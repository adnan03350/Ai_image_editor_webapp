# Fix "Subscribe Now" Button - No Action

## Issues Found:

### 1. ❌ Stripe API Keys NOT SET
- `STRIPE_SECRET_KEY`: NOT SET
- `STRIPE_PUBLISHABLE_KEY`: NOT SET

### 2. ❌ Wrong IDs in Plans
- Plans have **Product IDs** (`prod_...`) instead of **Price IDs** (`price_...`)
- Stripe checkout requires **Price IDs**, not Product IDs

## How to Fix:

### Step 1: Add Stripe API Keys to .env

1. Get your Stripe keys from: https://dashboard.stripe.com/test/apikeys
2. Add to your `.env` file:
   ```env
   STRIPE_PUBLISHABLE_KEY=pk_test_YOUR_PUBLISHABLE_KEY_HERE
   STRIPE_SECRET_KEY=sk_test_YOUR_SECRET_KEY_HERE
   ```
3. **Restart your Django server** after adding keys

### Step 2: Get Price IDs (NOT Product IDs)

Your plans currently have:
- Basic: `prod_TmRp3qgCeglBU8` (Product ID - WRONG)
- Pro: `prod_TmRqLeVdL5cHXk` (Product ID - WRONG)
- Enterprise: `prod_TmRruShOOKWIq2` (Product ID - WRONG)

You need **Price IDs** (start with `price_...`):

1. Go to: https://dashboard.stripe.com/test/products
2. Click on each product:
   - Click on **Basic Plan** (`prod_TmRp3qgCeglBU8`)
   - Under "Pricing" section, find the **Price ID** (starts with `price_...`)
   - Copy it
   - Repeat for Pro and Enterprise
3. Go to Django Admin: http://localhost:8000/admin/payments/subscriptionplan/
4. Edit each plan:
   - **Basic**: Paste Price ID (starts with `price_...`)
   - **Pro**: Paste Price ID (starts with `price_...`)
   - **Enterprise**: Paste Price ID (starts with `price_...`)
5. Save each plan

### Step 3: Make Sure User is Logged In

The checkout requires login. If not logged in:
1. Go to: http://localhost:8000/auth/login/
2. Login first
3. Then go to pricing page and click "Subscribe Now"

### Step 4: Test Again

After fixing:
1. Restart Django server
2. Login to your account
3. Go to: http://localhost:8000/payments/pricing/
4. Click "Subscribe Now"
5. Should redirect to Stripe checkout

## Quick Checklist:

- [ ] Stripe API keys added to `.env` file
- [ ] Django server restarted after adding keys
- [ ] Price IDs (not Product IDs) set in Django admin
- [ ] User is logged in
- [ ] Test again

## Difference: Product ID vs Price ID

- **Product ID**: `prod_...` - Identifies the product
- **Price ID**: `price_...` - Identifies the pricing for checkout (THIS IS WHAT YOU NEED!)

You can have multiple prices for one product (e.g., monthly, yearly), but checkout needs the specific Price ID.
