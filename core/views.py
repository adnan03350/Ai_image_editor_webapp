"""
Views for core app.
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import ensure_csrf_cookie
from django.core.paginator import Paginator
from django.core.files.base import ContentFile
from .models import ProcessedImage
from .serializers import ProcessedImageSerializer, ImageUploadSerializer
from .permissions import can_use_method, get_allowed_methods


class ProcessedImageViewSet(viewsets.ModelViewSet):
    """ViewSet for ProcessedImage model."""
    serializer_class = ProcessedImageSerializer
    permission_classes = []  # Allow anonymous access
    
    def get_queryset(self):
        if self.request.user.is_authenticated:
            return ProcessedImage.objects.filter(user=self.request.user)
        return ProcessedImage.objects.none()
    
    def perform_create(self, serializer):
        user = self.request.user if self.request.user.is_authenticated else None
        serializer.save(user=user)
    
    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        """Download processed image."""
        processed_image = self.get_object()
        if processed_image.processed_image and processed_image.status == 'completed':
            response = Response({
                'download_url': request.build_absolute_uri(processed_image.processed_image.url)
            })
            return response
        return Response({'error': 'Image not available'}, status=status.HTTP_404_NOT_FOUND)


def dashboard(request):
    """Method selection page - accessible to all users."""
    # Get user subscription if authenticated
    user_subscription = None
    is_subscribed = False
    if request.user.is_authenticated:
        try:
            user_subscription = request.user.subscription
            if user_subscription and user_subscription.plan:
                is_subscribed = user_subscription.is_active()
        except:
            pass
    
    # Get allowed methods for the user
    all_methods = [
        'super_resolution',
        'colorize',
        'colorize_restore',
        'face_enhance',
        'remove_background',
        'denoise',
        'sharpen',
        'compress',
        'convert',
    ]
    
    method_permissions = {
        method: can_use_method(request.user, method) for method in all_methods
    }
    
    import json
    return render(request, 'core/methods.html', {
        'user_subscription': user_subscription,
        'is_subscribed': is_subscribed,
        'user': request.user,  # Ensure user is in context
        'method_permissions': method_permissions,  # Permission map for each method
        'method_permissions_json': json.dumps(method_permissions),  # JSON for JavaScript
    })


@ensure_csrf_cookie
def method_detail(request, method_type):
    """Method detail page showing method information and upload functionality."""
    # Check if user can use this method
    if not can_use_method(request.user, method_type):
        from django.contrib import messages
        messages.warning(request, "This feature is not available in your current plan. Please subscribe or upgrade to unlock this image processing method.")
        return redirect('payments:pricing')
    
    # Get user subscription if authenticated
    user_subscription = None
    if request.user.is_authenticated:
        try:
            user_subscription = request.user.subscription
        except:
            pass
    # Define method information
    methods = {
        'super_resolution': {
            'name': 'Super Resolution',
            'description': 'Enhance image resolution up to 4x using Real-ESRGAN AI model. Perfect for upscaling photos while preserving fine details and textures.',
            'icon': 'fa-search-plus',
            'gradient': 'from-blue-500 to-blue-600',
            'api_endpoint': 'super-resolution',
        },
        'colorize': {
            'name': 'AI Colorization',
            'description': 'Add realistic, natural colors to black-and-white photos using DeOldify GAN model. Produces natural skin tones, hair colors, and vibrant backgrounds.',
            'icon': 'fa-palette',
            'gradient': 'from-purple-500 to-pink-600',
            'api_endpoint': 'colorize',
        },
        'colorize_restore': {
            'name': 'Colorize & Restore',
            'description': 'Complete old photo restoration: removes scratches and damage, enhances faces, AND adds realistic colors to black-and-white photos in one powerful pipeline. Perfect for vintage family photos.',
            'icon': 'fa-magic',
            'gradient': 'from-violet-500 to-fuchsia-600',
            'api_endpoint': 'colorize-restore',
        },
        'face_enhance': {
            'name': 'Face Enhancement',
            'description': 'Enhance facial features using GFPGAN. Improves clarity, reduces artifacts, and restores facial details with controlled strength.',
            'icon': 'fa-smile',
            'gradient': 'from-pink-500 to-rose-600',
            'api_endpoint': 'enhance-face',
        },
        'remove_background': {
            'name': 'Background Removal',
            'description': 'Remove backgrounds from images using U²-Net AI model. Creates transparent backgrounds perfect for product photos, portraits, and graphics.',
            'icon': 'fa-cut',
            'gradient': 'from-indigo-500 to-purple-600',
            'api_endpoint': 'remove-background',
        },
        'denoise': {
            'name': 'Image Denoising',
            'description': 'Remove noise and grain from images to improve quality. Perfect for low-light photos, scanned documents, and old digital images.',
            'icon': 'fa-magic',
            'gradient': 'from-teal-500 to-cyan-600',
            'api_endpoint': 'denoise',
        },
        'sharpen': {
            'name': 'Image Sharpening',
            'description': 'Enhance image sharpness and clarity. Improves edge definition and detail visibility for photos that appear slightly blurry.',
            'icon': 'fa-crosshairs',
            'gradient': 'from-orange-500 to-red-600',
            'api_endpoint': 'sharpen',
        },
        'compress': {
            'name': 'Image Compression',
            'description': 'Compress images to reduce file size while maintaining quality. Set target file size (KB/MB) or adjust quality level (1-100%).',
            'icon': 'fa-compress',
            'gradient': 'from-green-500 to-emerald-600',
            'api_endpoint': 'compress',
        },
        'convert': {
            'name': 'Format Conversion',
            'description': 'Convert images between PNG, JPG, WEBP (lossy/lossless), TIFF, and BMP formats with adjustable quality control for lossy formats.',
            'icon': 'fa-exchange-alt',
            'gradient': 'from-cyan-500 to-teal-600',
            'api_endpoint': 'convert',
        },
    }
    
    method_info = methods.get(method_type)
    if not method_info:
        return redirect('core:dashboard')
    
    context = {
        'method_type': method_type,
        'method_info': method_info,
        'user_subscription': user_subscription,
    }
    return render(request, 'core/method_detail.html', context)


def result_view(request, image_id):
    """Result page showing processed image with method name."""
    try:
        processed_image = ProcessedImage.objects.get(id=image_id)
        
        method_type = request.GET.get('method', processed_image.process_type)
        
        method_names = {
            'super_resolution': 'Super Resolution',
            'colorize': 'AI Colorization',
            'denoise': 'Denoising',
            'sharpen': 'Sharpening',
            'remove_background': 'Background Removal',
            'face_enhance': 'Face Enhancement',
            'colorize_restore': 'Colorize & Restore',
            'compress': 'Image Compression',
            'convert': 'Format Conversion',
        }
        
        context = {
            'processed_image': processed_image,
            'method_type': method_type,
            'method_name': method_names.get(method_type, method_type),
        }
        return render(request, 'core/result.html', context)
    except ProcessedImage.DoesNotExist:
        return redirect('core:dashboard')


def history(request):
    """History view - shows user's images if logged in."""
    if request.user.is_authenticated:
        images = ProcessedImage.objects.filter(user=request.user).order_by('-created_at')
    else:
        # For anonymous users, get images from session (if stored)
        images = ProcessedImage.objects.none()
    
    paginator = Paginator(images, 12)
    page_number = request.GET.get('page', 1)
    page_obj = paginator.get_page(page_number)
    return render(request, 'core/history.html', {'page_obj': page_obj})


@login_required
def process_image_view(request):
    """Process image view (redirect to API)."""
    return redirect('core:dashboard')


@api_view(['POST'])
@permission_classes([])  # Allow anonymous access
def theme_toggle(request):
    """Toggle theme and save to session."""
    theme = request.data.get('theme', 'light')
    request.session['theme'] = theme
    return Response({'theme': theme})
