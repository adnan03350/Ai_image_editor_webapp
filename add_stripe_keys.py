"""
Script to add Stripe keys to .env file
"""
import os
from pathlib import Path

# Your Stripe keys
STRIPE_PUBLISHABLE_KEY = "pk_test_51QXbzs088Th7MrXVhRmDmpLoPfiT5L4av946Zr9NDY1us5Fu1I4lJit600QWjI5MHhZbzxWsyDjTwjCfleb5yPG000CBuQsOyr"
STRIPE_SECRET_KEY = "sk_test_51QXbzs088Th7MrXVoYG6EI0GDVYSHEW56iF137rQO9yAv6z9kDpSlG149TOZkEQSQHeaM8SGyB5mffYOFbdBaBaw00tPhVRJ6p"

# Get project root
project_root = Path(__file__).parent
env_file = project_root / '.env'

print("Adding Stripe keys to .env file...")
print(f"Env file path: {env_file}")

# Read existing .env file if it exists
env_content = ""
if env_file.exists():
    with open(env_file, 'r', encoding='utf-8') as f:
        env_content = f.read()
    print("Found existing .env file")
else:
    print("Creating new .env file")

# Check if keys already exist
has_publishable = 'STRIPE_PUBLISHABLE_KEY' in env_content
has_secret = 'STRIPE_SECRET_KEY' in env_content

# Prepare new content
lines = env_content.split('\n') if env_content else []

# Remove old Stripe keys if they exist
lines = [line for line in lines if not line.startswith('STRIPE_PUBLISHABLE_KEY') and not line.startswith('STRIPE_SECRET_KEY')]

# Add new keys
if not any(line.strip() for line in lines):  # If file is empty or only has empty lines
    lines = []

# Add Stripe keys
lines.append('')
lines.append('# Stripe Configuration')
lines.append(f'STRIPE_PUBLISHABLE_KEY={STRIPE_PUBLISHABLE_KEY}')
lines.append(f'STRIPE_SECRET_KEY={STRIPE_SECRET_KEY}')

# Write back to file
new_content = '\n'.join(lines)
with open(env_file, 'w', encoding='utf-8') as f:
    f.write(new_content)

print("\n[SUCCESS] Stripe keys added to .env file!")
print("\nNext steps:")
print("1. Restart your Django server (stop with Ctrl+C, then run: python manage.py runserver)")
print("2. Verify keys are loaded by running: python diagnose_subscribe.py")
print("\nIMPORTANT: You still need to update Price IDs in Django admin!")
print("   - Get Price IDs from: https://dashboard.stripe.com/test/products")
print("   - Update in: http://localhost:8000/admin/payments/subscriptionplan/")
