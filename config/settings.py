"""
Django settings for AI Image Editor project.
"""
import os
from pathlib import Path
import environ

env = environ.Env(
    DEBUG=(bool, False)
)

# Build paths inside the project
BASE_DIR = Path(__file__).resolve().parent.parent

# Read .env file
environ.Env.read_env(os.path.join(BASE_DIR, '.env'))

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = env('SECRET_KEY', default='django-insecure-change-this-in-production')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = env.bool('DEBUG', default=False)  # Default to False for safer production defaults

# If you're behind a reverse proxy (nginx) that terminates SSL, this allows Django to
# correctly detect HTTPS from the X-Forwarded-Proto header.
# NOTE: Only safe when the Django app is not directly exposed to the internet.
SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

# Used for cookie/security settings below (does not affect request.is_secure()).
USE_HTTPS = env.bool('USE_HTTPS', default=False)

# ALLOWED_HOSTS - handle both list and string formats
_allowed_hosts = env('ALLOWED_HOSTS', default='')
if _allowed_hosts:
    # If it's a comma-separated string, split it; otherwise use as-is
    if ',' in _allowed_hosts:
        ALLOWED_HOSTS = [host.strip() for host in _allowed_hosts.split(',')]
    else:
        ALLOWED_HOSTS = [_allowed_hosts.strip()]
else:
    # Default fallback - allow localhost and Railway domains
    # Note: For production, explicitly set ALLOWED_HOSTS in environment variables
    ALLOWED_HOSTS = ['localhost', '127.0.0.1']
    # If running on Railway (detected by PORT env var), allow all Railway subdomains
    # Django supports subdomain wildcards with leading dot
    if env('PORT', default=None):
        ALLOWED_HOSTS.append('.up.railway.app')  # Matches all *.up.railway.app subdomains

# Application definition
INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'django.contrib.sites',  # Required for allauth
    'django.contrib.sitemaps',
    
    # Third party
    'rest_framework',
    'rest_framework.authtoken',
    'corsheaders',
    'allauth',
    'allauth.account',
    'allauth.socialaccount',
    'allauth.socialaccount.providers.google',
    
    # Local apps
    'core',
    'content',
    'users',
    'ai_services',
    'payments',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'allauth.account.middleware.AccountMiddleware',  # Required for allauth
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'config.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                # Payments UI is disabled for now (app is fully free)
                # 'payments.context_processors.subscription_context',
                'core.context_processors.analytics_context',
                'core.context_processors.adsense_context',
            ],
        },
    },
]

WSGI_APPLICATION = 'config.wsgi.application'

# Database
if env('USE_SQLITE', default=True):
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'db.sqlite3',
        }
    }
else:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': env('DB_NAME', default='ai_image_editor'),
            'USER': env('DB_USER', default='postgres'),
            'PASSWORD': env('DB_PASSWORD', default='postgres'),
            'HOST': env('DB_HOST', default='localhost'),
            'PORT': env('DB_PORT', default='5432'),
        }
    }

# Password validation
AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Internationalization
LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'UTC'
USE_I18N = True
USE_TZ = True

# Static files (CSS, JavaScript, Images)
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
# Only add static directory if it exists to avoid warnings
_static_dir = BASE_DIR / 'static'
STATICFILES_DIRS = [_static_dir] if _static_dir.exists() else []

# Media files
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

# Default primary key field type
DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# Custom User Model
AUTH_USER_MODEL = 'users.User'

# Django REST Framework
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        'rest_framework.authentication.TokenAuthentication',
        'rest_framework.authentication.SessionAuthentication',
    ],
    'DEFAULT_PERMISSION_CLASSES': [
        'rest_framework.permissions.IsAuthenticated',
    ],
    'DEFAULT_PAGINATION_CLASS': 'rest_framework.pagination.PageNumberPagination',
    'PAGE_SIZE': 20,
}

# CORS settings
CORS_ALLOWED_ORIGINS = env.list('CORS_ALLOWED_ORIGINS', default=[])
CORS_ALLOW_CREDENTIALS = True

# CSRF settings
# In production behind a reverse proxy (nginx) and with both apex + www domains,
# a host-only CSRF cookie can cause "CSRF cookie not set" if the browser switches
# between hosts. We support overriding via env, and default to Colorify's domain.
CSRF_TRUSTED_ORIGINS = env.list('CSRF_TRUSTED_ORIGINS', default=[])
# Use a custom CSRF cookie name to avoid collisions with old deployments that
# may have set multiple `csrftoken` cookies with different domain attributes.
CSRF_COOKIE_NAME = env('CSRF_COOKIE_NAME', default='csrf_colorify')

# Stripe Configuration
STRIPE_PUBLISHABLE_KEY = env('STRIPE_PUBLISHABLE_KEY', default='')
STRIPE_SECRET_KEY = env('STRIPE_SECRET_KEY', default='')
STRIPE_WEBHOOK_SECRET = env('STRIPE_WEBHOOK_SECRET', default='')

# File Upload Settings
FILE_UPLOAD_MAX_MEMORY_SIZE = 50 * 1024 * 1024  # 50MB
DATA_UPLOAD_MAX_MEMORY_SIZE = 50 * 1024 * 1024  # 50MB
DATA_UPLOAD_MAX_NUMBER_FIELDS = 10240

