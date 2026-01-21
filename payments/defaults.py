"""
Default subscription plan definitions.

We seed a sane set of plans so the Pricing page never renders empty on a fresh deploy.
Stripe IDs are placeholders by default and should be replaced with real `price_...` IDs
in the Django admin once Stripe is configured.
"""

from decimal import Decimal

from .models import SubscriptionPlan


def ensure_default_plans() -> None:
    """Create default plans if none exist (idempotent)."""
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
        # If a plan with the same name already exists, keep it (admin may have configured Stripe IDs).
        if SubscriptionPlan.objects.filter(name=data["name"]).exists():
            continue
        SubscriptionPlan.objects.create(**data)
