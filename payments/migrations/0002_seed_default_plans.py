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
        if SubscriptionPlan.objects.filter(name=data["name"]).exists():
            continue
        SubscriptionPlan.objects.create(**data)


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

