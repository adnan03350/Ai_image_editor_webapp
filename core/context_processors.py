"""
Context processors for core app.
"""
from django.conf import settings
import os
import re
from pathlib import Path
import environ

env = environ.Env()
BASE_DIR = Path(__file__).resolve().parent.parent.parent
environ.Env.read_env(os.path.join(BASE_DIR, '.env'))

# AdSense: paths where ads are allowed (publisher-content pages only)
ADS_ALLOWED_PATHS = [
    r'^/about-us/$',
    r'^/how-it-works/$',
    r'^/faq/$',
    r'^/blog/$',
    r'^/blog/[^/]+/$',
    r'^/guides/$',
    r'^/guides/[^/]+/$',
    r'^/editorial-policy/$',
]
ADS_ALLOWED_RE = re.compile('|'.join(ADS_ALLOWED_PATHS))


def analytics_context(request):
    """
    Add Google Analytics ID and Search Console verification to template context.
    GOOGLE_ANALYTICS_ID, GOOGLE_SITE_VERIFICATION (optional) from env.
    """
    return {
        'GOOGLE_ANALYTICS_ID': env('GOOGLE_ANALYTICS_ID', default=''),
        'GOOGLE_SITE_VERIFICATION': env('GOOGLE_SITE_VERIFICATION', default=''),
    }


def adsense_context(request):
    """
    Add ads_allowed flag based on request path.
    Ads only on content-rich pages: about, faq, how-it-works, blog, guides.
    """
    path = request.path
    ads_allowed = bool(ADS_ALLOWED_RE.match(path))
    return {'ads_allowed': ads_allowed}
