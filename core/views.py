"""
Views for core app.
"""
from rest_framework import viewsets, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.shortcuts import render, redirect, get_object_or_404
from django.http import FileResponse, Http404
import mimetypes
from django.contrib.auth.decorators import login_required
from django.views.decorators.http import require_http_methods
from django.views.decorators.csrf import ensure_csrf_cookie
from django.core.paginator import Paginator
from django.core.files.base import ContentFile
from .models import ProcessedImage
from .serializers import ProcessedImageSerializer, ImageUploadSerializer
from .permissions import can_use_method, get_allowed_methods


class ProcessedImageViewSet(viewsets.ModelViewSet):
    """ViewSet for ProcessedImage model. Users can only access their own images."""
    serializer_class = ProcessedImageSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        return ProcessedImage.objects.filter(user=self.request.user).order_by('-created_at')
    
    def perform_create(self, serializer):
        serializer.save(user=self.request.user)
    
    @action(detail=True, methods=['get'])
    def download(self, request, pk=None):
        """Download processed image via secure URL (ownership checked by get_object)."""
        processed_image = self.get_object()
        if processed_image.processed_image and processed_image.status == 'completed':
            from django.urls import reverse
            secure_url = request.build_absolute_uri(
                reverse('core:serve_result_image', kwargs={'image_id': processed_image.id, 'image_type': 'processed'})
            ) + '?download=1'
            return Response({'download_url': secure_url})
        return Response({'error': 'Image not available'}, status=status.HTTP_404_NOT_FOUND)


def dashboard(request):
    """Method selection page - accessible to all users."""
    # Free mode: all methods are available. Login is only required when uploading/processing.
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
        method: True for method in all_methods
    }
    
    import json
    return render(request, 'core/methods.html', {
        'user': request.user,  # Ensure user is in context
        'method_permissions': method_permissions,  # Permission map for each method
        'method_permissions_json': json.dumps(method_permissions),  # JSON for JavaScript
    })


@ensure_csrf_cookie
def method_detail(request, method_type):
    """Method detail page showing method information and upload functionality."""
    # Free mode: method pages are public. Upload/processing requires login (enforced in API).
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
    }
    return render(request, 'core/method_detail.html', context)


@login_required
def serve_result_image(request, image_id, image_type):
    """Serve original or processed image for a result (works when DEBUG=False)."""
    processed_image = get_object_or_404(ProcessedImage, id=image_id, user=request.user)
    if image_type == 'original':
        img_field = processed_image.original_image
    elif image_type == 'processed':
        img_field = processed_image.processed_image
    else:
        raise Http404
    if not img_field:
        raise Http404
    try:
        content_type, _ = mimetypes.guess_type(str(img_field.name)) or ('image/jpeg',)
        as_attachment = request.GET.get('download') == '1'
        response = FileResponse(img_field.open('rb'), content_type=content_type, as_attachment=as_attachment)
        if as_attachment:
            response['Content-Disposition'] = f'attachment; filename="{img_field.name.split("/")[-1]}"'
        return response
    except (ValueError, OSError):
        raise Http404


@login_required
def result_view(request, image_id):
    """Result page showing processed image with method name."""
    try:
        processed_image = ProcessedImage.objects.get(id=image_id, user=request.user)
        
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
        
        # Use our serve_result_image URLs - works when DEBUG=False (media not served by Django)
        original_url = request.build_absolute_uri(
            f'/result/{image_id}/original/'
        ) if processed_image.original_image else ''
        processed_url = request.build_absolute_uri(
            f'/result/{image_id}/processed/'
        ) if processed_image.processed_image else ''
        context = {
            'processed_image': processed_image,
            'method_type': method_type,
            'method_name': method_names.get(method_type, method_type),
            'original_image_url': original_url,
            'processed_image_url': processed_url,
        }
        return render(request, 'core/result.html', context)
    except ProcessedImage.DoesNotExist:
        return redirect('core:dashboard')


@login_required
def history(request):
    """History view - shows only the current user's images. Strictly filtered by ownership."""
    images = ProcessedImage.objects.filter(user=request.user).order_by('-created_at')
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


def privacy_policy(request):
    """Privacy Policy page."""
    return render(request, 'core/privacy_policy.html')


def terms_and_conditions(request):
    """Terms and Conditions page."""
    return render(request, 'core/terms_and_conditions.html')


def about_us(request):
    """About Us page. content_word_count for AdSense 400-word guard."""
    return render(request, 'core/about_us.html', {'content_word_count': 520})


