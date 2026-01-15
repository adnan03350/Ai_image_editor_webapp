"""
Comprehensive test of the entire web application
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.conf import settings
from payments.models import SubscriptionPlan, Subscription
from users.models import User
import stripe

print("\n" + "="*60)
print("COMPREHENSIVE WEB APP TEST")
print("="*60 + "\n")

# 1. Environment & Settings
print("1. ENVIRONMENT & SETTINGS")
print("-" * 60)
print(f"DEBUG: {settings.DEBUG}")
print(f"SECRET_KEY: {'SET' if settings.SECRET_KEY else 'NOT SET'}")
print(f"Database: {settings.DATABASES['default']['ENGINE']}")
print()

# 2. Stripe Configuration
print("2. STRIPE CONFIGURATION")
print("-" * 60)
stripe_pub = settings.STRIPE_PUBLISHABLE_KEY
stripe_sec = settings.STRIPE_SECRET_KEY
print(f"STRIPE_PUBLISHABLE_KEY: {'SET' if stripe_pub else 'NOT SET'}")
print(f"STRIPE_SECRET_KEY: {'SET' if stripe_sec else 'NOT SET'}")

if stripe_sec:
    stripe.api_key = stripe_sec
    try:
        # Test API connection
        account = stripe.Account.retrieve()
        print(f"[OK] Stripe API connection successful")
    except Exception as e:
        print(f"[ERROR] Stripe API connection failed: {e}")
else:
    print("[ERROR] Stripe secret key not configured!")
print()

# 3. Subscription Plans
print("3. SUBSCRIPTION PLANS")
print("-" * 60)
plans = SubscriptionPlan.objects.filter(is_active=True)
print(f"Active plans: {plans.count()}")

if plans.count() == 0:
    print("[ERROR] No active plans found!")
    print("Run: python manage.py setup_plans")
else:
    for plan in plans:
        print(f"\n  Plan: {plan.name} (ID: {plan.id})")
        print(f"    Price: ${plan.price}/{plan.interval}")
        print(f"    Stripe Price ID: {plan.stripe_price_id}")
        
        if plan.stripe_price_id:
            if plan.stripe_price_id.startswith('prod_'):
                print(f"    [ERROR] Product ID instead of Price ID!")
            elif plan.stripe_price_id.startswith('price_'):
                try:
                    price = stripe.Price.retrieve(plan.stripe_price_id)
                    print(f"    [OK] Price verified: ${price.unit_amount/100:.2f}")
                except Exception as e:
                    print(f"    [ERROR] Price not found in Stripe: {e}")
            else:
                print(f"    [ERROR] Invalid format")
        else:
            print(f"    [ERROR] No Price ID set")
print()

# 4. Users & Authentication
print("4. USERS & AUTHENTICATION")
print("-" * 60)
total_users = User.objects.count()
active_users = User.objects.filter(is_active=True).count()
print(f"Total users: {total_users}")
print(f"Active users: {active_users}")

# Check admin user
admin_users = User.objects.filter(is_superuser=True)
if admin_users.exists():
    admin = admin_users.first()
    print(f"Admin user: {admin.username} (ID: {admin.id})")
    print(f"  Email: {admin.email}")
    print(f"  Active: {admin.is_active}")
else:
    print("[WARNING] No admin user found!")
print()

# 5. Subscriptions
print("5. SUBSCRIPTIONS")
print("-" * 60)
subscriptions = Subscription.objects.all()
print(f"Total subscriptions: {subscriptions.count()}")
active_subs = subscriptions.filter(status='active')
print(f"Active subscriptions: {active_subs.count()}")

if subscriptions.exists():
    for sub in subscriptions[:5]:  # Show first 5
        print(f"\n  User: {sub.user.username}")
        print(f"    Plan: {sub.plan.name if sub.plan else 'None'}")
        print(f"    Status: {sub.status}")
        print(f"    Stripe Customer ID: {sub.stripe_customer_id or 'Not set'}")
print()

# 6. URL Routing
print("6. URL ROUTING")
print("-" * 60)
print("Key URLs:")
print("  - Pricing: /payments/pricing/")
print("  - Checkout: /payments/checkout/<plan_id>/")
print("  - Success: /payments/success/")
print("  - Cancel: /payments/cancel/")
print("  - Manage: /payments/manage/")
print("  - Login: /auth/login/")
print("  - Register: /auth/register/")
print("  - Dashboard: /")
print()

# 7. Checkout Flow Test
print("7. CHECKOUT FLOW TEST")
print("-" * 60)
if plans.exists() and stripe_sec:
    test_plan = plans.first()
    print(f"Testing with plan: {test_plan.name} (ID: {test_plan.id})")
    
    if test_plan.stripe_price_id and test_plan.stripe_price_id.startswith('price_'):
        try:
            # Test creating a checkout session
            test_customer = stripe.Customer.create(
                email="test@example.com",
                name="Test User",
                metadata={'test': 'true'}
            )
            
            checkout = stripe.checkout.Session.create(
                customer=test_customer.id,
                payment_method_types=['card'],
                line_items=[{
                    'price': test_plan.stripe_price_id,
                    'quantity': 1,
                }],
                mode='subscription',
                success_url='https://example.com/success',
                cancel_url='https://example.com/cancel',
            )
            
            print(f"[OK] Checkout session can be created")
            print(f"     Session ID: {checkout.id}")
            print(f"     URL: {checkout.url[:80]}...")
            
            # Cleanup
            stripe.Customer.delete(test_customer.id)
        except Exception as e:
            print(f"[ERROR] Cannot create checkout session: {e}")
    else:
        print("[ERROR] Plan has invalid Price ID")
else:
    print("[SKIP] Cannot test - missing plans or Stripe key")
print()

# 8. Summary & Recommendations
print("8. SUMMARY & RECOMMENDATIONS")
print("-" * 60)

issues = []
warnings = []

if not stripe_pub or not stripe_sec:
    issues.append("Stripe API keys not configured")

if plans.count() == 0:
    issues.append("No active subscription plans")

for plan in plans:
    if not plan.stripe_price_id:
        issues.append(f"Plan '{plan.name}' has no Price ID")
    elif plan.stripe_price_id.startswith('prod_'):
        issues.append(f"Plan '{plan.name}' has Product ID instead of Price ID")

if not issues:
    print("[SUCCESS] All critical checks passed!")
    print("\nIf 'Subscribe Now' button still doesn't work:")
    print("  1. Make sure user is logged in")
    print("  2. Check browser console for JavaScript errors (F12)")
    print("  3. Check Django server logs for errors")
    print("  4. Try clicking the link directly: /payments/checkout/7/")
else:
    print("[ISSUES FOUND]:")
    for issue in issues:
        print(f"  - {issue}")
    print("\nFix these issues first!")

print("\n" + "="*60)
