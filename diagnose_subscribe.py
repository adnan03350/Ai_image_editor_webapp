"""
Diagnose Subscribe Now button issues
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from payments.models import SubscriptionPlan
from django.conf import settings

print("\n=== Subscribe Button Diagnosis ===\n")

# Check Stripe keys
print("1. Stripe Configuration:")
print(f"   STRIPE_PUBLISHABLE_KEY: {'SET' if settings.STRIPE_PUBLISHABLE_KEY else 'NOT SET'}")
print(f"   STRIPE_SECRET_KEY: {'SET' if settings.STRIPE_SECRET_KEY else 'NOT SET'}")
print()

# Check plans
print("2. Subscription Plans:")
plans = SubscriptionPlan.objects.filter(is_active=True).order_by('price')
for p in plans:
    price_id = p.stripe_price_id
    is_product_id = price_id and price_id.startswith('prod_') if price_id else False
    is_price_id = price_id and price_id.startswith('price_') if price_id else False
    
    status = "CORRECT (Price ID)" if is_price_id else ("WRONG (Product ID)" if is_product_id else "NOT SET")
    
    print(f"   {p.name} (ID: {p.id}):")
    print(f"     Price: ${p.price}/month")
    print(f"     Stripe ID: {price_id if price_id else 'NOT SET'}")
    print(f"     Status: {status}")
    print(f"     Checkout URL: /payments/checkout/{p.id}/")
    print()

# Check issues
print("3. Issues Found:")
issues = []

if not settings.STRIPE_SECRET_KEY:
    issues.append("STRIPE_SECRET_KEY not set in .env file")
if not settings.STRIPE_PUBLISHABLE_KEY:
    issues.append("STRIPE_PUBLISHABLE_KEY not set in .env file")

wrong_ids = [p for p in plans if p.stripe_price_id and p.stripe_price_id.startswith('prod_')]
if wrong_ids:
    issues.append(f"{len(wrong_ids)} plan(s) have Product IDs instead of Price IDs")

if not issues:
    print("   No issues found!")
else:
    for issue in issues:
        print(f"   [ISSUE] {issue}")

print("\n=== Next Steps ===\n")

if wrong_ids:
    print("You still need to update Price IDs:")
    print("1. Go to: https://dashboard.stripe.com/test/products")
    print("2. Click on each product and copy the Price ID (starts with 'price_...')")
    print("3. Go to Django Admin: /admin/payments/subscriptionplan/")
    print("4. Edit each plan and paste the Price ID")
    print()

if not settings.STRIPE_SECRET_KEY:
    print("Add Stripe keys to .env file:")
    print("STRIPE_PUBLISHABLE_KEY=pk_test_...")
    print("STRIPE_SECRET_KEY=sk_test_...")
    print("Then restart Django server")
    print()
