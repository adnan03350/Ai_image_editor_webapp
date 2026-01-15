"""
Detailed check of subscription plans - Product IDs vs Price IDs
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from payments.models import SubscriptionPlan
import stripe
from django.conf import settings

print("\n=== Subscription Plans Check ===\n")

# Check Stripe API key
if not settings.STRIPE_SECRET_KEY:
    print("[ERROR] STRIPE_SECRET_KEY not set!")
    print("Please restart your server after adding keys to .env")
else:
    print("[OK] STRIPE_SECRET_KEY is set")
    stripe.api_key = settings.STRIPE_SECRET_KEY

# Check all plans
plans = SubscriptionPlan.objects.all()

if not plans.exists():
    print("[ERROR] No plans found in database!")
    print("Run: python manage.py setup_plans")
else:
    print(f"\nFound {plans.count()} plan(s):\n")
    
    for plan in plans:
        print(f"Plan: {plan.name}")
        print(f"  ID: {plan.id}")
        print(f"  Price: ${plan.price}")
        print(f"  Active: {plan.is_active}")
        print(f"  stripe_price_id: {plan.stripe_price_id}")
        
        # Check if it's a Product ID or Price ID
        if plan.stripe_price_id:
            if plan.stripe_price_id.startswith('prod_'):
                print(f"  [ERROR] This is a PRODUCT ID, not a PRICE ID!")
                print(f"  You need a Price ID (starts with 'price_')")
                
                # Try to get prices for this product
                try:
                    product = stripe.Product.retrieve(plan.stripe_price_id)
                    prices = stripe.Price.list(product=plan.stripe_price_id, limit=10)
                    
                    if prices.data:
                        print(f"  Available Price IDs for this product:")
                        for price in prices.data:
                            print(f"    - {price.id} (${price.unit_amount/100:.2f} {price.currency.upper()})")
                            print(f"      Active: {price.active}, Type: {price.type}")
                    else:
                        print(f"  [WARNING] No prices found for this product in Stripe!")
                except stripe.error.StripeError as e:
                    print(f"  [ERROR] Could not fetch product from Stripe: {e}")
                    
            elif plan.stripe_price_id.startswith('price_'):
                print(f"  [OK] This is a valid Price ID")
                
                # Verify the price exists in Stripe
                try:
                    price = stripe.Price.retrieve(plan.stripe_price_id)
                    print(f"  [OK] Price verified in Stripe")
                    print(f"    Amount: ${price.unit_amount/100:.2f} {price.currency.upper()}")
                    print(f"    Active: {price.active}")
                    print(f"    Product: {price.product}")
                except stripe.error.StripeError as e:
                    print(f"  [ERROR] Price ID not found in Stripe: {e}")
            else:
                print(f"  [ERROR] Invalid format (should start with 'price_' or 'prod_')")
        else:
            print(f"  [ERROR] stripe_price_id is empty!")
        
        print()

print("\n=== Summary ===")
print("If you see Product IDs (prod_...), you need to:")
print("1. Go to Stripe Dashboard: https://dashboard.stripe.com/test/products")
print("2. Click on each product")
print("3. Find the Price ID (starts with 'price_')")
print("4. Update the plan in Django Admin with the Price ID")
print("\nOr run: python manage.py update_stripe_prices")
