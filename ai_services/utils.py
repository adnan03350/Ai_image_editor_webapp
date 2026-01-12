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
    OldPhotoRestorationService,
    ColorizeAndRestoreService,
    CompressionService,
    FormatConversionService,
)

logger = logging.getLogger(__name__)


def process_image_sync(image_id):
    """Process an image synchronously (without Celery)."""
    try:
        processed_image = ProcessedImage.objects.get(id=image_id)
        processed_image.status = 'processing'
        processed_image.save()
        
        # Open original image
        original_img = Image.open(processed_image.original_image)
        
        # Select service based on process type
        service_map = {
            'super_resolution': SuperResolutionService,
            'colorize': ColorizationService,
            'denoise': DenoiseService,
            'sharpen': SharpenService,
            'remove_background': BackgroundRemovalService,
            'face_enhance': FaceEnhancementService,
            'photo_restoration': OldPhotoRestorationService,
            'colorize_restore': ColorizeAndRestoreService,
            'compress': CompressionService,
            'convert': FormatConversionService,
        }
        
        service_class = service_map.get(processed_image.process_type)
        if not service_class:
            raise ValueError(f"Unknown process type: {processed_image.process_type}")
        
        # Create service instance and process
        service = service_class()
        try:
            result_img = service.process(original_img, **processed_image.parameters)
            
            # Save processed image
            buffer = BytesIO()
            output_format = processed_image.parameters.get('output_format', 'PNG')
            target_format = processed_image.parameters.get('target_format', output_format)
            quality = processed_image.parameters.get('quality', 90)
            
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
            logger.error(f"Error processing image {image_id}: {e}")
            processed_image.status = 'failed'
            processed_image.error_message = str(e)
            processed_image.save()
            raise
        
        finally:
            # Cleanup service to free memory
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
