# Add Stripe Keys to .env File

## Your Stripe Keys:

```
STRIPE_PUBLISHABLE_KEY=pk_test_51QXbzs088Th7MrXVhRmDmpLoPfiT5L4av946Zr9NDY1us5Fu1I4lJit600QWjI5MHhZbzxWsyDjTwjCfleb5yPG000CBuQsOyr
STRIPE_SECRET_KEY=sk_test_51QXbzs088Th7MrXVoYG6EI0GDVYSHEW56iF137rQO9yAv6z9kDpSlG149TOZkEQSQHeaM8SGyB5mffYOFbdBaBaw00tPhVRJ6p
```

## Steps:

1. **Open your `.env` file** in the project root
2. **Add these two lines** (or replace if they exist):

```env
STRIPE_PUBLISHABLE_KEY=pk_test_51QXbzs088Th7MrXVhRmDmpLoPfiT5L4av946Zr9NDY1us5Fu1I4lJit600QWjI5MHhZbzxWsyDjTwjCfleb5yPG000CBuQsOyr
STRIPE_SECRET_KEY=sk_test_51QXbzs088Th7MrXVoYG6EI0GDVYSHEW56iF137rQO9yAv6z9kDpSlG149TOZkEQSQHeaM8SGyB5mffYOFbdBaBaw00tPhVRJ6p
```

3. **Save the file**
4. **Restart your Django server**

## Important Reminder:

You still need to update your plans with **Price IDs** (not Product IDs):
- Go to Stripe Dashboard: https://dashboard.stripe.com/test/products
- Get Price IDs (start with `price_...`) for each plan
- Update in Django Admin: /admin/payments/subscriptionplan/

## After Adding Keys:

1. Restart Django server
2. Verify keys are loaded: Check server logs or run `python check_subscribe_setup.py`
3. Test checkout again
