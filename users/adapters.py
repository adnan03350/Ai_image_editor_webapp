"""
Custom adapters for django-allauth to integrate with our User model.
"""
from allauth.account.adapter import DefaultAccountAdapter
from allauth.socialaccount.adapter import DefaultSocialAccountAdapter
from django.conf import settings
from django.http import HttpRequest
import logging

logger = logging.getLogger(__name__)


class CustomAccountAdapter(DefaultAccountAdapter):
    """Custom account adapter for regular email/password signups."""
    
    def is_open_for_signup(self, request: HttpRequest):
        """Allow signups."""
        return True


class CustomSocialAccountAdapter(DefaultSocialAccountAdapter):
    """Custom social account adapter for Google OAuth."""
    
    def is_open_for_signup(self, request: HttpRequest, sociallogin):
        """Allow social signups."""
        return True
    
    def pre_social_login(self, request, sociallogin):
        """Called before social login completes."""
        # If user already exists with this email, connect accounts
        if sociallogin.is_existing:
            return
        
        # Check if user with this email already exists
        if sociallogin.email_addresses:
            email = sociallogin.email_addresses[0].email
            from users.models import User
            try:
                user = User.objects.get(email=email)
                # Connect the social account to existing user
                try:
                    sociallogin.connect(request, user)
                except Exception as e:
                    # Never crash the OAuth flow with 500; log and let allauth continue.
                    logger.exception("Failed to connect Google account to existing user %s: %s", user.id, e)
            except User.DoesNotExist:
                pass
    
    def save_user(self, request, sociallogin, form=None):
        """Save user from social login."""
        user = super().save_user(request, sociallogin, form)
        # Ensure user is active
        user.is_active = True
        user.save()
        return user
