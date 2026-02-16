"""
Utility functions for AI image processing.
"""
import logging
from PIL import Image
from io import BytesIO
from django.core.files.base import ContentFile
from django.utils import timezone
from core.models import ProcessedImage
from .services import (
    SuperResolutionService,
    ColorizationService,
    DenoiseService,
    SharpenService,
    BackgroundRemovalService,
    FaceEnhancementService,
    ColorizeAndRestoreService,
    CompressionService,
    FormatConversionService,
)

logger = logging.getLogger(__name__)


def process_image_sync(image_id, mask_file=None):
    """Process an image synchronously (without Celery)."""
    try:
        processed_image = ProcessedImage.objects.get(id=image_id)
        processed_image.status = 'processing'
        processed_image.save()
        
        # Open original image
        original_img = Image.open(processed_image.original_image)
        
        # Attach mask file if provided (for object removal)
        # Removed: remove_object mask file handling
        if False and mask_file:
            processed_image._mask_file = mask_file
        
        # Select service based on process type
        service_map = {
            'super_resolution': SuperResolutionService,
            'colorize': ColorizationService,
            'denoise': DenoiseService,
            'sharpen': SharpenService,
            'remove_background': BackgroundRemovalService,
            'face_enhance': FaceEnhancementService,
            'colorize_restore': ColorizeAndRestoreService,
            'compress': CompressionService,
            'convert': FormatConversionService,
        }
        
        service_class = service_map.get(processed_image.process_type)
        if not service_class:
            raise ValueError(f"Unknown process type: {processed_image.process_type}")
        
        # Try to get cached service from model manager, otherwise create new
        # Note: colorize_restore uses file-path pipeline, not service.process()
        from .model_manager import get_cached_service
        cached_service = get_cached_service(processed_image.process_type)

        # Ensure parameters is a dict
        params = processed_image.parameters
        if isinstance(params, str):
            import json
            params = json.loads(params)
        elif params is None:
            params = {}
        elif not isinstance(params, dict):
            params = {}

        service = None
        # colorize_restore is file-path based - use special pipeline, not service
        if processed_image.process_type == "colorize_restore":
            from .colorize_and_restore import colorize_and_restore
            import os
            original_img.close()
            original_path = processed_image.original_image.path
            temp_path = None
            try:
                with Image.open(original_path) as img:
                    max_dim = max(img.size)
                    if max_dim > 2048:
                        scale = 2048 / max_dim
                        new_size = (int(img.size[0] * scale), int(img.size[1] * scale))
                        temp_path = original_path + ".optimized.jpg"
                        img.resize(new_size, Image.Resampling.LANCZOS).save(temp_path, quality=95)
                        process_path = temp_path
                    else:
                        process_path = original_path
                out_path = colorize_and_restore(process_path)
                if not out_path or not os.path.exists(out_path):
                    raise RuntimeError(f"colorize_and_restore returned invalid path: {out_path}")
                result_img = Image.open(out_path).copy()
            finally:
                if temp_path and os.path.exists(temp_path):
                    try:
                        os.unlink(temp_path)
                    except Exception:
                        pass
        else:
            # Only use cached service if it's a real service instance (not True/False)
            if cached_service and hasattr(cached_service, 'process'):
                service = cached_service
                logger.debug(f"Using cached service for {processed_image.process_type}")
            else:
                service = service_class()
                logger.debug(f"Created new service instance for {processed_image.process_type}")
            result_img = service.process(original_img, **params)

        try:
            # Save processed image
            buffer = BytesIO()
            output_format = params.get('output_format', 'PNG')
            target_format = params.get('target_format', output_format)
            quality = params.get('quality', 90)
            
            # Use target_format if available, otherwise output_format
            format_to_use = target_format.upper() if target_format else output_format.upper()
            
            if format_to_use == 'JPEG' or format_to_use == 'JPG':
                if result_img.mode == 'RGBA':
                    background = Image.new('RGB', result_img.size, (255, 255, 255))
                    background.paste(result_img, mask=result_img.split()[3])
                    result_img = background
                result_img.save(buffer, format='JPEG', quality=quality, optimize=True)
                filename = f'processed_{image_id}.jpg'
            elif format_to_use == 'WEBP' or format_to_use == 'WEBP_LOSSLESS':
                if format_to_use == 'WEBP_LOSSLESS':
                    result_img.save(buffer, format='WEBP', quality=100, method=6, optimize=True)
                else:
                    result_img.save(buffer, format='WEBP', quality=quality, method=6, optimize=True)
                filename = f'processed_{image_id}.webp'
            elif format_to_use == 'TIFF':
                result_img.save(buffer, format='TIFF', compression='tiff_lzw')
                filename = f'processed_{image_id}.tiff'
            elif format_to_use == 'BMP':
                if result_img.mode == 'RGBA':
                    background = Image.new('RGB', result_img.size, (255, 255, 255))
                    background.paste(result_img, mask=result_img.split()[3])
                    result_img = background
                result_img.save(buffer, format='BMP')
                filename = f'processed_{image_id}.bmp'
            else:  # PNG default
                result_img.save(buffer, format='PNG', optimize=True)
                filename = f'processed_{image_id}.png'
            
            buffer.seek(0)
            processed_image.processed_image.save(
                filename,
                ContentFile(buffer.read()),
                save=False
            )
            
            processed_image.status = 'completed'
            processed_image.completed_at = timezone.now()
            processed_image.save()
            
            logger.info(f"Successfully processed image {image_id} synchronously")
            return True
            
        except Exception as e:
            error_msg = str(e)
            logger.error(f"Error processing image {image_id}: {error_msg}")
            import traceback
            logger.error(traceback.format_exc())
            processed_image.status = 'failed'
            processed_image.error_message = error_msg
            processed_image.save()
            raise
        
        finally:
            # Cleanup service to free memory (only if we used one)
            if service is not None:
                del service
            
    except ProcessedImage.DoesNotExist:
        logger.error(f"ProcessedImage {image_id} not found")
        raise
    except Exception as e:
        logger.error(f"Failed to process image {image_id}: {e}")
        raise


def check_celery_available():
    """Check if Celery broker is available."""
    try:
        from celery import current_app
        broker = current_app.connection()
        broker.connect()
        broker.release()
        return True
    except Exception:
        return False
