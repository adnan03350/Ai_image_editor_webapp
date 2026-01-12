"""
URLs for core app.
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ProcessedImageViewSet, dashboard, history, process_image_view, theme_toggle, method_detail, result_view

router = DefaultRouter()
router.register(r'images', ProcessedImageViewSet, basename='processedimage')

app_name = 'core'

urlpatterns = [
    path('', dashboard, name='dashboard'),
    path('methods/<str:method_type>/', method_detail, name='method_detail'),
    path('result/<int:image_id>/', result_view, name='result'),
    path('history/', history, name='history'),
    path('process/', process_image_view, name='process_image'),
    path('api/theme/', theme_toggle, name='theme_toggle'),
    path('api/images/', include(router.urls)),
]
