"""
URL configuration for AI Image Editor project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static
from django.views.static import serve as static_serve
import os

from users.urls import urlpatterns as users_urlpatterns, api_urlpatterns

urlpatterns = [
    # Root-level files required by Google AdSense and search crawlers
    path('ads.txt', static_serve, {'document_root': settings.STATIC_ROOT or os.path.join(settings.BASE_DIR, 'static'), 'path': 'ads.txt'}),
    path('robots.txt', static_serve, {'document_root': settings.STATIC_ROOT or os.path.join(settings.BASE_DIR, 'static'), 'path': 'robots.txt'}),
    
    path('admin/', admin.site.urls),
    path('api/auth/', include(api_urlpatterns)),
    path('auth/', include((users_urlpatterns, 'users'), namespace='users')),
    path('accounts/', include('allauth.urls')),  # Django allauth URLs
    path('api/ai/', include('ai_services.urls')),
    # Payments/pricing disabled for now (app is fully free)
    # path('payments/', include('payments.urls')),
    path('', include(('core.urls', 'core'), namespace='core')),
]

# Serve media files in development
# Serve static and media files
# Note: In production, these should ideally be served by nginx/apache,
# but we serve them here as a fallback to ensure they work
urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
if settings.DEBUG:
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
