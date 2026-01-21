"""
Payment views for Stripe integration.
"""
import stripe
import logging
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
from .defaults import ensure_default_plans

logger = logging.getLogger(__name__)

# Set Stripe API key - check if it's set
if settings.STRIPE_SECRET_KEY:
    stripe.api_key = settings.STRIPE_SECRET_KEY
else:
    # If not set, stripe will raise an error when used
    pass


@login_required
def pricing(request):
    """Display pricing plans."""
    plans = SubscriptionPlan.objects.filter(is_active=True).order_by('price')
    if not plans.exists():
        # Fresh deploy safety: ensure the pricing page never renders empty.
        ensure_default_plans()
        plans = SubscriptionPlan.objects.filter(is_active=True).order_by('price')
    
    # Get user subscription with proper error handling
    user_subscription = None
    is_subscribed = False
    try:
        user_subscription = request.user.subscription
        if user_subscription and user_subscription.plan:
            is_subscribed = user_subscription.is_active()
    except:
        pass
    
    context = {
        'plans': plans,
        'user_subscription': user_subscription,
        'is_subscribed': is_subscribed,
        'stripe_publishable_key': settings.STRIPE_PUBLISHABLE_KEY,
        'stripe_configured': bool(settings.STRIPE_SECRET_KEY),
    }
    return render(request, 'payments/pricing.html', context)


@login_required
def create_checkout_session(request, plan_id):
    """Create Stripe checkout session."""
    import logging
    logger = logging.getLogger(__name__)
    
    try:
        # Check if Stripe API key is configured
        if not settings.STRIPE_SECRET_KEY:
            logger.error("Stripe secret key not configured")
            messages.error(request, "Stripe is not configured. Please contact the administrator.")
            return redirect('payments:pricing')
        
        # Ensure Stripe API key is set
        stripe.api_key = settings.STRIPE_SECRET_KEY
        
        # Get the plan
        try:
            plan = SubscriptionPlan.objects.get(id=plan_id, is_active=True)
        except SubscriptionPlan.DoesNotExist:
            logger.error(f"Plan {plan_id} not found or not active")
            messages.error(request, "Plan not found or not available.")
            return redirect('payments:pricing')
        
        # Check if plan has valid Price ID
        if not plan.stripe_price_id:
            logger.error(f"Plan {plan.name} has no stripe_price_id")
            messages.error(request, f"Plan '{plan.name}' is not properly configured. Please contact support.")
            return redirect('payments:pricing')
        
        if not plan.stripe_price_id.startswith('price_'):
            logger.error(f"Plan {plan.name} has invalid stripe_price_id: {plan.stripe_price_id}")
            messages.error(request, f"Plan '{plan.name}' has invalid configuration. Please contact support.")
            return redirect('payments:pricing')
        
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
                logger.info(f"Created Stripe customer {customer.id} for user {user.id}")
            except stripe.error.StripeError as e:
                logger.error(f"Error creating Stripe customer: {e}")
                messages.error(request, f"Error creating customer: {str(e)}")
                return redirect('payments:pricing')
        
        # Create checkout session
        try:
            # Build success URL - Stripe will replace {CHECKOUT_SESSION_ID} with actual session ID
            success_url = request.build_absolute_uri('/payments/success/') + '?session_id={CHECKOUT_SESSION_ID}'
            
            checkout_session = stripe.checkout.Session.create(
                customer=subscription.stripe_customer_id,
                payment_method_types=['card'],
                line_items=[{
                    'price': plan.stripe_price_id,
                    'quantity': 1,
                }],
                mode='subscription',
                success_url=success_url,
                cancel_url=request.build_absolute_uri('/payments/cancel/'),
                metadata={
                    'user_id': str(user.id),
                    'plan_id': str(plan.id),
                },
                allow_promotion_codes=True,
            )
            logger.info(f"Created checkout session {checkout_session.id} for user {user.id}, plan {plan.id}")
            return redirect(checkout_session.url)
        except stripe.error.StripeError as e:
            logger.error(f"Error creating checkout session: {e}")
            messages.error(request, f"Error creating checkout session: {str(e)}")
            return redirect('payments:pricing')
            
    except Exception as e:
        logger.exception(f"Unexpected error in create_checkout_session: {e}")
        messages.error(request, "An unexpected error occurred. Please try again later.")
        return redirect('payments:pricing')


