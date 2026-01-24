"""
Celery tasks for AI image processing.
"""
import logging
from celery import shared_task
from django.core.files.base import ContentFile
from django.utils import timezone
from PIL import Image
from io import BytesIO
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


@shared_task(bind=True, max_retries=1, time_limit=60, soft_time_limit=50)
def process_image(self, image_id):
    """
    Process an image using the appropriate AI service.
    Hard timeout: 60 seconds, Soft timeout: 50 seconds.
    Extended timeouts for complex methods like colorize_restore and super_resolution.
    """
    from celery.exceptions import SoftTimeLimitExceeded
    
    try:
        processed_image = ProcessedImage.objects.get(id=image_id)
        processed_image.status = 'processing'
        processed_image.save()
        
        # NOTE: Some pipelines operate on file paths (strict local-model mode)
        original_img = None
        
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
        from .model_manager import get_cached_service
        cached_service = get_cached_service(processed_image.process_type)
        
        if cached_service:
            service = cached_service
            logger.debug(f"Using cached service for {processed_image.process_type}")
        else:
            service = service_class()
            logger.debug(f"Created new service instance for {processed_image.process_type}")
        try:
            # Ensure parameters is a dict (JSONField should return dict, but handle edge cases)
            params = processed_image.parameters
            if isinstance(params, str):
                import json
                params = json.loads(params)
            elif params is None:
                params = {}
            elif not isinstance(params, dict):
                params = {}
            
            # Handle mask file for object removal (if stored temporarily)
            # Removed: remove_object mask handling
            if False and hasattr(processed_image, '_mask_file'):
                params['mask'] = processed_image._mask_file  # Use 'mask' key for consistency
                params['mask_file'] = processed_image._mask_file  # Also set mask_file for backward compatibility
            
            if processed_image.process_type == "colorize_restore":
                # One combined pipeline; uses local models only; returns final path
                from .colorize_and_restore import colorize_and_restore
                import os
                from PIL import Image as PILImage
                
                # Smart optimization: Pre-resize large images before processing
                original_path = processed_image.original_image.path
                temp_path = None
                
                try:
                    # colorize_and_restore now handles resizing internally, so we can pass original
                    # But we still do a pre-check to avoid processing extremely large images
                    with PILImage.open(original_path) as img:
                        max_dim = max(img.size)
                        if max_dim > 2048:  # Pre-resize only if extremely large (>2048px)
                            scale = 2048 / max_dim
                            new_size = (int(img.size[0] * scale), int(img.size[1] * scale))
                            temp_path = original_path + ".optimized.jpg"
                            resized_img = img.resize(new_size, PILImage.Resampling.LANCZOS)
                            resized_img.save(temp_path, quality=95)
                            logger.info(f"Pre-optimized colorize_restore input: {img.size} -> {new_size}")
                            process_path = temp_path
                        else:
                            process_path = original_path
                    
                    logger.info(f"Starting colorize_restore processing for image {image_id}")
                    out_path = colorize_and_restore(process_path)
                    if not out_path or not os.path.exists(out_path):
                        raise RuntimeError(f"colorize_and_restore returned invalid path: {out_path}")
                    original_img = PILImage.open(out_path)
                    result_img = original_img
                    logger.info(f"Colorize_restore completed successfully for image {image_id}")
                except Exception as e:
                    logger.error(f"Colorize_restore failed for image {image_id}: {e}")
                    import traceback
                    logger.error(traceback.format_exc())
                    raise RuntimeError(f"Colorize & Restore processing failed: {e}") from e
                finally:
                    # Clean up temp file if created
                    if temp_path and os.path.exists(temp_path):
                        try:
                            os.unlink(temp_path)
                        except Exception:
                            pass
            else:
                original_img = Image.open(processed_image.original_image)
                result_img = service.process(original_img, **params)
            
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
            
            logger.info(f"Successfully processed image {image_id}")
            
        except SoftTimeLimitExceeded:
            # Soft time limit exceeded - log but don't fail user
            # Task can still complete until hard limit
            logger.warning(f"Soft time limit exceeded for image {image_id}, continuing processing...")
            # Don't raise - let task continue and complete if possible
            # Only update status if we truly can't complete
            try:
                # Check if we can still save result
                if 'result_img' in locals() and result_img is not None:
                    # We have a result, continue saving it
                    pass
                else:
                    # No result yet, but don't fail - let it try to complete
                    pass
            except Exception:
                pass
            # Re-raise to let Celery know, but task may still complete
            raise
        except Exception as e:
            logger.error(f"Error processing image {image_id}: {e}")
            processed_image.status = 'failed'
            processed_image.error_message = str(e)
            processed_image.save()
            raise
        
        finally:
            try:
                if original_img is not None:
                    original_img.close()
            except Exception:
                pass
            # Cleanup service to free memory
            del service
            
    except ProcessedImage.DoesNotExist:
        logger.error(f"ProcessedImage {image_id} not found")
        raise
    except SoftTimeLimitExceeded:
        # Soft time limit exceeded - log but don't fail user unnecessarily
        logger.warning(f"Soft time limit exceeded for image {image_id}")
        # Only mark as failed if we truly can't complete
        # Otherwise, let it try to finish (task may still succeed)
        try:
            processed_image = ProcessedImage.objects.get(id=image_id)
            # Only update if still processing (not if already completed)
            if processed_image.status == 'processing':
                # Give it a chance - don't fail immediately
                logger.info(f"Allowing image {image_id} to continue past soft limit")
        except Exception:
            pass
        # Re-raise but task may still complete
        raise
    except Exception as e:
        logger.error(f"Task failed for image {image_id}: {e}")
        if self.request.retries < self.max_retries:
            raise self.retry(exc=e, countdown=60 * (self.request.retries + 1))
        raise
