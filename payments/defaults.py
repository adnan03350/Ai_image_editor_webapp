"""
Default subscription plan definitions.

We seed a sane set of plans so the Pricing page never renders empty on a fresh deploy.
Stripe IDs are placeholders by default and should be replaced with real `price_...` IDs
in the Django admin once Stripe is configured.
"""

from decimal import Decimal

from .models import SubscriptionPlan


def ensure_default_plans() -> None:
    """
    Ensure default plans exist and are active.

    - Creates missing plans.
    - If a plan exists but is inactive, it will be re-activated so Pricing never shows empty.
    - Does not overwrite Stripe IDs/prices for existing plans (admin may have configured them).
    """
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
            "max_images_per_month": 0,  # Unlimited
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
            "max_images_per_month": 0,  # Unlimited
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

        # Keep existing Stripe config, but ensure the plan is visible and has basic metadata.
        update_fields: list[str] = []
        if not plan.is_active:
            plan.is_active = True
            update_fields.append("is_active")
        if plan.is_popular != data["is_popular"]:
            plan.is_popular = data["is_popular"]
            update_fields.append("is_popular")
        if not plan.description and data.get("description"):
            plan.description = data["description"]
            update_fields.append("description")
        if not plan.features and data.get("features"):
            plan.features = data["features"]
            update_fields.append("features")

        if update_fields:
            plan.save(update_fields=update_fields)
