"""
Verify .env file and Stripe keys
"""
from pathlib import Path
import os

env_file = Path('.env')

print("\n=== .env File Verification ===\n")

if not env_file.exists():
    print("[ERROR] .env file does not exist!")
    print("Creating .env file with Stripe keys...")
    
    # Create .env file
    with open(env_file, 'w', encoding='utf-8') as f:
        f.write('# Stripe Configuration\n')
        f.write('STRIPE_PUBLISHABLE_KEY=pk_test_51QXbzs088Th7MrXVhRmDmpLoPfiT5L4av946Zr9NDY1us5Fu1I4lJit600QWjI5MHhZbzxWsyDjTwjCfleb5yPG000CBuQsOyr\n')
        f.write('STRIPE_SECRET_KEY=sk_test_51QXbzs088Th7MrXVoYG6EI0GDVYSHEW56iF137rQO9yAv6z9kDpSlG149TOZkEQSQHeaM8SGyB5mffYOFbdBaBaw00tPhVRJ6p\n')
    
    print("[SUCCESS] .env file created!")
else:
    print("[OK] .env file exists")
    
    # Read and check content
    with open(env_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    has_publishable = 'STRIPE_PUBLISHABLE_KEY' in content
    has_secret = 'STRIPE_SECRET_KEY' in content
    
    print(f"STRIPE_PUBLISHABLE_KEY in file: {has_publishable}")
    print(f"STRIPE_SECRET_KEY in file: {has_secret}")
    
    if not has_publishable or not has_secret:
        print("\n[WARNING] Stripe keys missing in .env file!")
        print("Adding keys...")
        
        # Read existing content
        lines = content.split('\n')
        
        # Remove old Stripe keys
        lines = [line for line in lines if not line.startswith('STRIPE_PUBLISHABLE_KEY') and not line.startswith('STRIPE_SECRET_KEY')]
        
        # Add new keys
        if lines and lines[-1].strip():
            lines.append('')
        lines.append('# Stripe Configuration')
        lines.append('STRIPE_PUBLISHABLE_KEY=pk_test_51QXbzs088Th7MrXVhRmDmpLoPfiT5L4av946Zr9NDY1us5Fu1I4lJit600QWjI5MHhZbzxWsyDjTwjCfleb5yPG000CBuQsOyr')
        lines.append('STRIPE_SECRET_KEY=sk_test_51QXbzs088Th7MrXVoYG6EI0GDVYSHEW56iF137rQO9yAv6z9kDpSlG149TOZkEQSQHeaM8SGyB5mffYOFbdBaBaw00tPhVRJ6p')
        
        with open(env_file, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))
        
        print("[SUCCESS] Stripe keys added to .env file!")

# Now test if Django can read them
print("\n=== Testing Django Settings ===\n")
try:
    import django
    import os
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
    django.setup()
    
    from django.conf import settings
    
    publishable = settings.STRIPE_PUBLISHABLE_KEY
    secret = settings.STRIPE_SECRET_KEY
    
    print(f"STRIPE_PUBLISHABLE_KEY loaded: {'YES' if publishable else 'NO'}")
    print(f"STRIPE_SECRET_KEY loaded: {'YES' if secret else 'NO'}")
    
    if not secret:
        print("\n[ERROR] STRIPE_SECRET_KEY is not loaded!")
        print("This means:")
        print("1. Server needs to be restarted, OR")
        print("2. .env file is not being read properly")
        print("\nSOLUTION: Restart your Django server!")
    else:
        print("\n[SUCCESS] Stripe keys are loaded in Django settings!")
        print("If you're still getting errors, make sure you restarted the server.")
        
except Exception as e:
    print(f"[ERROR] Could not test Django settings: {e}")

print("\n=== Next Steps ===")
print("1. Make sure .env file has the keys (verified above)")
print("2. RESTART your Django server (Ctrl+C, then: python manage.py runserver)")
print("3. Try clicking 'Subscribe Now' again")
