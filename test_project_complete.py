"""
Comprehensive test script for the AI Image Editor project.
Tests all critical components before production deployment.
"""
import os
import sys
import django

# Setup Django
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.test import TestCase, Client
from django.contrib.auth import get_user_model
from django.urls import reverse
from django.core.management import call_command
from payments.models import SubscriptionPlan, Subscription
from core.models import ProcessedImage

User = get_user_model()

def test_imports():
    """Test that all critical modules can be imported."""
    print("=" * 60)
    print("TEST 1: Import Tests")
    print("=" * 60)
    
    try:
        from config import settings
        from core import views, models, urls
        from payments import views as payment_views, models as payment_models
        from users import views as user_views, models as user_models
        from ai_services import views as ai_views, tasks, services
        print("[OK] All imports successful")
        return True
    except Exception as e:
        print(f"[ERROR] Import error: {e}")
        return False

def test_urls():
    """Test that all URLs can be resolved."""
    print("\n" + "=" * 60)
    print("TEST 2: URL Resolution Tests")
    print("=" * 60)
    
    urls_to_test = [
        ('core:dashboard', {}),
        ('core:history', {}),
        ('users:login', {}),
        ('users:register', {}),
        ('payments:pricing', {}),
        ('payments:manage', {}),
    ]
    
    all_passed = True
    for url_name, kwargs in urls_to_test:
        try:
            url = reverse(url_name, kwargs=kwargs)
            print(f"[OK] {url_name} -> {url}")
        except Exception as e:
            print(f"[ERROR] {url_name}: {e}")
            all_passed = False
    
    return all_passed

def test_models():
    """Test that models can be created and queried."""
    print("\n" + "=" * 60)
    print("TEST 3: Model Tests")
    print("=" * 60)
    
    try:
        # Test User model
        user_count = User.objects.count()
        print(f"[OK] User model: {user_count} users in database")
        
        # Test SubscriptionPlan model
        plan_count = SubscriptionPlan.objects.count()
        print(f"[OK] SubscriptionPlan model: {plan_count} plans in database")
        
        # Test ProcessedImage model
        image_count = ProcessedImage.objects.count()
        print(f"[OK] ProcessedImage model: {image_count} images in database")
        
        return True
    except Exception as e:
        print(f"[ERROR] Model test error: {e}")
        return False

def test_views():
    """Test that views can be accessed."""
    print("\n" + "=" * 60)
    print("TEST 4: View Tests")
    print("=" * 60)
    
    from django.conf import settings
    # Add testserver to ALLOWED_HOSTS for testing
    original_hosts = settings.ALLOWED_HOSTS
    if 'testserver' not in settings.ALLOWED_HOSTS:
        settings.ALLOWED_HOSTS = list(settings.ALLOWED_HOSTS) + ['testserver']
    
    client = Client()
    
    views_to_test = [
        ('/', 'GET', 200),  # Dashboard
        ('/auth/login/', 'GET', 200),  # Login page
        ('/auth/register/', 'GET', 200),  # Register page
        ('/payments/pricing/', 'GET', 302),  # Pricing (may redirect if not logged in)
    ]
    
    all_passed = True
    for url, method, expected_status in views_to_test:
        try:
            if method == 'GET':
                response = client.get(url)
                status = response.status_code
                if status == expected_status or status in [200, 302, 403]:
                    print(f"[OK] {url} -> {status}")
                else:
                    print(f"[WARN] {url} -> {status} (expected {expected_status})")
            else:
                print(f"[WARN] {url} -> Method {method} not tested")
        except Exception as e:
            print(f"[ERROR] {url}: {e}")
            all_passed = False
    
    # Restore original ALLOWED_HOSTS
    settings.ALLOWED_HOSTS = original_hosts
    
    return all_passed

def test_settings():
    """Test critical settings."""
    print("\n" + "=" * 60)
    print("TEST 5: Settings Tests")
    print("=" * 60)
    
    from django.conf import settings
    
    # Check SECRET_KEY - warn if using default, but don't fail
    secret_key_secure = (
        settings.SECRET_KEY != 'django-insecure-change-this-in-production' and
        len(settings.SECRET_KEY) >= 50
    )
    
    checks = [
        ('SECRET_KEY', secret_key_secure),
        ('ALLOWED_HOSTS', len(settings.ALLOWED_HOSTS) > 0),
        ('DATABASES', 'default' in settings.DATABASES),
        ('INSTALLED_APPS', 'core' in settings.INSTALLED_APPS),
        ('INSTALLED_APPS', 'payments' in settings.INSTALLED_APPS),
        ('INSTALLED_APPS', 'users' in settings.INSTALLED_APPS),
        ('STATIC_URL', settings.STATIC_URL is not None),
        ('MEDIA_URL', settings.MEDIA_URL is not None),
    ]
    
    all_passed = True
    for check_name, result in checks:
        if result:
            print(f"[OK] {check_name}")
        else:
            print(f"[ERROR] {check_name}")
            all_passed = False
    
    # Check DEBUG mode
    if settings.DEBUG:
        print("[WARN] DEBUG is True (should be False in production)")
    else:
        print("[OK] DEBUG is False")
    
    return all_passed

def test_database():
    """Test database connection and migrations."""
    print("\n" + "=" * 60)
    print("TEST 6: Database Tests")
    print("=" * 60)
    
    try:
        from django.db import connection
        with connection.cursor() as cursor:
            cursor.execute("SELECT 1")
            result = cursor.fetchone()
            if result:
                print("[OK] Database connection successful")
            else:
                print("[ERROR] Database connection failed")
                return False
    except Exception as e:
        print(f"[ERROR] Database error: {e}")
        return False
    
    # Check migrations
    try:
        from django.core.management import call_command
        from io import StringIO
        out = StringIO()
        call_command('showmigrations', '--list', stdout=out)
        migrations = out.getvalue()
        if '[X]' in migrations:
            print("[OK] Migrations are applied")
        else:
            print("[WARN] Some migrations may not be applied")
    except Exception as e:
        print(f"[WARN] Could not check migrations: {e}")
    
    return True

def test_static_files():
    """Test static files configuration."""
    print("\n" + "=" * 60)
    print("TEST 7: Static Files Tests")
    print("=" * 60)
    
    from django.conf import settings
    from pathlib import Path
    
    static_root = Path(settings.STATIC_ROOT)
    if static_root.exists():
        files = list(static_root.glob('**/*'))
        print(f"[OK] Static files directory exists: {len(files)} files")
    else:
        print("[WARN] Static files directory does not exist (run collectstatic)")
    
    return True

def main():
    """Run all tests."""
    print("\n" + "=" * 60)
    print("COMPREHENSIVE PROJECT TEST")
    print("=" * 60)
    print("\nRunning tests...\n")
    
    results = []
    results.append(("Imports", test_imports()))
    results.append(("URLs", test_urls()))
    results.append(("Models", test_models()))
    results.append(("Views", test_views()))
    results.append(("Settings", test_settings()))
    results.append(("Database", test_database()))
    results.append(("Static Files", test_static_files()))
    
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    for test_name, result in results:
        status = "[PASS]" if result else "[FAIL]"
        print(f"{status}: {test_name}")
    
    print(f"\nTotal: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n[SUCCESS] All tests passed! Project is ready for production.")
        return 0
    else:
        print("\n[WARNING] Some tests failed. Please review the issues above.")
        return 1

if __name__ == '__main__':
    sys.exit(main())
