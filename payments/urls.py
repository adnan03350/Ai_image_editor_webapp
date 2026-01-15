"""
URLs for payments app.
"""
from django.urls import path
from . import views

app_name = 'payments'

urlpatterns = [
    path('pricing/', views.pricing, name='pricing'),
    path('checkout/<int:plan_id>/', views.create_checkout_session, name='checkout'),
    path('success/', views.success, name='success'),
    path('cancel/', views.cancel, name='cancel'),
    path('manage/', views.subscription_manage, name='manage'),
    path('webhook/', views.stripe_webhook, name='webhook'),
    path('debug/', views.debug_subscription, name='debug'),  # Debug view
]
