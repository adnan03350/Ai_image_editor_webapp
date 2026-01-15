"""
Test subscription UI state
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from payments.models import Subscription, SubscriptionPlan
from users.models import User
from django.test import RequestFactory
from payments.context_processors import subscription_context

print("\n=== Testing Subscription UI State ===\n")

# Test context processor
factory = RequestFactory()
request = factory.get('/')

# Test with authenticated user
users = User.objects.filter(is_authenticated=True)[:3]
if not users.exists():
    users = User.objects.all()[:3]

for user in users:
    print(f"\nUser: {user.username}")
    request.user = user
    
    # Get subscription
    try:
        subscription = user.subscription
        print(f"  Has subscription: Yes")
        print(f"  Plan: {subscription.plan.name if subscription.plan else 'None'}")
        print(f"  Status: {subscription.status}")
        print(f"  is_active(): {subscription.is_active()}")
    except:
        print(f"  Has subscription: No")
    
    # Test context processor
    context = subscription_context(request)
    print(f"  Context processor returns:")
    print(f"    is_subscribed: {context.get('is_subscribed', 'NOT SET')}")
    print(f"    user_subscription: {'SET' if context.get('user_subscription') else 'NOT SET'}")
    print(f"    user_plan: {context.get('user_plan', 'NOT SET')}")

print("\n=== Testing Pricing View Context ===\n")
from payments.views import pricing
from django.contrib.auth import get_user

# Get a test user
test_user = User.objects.first()
if test_user:
    request.user = test_user
    print(f"Testing with user: {test_user.username}")
    
    # Simulate pricing view
    try:
        subscription = test_user.subscription
        is_subscribed = False
        if subscription and subscription.plan:
            is_subscribed = subscription.is_active()
        print(f"  is_subscribed calculated: {is_subscribed}")
        print(f"  subscription.plan: {subscription.plan.name if subscription.plan else 'None'}")
    except Exception as e:
        print(f"  Error: {e}")

print("\n=== Summary ===")
print("If is_subscribed is False but user has active subscription:")
print("  - Check subscription.is_active() method")
print("  - Check subscription.status and current_period_end")