# Celery Configuration
CELERY_BROKER_URL = env('CELERY_BROKER_URL', default='redis://localhost:6379/0')
CELERY_RESULT_BACKEND = env('CELERY_RESULT_BACKEND', default='redis://localhost:6379/0')
CELERY_ACCEPT_CONTENT = ['json']
CELERY_TASK_SERIALIZER = 'json'
CELERY_RESULT_SERIALIZER = 'json'
CELERY_TIMEZONE = TIME_ZONE
CELERY_TASK_TRACK_STARTED = True
CELERY_TASK_TIME_LIMIT = 60  # 60 seconds hard limit (allows for complex methods like colorize_restore)
CELERY_TASK_SOFT_TIME_LIMIT = 50  # 50 seconds soft limit (graceful warning, not rejection)
CELERY_WORKER_MAX_TASKS_PER_CHILD = 10  # Allow multiple tasks before restart (models are cached)
CELERY_TASK_REJECT_ON_WORKER_LOST = True  # Reject tasks if worker dies

# AI Model Settings
AI_MODELS_DIR = BASE_DIR / 'ai_models'
AI_MODELS_DIR.mkdir(exist_ok=True)

# GPU Settings
USE_CUDA = env.bool('USE_CUDA', default=True)
GPU_MEMORY_LIMIT = env.int('GPU_MEMORY_LIMIT', default=6144)  # 6GB in MB

# Logging
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
    'loggers': {
        'django': {
            'handlers': ['console'],
            'level': env('DJANGO_LOG_LEVEL', default='INFO'),
            'propagate': False,
        },
        'ai_services': {
            'handlers': ['console'],
            'level': 'DEBUG',
            'propagate': False,
        },
    },
}

# Login URLs
LOGIN_URL = '/auth/login/'
LOGIN_REDIRECT_URL = '/'
LOGOUT_REDIRECT_URL = '/'
# Allow anonymous access - login is optional
# Users can still login if they want to save their history

# Django Allauth Configuration
SITE_ID = 1

AUTHENTICATION_BACKENDS = [
    # Needed to login by username in Django admin, regardless of `allauth`
    'django.contrib.auth.backends.ModelBackend',
    # `allauth` specific authentication methods, such as login by email
    'allauth.account.auth_backends.AuthenticationBackend',
]

# Allauth Settings
ACCOUNT_LOGIN_METHODS = {'email'}  # Use email for login
ACCOUNT_SIGNUP_FIELDS = ['email*', 'password1*', 'password2*']  # Signup fields
ACCOUNT_EMAIL_VERIFICATION = 'optional'  # 'mandatory', 'optional', or 'none'
ACCOUNT_UNIQUE_EMAIL = True
ACCOUNT_ADAPTER = 'users.adapters.CustomAccountAdapter'
SOCIALACCOUNT_ADAPTER = 'users.adapters.CustomSocialAccountAdapter'
ACCOUNT_DEFAULT_HTTP_PROTOCOL = 'https' if USE_HTTPS else 'http'

# Social Account Settings
# Note: Google OAuth credentials are configured in Django Admin under Social Applications
# Go to /admin/socialaccount/socialapp/ to add your Google OAuth credentials
SOCIALACCOUNT_PROVIDERS = {
    'google': {
        'SCOPE': [
            'profile',
            'email',
        ],
        'AUTH_PARAMS': {
            'access_type': 'online',
        },
        # Credentials are stored in SocialApplication model (configured in admin)
        # Not in settings - this is by design for security
    }
}

# Auto-login after social signup
SOCIALACCOUNT_AUTO_SIGNUP = True
SOCIALACCOUNT_EMAIL_REQUIRED = True
SOCIALACCOUNT_EMAIL_VERIFICATION = 'optional'

# Security settings for production
if not DEBUG:
    # IMPORTANT:
    # - On Railway / behind a proxy with HTTPS termination, you can enable secure cookies.
    # - On a fresh VPS accessed over plain HTTP (no SSL yet), secure cookies will BREAK sessions,
    #   which makes the frontend appear "stuck" on processing because status polling can't
    #   access the same session.
    # Keep redirects disabled by default (Railway / many proxies already handle HTTPS redirects).
    # If you enable HTTPS on your VPS and want Django to redirect HTTP -> HTTPS, set:
    # SECURE_SSL_REDIRECT=True in environment.
    SECURE_SSL_REDIRECT = env.bool('SECURE_SSL_REDIRECT', default=False)

    # Only mark cookies as Secure when HTTPS is actually in use.
    SESSION_COOKIE_SECURE = USE_HTTPS
    CSRF_COOKIE_SECURE = USE_HTTPS
    SESSION_COOKIE_SAMESITE = 'Lax'
    CSRF_COOKIE_SAMESITE = 'Lax'

    # Share session/csrf cookies across apex + www when using a custom domain.
    _cookie_domain = env('COOKIE_DOMAIN', default='')
    if not _cookie_domain:
        if 'colorify.pro' in ALLOWED_HOSTS or 'www.colorify.pro' in ALLOWED_HOSTS:
            _cookie_domain = '.colorify.pro'
    if _cookie_domain:
        SESSION_COOKIE_DOMAIN = _cookie_domain
        CSRF_COOKIE_DOMAIN = _cookie_domain

    # If CSRF trusted origins isn't explicitly set, derive it from explicit ALLOWED_HOSTS.
    # (Wildcards like ".up.railway.app" can't be expanded safely; set CSRF_TRUSTED_ORIGINS via env.)
    if not CSRF_TRUSTED_ORIGINS:
        CSRF_TRUSTED_ORIGINS = []
        for host in ALLOWED_HOSTS:
            if not host or host in ('localhost', '127.0.0.1'):
                continue
            if host.startswith('.'):
                continue
            if '*' in host:
                continue
            CSRF_TRUSTED_ORIGINS.append(f'https://{host}')
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = 'DENY'
    # HSTS - Only enable if you're sure your site will always be served over HTTPS
    # SECURE_HSTS_SECONDS = 31536000  # 1 year
    # SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    # SECURE_HSTS_PRELOAD = True