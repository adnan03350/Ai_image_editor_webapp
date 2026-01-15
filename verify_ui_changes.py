"""
Verify UI changes are in place
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from payments.models import Subscription
from users.models import User

print("\n=== Verifying UI Changes ===\n")

# Check users
users = User.objects.all()[:5]
print(f"Found {users.count()} users\n")

for user in users:
    print(f"User: {user.username}")
    try:
        sub = user.subscription
        print(f"  Subscription exists: Yes")
        print(f"  Plan: {sub.plan.name if sub.plan else 'None'}")
        print(f"  Status: {sub.status}")
        print(f"  is_active(): {sub.is_active()}")
        print(f"  Period end: {sub.current_period_end}")
    except Exception as e:
        print(f"  Subscription exists: No ({type(e).__name__})")

print("\n=== Checking Template Files ===\n")

# Check if files exist and have the right content
import os
from pathlib import Path

files_to_check = [
    'templates/payments/pricing.html',
    'templates/core/methods.html',
    'templates/payments/success.html',
    'templates/base.html',
    'payments/context_processors.py',
    'payments/views.py',
]

for file_path in files_to_check:
    full_path = Path(file_path)
    if full_path.exists():
        content = full_path.read_text(encoding='utf-8')
        
        # Check for key indicators
        has_is_subscribed = 'is_subscribed' in content
        has_subscribed_badge = 'Subscribed ✅' in content or 'Subscribed' in content
        has_success_modal = 'success-modal' in content or 'fixed inset-0' in content
        
        print(f"{file_path}:")
        print(f"  Exists: Yes")
        print(f"  Has is_subscribed: {has_is_subscribed}")
        if 'pricing.html' in file_path:
            print(f"  Has subscribed badge: {has_subscribed_badge}")
        if 'success.html' in file_path:
            print(f"  Has modal: {has_success_modal}")
        if 'methods.html' in file_path:
            print(f"  Has subscription card: {'Subscription Status Card' in content}")
    else:
        print(f"{file_path}: NOT FOUND")

print("\n=== Next Steps ===")
print("1. RESTART your Django server (Ctrl+C, then: python manage.py runserver)")
print("2. Clear browser cache (Ctrl+Shift+R or Ctrl+F5)")
print("3. Make sure you're logged in")
print("4. Check the pricing page - should show 'Subscribed ✅' if you have active subscription")
