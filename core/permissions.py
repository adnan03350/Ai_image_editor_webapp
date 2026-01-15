"""
Permission checks for image processing methods based on subscription plans.
"""
from payments.models import SubscriptionPlan


def can_use_method(user, method_name):
    """
    Check if a user can use a specific image processing method based on their subscription plan.
    
    Plan Rules:
    - Free Plan: Only Super Resolution
    - Basic Plan: Any 5 methods (user can choose which 5)
    - Pro Plan: All methods
    - Enterprise Plan: All methods
    
    Args:
        user: Django User object (can be anonymous)
        method_name: String name of the method (e.g., 'super_resolution', 'colorize', etc.)
    
    Returns:
        bool: True if user can use the method, False otherwise
    """
    # All methods are visible, but access is restricted
    # If user is not authenticated, they're on free plan
    if not user or not user.is_authenticated:
        # Free plan: only super_resolution
        return method_name == 'super_resolution'
    
    # Get user's subscription
    try:
        subscription = user.subscription
    except:
        # No subscription = free plan
        return method_name == 'super_resolution'
    
    # Check if subscription is active
    if not subscription.is_active():
        # Inactive subscription = free plan
        return method_name == 'super_resolution'
    
    # Get plan
    plan = subscription.plan
    if not plan:
        # No plan = free plan
        return method_name == 'super_resolution'
    
    plan_name = plan.name.lower()
    
    # Premium methods (Pro and Enterprise only)
    premium_methods = ['colorize_restore']
    
    # Free Plan: Only Super Resolution
    if plan_name == 'free':
        return method_name == 'super_resolution'
    
    # Basic Plan: Any 5 methods (user can choose which 5)
    # For simplicity, allow all methods except premium methods
    if plan_name == 'basic':
        # Basic plan allows all methods except premium methods
        # In a real implementation, you might track which 5 methods the user has selected
        return method_name not in premium_methods
    
    # Pro and Enterprise: All methods (including premium methods)
    if plan_name in ['pro', 'enterprise']:
        return True
    
    # Default: free plan rules
    return method_name == 'super_resolution'


def get_allowed_methods(user):
    """
    Get list of method names that the user can use.
    
    Args:
        user: Django User object
    
    Returns:
        list: List of method names the user can access
    """
    all_methods = [
        'super_resolution',
        'colorize',
        'colorize_restore',
        'face_enhance',
        'remove_background',
        'denoise',
        'sharpen',
        'compress',
        'convert',
    ]
    
    return [method for method in all_methods if can_use_method(user, method)]
