# Quick Stripe Setup Guide

Follow these steps to connect Stripe to your application.

## Step 1: Create Stripe Account (If You Don't Have One)

1. Go to: **https://stripe.com**
2. Click "Sign up" and create an account
3. Complete the account setup (verify email, add business details)

## Step 2: Get Your Stripe API Keys

1. Go to: **https://dashboard.stripe.com/test/apikeys**
2. You'll see two keys:
   - **Publishable key** (starts with `pk_test_...`)
   - **Secret key** (starts with `sk_test_...` - click "Reveal test key")
3. **Copy both keys** - you'll need them in Step 4

## Step 3: Create Products and Prices in Stripe

### Method 1: Using Stripe Dashboard (Recommended)

1. Go to: **https://dashboard.stripe.com/test/products**
2. Click **"Add product"** button

#### Create Basic Plan ($9.99/month):
- **Name**: `Basic Plan`
- **Description**: `100 images per month`
- Click **"Add pricing"**
  - **Price**: `9.99`
  - **Billing period**: `Monthly`
  - Click **"Save"**
- **Copy the Price ID** (starts with `price_...`) - you'll need this!

#### Create Pro Plan ($19.99/month):
- **Name**: `Pro Plan`
- **Description**: `Unlimited images`
- Click **"Add pricing"**
  - **Price**: `19.99`
  - **Billing period**: `Monthly`
  - Click **"Save"**
- **Copy the Price ID** (starts with `price_...`)

#### Create Enterprise Plan ($49.99/month):
- **Name**: `Enterprise Plan`
- **Description**: `For teams and businesses`
- Click **"Add pricing"**
  - **Price**: `49.99`
  - **Billing period**: `Monthly`
  - Click **"Save"**
- **Copy the Price ID** (starts with `price_...`)

## Step 4: Add Stripe Keys to Your .env File

1. Open your `.env` file in the project root
2. Add these lines (replace with your actual keys):

```env
# Stripe Configuration
STRIPE_PUBLISHABLE_KEY=pk_test_YOUR_PUBLISHABLE_KEY_HERE
STRIPE_SECRET_KEY=sk_test_YOUR_SECRET_KEY_HERE
STRIPE_WEBHOOK_SECRET=whsec_YOUR_WEBHOOK_SECRET_HERE
```

**Note**: For now, leave `STRIPE_WEBHOOK_SECRET` empty or use a placeholder. We'll set it up in Step 5.

## Step 5: Update Subscription Plans with Stripe Price IDs

1. Go to Django Admin: **http://localhost:8000/admin/payments/subscriptionplan/**
2. Click on **"Basic"** plan
3. Find the **"Stripe price id"** field
4. Paste the Price ID you copied from Stripe (e.g., `price_1ABC123...`)
5. Click **"Save"**
6. Repeat for **"Pro"** and **"Enterprise"** plans

## Step 6: Set Up Webhook (For Production)

### For Local Development (Optional):
1. Install Stripe CLI: https://stripe.com/docs/stripe-cli
2. Run: `stripe login`
3. Run: `stripe listen --forward-to localhost:8000/payments/webhook/`
4. Copy the webhook secret (starts with `whsec_...`)
5. Add it to your `.env` file

### For Production:
1. Go to: **https://dashboard.stripe.com/test/webhooks**
2. Click **"Add endpoint"**
3. **Endpoint URL**: `https://your-domain.com/payments/webhook/`
4. Select these events:
   - `checkout.session.completed`
   - `customer.subscription.created`
   - `customer.subscription.updated`
   - `customer.subscription.deleted`
   - `invoice.payment_succeeded`
   - `invoice.payment_failed`
5. Click **"Add endpoint"**
6. Copy the **Signing secret** (starts with `whsec_...`)
7. Add it to your production `.env` file

## Step 7: Test the Integration

1. **Start your Django server**:
   ```bash
   python manage.py runserver
   ```

2. **Go to pricing page**: http://localhost:8000/payments/pricing/

3. **Click "Subscribe Now"** on any plan

4. **Use Stripe test card**:
   - Card number: `4242 4242 4242 4242`
   - Expiry: Any future date (e.g., `12/25`)
   - CVC: Any 3 digits (e.g., `123`)
   - ZIP: Any 5 digits (e.g., `12345`)

5. **Complete the checkout**

6. **Verify**:
   - You should be redirected to success page
   - Check Django admin: `/admin/payments/subscription/` - subscription should be created
   - Check Stripe dashboard: https://dashboard.stripe.com/test/payments - payment should appear

## Troubleshooting

### "No such price" error
- Make sure you updated the `stripe_price_id` in Django admin
- Verify the Price ID is correct (starts with `price_...`)

### "Invalid API key" error
- Check your `.env` file has the correct keys
- Make sure you're using test keys (start with `pk_test_` and `sk_test_`)
- Restart your Django server after updating `.env`

### Webhook not working
- For local development, use Stripe CLI to forward webhooks
- For production, make sure the webhook URL is accessible
- Check webhook logs in Stripe dashboard

## Next Steps

Once everything works in test mode:
1. Switch to **Live mode** in Stripe dashboard
2. Get live API keys
3. Create live products/prices
4. Update `.env` with live keys
5. Set up production webhook

## Need Help?

- Stripe Docs: https://stripe.com/docs
- Stripe Support: https://support.stripe.com
- Check `STRIPE_SETUP.md` for more detailed information
