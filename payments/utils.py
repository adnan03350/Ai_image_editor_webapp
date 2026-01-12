"""
Utility functions for payment and subscription management.
"""
from functools import wraps
from django.shortcuts import redirect
from django.contrib import messages
from .models import Subscription


def check_subscription_required(view_func):
    """Decorator to check if user has active subscription before processing images."""
    @wraps(view_func)
    def _wrapped_view(request, *args, **kwargs):
        if not request.user.is_authenticated:
            # Allow anonymous users (they get free tier)
            return view_func(request, *args, **kwargs)
        
        try:
            subscription = request.user.subscription
        except Subscription.DoesNotExist:
            # No subscription = free tier (5 images/month)
            subscription = None
        
        if subscription:
            subscription.reset_monthly_usage()
            
            if not subscription.can_process_image():
                messages.warning(
                    request,
                    f"You've reached your monthly limit. Upgrade to a premium plan for unlimited processing!"
                )
                return redirect('payments:pricing')
        else:
            # Free tier - check if they've used 5 images
            # This is a simple check - in production, you'd want to track this properly
            # For now, we'll allow it and track in the subscription model
            pass
        
        return view_func(request, *args, **kwargs)
    
    return _wrapped_view


def increment_usage(user):
    """Increment image processing usage for a user."""
    if not user.is_authenticated:
        return  # Anonymous users don't track usage
    
    try:
        subscription = user.subscription
        subscription.increment_usage()
    except Subscription.DoesNotExist:
        # Create a free subscription for tracking
        subscription = Subscription.objects.create(
            user=user,
            status='active'  # Free tier is "active"
        )
        subscription.increment_usage()
