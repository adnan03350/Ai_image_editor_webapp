"""
Context processors for core app.
"""
from django.conf import settings
import os
from pathlib import Path
import environ

env = environ.Env()
BASE_DIR = Path(__file__).resolve().parent.parent.parent
environ.Env.read_env(os.path.join(BASE_DIR, '.env'))


def analytics_context(request):
    """
    Add Google Analytics ID to template context.
    Get from environment variable: GOOGLE_ANALYTICS_ID
    """
    return {
        'GOOGLE_ANALYTICS_ID': env('GOOGLE_ANALYTICS_ID', default=''),
    }
