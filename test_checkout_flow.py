"""
Test the checkout flow to identify issues
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from payments.models import SubscriptionPlan
from django.conf import settings
import stripe

print("\n=== Testing Checkout Flow ===\n")

# 1. Check Stripe keys
print("1. Stripe Configuration:")
print(f"   STRIPE_SECRET_KEY: {'SET' if settings.STRIPE_SECRET_KEY else 'NOT SET'}")
print(f"   STRIPE_PUBLISHABLE_KEY: {'SET' if settings.STRIPE_PUBLISHABLE_KEY else 'NOT SET'}")
if settings.STRIPE_SECRET_KEY:
    stripe.api_key = settings.STRIPE_SECRET_KEY
    print("   [OK] Stripe API key configured")
else:
    print("   [ERROR] Stripe API key not set!")
    exit(1)

# 2. Check plans
print("\n2. Subscription Plans:")
plans = SubscriptionPlan.objects.filter(is_active=True)
if not plans.exists():
    print("   [ERROR] No active plans found!")
    exit(1)

for plan in plans:
    print(f"\n   Plan: {plan.name} (ID: {plan.id})")
    print(f"   Price: ${plan.price}")
    print(f"   Stripe Price ID: {plan.stripe_price_id}")
    
    # Check Price ID format
    if not plan.stripe_price_id:
        print("   [ERROR] stripe_price_id is empty!")
        continue
    
    if plan.stripe_price_id.startswith('prod_'):
        print("   [ERROR] This is a Product ID, not a Price ID!")
        continue
    
    if not plan.stripe_price_id.startswith('price_'):
        print("   [ERROR] Invalid format!")
        continue
    
    # Verify Price ID in Stripe
    try:
        price = stripe.Price.retrieve(plan.stripe_price_id)
        print(f"   [OK] Price verified in Stripe")
        print(f"   Amount: ${price.unit_amount/100:.2f} {price.currency.upper()}")
        print(f"   Active: {price.active}")
        print(f"   Type: {price.type}")
        
        # Test creating a checkout session (dry run)
        try:
            # We'll test with a test customer
            test_customer = stripe.Customer.create(
                email="test@example.com",
                name="Test User",
                metadata={'test': 'true'}
            )
            print(f"   [OK] Test customer created: {test_customer.id}")
            
            # Try to create a checkout session
            checkout = stripe.checkout.Session.create(
                customer=test_customer.id,
                payment_method_types=['card'],
                line_items=[{
                    'price': plan.stripe_price_id,
                    'quantity': 1,
                }],
                mode='subscription',
                success_url='https://example.com/success',
                cancel_url='https://example.com/cancel',
            )
            print(f"   [OK] Checkout session can be created!")
            print(f"   Checkout URL: {checkout.url}")
            
            # Clean up test customer
            stripe.Customer.delete(test_customer.id)
            print(f"   [OK] Test customer deleted")
            
        except stripe.error.StripeError as e:
            print(f"   [ERROR] Cannot create checkout session: {e}")
            
    except stripe.error.StripeError as e:
        print(f"   [ERROR] Price ID not found in Stripe: {e}")

# 3. Check URL routing
print("\n3. URL Routing:")
print("   Checkout URL pattern: /payments/checkout/<int:plan_id>/")
print("   Example URLs:")
for plan in plans:
    print(f"   - http://localhost:8000/payments/checkout/{plan.id}/")

print("\n=== Summary ===")
print("If all checks pass, the button should work.")
print("Make sure:")
print("1. User is logged in")
print("2. Server is running")
print("3. No JavaScript errors in browser console")
