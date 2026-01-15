"""
Script to reset admin password.
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from users.models import User

# Get admin user
try:
    admin_user = User.objects.get(username='admin')
    # Set new password
    new_password = 'admin123'
    admin_user.set_password(new_password)
    admin_user.save()
    print(f"[SUCCESS] Password reset successfully!")
    print(f"\nAdmin Login Credentials:")
    print(f"   Username: admin")
    print(f"   Password: {new_password}")
    print(f"\nAdmin Panel URL: http://localhost:8000/admin/")
except User.DoesNotExist:
    print("[INFO] Admin user not found. Creating new admin user...")
    admin_user = User.objects.create_superuser(
        username='admin',
        email='admin@example.com',
        password='admin123'
    )
    print(f"[SUCCESS] Admin user created!")
    print(f"\nAdmin Login Credentials:")
    print(f"   Username: admin")
    print(f"   Password: admin123")
    print(f"\nAdmin Panel URL: http://localhost:8000/admin/")
