"""
Payment views for Stripe integration.
"""
import stripe
from django.conf import settings
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.decorators import login_required
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods
from django.http import JsonResponse, HttpResponse
from django.contrib import messages
from django.utils import timezone
from .models import SubscriptionPlan, Subscription, Payment
from users.models import User
import json

stripe.api_key = settings.STRIPE_SECRET_KEY


@login_required
def pricing(request):
    """Display pricing plans."""
    plans = SubscriptionPlan.objects.filter(is_active=True).order_by('price')
    user_subscription = getattr(request.user, 'subscription', None)
    
    context = {
        'plans': plans,
        'user_subscription': user_subscription,
        'stripe_publishable_key': settings.STRIPE_PUBLISHABLE_KEY,
    }
    return render(request, 'payments/pricing.html', context)


@login_required
def create_checkout_session(request, plan_id):
    """Create Stripe checkout session."""
    plan = get_object_or_404(SubscriptionPlan, id=plan_id, is_active=True)
    
    # Get or create Stripe customer
    user = request.user
    subscription, created = Subscription.objects.get_or_create(
        user=user,
        defaults={'status': 'incomplete'}
    )
    
    if not subscription.stripe_customer_id:
        try:
            customer = stripe.Customer.create(
                email=user.email,
                name=user.get_full_name() or user.username,
                metadata={'user_id': user.id}
            )
            subscription.stripe_customer_id = customer.id
            subscription.save()
        except stripe.error.StripeError as e:
            messages.error(request, f"Error creating customer: {str(e)}")
            return redirect('payments:pricing')
    
    try:
        checkout_session = stripe.checkout.Session.create(
            customer=subscription.stripe_customer_id,
            payment_method_types=['card'],
            line_items=[{
                'price': plan.stripe_price_id,
                'quantity': 1,
            }],
            mode='subscription',
            success_url=request.build_absolute_uri('/payments/success/?session_id={CHECKOUT_SESSION_ID}'),
            cancel_url=request.build_absolute_uri('/payments/cancel/'),
            metadata={
                'user_id': user.id,
                'plan_id': plan.id,
            }
        )
        return redirect(checkout_session.url)
    except stripe.error.StripeError as e:
        messages.error(request, f"Error creating checkout session: {str(e)}")
        return redirect('payments:pricing')


@login_required
def success(request):
    """Handle successful payment."""
    session_id = request.GET.get('session_id')
    
    if not session_id:
        messages.error(request, "No session ID provided.")
        return redirect('payments:pricing')
    
    try:
        session = stripe.checkout.Session.retrieve(session_id)
        
        if session.payment_status == 'paid':
            # Update subscription from webhook, but show success message
            messages.success(request, "Payment successful! Your subscription is now active.")
            return redirect('core:dashboard')
        else:
            messages.warning(request, "Payment is still processing. You will be notified when it's complete.")
            return redirect('payments:pricing')
    except stripe.error.StripeError as e:
        messages.error(request, f"Error retrieving session: {str(e)}")
        return redirect('payments:pricing')


@login_required
def cancel(request):
    """Handle canceled payment."""
    messages.info(request, "Payment was canceled. You can try again anytime.")
    return redirect('payments:pricing')


@login_required
def subscription_manage(request):
    """Manage subscription (cancel, update)."""
    try:
        subscription = request.user.subscription
    except Subscription.DoesNotExist:
        messages.info(request, "You don't have an active subscription.")
        return redirect('payments:pricing')
    
    if request.method == 'POST':
        action = request.POST.get('action')
        
        if action == 'cancel':
            try:
                if subscription.stripe_subscription_id:
                    stripe_subscription = stripe.Subscription.retrieve(subscription.stripe_subscription_id)
                    stripe.Subscription.modify(
                        subscription.stripe_subscription_id,
                        cancel_at_period_end=True
                    )
                    subscription.cancel_at_period_end = True
                    subscription.save()
                    messages.success(request, "Your subscription will be canceled at the end of the current period.")
                else:
                    subscription.status = 'canceled'
                    subscription.save()
                    messages.success(request, "Subscription canceled.")
            except stripe.error.StripeError as e:
                messages.error(request, f"Error canceling subscription: {str(e)}")
        
        elif action == 'reactivate':
            try:
                if subscription.stripe_subscription_id:
                    stripe.Subscription.modify(
                        subscription.stripe_subscription_id,
                        cancel_at_period_end=False
                    )
                    subscription.cancel_at_period_end = False
                    subscription.save()
                    messages.success(request, "Subscription reactivated.")
            except stripe.error.StripeError as e:
                messages.error(request, f"Error reactivating subscription: {str(e)}")
        
        return redirect('payments:manage')
    
    # Get Stripe customer portal session
    portal_session = None
    if subscription.stripe_customer_id:
        try:
            portal_session = stripe.billing_portal.Session.create(
                customer=subscription.stripe_customer_id,
                return_url=request.build_absolute_uri('/payments/manage/'),
            )
        except stripe.error.StripeError:
            pass
    
    context = {
        'subscription': subscription,
        'portal_session': portal_session,
    }
    return render(request, 'payments/manage.html', context)


