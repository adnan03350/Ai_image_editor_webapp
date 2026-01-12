"""
AI Services Django app.
"""
# Import compatibility fix FIRST before any other imports
from . import torchvision_compat  # noqa: F401

default_app_config = 'ai_services.apps.AiServicesConfig'