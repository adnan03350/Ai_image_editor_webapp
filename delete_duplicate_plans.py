"""
Script to delete duplicate subscription plans.
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from payments.models import SubscriptionPlan

# List of duplicate plan IDs to delete
duplicate_ids = [4, 5, 6]  # basic (lowercase), duplicate Pro, Enterprises (typo)

print("Deleting duplicate plans...")
print(f"Duplicate IDs to delete: {duplicate_ids}")

for plan_id in duplicate_ids:
    try:
        plan = SubscriptionPlan.objects.get(id=plan_id)
        plan_name = plan.name
        plan.delete()
        print(f"[SUCCESS] Deleted plan: {plan_name} (ID: {plan_id})")
    except SubscriptionPlan.DoesNotExist:
        print(f"[WARNING] Plan ID {plan_id} not found, skipping...")
    except Exception as e:
        print(f"[ERROR] Failed to delete plan ID {plan_id}: {str(e)}")

print("\nRemaining plans:")
remaining = SubscriptionPlan.objects.all().order_by('id')
for plan in remaining:
    print(f"  ID: {plan.id}, Name: {plan.name}, Price: ${plan.price}, Active: {plan.is_active}")

print("\n[SUCCESS] Cleanup complete!")
