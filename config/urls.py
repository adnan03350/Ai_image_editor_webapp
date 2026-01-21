"""
URL configuration for AI Image Editor project.
"""
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

from users.urls import urlpatterns as users_urlpatterns, api_urlpatterns

urlpatterns = [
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
