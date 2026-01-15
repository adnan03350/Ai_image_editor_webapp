"""
Check plan Price IDs
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from payments.models import SubscriptionPlan

plans = SubscriptionPlan.objects.filter(is_active=True).order_by('price')

print("\n=== Plan Price IDs ===\n")

for p in plans:
    price_id = p.stripe_price_id
    is_product_id = price_id and price_id.startswith('prod_') if price_id else False
    is_price_id = price_id and price_id.startswith('price_') if price_id else False
    
    status = "CORRECT (Price ID)" if is_price_id else ("WRONG (Product ID - needs Price ID)" if is_product_id else "NOT SET")
    
    print(f"{p.name}:")
    print(f"  Stripe ID: {price_id if price_id else 'NOT SET'}")
    print(f"  Status: {status}")
    print()
