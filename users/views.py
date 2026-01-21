"""
Views for users app.
"""
import logging
import os
from rest_framework import generics, status
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.authtoken.models import Token
from django.contrib.auth import login, logout
from django.shortcuts import render, redirect
from django.views.decorators.http import require_http_methods
from django.contrib.auth.decorators import login_required
from .models import User
from .serializers import UserRegistrationSerializer, UserSerializer, LoginSerializer

logger = logging.getLogger(__name__)


def _ensure_google_oauth_ready(request):
    """
    Prevent 500 errors on /accounts/google/login/ when SocialApp/Site is missing or mis-linked.
    Returns (ready: bool, message: str|None).
    """
    try:
        from allauth.socialaccount.models import SocialApp
        from django.contrib.sites.shortcuts import get_current_site

        site = get_current_site(request)

        # Keep the Sites framework in sync with the actual host being used.
        # Misconfigured Site domain is a common cause of OAuth issues in production.
        try:
            host = (request.get_host() or '').split(':')[0]
            if site and host and site.domain != host:
                site.domain = host
                site.name = host
                site.save(update_fields=['domain', 'name'])
        except Exception:
            # Never block the OAuth flow on Sites updates.
            pass

        # Find any Google SocialApp (common misconfig: app exists but isn't linked to current Site)
        app = SocialApp.objects.filter(provider='google').first()

        # If no SocialApp exists, try to create one from env vars (optional)
        if not app:
            client_id = os.environ.get('GOOGLE_OAUTH_CLIENT_ID')
            client_secret = os.environ.get('GOOGLE_OAUTH_CLIENT_SECRET')
            if not client_id or not client_secret:
                return False, (
                    "Google sign-in is not configured yet. "
                    "Please add Google OAuth credentials in Admin → Social applications, "
                    "and link it to your Site."
                )
            app = SocialApp.objects.create(
                provider='google',
                name='Google',
                client_id=client_id,
                secret=client_secret,
            )

        # Ensure app is linked to this Site
        if site and not app.sites.filter(id=site.id).exists():
            app.sites.add(site)

        return True, None
    except Exception as e:
        logger.exception("Google OAuth readiness check failed: %s", e)
        return False, "Google sign-in is temporarily unavailable. Please try again in a moment."


class RegisterView(generics.CreateAPIView):
    """User registration view."""
    queryset = User.objects.all()
    permission_classes = [AllowAny]
    serializer_class = UserRegistrationSerializer
    
    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()
        token, created = Token.objects.get_or_create(user=user)
        return Response({
            'token': token.key,
            'user': UserSerializer(user).data
        }, status=status.HTTP_201_CREATED)


@api_view(['POST'])
@permission_classes([AllowAny])
def login_view(request):
    """User login view."""
    serializer = LoginSerializer(data=request.data)
    if serializer.is_valid():
        user = serializer.validated_data['user']
        token, created = Token.objects.get_or_create(user=user)
        login(request, user, backend='django.contrib.auth.backends.ModelBackend')
        return Response({
            'token': token.key,
            'user': UserSerializer(user).data
        })
    return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def logout_view(request):
    """User logout view."""
    try:
        request.user.auth_token.delete()
    except:
        pass
    return Response({'message': 'Successfully logged out.'})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def profile_view(request):
    """Get current user profile."""
    return Response(UserSerializer(request.user).data)


@require_http_methods(["GET", "POST"])
def login_page(request):
    """Login page view."""
    if request.user.is_authenticated:
        return redirect('core:dashboard')
    
    google_oauth_ready, google_oauth_message = _ensure_google_oauth_ready(request)

    if request.method == 'POST':
        serializer = LoginSerializer(data=request.POST)
        if serializer.is_valid():
            user = serializer.validated_data['user']
            login(request, user, backend='django.contrib.auth.backends.ModelBackend')
            token, created = Token.objects.get_or_create(user=user)
            return redirect('core:dashboard')
        else:
            return render(
                request,
                'core/login.html',
                {
                    'error': 'Invalid credentials',
                    'google_oauth_ready': google_oauth_ready,
                    'google_oauth_message': google_oauth_message,
                },
            )
    
    return render(
        request,
        'core/login.html',
        {
            'google_oauth_ready': google_oauth_ready,
            'google_oauth_message': google_oauth_message,
        },
    )


@require_http_methods(["GET", "POST"])
def register_page(request):
    """Register page view."""
    if request.user.is_authenticated:
        return redirect('core:dashboard')
    
    google_oauth_ready, google_oauth_message = _ensure_google_oauth_ready(request)

    if request.method == 'POST':
        serializer = UserRegistrationSerializer(data=request.POST)
        if serializer.is_valid():
            user = serializer.save()
            login(request, user, backend='django.contrib.auth.backends.ModelBackend')
            token, created = Token.objects.get_or_create(user=user)
            return redirect('core:dashboard')
        else:
            return render(
                request,
                'core/register.html',
                {
                    'errors': serializer.errors,
                    'google_oauth_ready': google_oauth_ready,
                    'google_oauth_message': google_oauth_message,
                },
            )
    
    return render(
        request,
        'core/register.html',
        {
            'google_oauth_ready': google_oauth_ready,
            'google_oauth_message': google_oauth_message,
        },
    )


@login_required
def logout_page(request):
    """Logout page view."""
    try:
        if hasattr(request.user, 'auth_token'):
            request.user.auth_token.delete()
    except:
        pass
    logout(request)
    return redirect('users:login')
