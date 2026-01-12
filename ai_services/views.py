"""
Views for AI services app.
"""
import logging
import json
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, parser_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.parsers import MultiPartParser, FormParser
from django.core.files.uploadedfile import InMemoryUploadedFile
from django.core.files.base import ContentFile
from PIL import Image
from io import BytesIO
from core.models import ProcessedImage
from core.serializers import ImageUploadSerializer, ProcessedImageSerializer
from .tasks import process_image
from .utils import process_image_sync, check_celery_available
from payments.utils import increment_usage
from payments.models import Subscription

logger = logging.getLogger(__name__)


def _upload_and_process_internal(request, process_type_override=None, parameters_override=None):
    """Upload image and start processing. Internal helper function - not a view."""
    # If process_type is provided, create a new data structure
    if process_type_override:
        # Create a dictionary with all request.data fields plus process_type
        data = {}
        # Copy all fields from request.data
        for key, value in request.data.items():
            data[key] = value
        data['process_type'] = process_type_override
        if parameters_override:
            data['parameters'] = json.dumps(parameters_override) if parameters_override else '{}'
        serializer = ImageUploadSerializer(data=data)
    else:
        serializer = ImageUploadSerializer(data=request.data)
    
    if not serializer.is_valid():
        logger.error(f"Serializer errors: {serializer.errors}")
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    try:
        # Validate image size (max 50MB)
        uploaded_file = serializer.validated_data['image']
        if uploaded_file.size > 50 * 1024 * 1024:  # 50MB
            return Response(
                {'error': 'Image size exceeds 50MB limit'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Validate image format
        try:
            img = Image.open(uploaded_file)
            img.verify()
            uploaded_file.seek(0)  # Reset file pointer
        except Exception as e:
            return Response(
                {'error': 'Invalid image format'},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        # Check subscription limits for authenticated users
        if request.user.is_authenticated:
            try:
                subscription = request.user.subscription
                subscription.reset_monthly_usage()
                
                if not subscription.can_process_image():
                    return Response(
                        {
                            'error': 'Monthly limit reached',
                            'message': 'You have reached your monthly image processing limit. Please upgrade your plan or wait until next month.',
                            'upgrade_url': '/payments/pricing/'
                        },
                        status=status.HTTP_403_FORBIDDEN
                    )
            except Subscription.DoesNotExist:
                # Free tier - check if they've used 5 images
                # Create a free subscription for tracking
                subscription = Subscription.objects.create(
                    user=request.user,
                    status='active'
                )
                subscription.reset_monthly_usage()
                
                if not subscription.can_process_image():
                    return Response(
                        {
                            'error': 'Monthly limit reached',
                            'message': 'You have reached your free tier limit (5 images/month). Please upgrade for unlimited processing.',
                            'upgrade_url': '/payments/pricing/'
                        },
                        status=status.HTTP_403_FORBIDDEN
                    )
        
        # Create ProcessedImage instance (user is optional)
        user = request.user if request.user.is_authenticated else None
        processed_image = ProcessedImage.objects.create(
            user=user,
            original_image=uploaded_file,
            process_type=serializer.validated_data['process_type'],
            parameters=serializer.validated_data.get('parameters', {}),
            status='pending'
        )
        
        # Store image ID in session for anonymous users
        if not request.user.is_authenticated:
            if 'processed_images' not in request.session:
                request.session['processed_images'] = []
            request.session['processed_images'].append(processed_image.id)
            request.session.save()
        
        # Increment usage counter (before processing starts)
        if request.user.is_authenticated:
            increment_usage(request.user)
        
        # Try to use Celery if available, otherwise process synchronously
        try:
            if check_celery_available():
                # Use Celery for async processing
                task = process_image.delay(processed_image.id)
                processed_image.task_id = task.id
                processed_image.save()
            else:
                # Fallback to synchronous processing
                logger.info("Celery not available, processing synchronously")
                process_image_sync(processed_image.id)
        except Exception as e:
            # If Celery fails, fallback to synchronous
            logger.warning(f"Celery task failed, falling back to sync: {e}")
            try:
                process_image_sync(processed_image.id)
            except Exception as sync_error:
                logger.error(f"Synchronous processing also failed: {sync_error}")
                processed_image.status = 'failed'
                processed_image.error_message = str(sync_error)
                processed_image.save()
        
        # Return response
        response_serializer = ProcessedImageSerializer(
            processed_image,
            context={'request': request}
        )
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        logger.error(f"Error uploading image: {e}")
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([])  # Allow anonymous access
@parser_classes([MultiPartParser, FormParser])
def upload_and_process(request):
    """Upload image and start processing. Public view endpoint."""
    return _upload_and_process_internal(request)


@api_view(['GET'])
@permission_classes([])  # Allow anonymous access
def get_process_status(request, image_id):
    """Get processing status of an image."""
    try:
        processed_image = ProcessedImage.objects.get(pk=image_id)
        
        # Check if user has access (authenticated users see their own, anonymous users see session images)
        if request.user.is_authenticated:
            if processed_image.user != request.user:
                return Response(
                    {'error': 'Image not found'},
                    status=status.HTTP_404_NOT_FOUND
                )
        else:
            # Anonymous users can only access images in their session
            session_images = request.session.get('processed_images', [])
            if processed_image.id not in session_images:
                return Response(
                    {'error': 'Image not found'},
                    status=status.HTTP_404_NOT_FOUND
                )
        
        serializer = ProcessedImageSerializer(
            processed_image,
            context={'request': request}
        )
        return Response(serializer.data)
        
    except ProcessedImage.DoesNotExist:
        return Response(
            {'error': 'Image not found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except (ValueError, TypeError):
        return Response(
            {'error': 'Invalid image ID'},
            status=status.HTTP_400_BAD_REQUEST
        )


@api_view(['POST'])
@permission_classes([])  # Allow anonymous access
@parser_classes([MultiPartParser, FormParser])
def enhance_image(request):
    """Enhance image (alias for upload_and_process with enhance type)."""
    return upload_and_process(request, process_type_override='enhance')


@api_view(['POST'])
@permission_classes([])  # Allow anonymous access
@parser_classes([MultiPartParser, FormParser])
def super_resolution(request):
    """Super resolution processing."""
    return _upload_and_process_internal(request, process_type_override='super_resolution')


@api_view(['POST'])
@permission_classes([])  # Allow anonymous access
@parser_classes([MultiPartParser, FormParser])
def colorize(request):
    """Colorize black and white image."""
    return _upload_and_process_internal(request, process_type_override='colorize')


@api_view(['POST'])
@permission_classes([])  # Allow anonymous access
@parser_classes([MultiPartParser, FormParser])
def denoise(request):
    """Denoise image."""
    return _upload_and_process_internal(request, process_type_override='denoise')


@api_view(['POST'])
@permission_classes([])  # Allow anonymous access
@parser_classes([MultiPartParser, FormParser])
def sharpen(request):
    """Sharpen image."""
    return _upload_and_process_internal(request, process_type_override='sharpen')


@api_view(['POST'])
@permission_classes([])  # Allow anonymous access
@parser_classes([MultiPartParser, FormParser])
def remove_background(request):
    """Remove background from image."""
    return _upload_and_process_internal(request, process_type_override='remove_background')


@api_view(['POST'])
@permission_classes([])  # Allow anonymous access
@parser_classes([MultiPartParser, FormParser])
def enhance_face(request):
    """Enhance faces in image."""
    parameters = {}
    if 'face_enhance_strength' in request.data:
        parameters['face_enhance_strength'] = float(request.data['face_enhance_strength'])
    return _upload_and_process_internal(request, process_type_override='face_enhance', parameters_override=parameters)


@api_view(['POST'])
@permission_classes([])  # Allow anonymous access
@parser_classes([MultiPartParser, FormParser])
def restore_photo(request):
    """Restore old photo with scratch removal and face enhancement."""
    return _upload_and_process_internal(request, process_type_override='photo_restoration')


@api_view(['POST'])
@permission_classes([])  # Allow anonymous access
@parser_classes([MultiPartParser, FormParser])
def colorize_restore(request):
    """Colorize and restore old black-and-white photo in one step."""
    return _upload_and_process_internal(request, process_type_override='colorize_restore')


@api_view(['POST'])
@permission_classes([])  # Allow anonymous access
@parser_classes([MultiPartParser, FormParser])
def compress(request):
    """Compress image."""
    parameters = {}
    if 'quality' in request.data:
        parameters['quality'] = int(request.data['quality'])
    if 'target_size_kb' in request.data:
        parameters['target_size_kb'] = float(request.data['target_size_kb'])
    return _upload_and_process_internal(request, process_type_override='compress', parameters_override=parameters)


@api_view(['POST'])
@permission_classes([])  # Allow anonymous access
@parser_classes([MultiPartParser, FormParser])
def convert_format(request):
    """Convert image format."""
    parameters = {}
    if 'target_format' in request.data:
        parameters['target_format'] = request.data['target_format']
    if 'quality' in request.data:
        parameters['quality'] = int(request.data['quality'])
    return _upload_and_process_internal(request, process_type_override='convert', parameters_override=parameters)
