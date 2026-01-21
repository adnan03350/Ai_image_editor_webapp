from decimal import Decimal

from django.db import migrations


def seed_default_plans(apps, schema_editor):
    SubscriptionPlan = apps.get_model("payments", "SubscriptionPlan")

    defaults = [
        {
            "name": "Basic",
            "stripe_price_id": "price_basic_monthly",
            "price": Decimal("9.99"),
            "currency": "usd",
            "interval": "month",
            "max_images_per_month": 100,
            "max_image_size_mb": 20,
            "watermark": False,
            "priority_processing": False,
            "api_access": False,
            "is_active": True,
            "is_popular": False,
            "description": "Perfect for casual users and hobbyists",
            "features": [
                "100 images per month",
                "All AI features",
                "No watermark",
                "20MB max file size",
                "Standard processing speed",
            ],
        },
        {
            "name": "Pro",
            "stripe_price_id": "price_pro_monthly",
            "price": Decimal("19.99"),
            "currency": "usd",
            "interval": "month",
            "max_images_per_month": 0,
            "max_image_size_mb": 50,
            "watermark": False,
            "priority_processing": True,
            "api_access": True,
            "is_active": True,
            "is_popular": True,
            "description": "Best for professionals and power users",
            "features": [
                "Unlimited images",
                "All AI features",
                "No watermark",
                "50MB max file size",
                "Priority processing",
                "API access",
            ],
        },
        {
            "name": "Enterprise",
            "stripe_price_id": "price_enterprise_monthly",
            "price": Decimal("49.99"),
            "currency": "usd",
            "interval": "month",
            "max_images_per_month": 0,
            "max_image_size_mb": 100,
            "watermark": False,
            "priority_processing": True,
            "api_access": True,
            "is_active": True,
            "is_popular": False,
            "description": "For teams and businesses",
            "features": [
                "Unlimited images",
                "All AI features",
                "No watermark",
                "100MB max file size",
                "Priority processing",
                "API access",
                "Priority support",
            ],
        },
    ]

    for data in defaults:
        plan = SubscriptionPlan.objects.filter(name=data["name"]).first()
        if not plan:
            SubscriptionPlan.objects.create(**data)
            continue

        # Do not overwrite Stripe IDs/prices if the admin configured them already.
        update_fields = []
        if not getattr(plan, "is_active", True):
            plan.is_active = True
            update_fields.append("is_active")
        if getattr(plan, "is_popular", False) != data.get("is_popular", False):
            plan.is_popular = data.get("is_popular", False)
            update_fields.append("is_popular")
        if not getattr(plan, "description", "") and data.get("description"):
            plan.description = data["description"]
            update_fields.append("description")
        if not getattr(plan, "features", None) and data.get("features"):
            plan.features = data["features"]
            update_fields.append("features")

        if update_fields:
            plan.save(update_fields=update_fields)


def noop_reverse(apps, schema_editor):
    # No-op: we don't delete plans automatically.
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("payments", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(seed_default_plans, reverse_code=noop_reverse),
    ]