@login_required
def success(request):
    """Handle successful payment."""
    import logging
    logger = logging.getLogger(__name__)
    
    # Ensure Stripe API key is set
    if settings.STRIPE_SECRET_KEY:
        stripe.api_key = settings.STRIPE_SECRET_KEY
    else:
        messages.error(request, "Stripe is not configured.")
        return redirect('payments:pricing')
    
    session_id = request.GET.get('session_id')
    
    # Handle missing or invalid session_id
    if not session_id or session_id == '{CHECKOUT_SESSION_ID}' or (session_id and not session_id.startswith('cs_')):
        # If session_id is invalid, check if user has subscription (active or recent)
        # This handles cases where Stripe redirect fails or user accesses page directly
        logger.warning(f"Success page accessed with invalid session_id: {session_id}")
        
        try:
            # Check if current user has a subscription
            user_subscription = request.user.subscription
            
            if user_subscription:
                # If subscription has a plan, show success page
                if user_subscription.plan:
                    logger.info(f"User {request.user.id} has subscription with plan {user_subscription.plan.name}, showing success page")
                    return render(request, 'payments/success.html', {
                        'plan': user_subscription.plan,
                        'subscription': user_subscription,
                        'session_id': None,
                        'is_subscribed': user_subscription.is_active()
                    })
                else:
                    # Subscription exists but no plan yet - webhook might be processing
                    logger.info(f"User {request.user.id} has subscription without plan, redirecting to manage")
                    messages.info(request, "Your payment is being processed. Please check your subscription status below.")
                    return redirect('payments:manage')
        except Exception as e:
            logger.error(f"Error checking subscription in success view: {e}")
        
        # No subscription found - redirect to manage page with helpful message
        # (user might have completed checkout but webhook is still processing)
        logger.info(f"User {request.user.id} accessed success page without subscription, redirecting to manage")
        messages.info(request, "If you just completed a payment, it may still be processing. Please check your subscription status.")
        return redirect('payments:manage')
    
    # Valid session_id provided, retrieve from Stripe
    try:
        session = stripe.checkout.Session.retrieve(session_id)
        
        if session.payment_status == 'paid':
            # Immediately update subscription (don't wait for webhook)
            user_id = session.metadata.get('user_id')
            plan_id = session.metadata.get('plan_id')
            
            if user_id and plan_id:
                try:
                    user = User.objects.get(id=user_id)
                    plan = SubscriptionPlan.objects.get(id=plan_id)
                    
                    # Get or create subscription
                    subscription, created = Subscription.objects.get_or_create(
                        user=user,
                        defaults={'plan': plan, 'status': 'incomplete'}
                    )
                    
                    # Update subscription immediately
                    subscription.plan = plan
                    subscription.status = 'active'
                    
                    # Get subscription ID from session (for subscription mode)
                    if hasattr(session, 'subscription') and session.subscription:
                        subscription.stripe_subscription_id = session.subscription
                        # Get subscription details from Stripe
                        try:
                            stripe_sub = stripe.Subscription.retrieve(session.subscription)
                            subscription.current_period_start = timezone.datetime.fromtimestamp(
                                stripe_sub.current_period_start,
                                tz=timezone.utc
                            )
                            subscription.current_period_end = timezone.datetime.fromtimestamp(
                                stripe_sub.current_period_end,
                                tz=timezone.utc
                            )
                        except:
                            pass
                    else:
                        # Set default period (1 month from now)
                        subscription.current_period_start = timezone.now()
                        subscription.current_period_end = timezone.now() + timezone.timedelta(days=30)
                    
                    subscription.save()
                    
                    # Refresh user object to get updated subscription
                    user.refresh_from_db()
                    
                    # Pass plan name to template for congratulations
                    return render(request, 'payments/success.html', {
                        'plan': plan,
                        'subscription': subscription,
                        'session_id': session_id,
                        'is_subscribed': True
                    })
                    
                except (User.DoesNotExist, SubscriptionPlan.DoesNotExist) as e:
                    logger.error(f"Error updating subscription: {e}")
            
            # Fallback to manage page
            messages.success(request, "Payment successful! Your subscription is now active.")
            return redirect('payments:manage')
        else:
            messages.warning(request, "Payment is still processing. You will be notified when it's complete.")
            return redirect('payments:pricing')
    except stripe.error.StripeError as e:
        logger.error(f"Stripe error retrieving session {session_id}: {str(e)}")
        messages.error(request, f"Error retrieving session: {str(e)}")
        return redirect('payments:pricing')
    except Exception as e:
        logger.exception(f"Unexpected error in success view: {e}")
        messages.error(request, "An unexpected error occurred. Please contact support.")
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


@login_required
def debug_subscription(request):
    """Debug view to check subscription state."""
    try:
        subscription = request.user.subscription
        context = {
            'user': request.user,
            'subscription': subscription,
            'has_subscription': True,
            'has_plan': subscription.plan is not None,
            'plan_name': subscription.plan.name if subscription.plan else None,
            'status': subscription.status,
            'is_active': subscription.is_active(),
            'current_period_end': subscription.current_period_end,
        }
    except:
        context = {
            'user': request.user,
            'has_subscription': False,
        }
    
    # Test context processor
    from payments.context_processors import subscription_context
    ctx_processor = subscription_context(request)
    context['context_processor'] = ctx_processor
    
    return render(request, 'payments/debug.html', context)
