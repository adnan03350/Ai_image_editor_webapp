"""
Check subscription setup issues
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from payments.models import SubscriptionPlan
from django.conf import settings

print("\n=== Subscription Setup Check ===\n")

# Check Stripe keys
print("1. Stripe Configuration:")
print(f"   STRIPE_PUBLISHABLE_KEY: {'SET' if settings.STRIPE_PUBLISHABLE_KEY else 'NOT SET'}")
print(f"   STRIPE_SECRET_KEY: {'SET' if settings.STRIPE_SECRET_KEY else 'NOT SET'}")
print()

# Check plans
print("2. Subscription Plans:")
plans = SubscriptionPlan.objects.filter(is_active=True).order_by('price')
for p in plans:
    price_id_status = "SET" if p.stripe_price_id and p.stripe_price_id != 'price_basic_monthly' and not p.stripe_price_id.startswith('price_') == False else "NOT SET"
    print(f"   {p.name}:")
    print(f"     Price: ${p.price}/month")
    print(f"     Stripe Price ID: {p.stripe_price_id if p.stripe_price_id else 'NOT SET'}")
    print(f"     Price ID Status: {price_id_status}")
    print()

# Check URLs
print("3. Checkout URLs:")
for p in plans:
    print(f"   {p.name}: /payments/checkout/{p.id}/")
print()

print("=== Issues to Check ===")
if not settings.STRIPE_SECRET_KEY:
    print("❌ STRIPE_SECRET_KEY not set - Add to .env file")
if not settings.STRIPE_PUBLISHABLE_KEY:
    print("❌ STRIPE_PUBLISHABLE_KEY not set - Add to .env file")
    
missing_price_ids = [p for p in plans if not p.stripe_price_id or p.stripe_price_id.startswith('price_') == False]
if missing_price_ids:
    print(f"❌ {len(missing_price_ids)} plan(s) missing valid Stripe Price IDs")
    print("   Update in Django Admin: /admin/payments/subscriptionplan/")
