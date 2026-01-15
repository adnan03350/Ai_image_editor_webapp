"""
Management command to set up default subscription plans.
Run this after creating products in Stripe.
"""
from django.core.management.base import BaseCommand
from payments.models import SubscriptionPlan


class Command(BaseCommand):
    help = 'Set up default subscription plans'

    def handle(self, *args, **options):
        self.stdout.write('Setting up subscription plans...')
        
        # Basic Plan
        basic_plan, created = SubscriptionPlan.objects.get_or_create(
            name='Basic',
            defaults={
                'stripe_price_id': 'price_basic_monthly',  # Replace with actual Stripe Price ID
                'price': 9.99,
                'currency': 'usd',
                'interval': 'month',
                'max_images_per_month': 100,
                'max_image_size_mb': 20,
                'watermark': False,
                'priority_processing': False,
                'api_access': False,
                'is_active': True,
                'is_popular': False,
                'description': 'Perfect for casual users and hobbyists',
                'features': [
                    '100 images per month',
                    'All AI features',
                    'No watermark',
                    '20MB max file size',
                    'Standard processing speed',
                ]
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'Created plan: {basic_plan.name}'))
        else:
            self.stdout.write(f'Plan already exists: {basic_plan.name}')
        
        # Pro Plan
        pro_plan, created = SubscriptionPlan.objects.get_or_create(
            name='Pro',
            defaults={
                'stripe_price_id': 'price_pro_monthly',  # Replace with actual Stripe Price ID
                'price': 19.99,
                'currency': 'usd',
                'interval': 'month',
                'max_images_per_month': 0,  # Unlimited
                'max_image_size_mb': 50,
                'watermark': False,
                'priority_processing': True,
                'api_access': True,
                'is_active': True,
                'is_popular': True,
                'description': 'Best for professionals and power users',
                'features': [
                    'Unlimited images',
                    'All AI features',
                    'No watermark',
                    '50MB max file size',
                    'Priority processing',
                    'API access',
                ]
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'Created plan: {pro_plan.name}'))
        else:
            self.stdout.write(f'Plan already exists: {pro_plan.name}')
        
        # Enterprise Plan
        enterprise_plan, created = SubscriptionPlan.objects.get_or_create(
            name='Enterprise',
            defaults={
                'stripe_price_id': 'price_enterprise_monthly',  # Replace with actual Stripe Price ID
                'price': 49.99,
                'currency': 'usd',
                'interval': 'month',
                'max_images_per_month': 0,  # Unlimited
                'max_image_size_mb': 100,
                'watermark': False,
                'priority_processing': True,
                'api_access': True,
                'is_active': True,
                'is_popular': False,
                'description': 'For teams and businesses',
                'features': [
                    'Unlimited images',
                    'All AI features',
                    'No watermark',
                    '100MB max file size',
                    'Priority processing',
                    'API access',
                    'Priority support',
                ]
            }
        )
        if created:
            self.stdout.write(self.style.SUCCESS(f'Created plan: {enterprise_plan.name}'))
        else:
            self.stdout.write(f'Plan already exists: {enterprise_plan.name}')
        
        self.stdout.write(self.style.SUCCESS('\n[SUCCESS] All plans set up successfully!'))
        self.stdout.write('\n[IMPORTANT] Update stripe_price_id in admin panel with actual Stripe Price IDs')
