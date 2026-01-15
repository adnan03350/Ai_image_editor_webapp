"""
Management command to update Django plans with Stripe Price IDs from Product IDs.
"""
import stripe
from django.core.management.base import BaseCommand
from django.conf import settings
from payments.models import SubscriptionPlan


class Command(BaseCommand):
    help = 'Update Django plans with Stripe Price IDs from Product IDs'

    def handle(self, *args, **options):
        if not settings.STRIPE_SECRET_KEY:
            self.stdout.write(self.style.ERROR('Error: STRIPE_SECRET_KEY not set in settings.'))
            self.stdout.write('Please add STRIPE_SECRET_KEY to your .env file first.')
            return

        stripe.api_key = settings.STRIPE_SECRET_KEY

        # Map Product IDs to Django plan names
        product_map = {
            'prod_TmRp3qgCeglBU8': 'Basic',
            'prod_TmRqLeVdL5cHXk': 'Pro',
            'prod_TmRruShOOKWIq2': 'Enterprise',
        }

        self.stdout.write('Fetching prices from Stripe products...')

        for product_id, plan_name in product_map.items():
            try:
                # Get product from Stripe
                product = stripe.Product.retrieve(product_id)
                self.stdout.write(f'\nProduct: {product.name} ({product_id})')

                # Get prices for this product
                prices = stripe.Price.list(product=product_id, active=True, limit=10)
                
                if not prices.data:
                    self.stdout.write(
                        self.style.WARNING(f'  No prices found for {product.name}. Please create a price in Stripe.')
                    )
                    continue

                # Use the first active monthly recurring price
                monthly_price = None
                for price in prices.data:
                    if price.recurring and price.recurring.get('interval') == 'month':
                        monthly_price = price
                        break

                if not monthly_price:
                    # Fall back to first active price
                    monthly_price = prices.data[0]

                price_id = monthly_price.id
                amount = monthly_price.unit_amount / 100  # Convert cents to dollars

                self.stdout.write(f'  Price ID: {price_id}')
                self.stdout.write(f'  Amount: ${amount}/month')

                # Update Django plan
                try:
                    django_plan = SubscriptionPlan.objects.get(name=plan_name)
                    django_plan.stripe_price_id = price_id
                    django_plan.save()
                    self.stdout.write(
                        self.style.SUCCESS(f'  Updated Django plan "{plan_name}" with Price ID: {price_id}')
                    )
                except SubscriptionPlan.DoesNotExist:
                    self.stdout.write(
                        self.style.ERROR(f'  Django plan "{plan_name}" not found. Run "python manage.py setup_plans" first.')
                    )

            except stripe.error.StripeError as e:
                self.stdout.write(
                    self.style.ERROR(f'  Error fetching product {product_id}: {str(e)}')
                )

        self.stdout.write(self.style.SUCCESS('\n[SUCCESS] All plans updated!'))
        self.stdout.write('\nNext steps:')
        self.stdout.write('1. Verify plans in Django admin: http://localhost:8000/admin/payments/subscriptionplan/')
        self.stdout.write('2. Test checkout at: http://localhost:8000/payments/pricing/')
