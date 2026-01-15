# Connect Stripe - Quick Start

## 🚀 Fast Setup (5 Minutes)

### Step 1: Get Stripe API Keys

1. **Go to Stripe Dashboard**: https://dashboard.stripe.com/test/apikeys
2. **Copy these two keys**:
   - **Publishable key** (starts with `pk_test_...`)
   - **Secret key** (starts with `sk_test_...` - click "Reveal test key")

### Step 2: Add Keys to .env File

Open your `.env` file and add:

```env
STRIPE_PUBLISHABLE_KEY=pk_test_YOUR_KEY_HERE
STRIPE_SECRET_KEY=sk_test_YOUR_KEY_HERE
```

**Save the file!**

### Step 3: Create Products in Stripe (Choose One Method)

#### Option A: Automatic (Recommended)
Run this command (it will create products and update your plans automatically):

```bash
python manage.py create_stripe_products
```

#### Option B: Manual
1. Go to: https://dashboard.stripe.com/test/products
2. Create 3 products:
   - **Basic Plan**: $9.99/month
   - **Pro Plan**: $19.99/month
   - **Enterprise Plan**: $49.99/month
3. Copy each Price ID (starts with `price_...`)
4. Go to Django Admin: http://localhost:8000/admin/payments/subscriptionplan/
5. Update each plan's `stripe_price_id` field

### Step 4: Test It!

1. **Restart your Django server** (if it's running)
2. Go to: http://localhost:8000/payments/pricing/
3. Click "Subscribe Now" on any plan
4. Use test card: `4242 4242 4242 4242`
5. Complete checkout

## ✅ Done!

Your Stripe integration is now connected!

## 📝 Full Guide

See `STRIPE_QUICK_SETUP.md` for detailed instructions.

## 🔧 Troubleshooting

**"No such price" error?**
- Make sure you updated `stripe_price_id` in Django admin
- Or run: `python manage.py create_stripe_products`

**"Invalid API key" error?**
- Check your `.env` file has the correct keys
- Restart Django server after updating `.env`
