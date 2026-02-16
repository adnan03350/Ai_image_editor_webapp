"""
URL configuration for AI Image Editor project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.static import serve as static_serve
import os

from django.contrib.sitemaps.views import sitemap
from users.urls import urlpatterns as users_urlpatterns, api_urlpatterns
from core.seo import robots_txt, StaticSitemap, BlogSitemap, GuidesSitemap

sitemaps = {
    'static': StaticSitemap,
    'blog': BlogSitemap,
    'guides': GuidesSitemap,
}

urlpatterns = [
    # Method demo images (served from method_imgs folder)
    path('method_imgs/<path:path>', static_serve, {'document_root': settings.BASE_DIR / 'method_imgs'}),
    # Root-level files required by Google AdSense and search crawlers
    path('ads.txt', static_serve, {'document_root': settings.STATIC_ROOT or os.path.join(settings.BASE_DIR, 'static'), 'path': 'ads.txt'}),
    path('robots.txt', robots_txt),
    path('sitemap.xml', sitemap, {'sitemaps': sitemaps}, name='django.contrib.sitemaps.views.sitemap'),
    
    path('admin/', admin.site.urls),
    path('api/auth/', include(api_urlpatterns)),
    path('auth/', include((users_urlpatterns, 'users'), namespace='users')),
    path('accounts/', include('allauth.urls')),  # Django allauth URLs
    path('api/ai/', include('ai_services.urls')),
    # Content hub (blog, guides) - before core for proper routing
    path('', include(('content.urls', 'content'), namespace='content')),
    path('', include(('core.urls', 'core'), namespace='core')),
]

# Serve media files in development
# Serve static and media files
# Note: In production, these should ideally be served by nginx/apache,
# but we serve them here as a fallback to ensure they work
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
