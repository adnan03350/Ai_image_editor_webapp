"""
Verify subscription plans
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from payments.models import SubscriptionPlan

plans = SubscriptionPlan.objects.filter(is_active=True).order_by('price')

print('\n=== Subscription Plans ===\n')

for p in plans:
    images = "Unlimited" if p.max_images_per_month == 0 else f"{p.max_images_per_month} images"
    print(f"{p.name} Plan - ${p.price}/month")
    print(f"  Images/month: {images}")
    print(f"  Max size: {p.max_image_size_mb}MB")
    print(f"  Features: {len(p.features)} features")
    print(f"  Popular: {'Yes' if p.is_popular else 'No'}")
    print()
