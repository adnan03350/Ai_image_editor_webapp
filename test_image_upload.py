"""
Test script to diagnose image upload issues.
"""
import os
import sys
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings')
django.setup()

from django.test import Client
from django.core.files.uploadedfile import SimpleUploadedFile
from pathlib import Path

def test_upload():
    """Test image upload functionality."""
    print("=" * 60)
    print("IMAGE UPLOAD TEST")
    print("=" * 60)
    
    # Create a test image
    test_image = SimpleUploadedFile(
        "test.jpg",
        b"fake image content",
        content_type="image/jpeg"
    )
    
    client = Client()
    
    # Test endpoints
    endpoints = [
        ('/api/ai/upload/', {'image': test_image, 'process_type': 'super_resolution'}),
        ('/api/ai/super-resolution/', {'image': test_image}),
    ]
    
    for endpoint, data in endpoints:
        print(f"\nTesting endpoint: {endpoint}")
        try:
            response = client.post(endpoint, data, format='multipart')
            print(f"  Status: {response.status_code}")
            if response.status_code == 201:
                print(f"  [OK] Upload successful!")
                result = response.json()
                print(f"  Image ID: {result.get('id')}")
            elif response.status_code == 400:
                print(f"  [ERROR] Bad request: {response.json()}")
            elif response.status_code == 403:
                print(f"  [ERROR] Forbidden: {response.json()}")
            else:
                print(f"  [ERROR] Unexpected status: {response.content[:200]}")
        except Exception as e:
            print(f"  [ERROR] Exception: {e}")
    
    # Check media directory
    print("\n" + "=" * 60)
    print("MEDIA DIRECTORY CHECK")
    print("=" * 60)
    from django.conf import settings
    media_root = Path(settings.MEDIA_ROOT)
    print(f"MEDIA_ROOT: {media_root}")
    print(f"Exists: {media_root.exists()}")
    print(f"Writable: {os.access(media_root, os.W_OK) if media_root.exists() else False}")
    
    if media_root.exists():
        originals = media_root / 'originals'
        processed = media_root / 'processed'
        print(f"\nOriginals directory: {originals.exists()}")
        print(f"Processed directory: {processed.exists()}")
        if originals.exists():
            files = list(originals.glob('*'))
            print(f"Files in originals: {len(files)}")
    
    # Check URL configuration
    print("\n" + "=" * 60)
    print("URL CONFIGURATION CHECK")
    print("=" * 60)
    from django.urls import reverse
    try:
        upload_url = reverse('ai_services:upload_and_process')
        print(f"[OK] Upload URL: {upload_url}")
    except Exception as e:
        print(f"[ERROR] URL reverse failed: {e}")
    
    try:
        super_res_url = reverse('ai_services:super_resolution')
        print(f"[OK] Super resolution URL: {super_res_url}")
    except Exception as e:
        print(f"[ERROR] URL reverse failed: {e}")

if __name__ == '__main__':
    test_upload()
