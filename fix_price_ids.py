"""
Fix Price IDs - Convert Product IDs to Price IDs automatically
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from payments.models import SubscriptionPlan
import stripe
from django.conf import settings

print("\n=== Fixing Price IDs ===\n")

# Check Stripe API key
if not settings.STRIPE_SECRET_KEY:
    print("[ERROR] STRIPE_SECRET_KEY not set!")
    print("Please restart your server after adding keys to .env")
    exit(1)

stripe.api_key = settings.STRIPE_SECRET_KEY

# Map Product IDs to Plan names
product_to_plan = {
    'prod_TmRp3qgCeglBU8': 'Basic',
    'prod_TmRqLeVdL5cHXk': 'Pro',
    'prod_TmRruShOOKWIq2': 'Enterprise',
}

# Get all plans
plans = SubscriptionPlan.objects.all()

updated_count = 0

for plan in plans:
    print(f"\nChecking plan: {plan.name}")
    print(f"  Current stripe_price_id: {plan.stripe_price_id}")
    
    # Check if it's a Product ID
    if plan.stripe_price_id and plan.stripe_price_id.startswith('prod_'):
        print(f"  [FIXING] This is a Product ID, converting to Price ID...")
        
        try:
            # Get prices for this product
            prices = stripe.Price.list(product=plan.stripe_price_id, limit=10, active=True)
            
            if prices.data:
                # Get the first active recurring price
                price = None
                for p in prices.data:
                    if p.active and p.type == 'recurring':
                        price = p
                        break
                
                if price:
                    old_id = plan.stripe_price_id
                    plan.stripe_price_id = price.id
                    plan.save()
                    print(f"  [SUCCESS] Updated!")
                    print(f"    Old: {old_id}")
                    print(f"    New: {price.id}")
                    print(f"    Amount: ${price.unit_amount/100:.2f} {price.currency.upper()}")
                    updated_count += 1
                else:
                    print(f"  [ERROR] No active recurring price found for this product")
            else:
                print(f"  [ERROR] No prices found for this product")
                
        except stripe.error.StripeError as e:
            print(f"  [ERROR] Could not fetch prices from Stripe: {e}")
    
    elif plan.stripe_price_id and plan.stripe_price_id.startswith('price_'):
        print(f"  [OK] Already has a valid Price ID")
        
        # Verify it exists in Stripe
        try:
            price = stripe.Price.retrieve(plan.stripe_price_id)
            print(f"  [OK] Price verified in Stripe")
        except stripe.error.StripeError as e:
            print(f"  [WARNING] Price ID not found in Stripe: {e}")
    else:
        print(f"  [ERROR] Invalid or missing stripe_price_id")

print(f"\n=== Summary ===")
print(f"Updated {updated_count} plan(s)")

if updated_count > 0:
    print("\n[SUCCESS] Price IDs have been fixed!")
    print("Now try clicking 'Subscribe Now' again.")
    print("\nThe button should work now!")
else:
    print("\nNo updates needed or errors occurred.")
    print("Please check the output above for details.")
