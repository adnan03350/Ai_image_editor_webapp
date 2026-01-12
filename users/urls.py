"""
URLs for users app.
"""
from django.urls import path
from .views import RegisterView, login_view, logout_view, profile_view, login_page, register_page, logout_page

app_name = 'users'

urlpatterns = [
    # Template views (for root /auth/ path)
    path('register/', register_page, name='register'),
    path('login/', login_page, name='login'),
    path('logout/', logout_page, name='logout'),
]

# API endpoints (for /api/auth/ path)
api_urlpatterns = [
    path('register/', RegisterView.as_view(), name='api_register'),
    path('login/', login_view, name='api_login'),
    path('logout/', logout_view, name='api_logout'),
    path('profile/', profile_view, name='api_profile'),
]
