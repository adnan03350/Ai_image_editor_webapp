"""
Context processors for payments app.
"""
from .models import Subscription

def subscription_context(request):
    """Add subscription information to template context."""
    context = {}
    if request.user.is_authenticated:
        try:
            subscription = request.user.subscription
            if subscription:
                context['user_subscription'] = subscription
                if subscription.plan:
                    context['user_plan'] = subscription.plan
                    context['is_subscribed'] = subscription.is_active()
                else:
                    context['is_subscribed'] = False
            else:
                context['is_subscribed'] = False
        except Subscription.DoesNotExist:
            context['is_subscribed'] = False
    else:
        context['is_subscribed'] = False
    return context
