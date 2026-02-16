"""
URLs for core app.
"""
from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import (
    ProcessedImageViewSet, dashboard, history, process_image_view, theme_toggle,
    method_detail, result_view, privacy_policy, terms_and_conditions, about_us, contact_us,
    faq, how_it_works, editorial_policy,
)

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
    # Legal and information pages
    path('privacy-policy/', privacy_policy, name='privacy_policy'),
    path('terms-and-conditions/', terms_and_conditions, name='terms_and_conditions'),
    path('about-us/', about_us, name='about_us'),
    path('contact-us/', contact_us, name='contact_us'),
    path('faq/', faq, name='faq'),
    path('how-it-works/', how_it_works, name='how_it_works'),
    path('editorial-policy/', editorial_policy, name='editorial_policy'),
]
