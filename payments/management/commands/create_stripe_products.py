"""
Management command to create Stripe products and prices.
This helps automate the Stripe setup process.
"""
import stripe
from django.core.management.base import BaseCommand
from django.conf import settings
from payments.models import SubscriptionPlan


class Command(BaseCommand):
    help = 'Create products and prices in Stripe and update Django plans'

    def add_arguments(self, parser):
        parser.add_argument(
            '--update-only',
            action='store_true',
            help='Only update existing plans with Stripe Price IDs (do not create products)',
        )

    def handle(self, *args, **options):
        if not settings.STRIPE_SECRET_KEY:
            self.stdout.write(self.style.ERROR('Error: STRIPE_SECRET_KEY not set in settings.'))
            self.stdout.write('Please add STRIPE_SECRET_KEY to your .env file first.')
            return

        stripe.api_key = settings.STRIPE_SECRET_KEY

        if options['update_only']:
            self.stdout.write('Updating existing plans with Stripe Price IDs...')
            self._update_plans()
        else:
            self.stdout.write('Creating products and prices in Stripe...')
            self._create_products()

    def _create_products(self):
        """Create products and prices in Stripe."""
        plans_config = [
            {
                'name': 'Basic',
                'description': '100 images per month',
                'price': 999,  # $9.99 in cents
                'django_plan_name': 'Basic',
            },
            {
                'name': 'Pro',
                'description': 'Unlimited images',
                'price': 1999,  # $19.99 in cents
                'django_plan_name': 'Pro',
            },
            {
                'name': 'Enterprise',
                'description': 'For teams and businesses',
                'price': 4999,  # $49.99 in cents
                'django_plan_name': 'Enterprise',
            },
        ]

        for plan_config in plans_config:
            try:
                # Create product in Stripe
                product = stripe.Product.create(
                    name=f"{plan_config['name']} Plan",
                    description=plan_config['description'],
                )

                # Create price in Stripe
                price = stripe.Price.create(
                    product=product.id,
                    unit_amount=plan_config['price'],
                    currency='usd',
                    recurring={'interval': 'month'},
                )

                self.stdout.write(
                    self.style.SUCCESS(
                        f"Created {plan_config['name']} Plan:\n"
                        f"  Product ID: {product.id}\n"
                        f"  Price ID: {price.id}"
                    )
                )

                # Update Django plan with Stripe Price ID
                try:
                    django_plan = SubscriptionPlan.objects.get(name=plan_config['django_plan_name'])
                    django_plan.stripe_price_id = price.id
                    django_plan.save()
                    self.stdout.write(
                        self.style.SUCCESS(f"  Updated Django plan '{django_plan.name}' with Price ID: {price.id}")
                    )
                except SubscriptionPlan.DoesNotExist:
                    self.stdout.write(
                        self.style.WARNING(
                            f"  Django plan '{plan_config['django_plan_name']}' not found. "
                            f"Run 'python manage.py setup_plans' first, then update manually in admin."
                        )
                    )

            except stripe.error.StripeError as e:
                self.stdout.write(
                    self.style.ERROR(f"Error creating {plan_config['name']} plan: {str(e)}")
                )

        self.stdout.write(self.style.SUCCESS('\n[SUCCESS] Products and prices created in Stripe!'))
        self.stdout.write('\nNext steps:')
        self.stdout.write('1. Verify products in Stripe dashboard: https://dashboard.stripe.com/test/products')
        self.stdout.write('2. Test checkout at: http://localhost:8000/payments/pricing/')

    def _update_plans(self):
        """Update existing Django plans with Stripe Price IDs from Stripe."""
        try:
            # Get all prices from Stripe
            prices = stripe.Price.list(limit=100, active=True)
            
            # Create a mapping of product names to price IDs
            products = stripe.Product.list(limit=100)
            product_map = {p.name: p.id for p in products}
            
            for price in prices:
                product = stripe.Product.retrieve(price.product)
                plan_name = product.name.replace(' Plan', '').strip()
                
                try:
                    django_plan = SubscriptionPlan.objects.get(name=plan_name)
                    if not django_plan.stripe_price_id or django_plan.stripe_price_id != price.id:
                        django_plan.stripe_price_id = price.id
                        django_plan.save()
                        self.stdout.write(
                            self.style.SUCCESS(
                                f"Updated {plan_name} plan with Price ID: {price.id}"
                            )
                        )
                except SubscriptionPlan.DoesNotExist:
                    self.stdout.write(
                        self.style.WARNING(f"Django plan '{plan_name}' not found")
                    )
                    
        except stripe.error.StripeError as e:
            self.stdout.write(self.style.ERROR(f"Error fetching Stripe data: {str(e)}"))