def faq(request):
    """FAQ page with AdSense-friendly substantial content and FAQ schema."""
    import json
    faq_items = [
        ("What is Colorify.pro?", "Colorify.pro is a professional AI-powered image processing platform. We offer tools for photo colorization, super resolution upscaling, background removal, face enhancement, denoising, sharpening, format conversion, and compression. All tools use state-of-the-art machine learning models including Real-ESRGAN, GFPGAN, and U²-Net."),
        ("Is Colorify.pro free to use?", "Yes. Our core image processing features are free to use. You can create an account to save your processing history and download results. Registration is optional for browsing, but required when uploading and processing images."),
        ("What image formats are supported?", "We support common image formats including PNG, JPEG, JPG, and WEBP. The maximum file size is 50MB per image. For format conversion, we can output PNG, JPEG, WEBP (lossy and lossless), TIFF, and BMP."),
        ("What is Super Resolution and when should I use it?", "Super Resolution uses Real-ESRGAN AI to upscale your images up to 4× while preserving detail and avoiding over-sharpening. It's ideal for low-resolution photos, thumbnails, or screenshots you want to print or display at higher resolution. Processing time depends on image size and whether you're using GPU or CPU."),
        ("How does AI Colorization work?", "Our colorization uses deep learning models trained on millions of color images to predict realistic colors for black-and-white photos. The AI analyzes shapes, textures, and context to apply natural skin tones, skies, vegetation, and other colors. Results work best on clear, well-lit grayscale photos."),
        ("What is Colorize & Restore?", "Colorize & Restore is a combined pipeline: it first restores damaged areas (scratches, folds, spots), then colorizes the image, and finally enhances faces. It's designed for old or damaged black-and-white photos that need full restoration and colorization in one step."),
        ("Can I remove backgrounds from images?", "Yes. Our Background Removal tool uses the U²-Net AI model to detect and remove backgrounds, producing images with transparent backgrounds (PNG). This is useful for product photos, portraits, and graphics. The output maintains clean edges around the subject."),
        ("What does Face Enhancement do?", "Face Enhancement uses GFPGAN to improve facial details in photos—reducing blur, restoring fine features, and fixing common artifacts. It works best on portraits and group photos with visible faces. You can adjust the enhancement strength for subtle or stronger results."),
        ("What happens to my uploaded images?", "Your images are processed on our servers to run the AI models. We store them temporarily to provide you with processed results and history. We do not use your images for training or marketing. For full details, see our Privacy Policy."),
        ("Is my data secure?", "We use industry-standard security practices to protect your account and images. Data is transmitted over HTTPS. We recommend not uploading sensitive or confidential images if you have concerns about cloud processing."),
        ("Why does processing take a long time?", "AI models are computationally intensive. Super resolution and colorize-restore especially can take 30 seconds to several minutes depending on image size and server load. We optimize for quality and reliability. Smaller images generally process faster."),
        ("What if processing fails?", "If you see an error, try uploading a smaller image or a different format. Ensure the file is under 50MB and in a supported format. If issues persist, contact us via the Contact page with details."),
    ]
    faq_schema = {
        "@context": "https://schema.org",
        "@type": "FAQPage",
        "mainEntity": [
            {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}}
            for q, a in faq_items
        ],
    }
    return render(request, 'core/faq.html', {
        'content_word_count': 950,
        'faq_schema_json': json.dumps(faq_schema),
    })


def how_it_works(request):
    """How It Works page - guides and tutorials."""
    return render(request, 'core/how_it_works.html', {'content_word_count': 850})


def editorial_policy(request):
    """Editorial/Content Policy page for trust and transparency."""
    return render(request, 'core/editorial_policy.html', {'content_word_count': 550})


def contact_us(request):
    """Contact Us page with contact form."""
    if request.method == 'POST':
        # Basic form validation
        name = request.POST.get('name', '').strip()
        email = request.POST.get('email', '').strip()
        message = request.POST.get('message', '').strip()
        
        errors = []
        if not name:
            errors.append('Name is required.')
        if not email:
            errors.append('Email is required.')
        elif '@' not in email:
            errors.append('Please enter a valid email address.')
        if not message:
            errors.append('Message is required.')
        elif len(message) < 10:
            errors.append('Message must be at least 10 characters long.')
        
        if errors:
            return render(request, 'core/contact_us.html', {
                'errors': errors,
                'form_data': {'name': name, 'email': email, 'message': message}
            })
        
        # TODO: Implement actual email sending or database storage
        # For now, just show success message
        from django.contrib import messages
        messages.success(request, 'Thank you for contacting us! We will get back to you soon.')
        return redirect('core:contact_us')
    
    return render(request, 'core/contact_us.html')
