# Stripe Payment Integration Setup Guide

This guide will help you set up Stripe payments for your AI Image Editor application.

## Step 1: Create Stripe Account

1. Go to https://stripe.com and sign up for an account
2. Complete the account setup (verify email, add business details)
3. Get your API keys from the Dashboard

## Step 2: Get Stripe API Keys

1. Go to https://dashboard.stripe.com/test/apikeys (for testing)
2. Copy your **Publishable key** and **Secret key**
3. For production, switch to "Live mode" and get live keys

## Step 3: Create Products and Prices in Stripe

### Option A: Using Stripe Dashboard

1. Go to https://dashboard.stripe.com/test/products
2. Click "Add product"
3. Create products for each plan:
   - **Basic Plan**: $9.99/month
   - **Pro Plan**: $19.99/month  
   - **Enterprise Plan**: $49.99/month
4. For each product:
   - Set name and description
   - Set pricing: Recurring, Monthly
   - Copy the **Price ID** (starts with `price_...`)

### Option B: Using Stripe CLI

```bash
# Install Stripe CLI: https://stripe.com/docs/stripe-cli

# Create Basic Plan
stripe products create --name="Basic Plan" --description="100 images/month"
stripe prices create --product=prod_xxx --unit-amount=999 --currency=usd --recurring-interval=month

# Create Pro Plan
stripe products create --name="Pro Plan" --description="Unlimited images"
stripe prices create --product=prod_xxx --unit-amount=1999 --currency=usd --recurring-interval=month

# Create Enterprise Plan
stripe products create --name="Enterprise Plan" --description="For teams"
stripe prices create --product=prod_xxx --unit-amount=4999 --currency=usd --recurring-interval=month
```

## Step 4: Set Up Webhook

1. Go to https://dashboard.stripe.com/test/webhooks
2. Click "Add endpoint"
3. Set endpoint URL: `https://your-domain.com/payments/webhook/`
4. Select events to listen to:
   - `checkout.session.completed`
   - `customer.subscription.created`
   - `customer.subscription.updated`
   - `customer.subscription.deleted`
   - `invoice.payment_succeeded`
   - `invoice.payment_failed`
5. Copy the **Webhook signing secret** (starts with `whsec_...`)

## Step 5: Configure Environment Variables

Add these to your `.env` file:

```env
# Stripe Configuration
STRIPE_PUBLISHABLE_KEY=pk_test_...
STRIPE_SECRET_KEY=sk_test_...
STRIPE_WEBHOOK_SECRET=whsec_...
```

For production, use live keys:
```env
STRIPE_PUBLISHABLE_KEY=pk_live_...
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...
```

## Step 6: Set Up Subscription Plans in Django

1. Run migrations:
   ```bash
   python manage.py makemigrations payments
   python manage.py migrate
   ```

2. Set up default plans:
   ```bash
   python manage.py setup_plans
   ```

3. Update Stripe Price IDs in Django Admin:
   - Go to `/admin/payments/subscriptionplan/`
   - Edit each plan
   - Update `stripe_price_id` with the actual Price IDs from Stripe

## Step 7: Test the Integration

### Test Cards (Stripe Test Mode)

- **Success**: `4242 4242 4242 4242`
- **Decline**: `4000 0000 0000 0002`
- **Requires Authentication**: `4000 0025 0000 3155`

Use any future expiry date, any 3-digit CVC, and any ZIP code.

### Testing Steps

1. Start your development server
2. Go to `/payments/pricing/`
3. Click "Subscribe Now" on a plan
4. Use test card `4242 4242 4242 4242`
5. Complete checkout
6. Verify subscription is created in Django admin
7. Test webhook by processing a payment

## Step 8: Test Webhook Locally (Optional)

1. Install Stripe CLI: https://stripe.com/docs/stripe-cli
2. Login: `stripe login`
3. Forward webhooks: `stripe listen --forward-to localhost:8000/payments/webhook/`
4. Copy the webhook secret and add to `.env`
5. Test by making a payment

## Step 9: Production Deployment

1. Switch Stripe to **Live mode**
2. Get live API keys
3. Create live products and prices
4. Update `.env` with live keys
5. Set up production webhook endpoint
6. Update webhook secret in production `.env`
7. Test with real card (use your own card for small amount)

## Troubleshooting

### Webhook Not Working

- Check webhook URL is accessible
- Verify webhook secret is correct
- Check webhook logs in Stripe dashboard
- Ensure CSRF exemption is working

### Subscription Not Created

- Check webhook events are being received
- Verify user ID in metadata
- Check Django logs for errors
- Ensure database migrations ran

### Payment Succeeds But No Access

- Check subscription status in admin
- Verify `can_process_image()` logic
- Check usage limits
- Review subscription model

## Security Notes

- ✅ Never commit `.env` file with real keys
- ✅ Use environment variables in production
- ✅ Enable HTTPS for webhook endpoints
- ✅ Verify webhook signatures
- ✅ Use strong SECRET_KEY
- ✅ Set DEBUG=False in production

## Support

- Stripe Docs: https://stripe.com/docs
- Stripe Support: https://support.stripe.com
- Django Stripe Integration: Check `payments/views.py` for implementation
