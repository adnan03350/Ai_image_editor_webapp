# Update Stripe Price IDs

You've provided Product IDs. To connect them, we need **Price IDs** (not Product IDs) for Stripe checkout.

## Option 1: Automatic (Recommended)

If you have your Stripe API keys set up:

1. **Add Stripe keys to `.env` file**:
   ```env
   STRIPE_PUBLISHABLE_KEY=pk_test_YOUR_KEY_HERE
   STRIPE_SECRET_KEY=sk_test_YOUR_KEY_HERE
   ```

2. **Run the update command**:
   ```bash
   python manage.py update_stripe_prices
   ```

   This will automatically:
   - Fetch the Price IDs from your Product IDs
   - Update your Django plans

## Option 2: Manual (If you know the Price IDs)

If you know the Price IDs (they start with `price_...`):

1. Go to: **http://localhost:8000/admin/payments/subscriptionplan/**
2. Edit each plan:
   - **Basic Plan**: Paste Price ID for `prod_TmRp3qgCeglBU8`
   - **Pro Plan**: Paste Price ID for `prod_TmRqLeVdL5cHXk`
   - **Enterprise Plan**: Paste Price ID for `prod_TmRruShOOKWIq2`
3. Save each plan

## How to Get Price IDs from Stripe

1. Go to: **https://dashboard.stripe.com/test/products**
2. Click on each product:
   - **Basic Plan** (`prod_TmRp3qgCeglBU8`)
   - **Pro Plan** (`prod_TmRqLeVdL5cHXk`)
   - **Enterprise Plan** (`prod_TmRruShOOKWIq2`)
3. Under "Pricing", you'll see the **Price ID** (starts with `price_...`)
4. Copy each Price ID

## Quick Check

To verify your plans are connected:
1. Go to: **http://localhost:8000/admin/payments/subscriptionplan/**
2. Check that each plan has a `stripe_price_id` set (not empty)
3. The Price ID should start with `price_...`

## Test After Updating

1. Go to: **http://localhost:8000/payments/pricing/**
2. Click "Subscribe Now" on any plan
3. Use test card: `4242 4242 4242 4242`
4. Complete checkout