@csrf_exempt
@require_http_methods(["POST"])
def stripe_webhook(request):
    """Handle Stripe webhooks."""
    payload = request.body
    sig_header = request.META.get('HTTP_STRIPE_SIGNATURE')
    endpoint_secret = settings.STRIPE_WEBHOOK_SECRET
    
    try:
        event = stripe.Webhook.construct_event(
            payload, sig_header, endpoint_secret
        )
    except ValueError:
        return HttpResponse(status=400)
    except stripe.error.SignatureVerificationError:
        return HttpResponse(status=400)
    
    # Handle the event
    if event['type'] == 'checkout.session.completed':
        session = event['data']['object']
        handle_checkout_session(session)
    
    elif event['type'] == 'customer.subscription.created':
        subscription = event['data']['object']
        handle_subscription_created(subscription)
    
    elif event['type'] == 'customer.subscription.updated':
        subscription = event['data']['object']
        handle_subscription_updated(subscription)
    
    elif event['type'] == 'customer.subscription.deleted':
        subscription = event['data']['object']
        handle_subscription_deleted(subscription)
    
    elif event['type'] == 'invoice.payment_succeeded':
        invoice = event['data']['object']
        handle_payment_succeeded(invoice)
    
    elif event['type'] == 'invoice.payment_failed':
        invoice = event['data']['object']
        handle_payment_failed(invoice)
    
    return HttpResponse(status=200)


def handle_checkout_session(session):
    """Handle checkout session completion."""
    user_id = session['metadata'].get('user_id')
    plan_id = session['metadata'].get('plan_id')
    
    try:
        user = User.objects.get(id=user_id)
        plan = SubscriptionPlan.objects.get(id=plan_id)
        
        subscription, created = Subscription.objects.get_or_create(
            user=user,
            defaults={'plan': plan, 'status': 'incomplete'}
        )
        
        if session.get('subscription'):
            subscription.stripe_subscription_id = session['subscription']
            subscription.status = 'active'
            subscription.current_period_start = timezone.datetime.fromtimestamp(
                session.get('created', timezone.now().timestamp()),
                tz=timezone.utc
            )
            subscription.current_period_end = timezone.datetime.fromtimestamp(
                session.get('expires_at', timezone.now().timestamp() + 2592000),
                tz=timezone.utc
            )
        else:
            subscription.plan = plan
            subscription.status = 'active'
        
        subscription.save()
    except (User.DoesNotExist, SubscriptionPlan.DoesNotExist) as e:
        print(f"Error handling checkout session: {e}")


def handle_subscription_created(subscription_obj):
    """Handle subscription creation."""
    customer_id = subscription_obj['customer']
    
    try:
        subscription = Subscription.objects.get(stripe_customer_id=customer_id)
        subscription.stripe_subscription_id = subscription_obj['id']
        subscription.status = subscription_obj['status']
        subscription.current_period_start = timezone.datetime.fromtimestamp(
            subscription_obj['current_period_start'],
            tz=timezone.utc
        )
        subscription.current_period_end = timezone.datetime.fromtimestamp(
            subscription_obj['current_period_end'],
            tz=timezone.utc
        )
        subscription.save()
    except Subscription.DoesNotExist:
        pass


def handle_subscription_updated(subscription_obj):
    """Handle subscription update."""
    subscription_id = subscription_obj['id']
    
    try:
        subscription = Subscription.objects.get(stripe_subscription_id=subscription_id)
        subscription.status = subscription_obj['status']
        subscription.current_period_start = timezone.datetime.fromtimestamp(
            subscription_obj['current_period_start'],
            tz=timezone.utc
        )
        subscription.current_period_end = timezone.datetime.fromtimestamp(
            subscription_obj['current_period_end'],
            tz=timezone.utc
        )
        subscription.cancel_at_period_end = subscription_obj.get('cancel_at_period_end', False)
        subscription.save()
    except Subscription.DoesNotExist:
        pass


def handle_subscription_deleted(subscription_obj):
    """Handle subscription deletion."""
    subscription_id = subscription_obj['id']
    
    try:
        subscription = Subscription.objects.get(stripe_subscription_id=subscription_id)
        subscription.status = 'canceled'
        subscription.plan = None
        subscription.save()
    except Subscription.DoesNotExist:
        pass


def handle_payment_succeeded(invoice):
    """Handle successful payment."""
    customer_id = invoice['customer']
    subscription_id = invoice.get('subscription')
    
    try:
        subscription = Subscription.objects.get(stripe_customer_id=customer_id)
        if subscription_id:
            subscription.stripe_subscription_id = subscription_id
        
        # Create payment record
        Payment.objects.create(
            user=subscription.user,
            subscription=subscription,
            stripe_charge_id=invoice.get('charge'),
            amount=invoice['amount_paid'] / 100,  # Convert from cents
            currency=invoice['currency'],
            status='succeeded'
        )
        
        subscription.status = 'active'
        subscription.save()
    except Subscription.DoesNotExist:
        pass


def handle_payment_failed(invoice):
    """Handle failed payment."""
    customer_id = invoice['customer']
    
    try:
        subscription = Subscription.objects.get(stripe_customer_id=customer_id)
        subscription.status = 'past_due'
        subscription.save()
        
        # Create payment record
        Payment.objects.create(
            user=subscription.user,
            subscription=subscription,
            amount=invoice['amount_due'] / 100,
            currency=invoice['currency'],
            status='failed'
        )
    except Subscription.DoesNotExist:
        pass
