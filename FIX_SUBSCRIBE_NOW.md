# Fix "Subscribe Now" Button - Complete Fix

## Current Issues:

### ❌ Issue 1: Stripe Keys Not Loaded
- Keys might be in `.env` but server not restarted
- OR keys not added to `.env` yet

### ❌ Issue 2: Wrong IDs in Plans
- Plans have **Product IDs** (`prod_...`) instead of **Price IDs** (`price_...`)
- Stripe checkout requires Price IDs

## Step-by-Step Fix:

### Step 1: Add Stripe Keys to .env

1. **Open `.env` file** in project root
2. **Add these lines**:

```env
STRIPE_PUBLISHABLE_KEY=pk_test_51QXbzs088Th7MrXVhRmDmpLoPfiT5L4av946Zr9NDY1us5Fu1I4lJit600QWjI5MHhZbzxWsyDjTwjCfleb5yPG000CBuQsOyr
STRIPE_SECRET_KEY=sk_test_51QXbzs088Th7MrXVoYG6EI0GDVYSHEW56iF137rQO9yAv6z9kDpSlG149TOZkEQSQHeaM8SGyB5mffYOFbdBaBaw00tPhVRJ6p
```

3. **Save the file**
4. **RESTART your Django server** (stop and start again)

### Step 2: Get Price IDs from Stripe

**IMPORTANT**: You need **Price IDs** (not Product IDs)!

1. Go to: **https://dashboard.stripe.com/test/products**
2. Click on each product:
   
   **Basic Plan** (`prod_TmRp3qgCeglBU8`):
   - Click the product
   - Look for "Pricing" section
   - Copy the **Price ID** (starts with `price_...`)
   
   **Pro Plan** (`prod_TmRqLeVdL5cHXk`):
   - Click the product
   - Copy the **Price ID**
   
   **Enterprise Plan** (`prod_TmRruShOOKWIq2`):
   - Click the product
   - Copy the **Price ID**

### Step 3: Update Plans in Django Admin

1. Go to: **http://localhost:8000/admin/payments/subscriptionplan/**
2. Login (username: `admin`, password: `admin123`)
3. Click on **"Basic"** plan (ID: 7)
4. Find **"Stripe price id"** field
5. **Delete** `prod_TmRp3qgCeglBU8`
6. **Paste** the Price ID you copied (starts with `price_...`)
7. Click **"Save"**
8. Repeat for **"Pro"** (ID: 8) and **"Enterprise"** (ID: 9)

### Step 4: Make Sure You're Logged In

The checkout requires login. If not logged in:
1. Go to: http://localhost:8000/auth/login/
2. Login first
3. Then go to pricing page

### Step 5: Test Again

1. **Restart Django server** (important!)
2. **Login** to your account
3. Go to: http://localhost:8000/payments/pricing/
4. Click **"Subscribe Now"** on any plan
5. Should redirect to Stripe checkout

## Quick Checklist:

- [ ] Stripe keys added to `.env` file
- [ ] Django server **restarted** after adding keys
- [ ] Price IDs (not Product IDs) copied from Stripe
- [ ] Price IDs updated in Django admin
- [ ] User is logged in
- [ ] Test again

## Common Mistakes:

❌ **Forgetting to restart server** after adding keys
❌ **Using Product IDs** instead of Price IDs
❌ **Not logged in** when clicking Subscribe
❌ **Wrong Price ID format** (must start with `price_`)

## Verify Setup:

Run this command to check:
```bash
python diagnose_subscribe.py
```

All issues should be resolved before the button works!
