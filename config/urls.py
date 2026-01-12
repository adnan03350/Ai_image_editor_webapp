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
    path('payments/', include('payments.urls')),
    path('', include(('core.urls', 'core'), namespace='core')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
