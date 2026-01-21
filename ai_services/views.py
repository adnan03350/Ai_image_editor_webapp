"""
Views for AI services app.
"""
import logging
import json
from urllib.parse import quote, urlparse
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, parser_classes, renderer_classes
from rest_framework.response import Response
from rest_framework.renderers import JSONRenderer
from rest_framework.parsers import MultiPartParser, FormParser
from django.urls import reverse
from django.core.files.uploadedfile import InMemoryUploadedFile
from django.core.files.base import ContentFile
from PIL import Image
from io import BytesIO
from core.models import ProcessedImage
from core.serializers import ImageUploadSerializer, ProcessedImageSerializer
from core.permissions import can_use_method
from .tasks import process_image
from .utils import process_image_sync, check_celery_available

logger = logging.getLogger(__name__)


def _upload_and_process_internal(request, process_type_override=None, parameters_override=None):
    """Upload image and start processing. Internal helper function - not a view."""
    # Free mode: require login only when uploading/processing
    if not request.user or not request.user.is_authenticated:
        referer = request.META.get("HTTP_REFERER", "") or ""
        next_path = "/"
        try:
            parsed = urlparse(referer)
            # Keep only path+query (avoid embedding full origin in ?next=)
            next_path = parsed.path or "/"
            if parsed.query:
                next_path = f"{next_path}?{parsed.query}"
        except Exception:
            next_path = "/"
        return Response(
            {
                "error": "authentication_required",
                "message": "Please login or register to upload and process images.",
                "login_url": f"/auth/login/?next={quote(next_path)}",
                "register_url": f"/auth/register/?next={quote(next_path)}",
            },
            status=status.HTTP_401_UNAUTHORIZED,
        )

    # If process_type is provided, create a new data structure
    if process_type_override:
        # Create a dictionary with all request.data fields plus process_type
        data = {}
        # Copy all fields from request.data
        for key, value in request.data.items():
            # Handle mask file separately for object removal
            if key == 'mask' and hasattr(value, 'read'):
                data[key] = value
            else:
                data[key] = value
        data['process_type'] = process_type_override
        if parameters_override:
            data['parameters'] = json.dumps(parameters_override) if parameters_override else '{}'
        # Removed: remove_object method - mask and bbox handling disabled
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
        
        # Get process_type early for permission check and mask handling
        process_type = process_type_override
        if not process_type:
            # Try to get from serializer (may not be validated yet)
            if hasattr(serializer, 'initial_data') and 'process_type' in serializer.initial_data:
                process_type = serializer.initial_data['process_type']
            elif hasattr(serializer, 'validated_data') and 'process_type' in serializer.validated_data:
                process_type = serializer.validated_data['process_type']
        
        # Free mode: all methods are available (no plan/limits)
        
        # Prepare parameters
        params = serializer.validated_data.get('parameters', {})
        if isinstance(params, str):
            params = json.loads(params)
        elif params is None:
            params = {}
        
        # Handle mask and bbox for object removal
        # Note: mask file cannot be stored in JSONField, so we'll process it during service call
        if process_type == 'remove_object':
            # Handle bounding box if provided
            if 'bbox' in request.data and request.data['bbox']:
                try:
                    bbox_str = request.data['bbox']
                    bbox = json.loads(bbox_str) if isinstance(bbox_str, str) else bbox_str
                    params['bbox'] = bbox
                except Exception as e:
                    logger.warning(f"Failed to parse bbox: {e}")
            # Mask file will be passed separately to service during processing (stored in _mask_file)
        
        # Create ProcessedImage instance (user is required in free mode)
        user = request.user
        processed_image = ProcessedImage.objects.create(
            user=user,
            original_image=uploaded_file,
            process_type=serializer.validated_data['process_type'],
            parameters=params,
            status='pending'
        )
        logger.info(
            "Created ProcessedImage id=%s type=%s user=%s",
            processed_image.id,
            processed_image.process_type,
            processed_image.user_id,
        )
        
        # Store mask file temporarily for object removal (if provided)
        # Attach mask file to processed_image for access during async processing
        # Removed: remove_object mask handling
        if False and 'mask' in request.data:
            mask_file = request.data['mask']
            # Store as attribute (won't be saved to DB, but accessible during processing)
            processed_image._mask_file = mask_file
        
        # No subscription/usage tracking in free mode
        
        # Try to use Celery if available, otherwise process synchronously
        # Object removal with mask must be processed synchronously to handle mask file
        try:
            # Background removal is CPU-heavy and can appear "stuck" in Celery on small VPSes
            # (model load per worker / worker recycling). Run it synchronously for reliability/speed.
            if check_celery_available() and process_type not in ('remove_object', 'remove_background'):
                # Use Celery for async processing (except object removal which needs mask file)
                task = process_image.delay(processed_image.id)
                processed_image.task_id = task.id
                processed_image.save()
            else:
                # Process synchronously (required for object removal with mask, or if Celery unavailable)
                # Removed: remove_object synchronous processing
                if False:
                    logger.info("Processing object removal synchronously (mask file handling)")
                else:
                    logger.info("Celery not available, processing synchronously")
                process_image_sync(processed_image.id)
        except Exception as e:
            # If Celery fails, fallback to synchronous
            logger.warning(f"Celery task failed, falling back to sync: {e}")
            try:
                # Pass mask file if available
                mask_file = None  # Removed: remove_object mask handling
                process_image_sync(processed_image.id, mask_file=mask_file)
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
        payload = dict(response_serializer.data)
        # Provide explicit URLs so frontend doesn't guess endpoints
        status_url = request.build_absolute_uri(
            reverse('ai_services:get_process_status', kwargs={'image_id': processed_image.id})
        )
        # Auth-only status URLs (no token)
        payload.update(
            {
                'status_url': status_url,
                'result_url': request.build_absolute_uri(
                    reverse('core:result', kwargs={'image_id': processed_image.id})
                ),
            }
        )
        return Response(payload, status=status.HTTP_201_CREATED)
        
    except Exception as e:
        logger.error(f"Error uploading image: {e}")
        return Response(
            {'error': str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['POST'])
@permission_classes([])  # Allow anonymous; we return a clean 401 JSON on demand
@renderer_classes([JSONRenderer])  # Always return JSON (frontend polling relies on JSON)
@parser_classes([MultiPartParser, FormParser])
def upload_and_process(request):
    """Upload image and start processing. Public view endpoint."""
    return _upload_and_process_internal(request)


@api_view(['GET'])
@permission_classes([])  # Allow anonymous; return 401 JSON if needed
@renderer_classes([JSONRenderer])  # Always return JSON (frontend polling relies on JSON)
def get_process_status(request, image_id):
    """Get processing status of an image."""
    try:
        if not request.user or not request.user.is_authenticated:
            return Response(
                {
                    "error": "authentication_required",
                    "message": "Please login to view processing status.",
                    "login_url": "/auth/login/",
                },
                status=status.HTTP_401_UNAUTHORIZED,
            )

        processed_image = ProcessedImage.objects.get(pk=image_id)

        # Auth-only access in free mode
        if processed_image.user != request.user:
            return Response(
                {'error': 'Image not found', 'code': 'not_found'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        serializer = ProcessedImageSerializer(
            processed_image,
            context={'request': request}
        )
        payload = dict(serializer.data)
        # Always include status_url so frontend can keep polling the same URL
        status_url = request.build_absolute_uri(
            reverse('ai_services:get_process_status', kwargs={'image_id': processed_image.id})
        )
        payload['status_url'] = status_url
        payload['result_url'] = request.build_absolute_uri(
            reverse('core:result', kwargs={'image_id': processed_image.id})
        )
        return Response(payload)
        
    except ProcessedImage.DoesNotExist:
        return Response(
            {'error': 'Image not found', 'code': 'not_found'},
            status=status.HTTP_404_NOT_FOUND
        )
    except (ValueError, TypeError):
        return Response(
            {'error': 'Invalid image ID', 'code': 'invalid_id'},
            status=status.HTTP_400_BAD_REQUEST
        )


@api_view(['POST'])
@permission_classes([])  # Allow anonymous; we return a clean 401 JSON on demand
@parser_classes([MultiPartParser, FormParser])
def enhance_image(request):
    """Enhance image (alias for upload_and_process with enhance type)."""
    return upload_and_process(request, process_type_override='enhance')


@api_view(['POST'])
@permission_classes([])  # Allow anonymous; we return a clean 401 JSON on demand
@parser_classes([MultiPartParser, FormParser])
def super_resolution(request):
    """Super resolution processing."""
    return _upload_and_process_internal(request, process_type_override='super_resolution')


@api_view(['POST'])
@permission_classes([])  # Allow anonymous; we return a clean 401 JSON on demand
@parser_classes([MultiPartParser, FormParser])
def colorize(request):
    """Colorize black and white image."""
    return _upload_and_process_internal(request, process_type_override='colorize')


@api_view(['POST'])
@permission_classes([])  # Allow anonymous; we return a clean 401 JSON on demand
@parser_classes([MultiPartParser, FormParser])
def denoise(request):
    """Denoise image."""
    return _upload_and_process_internal(request, process_type_override='denoise')


@api_view(['POST'])
@permission_classes([])  # Allow anonymous; we return a clean 401 JSON on demand
@parser_classes([MultiPartParser, FormParser])
def sharpen(request):
    """Sharpen image."""
    return _upload_and_process_internal(request, process_type_override='sharpen')


@api_view(['POST'])
@permission_classes([])  # Allow anonymous; we return a clean 401 JSON on demand
@renderer_classes([JSONRenderer])  # Always return JSON (frontend relies on JSON)
@parser_classes([MultiPartParser, FormParser])
def remove_background(request):
    """Remove background from image."""
    try:
        return _upload_and_process_internal(request, process_type_override='remove_background')
    except Exception as e:
        logger.exception("remove_background failed")
        return Response(
            {"error": "remove_background_failed", "detail": str(e)},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )


@api_view(['POST'])
@permission_classes([])  # Allow anonymous; we return a clean 401 JSON on demand
@parser_classes([MultiPartParser, FormParser])
def enhance_face(request):
    """Enhance faces in image."""
    parameters = {}
    if 'face_enhance_strength' in request.data:
        parameters['face_enhance_strength'] = float(request.data['face_enhance_strength'])
    return _upload_and_process_internal(request, process_type_override='face_enhance', parameters_override=parameters)


@api_view(['POST'])
@permission_classes([])  # Allow anonymous; we return a clean 401 JSON on demand
@parser_classes([MultiPartParser, FormParser])
def colorize_restore(request):
    """
    Colorize and restore old black-and-white photo in one step.
    Free mode: available to all logged-in users.
    """
    return _upload_and_process_internal(request, process_type_override='colorize_restore')


@api_view(['POST'])
@permission_classes([])  # Allow anonymous; we return a clean 401 JSON on demand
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
@permission_classes([])  # Allow anonymous; we return a clean 401 JSON on demand
@parser_classes([MultiPartParser, FormParser])
def convert_format(request):
    """Convert image format."""
    parameters = {}
    if 'target_format' in request.data:
        parameters['target_format'] = request.data['target_format']
    if 'quality' in request.data:
        parameters['quality'] = int(request.data['quality'])
    return _upload_and_process_internal(request, process_type_override='convert', parameters_override=parameters)


