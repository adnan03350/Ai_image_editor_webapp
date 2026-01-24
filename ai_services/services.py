"""
AI image processing services.
"""
# Import compatibility fix FIRST before any other imports that might use basicsr
from . import torchvision_compat  # noqa: F401

# Patch basicsr.data.degradations BEFORE any basicsr imports
import sys
import types
import numpy as np
try:
    from scipy import special
except ImportError:
    # Fallback if scipy is not available
    special = None

def _create_degradations_module():
    """Create a degradations module with required functions."""
    degradations_module = types.ModuleType('degradations')
    
    # Add circular_lowpass_kernel function if scipy is available
    if special is not None:
        def circular_lowpass_kernel(cutoff, kernel_size, pad_to=0):
            """2D sinc filter for image degradation simulation."""
            assert kernel_size % 2 == 1, 'Kernel size must be an odd number.'
            kernel = np.fromfunction(
                lambda x, y: cutoff * special.j1(cutoff * np.sqrt(
                    (x - (kernel_size - 1) / 2)**2 + (y - (kernel_size - 1) / 2)**2)) / (2 * np.pi * np.sqrt(
                        (x - (kernel_size - 1) / 2)**2 + (y - (kernel_size - 1) / 2)**2)), 
                [kernel_size, kernel_size])
            kernel[(kernel_size - 1) // 2, (kernel_size - 1) // 2] = cutoff**2 / (4 * np.pi)
            kernel = kernel / np.sum(kernel)
            if pad_to > kernel_size:
                pad_size = (pad_to - kernel_size) // 2
                kernel = np.pad(kernel, ((pad_size, pad_size), (pad_size, pad_size)))
            return kernel
        degradations_module.circular_lowpass_kernel = circular_lowpass_kernel
    
    return degradations_module

try:
    import basicsr.data
    if not hasattr(basicsr.data, 'degradations'):
        degradations_module = _create_degradations_module()
        basicsr.data.degradations = degradations_module
        sys.modules['basicsr.data.degradations'] = degradations_module
    else:
        # Add function to existing module if missing
        if not hasattr(basicsr.data.degradations, 'circular_lowpass_kernel') and special is not None:
            degradations_module = _create_degradations_module()
            basicsr.data.degradations.circular_lowpass_kernel = degradations_module.circular_lowpass_kernel
except (ImportError, AttributeError):
    # Create it in sys.modules even if basicsr.data doesn't exist yet
    degradations_module = _create_degradations_module()
    sys.modules['basicsr.data.degradations'] = degradations_module

import logging
import cv2
import numpy as np
from PIL import Image, ImageEnhance, ImageFilter
import torch
from django.conf import settings
from io import BytesIO
import os
import requests
from .base_service import BaseAIService

logger = logging.getLogger(__name__)


class SuperResolutionService(BaseAIService):
    """Service for image super-resolution using Real-ESRGAN."""
    
    # Shared model instance across all requests (loaded once, reused)
    _shared_model = None
    _model_lock = None
    
    def load_model(self):
        """Load Real-ESRGAN model (shared instance for performance)."""
        # Use shared model instance to avoid reloading on every request
        if SuperResolutionService._shared_model is not None:
            self.model = SuperResolutionService._shared_model
            self.model_loaded = True
            logger.debug("Using cached Real-ESRGAN model instance")
            return
        
        try:
            from realesrgan import RealESRGANer
            import threading
            
            # Thread-safe model loading
            if SuperResolutionService._model_lock is None:
                SuperResolutionService._model_lock = threading.Lock()
            
            with SuperResolutionService._model_lock:
                # Double-check after acquiring lock
                if SuperResolutionService._shared_model is not None:
                    self.model = SuperResolutionService._shared_model
                    self.model_loaded = True
                    return
                
                model_path = settings.AI_MODELS_DIR / 'RealESRGAN_x4plus.pth'
                
                # Ensure model directory exists
                settings.AI_MODELS_DIR.mkdir(parents=True, exist_ok=True)
                
                # Download model if it doesn't exist or if it's corrupted
                should_download = False
                if not model_path.exists():
                    should_download = True
                    logger.info("Real-ESRGAN model not found. Downloading...")
                else:
                    # Check if file is valid by trying to load it
                    try:
                        checkpoint = torch.load(str(model_path), map_location='cpu', weights_only=False)
                        if not isinstance(checkpoint, dict) or 'params' not in checkpoint and 'params_ema' not in checkpoint:
                            logger.warning("Model file appears corrupted, re-downloading...")
                            should_download = True
                    except Exception as e:
                        logger.warning(f"Model file appears corrupted ({e}), re-downloading...")
                        should_download = True
                
                if should_download:
                    model_url = "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth"
                    try:
                        response = requests.get(model_url, stream=True, timeout=300)
                        response.raise_for_status()
                        total_size = int(response.headers.get('content-length', 0))
                        downloaded_size = 0
                        with open(model_path, 'wb') as f:
                            for chunk in response.iter_content(chunk_size=8192):
                                f.write(chunk)
                                downloaded_size += len(chunk)
                                if total_size:
                                    progress = (downloaded_size / total_size) * 100
                                    if int(progress) % 10 == 0:
                                        logger.info(f"Downloaded {downloaded_size / (1024*1024):.1f}MB / {total_size / (1024*1024):.1f}MB ({progress:.1f}%)")
                        logger.info(f"Real-ESRGAN model downloaded to {model_path}")
                    except Exception as e:
                        logger.error(f"Failed to download Real-ESRGAN model: {e}")
                        raise
                
                # Initialize RealESRGANer
                # Manually build the model architecture to avoid the NoneType error
                # RealESRGAN_x4plus uses RRDBNet architecture
                from basicsr.archs.rrdbnet_arch import RRDBNet
                
                # Build the model architecture for RealESRGAN_x4plus
                # Parameters: num_in_ch=3, num_out_ch=3, num_feat=64, num_block=23, num_grow_ch=32, scale=4
                model = RRDBNet(
                    num_in_ch=3,
                    num_out_ch=3,
                    num_feat=64,
                    num_block=23,
                    num_grow_ch=32,
                    scale=4
                )
                
                # Patch basicsr.data.degradations is already done at module level
                # Just verify it exists before importing RealESRGANer
                if 'basicsr.data.degradations' not in sys.modules:
                    sys.modules['basicsr.data.degradations'] = types.ModuleType('degradations')
                    logger.info("Created basicsr.data.degradations in sys.modules during load_model")
                
                # Initialize RealESRGANer with the manually built model
                # Use tiling for CPU to reduce memory usage (tile=512 for CPU/VPS, 0 for GPU)
                tile_size = 0 if self.device.type == 'cuda' else 512
                shared_model = RealESRGANer(
                    scale=4,
                    model_path=str(model_path),
                    model=model,  # Use the manually built model architecture
                    tile=tile_size,  # Enable smaller tiling for CPU to reduce memory
                    tile_pad=10,
                    pre_pad=0,
                    half=self.device.type == 'cuda',
                    gpu_id=0 if self.device.type == 'cuda' else None,
                )
                
                # Cache the model instance
                SuperResolutionService._shared_model = shared_model
                self.model = shared_model
                self.model_loaded = True
                logger.info("Super-resolution service (Real-ESRGAN) loaded and cached successfully")
        except ImportError:
            logger.error("Real-ESRGAN package is required. Install with: pip install realesrgan basicsr")
            raise
        except Exception as e:
            logger.error(f"Failed to load Real-ESRGAN model: {e}")
            raise
    
    def process(self, image, **kwargs):
        """Process image for super-resolution with timeout protection."""
        self._ensure_model_loaded()
        
        # Add timeout protection (10 seconds max)
        import signal
        import threading
        
        result = [None]
        error = [None]
        
        def process_with_timeout():
            try:
                # Ensure basicsr.data.degradations exists
                if 'basicsr.data.degradations' not in sys.modules:
                    sys.modules['basicsr.data.degradations'] = types.ModuleType('degradations')
                
                if isinstance(image, Image.Image):
                    # CRITICAL: Limit input to 512px for 3-10 second processing
                    max_size = 512  # Reduced from 1024 for faster processing
                    image_resized, was_resized = self._resize_image_if_needed(image, max_size)
                    img_array = np.array(image_resized.convert('RGB'))
                else:
                    img_array = image if len(image.shape) == 3 else cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
                
                # Real-ESRGAN expects BGR format
                img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
                
                # Clear memory before processing
                import gc
                gc.collect()
                if self.device.type == 'cuda':
                    torch.cuda.empty_cache()
                
                # Process with Real-ESRGAN (use torch.no_grad for inference speed)
                with torch.no_grad():
                    output, _ = self.model.enhance(img_bgr, outscale=4)
                
                # Clear memory after processing
                del img_bgr, img_array
                gc.collect()
                if self.device.type == 'cuda':
                    torch.cuda.empty_cache()
                
                # Convert back to RGB
                output_rgb = cv2.cvtColor(output, cv2.COLOR_BGR2RGB)
                del output
                gc.collect()
                
                result[0] = Image.fromarray(output_rgb)
            except Exception as e:
                error[0] = e
        
        # Run processing in thread with timeout
        thread = threading.Thread(target=process_with_timeout)
        thread.daemon = True
        thread.start()
        thread.join(timeout=10.0)  # 10 second timeout
        
        if thread.is_alive():
            # Timeout exceeded
            logger.error("Super-resolution processing exceeded 10 second timeout")
            raise TimeoutError("Processing took too long. Please try again with a smaller image (max 512px).")
        
        if error[0]:
            logger.error(f"Super-resolution processing failed: {error[0]}")
            import traceback
            logger.error(traceback.format_exc())
            raise error[0]
        
        if result[0] is None:
            raise RuntimeError("Processing failed: No result returned")
        
        return result[0]


class ColorizationService(BaseAIService):
    """
    Service for image colorization.

    Uses ONLY the local models shipped under:
      /app/Colorizartion_&_Restoration/Colorizartion_&_Restoration/

    This is the same OpenCV DNN Caffe colorizer used by the combined Colorize & Restore pipeline.
    No runtime downloads.
    """
    
    # Shared colorizer function across all requests
    _shared_colorizer = None
    _colorizer_lock = None
    
    def __init__(self):
        super().__init__()
        self._colorize_func = None
    
    def load_model(self):
        """Load local OpenCV DNN colorizer (shared instance for performance)."""
        # Use shared colorizer to avoid reloading on every request
        if ColorizationService._shared_colorizer is not None:
            self._colorize_func = ColorizationService._shared_colorizer
            self.model_loaded = True
            logger.debug("Using cached colorizer instance")
            return
        
        try:
            import threading
            
            # Thread-safe model loading
            if ColorizationService._colorizer_lock is None:
                ColorizationService._colorizer_lock = threading.Lock()
            
            with ColorizationService._colorizer_lock:
                # Double-check after acquiring lock
                if ColorizationService._shared_colorizer is not None:
                    self._colorize_func = ColorizationService._shared_colorizer
                    self.model_loaded = True
                    return
                
                from .colorize_and_restore import get_colorizer_only
                ColorizationService._shared_colorizer = get_colorizer_only()
                self._colorize_func = ColorizationService._shared_colorizer
                self.model_loaded = True
                logger.info("Colorizer loaded and cached successfully")
        except Exception as e:
            logger.error(f"Failed to load colorizer: {e}")
            raise
    
    def process(self, image, **kwargs):
        """Process image for colorization with size limits for 3-10 second processing."""
        self._ensure_model_loaded()
        if self._colorize_func is None:
            raise RuntimeError("Local colorizer is not initialized")
        
        try:
            # Convert to PIL Image if needed
            if not isinstance(image, Image.Image):
                image = Image.fromarray(image)
            
            # CRITICAL: Resize large images for faster processing (max 1024px)
            image, _ = self._resize_image_if_needed(image, max_size=1024)
            
            # Ensure RGB format
            if image.mode == 'RGBA':
                background = Image.new('RGB', image.size, (255, 255, 255))
                background.paste(image, mask=image.split()[3])
                image = background
            elif image.mode == 'LA':
                rgb_img = Image.new('RGB', image.size, (255, 255, 255))
                rgb_img.paste(image.convert('L'), mask=image.split()[1])
                image = rgb_img
            elif image.mode != 'RGB':
                image = image.convert('RGB')
            
            # Check if image is grayscale
            img_array = np.array(image)
            if len(img_array.shape) == 3 and img_array.shape[2] == 3:
                channel_variance = np.var(img_array, axis=2)
                is_grayscale = channel_variance.mean() < 10
            else:
                is_grayscale = True
            
            if not is_grayscale:
                logger.info("Image appears to be already colored. Enhancing colors instead.")
                return self._enhance_colors(image)
            
            # Process with OpenCV DNN (fast, no GPU needed but uses optimized OpenCV)
            img_bgr = cv2.cvtColor(np.array(image.convert('RGB')), cv2.COLOR_RGB2BGR)
            colorized_bgr = self._colorize_func(img_bgr)
            if colorized_bgr is None:
                raise RuntimeError("Colorizer returned None")
            result = Image.fromarray(cv2.cvtColor(colorized_bgr, cv2.COLOR_BGR2RGB)).convert('RGB')
            
            if result is None:
                raise RuntimeError("Colorization failed.")
            
            return result
            
        except Exception as e:
            logger.error(f"Colorization processing failed: {e}")
            raise
    
    def _colorize_with_deoldify(self, image: Image.Image):
        """Colorize image using DeOldify GAN model with proper preprocessing/postprocessing."""
        if not self.deoldify_colorizer:
            return None
        
        try:
            # DeOldify's get_transformed_image expects a file path, not a PIL Image
            # So we need to save to a temporary file first
            import tempfile
            import os
            
            render_factor = 35 if self.deoldify_model_type == 'artistic' else 25
            
            # Save image to temporary file
            with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp_file:
                image.save(tmp_file.name, 'JPEG')
                tmp_path = tmp_file.name
            
            try:
                from pathlib import Path
                # DeOldify expects a Path object
                colorized = self.deoldify_colorizer.get_transformed_image(
                    Path(tmp_path),
                    render_factor=render_factor,
                    post_process=True,
                    watermarked=False
                )
                
                # get_transformed_image returns PIL Image
                if not isinstance(colorized, Image.Image):
                    colorized = Image.fromarray(np.array(colorized))
                
                # Ensure RGB mode
                return colorized.convert('RGB')
            finally:
                # Clean up temporary file
                if os.path.exists(tmp_path):
                    os.unlink(tmp_path)
            
        except Exception as e:
            logger.error(f"DeOldify GAN colorization error: {e}")
            import traceback
            logger.debug(traceback.format_exc())
            return None
    
    def _enhance_colors(self, image: Image.Image):
        """Enhance colors in an already-colored image."""
        img_array = np.array(image.convert('RGB'))
        hsv = cv2.cvtColor(img_array, cv2.COLOR_RGB2HSV).astype(np.float32)
        hsv[:, :, 1] = np.clip(hsv[:, :, 1] * 1.15, 0, 255)
        rgb_enhanced = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2RGB)
        return Image.fromarray(rgb_enhanced)


class DenoiseService(BaseAIService):
    """Service for image denoising."""
    
    def load_model(self):
        """No model needed for basic denoising."""
        self.model_loaded = True
    
    def process(self, image, **kwargs):
        """Process image for denoising with size limits."""
        self._ensure_model_loaded()
        try:
            if isinstance(image, Image.Image):
                # Resize large images for faster processing
                image, _ = self._resize_image_if_needed(image, max_size=1024)
                img_array = np.array(image.convert('RGB'))
            else:
                img_array = image if len(image.shape) == 3 else cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
            
            # Apply optimized denoising (reduced parameters for speed)
            denoised = cv2.fastNlMeansDenoisingColored(img_array, None, 7, 7, 5, 15)
            
            return Image.fromarray(denoised)
        except Exception as e:
            logger.error(f"Denoising processing failed: {e}")
            raise


class SharpenService(BaseAIService):
    """Service for image sharpening."""
    
    def load_model(self):
        """No model needed for sharpening."""
        self.model_loaded = True
    
    def process(self, image, **kwargs):
        """Process image for sharpening with size limits."""
        self._ensure_model_loaded()
        try:
            if isinstance(image, Image.Image):
                # Resize large images for faster processing
                image, _ = self._resize_image_if_needed(image, max_size=2048)
                img_array = np.array(image.convert('RGB'))
            else:
                img_array = image if len(image.shape) == 3 else cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
            
            # Create sharpening kernel
            kernel = np.array([[-1, -1, -1],
                              [-1,  9, -1],
                              [-1, -1, -1]])
            
            sharpened = cv2.filter2D(img_array, -1, kernel)
            sharpened = np.clip(sharpened, 0, 255).astype(np.uint8)
            
            return Image.fromarray(sharpened)
        except Exception as e:
            logger.error(f"Sharpening processing failed: {e}")
            raise


class BackgroundRemovalService(BaseAIService):
    """Service for background removal using U²-Net (rembg)."""
    
    # Shared session per process to avoid re-loading the ONNX model for every request
    _shared_session = None
    
    def load_model(self):
        """Load U²-Net model for background removal."""
        try:
            import os
            import rembg
            self.remove_func = rembg.remove

            # Persist rembg model downloads across container rebuilds (volume-mounted /app/ai_models).
            # rembg uses U2NET_HOME (default: ~/.u2net). We redirect it to our models volume.
            try:
                u2net_home = str(settings.AI_MODELS_DIR / "rembg_u2net")
                os.makedirs(u2net_home, exist_ok=True)
                os.environ.setdefault("U2NET_HOME", u2net_home)
            except Exception:
                pass
            
            # Prefer faster model on CPU; override via env if you want.
            # Examples: u2net (slower/better), u2netp (faster), isnet-general-use (often good)
            model_name = (os.getenv("REMBG_MODEL", "u2netp") or "u2netp").strip()
            if BackgroundRemovalService._shared_session is None:
                BackgroundRemovalService._shared_session = rembg.new_session(model_name)
                logger.info("Background removal session initialized (model=%s)", model_name)
            self.model_loaded = True
            logger.info("Background removal service (U²-Net) loaded successfully")
        except ImportError:
            logger.error("rembg package is required. Install with: pip install rembg onnxruntime")
            raise
        except Exception as e:
            logger.error(f"Failed to load background removal model: {e}")
            raise
    
    def process(self, image, **kwargs):
        """Process image for background removal with timeout protection."""
        self._ensure_model_loaded()
        
        # Add timeout protection (10 seconds max)
        import threading
        import os
        
        result = [None]
        error = [None]
        
        def process_with_timeout():
            try:
                # CRITICAL: Reduce max dimension to 768px for 3-10 second processing
                max_dim = int(os.getenv("REMBG_MAX_DIM", "768") or "768")

                if isinstance(image, Image.Image):
                    src = image.convert("RGBA")
                else:
                    src = Image.fromarray(image).convert("RGBA")

                orig_w, orig_h = src.size
                resized = src
                if max_dim and max(orig_w, orig_h) > max_dim:
                    scale = max_dim / float(max(orig_w, orig_h))
                    new_w = max(1, int(orig_w * scale))
                    new_h = max(1, int(orig_h * scale))
                    resized = src.resize((new_w, new_h), Image.Resampling.LANCZOS)

                img_bytes = BytesIO()
                resized.save(img_bytes, format="PNG")
                img_bytes.seek(0)

                session = BackgroundRemovalService._shared_session
                if session is None:
                    output_bytes = self.remove_func(img_bytes.read())
                else:
                    output_bytes = self.remove_func(
                        img_bytes.read(),
                        session=session,
                        alpha_matting=False,
                    )

                out = Image.open(BytesIO(output_bytes)).convert("RGBA")
                if out.size != (orig_w, orig_h):
                    out = out.resize((orig_w, orig_h), Image.Resampling.LANCZOS)
                result[0] = out
            except Exception as e:
                error[0] = e
        
        # Run processing in thread with timeout
        thread = threading.Thread(target=process_with_timeout)
        thread.daemon = True
        thread.start()
        thread.join(timeout=10.0)  # 10 second timeout
        
        if thread.is_alive():
            logger.error("Background removal processing exceeded 10 second timeout")
            raise TimeoutError("Processing took too long. Please try again with a smaller image (max 768px).")
        
        if error[0]:
            logger.error(f"Background removal processing failed: {error[0]}")
            raise error[0]
        
        if result[0] is None:
            raise RuntimeError("Processing failed: No result returned")
        
        return result[0]


class FaceEnhancementService(BaseAIService):
    """Service for face enhancement using GFPGAN."""
    
    # Shared model instance across all requests
    _shared_model = None
    _model_lock = None
    
    def load_model(self):
        """Load GFPGAN model (shared instance for performance)."""
        # Use shared model instance to avoid reloading on every request
        if FaceEnhancementService._shared_model is not None:
            self.model = FaceEnhancementService._shared_model
            self.model_loaded = True
            logger.debug("Using cached GFPGAN model instance")
            return
        
        try:
            from gfpgan import GFPGANer
            import threading
            
            # Thread-safe model loading
            if FaceEnhancementService._model_lock is None:
                FaceEnhancementService._model_lock = threading.Lock()
            
            with FaceEnhancementService._model_lock:
                # Double-check after acquiring lock
                if FaceEnhancementService._shared_model is not None:
                    self.model = FaceEnhancementService._shared_model
                    self.model_loaded = True
                    return
                
                model_path = settings.AI_MODELS_DIR / 'GFPGANv1.4.pth'
                settings.AI_MODELS_DIR.mkdir(parents=True, exist_ok=True)
                
                if not model_path.exists():
                    logger.info("GFPGAN model not found. Downloading...")
                    model_url = "https://github.com/TencentARC/GFPGAN/releases/download/v1.3.0/GFPGANv1.4.pth"
                    try:
                        response = requests.get(model_url, stream=True, timeout=300)
                        response.raise_for_status()
                        total_size = int(response.headers.get('content-length', 0))
                        downloaded_size = 0
                        with open(model_path, 'wb') as f:
                            for chunk in response.iter_content(chunk_size=8192):
                                f.write(chunk)
                                downloaded_size += len(chunk)
                                if total_size:
                                    progress = (downloaded_size / total_size) * 100
                                    if int(progress) % 10 == 0:
                                        logger.info(f"Downloaded {downloaded_size / (1024*1024):.1f}MB / {total_size / (1024*1024):.1f}MB ({progress:.1f}%)")
                        logger.info(f"GFPGAN model downloaded to {model_path}")
                    except Exception as e:
                        logger.error(f"Failed to download GFPGAN model: {e}")
                        raise
                
                shared_model = GFPGANer(
                    model_path=str(model_path),
                    upscale=1,
                    arch='clean',
                    channel_multiplier=2,
                    bg_upsampler=None,
                    device=str(self.device),
                )
                
                # Cache the model instance
                FaceEnhancementService._shared_model = shared_model
                self.model = shared_model
                self.model_loaded = True
                logger.info("Face enhancement service (GFPGAN) loaded and cached successfully")
        except ImportError:
            logger.error("GFPGAN package is required. Install with: pip install gfpgan")
            raise
        except Exception as e:
            logger.error(f"Failed to load GFPGAN model: {e}")
            raise
    
    def process(self, image, **kwargs):
        """Process image for face enhancement with timeout protection."""
        self._ensure_model_loaded()
        
        # Add timeout protection (10 seconds max)
        import threading
        
        result = [None]
        error = [None]
        
        def process_with_timeout():
            try:
                face_enhance_strength = kwargs.get('face_enhance_strength', 1.0)
                
                if isinstance(image, Image.Image):
                    # CRITICAL: Resize to max 512px for 3-10 second processing
                    image_resized, _ = self._resize_image_if_needed(image, max_size=512)
                    img_array = np.array(image_resized.convert('RGB'))
                else:
                    img_array = image if len(image.shape) == 3 else cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
                
                h, w = img_array.shape[:2]
                
                # Apply GFPGAN face enhancement with torch.no_grad for speed
                import gc
                gc.collect()
                if self.device.type == 'cuda':
                    torch.cuda.empty_cache()
                
                with torch.no_grad():
                    _, _, enhanced = self.model.enhance(
                        img_array,
                        has_aligned=False,
                        only_center_face=False,
                        paste_back=True
                    )
                
                gc.collect()
                if self.device.type == 'cuda':
                    torch.cuda.empty_cache()
                
                result[0] = Image.fromarray(enhanced)
            except Exception as e:
                error[0] = e
        
        # Run processing in thread with timeout
        thread = threading.Thread(target=process_with_timeout)
        thread.daemon = True
        thread.start()
        thread.join(timeout=10.0)  # 10 second timeout
        
        if thread.is_alive():
            logger.error("Face enhancement processing exceeded 10 second timeout")
            raise TimeoutError("Processing took too long. Please try again with a smaller image (max 512px).")
        
        if error[0]:
            logger.error(f"Face enhancement processing failed: {error[0]}")
            raise error[0]
        
        if result[0] is None:
            raise RuntimeError("Processing failed: No result returned")
        
        return result[0]


# Removed: OldPhotoRestorationService - no longer needed (replaced by ColorizeAndRestoreService)


class CompressionService(BaseAIService):
    """Service for image compression."""
    
    def load_model(self):
        """No model needed for compression."""
        self.model_loaded = True
    
    def process(self, image, **kwargs):
        """Process image for compression."""
        self._ensure_model_loaded()
        try:
            target_size_kb = kwargs.get('target_size_kb', None)
            quality = kwargs.get('quality', 85)
            
            if isinstance(image, Image.Image):
                output = BytesIO()
                
                if target_size_kb:
                    # Try to achieve target size
                    quality_range = [quality, 70, 60, 50, 40, 30, 20]
                    for q in quality_range:
                        output.seek(0)
                        output.truncate(0)
                        image.save(output, format='JPEG', quality=q, optimize=True)
                        size_kb = len(output.getvalue()) / 1024
                        if size_kb <= target_size_kb:
                            break
                    output.seek(0)
                    return Image.open(output)
                else:
                    # Use quality parameter
                    image.save(output, format='JPEG', quality=quality, optimize=True)
                    output.seek(0)
                    return Image.open(output)
            else:
                pil_image = Image.fromarray(image)
                output = BytesIO()
                pil_image.save(output, format='JPEG', quality=quality, optimize=True)
                output.seek(0)
                return Image.open(output)
        except Exception as e:
            logger.error(f"Compression processing failed: {e}")
            raise


class ColorizeAndRestoreService(BaseAIService):
    """
    Service that combines colorization and photo restoration in ONE pipeline.
    Uses ONLY local trained models from Colorizartion_&_Restoration directory.
    NO external APIs, NO placeholders, NO fake processing.
    """
    
    def __init__(self):
        super().__init__()
        self.colorize_restore_func = None
    
    def load_model(self):
        """Load colorization and restoration models from local directory."""
        try:
            from .colorize_and_restore import colorize_and_restore
            self.colorize_restore_func = colorize_and_restore
            self.model_loaded = True
            logger.info("Colorize and Restore service loaded successfully")
        except ImportError as e:
            logger.error(f"Failed to import colorize_and_restore: {e}")
            logger.error("Make sure the Colorizartion_&_Restoration directory exists in the project root")
            raise
        except Exception as e:
            logger.error(f"Failed to load Colorize and Restore service: {e}")
            raise
    
    def process(self, image, **kwargs):
        """
        Single pipeline: Colorize AND Restore image in one pass.
        
        Pipeline:
        1. Remove scratches and damage (EraseScratches)
        2. Colorize image (OpenCV DNN Caffe model)
        3. Enhance faces (CodeFormer)
        
        Uses ONLY local trained models from Colorizartion_&_Restoration directory.
        """
        self._ensure_model_loaded()

        try:
            # Validate and convert input
            if not isinstance(image, Image.Image):
                image = Image.fromarray(image)
            
            if image.mode != 'RGB':
                image = image.convert('RGB')

            if not self.colorize_restore_func:
                raise RuntimeError("Colorize and Restore function not initialized. Models may not have loaded correctly.")

            logger.info("=" * 60)
            logger.info("ColorizeAndRestoreService: Starting single pipeline...")
            logger.info(f"Input: size={image.size}, mode={image.mode}")
            logger.info("=" * 60)

            raise RuntimeError(
                "ColorizeAndRestoreService is file-path based. "
                "It must be executed via tasks using ProcessedImage.original_image.path."
            )
            
            # Validate result
            if result is None:
                raise RuntimeError("Processing returned None")
            
            if not isinstance(result, Image.Image):
                raise RuntimeError(f"Processing returned invalid type: {type(result)}")
            
            if result.mode != 'RGB':
                result = result.convert('RGB')
            
            # Verify result is different from input
            if result is image:
                logger.error("ERROR: Result is the same object as input!")
                raise RuntimeError("Processing returned the same image object")
            
            if result.size == image.size and hasattr(result, 'tobytes') and hasattr(image, 'tobytes'):
                if result.tobytes() == image.tobytes():
                    logger.error("ERROR: Result is identical to input!")
                    raise RuntimeError("Processing returned identical image - no changes were made")

            logger.info("=" * 60)
            logger.info("Colorize & Restore completed successfully!")
            logger.info(f"Output: size={result.size}, mode={result.mode}")
            logger.info("=" * 60)

            return result
            
        except RuntimeError:
            # Re-raise RuntimeErrors as-is (they already have good messages)
            raise
        except Exception as e:
            logger.error("=" * 60)
            logger.error(f"Colorize and Restore processing failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            logger.error("=" * 60)
            raise RuntimeError(f"Colorize and Restore failed: {e}") from e


class FormatConversionService(BaseAIService):
    """Service for image format conversion."""
    
    def load_model(self):
        """No model needed for format conversion."""
        self.model_loaded = True
    
    def process(self, image, **kwargs):
        """Process image for format conversion."""
        self._ensure_model_loaded()
        try:
            target_format = kwargs.get('target_format', 'PNG').upper()
            quality = kwargs.get('quality', 95)
            
            if isinstance(image, Image.Image):
                output = BytesIO()
                
                if target_format == 'JPEG' or target_format == 'JPG':
                    # Convert RGBA to RGB for JPEG
                    if image.mode == 'RGBA':
                        background = Image.new('RGB', image.size, (255, 255, 255))
                        background.paste(image, mask=image.split()[3])
                        image = background
                    image.save(output, format='JPEG', quality=quality, optimize=True)
                elif target_format == 'WEBP':
                    image.save(output, format='WEBP', quality=quality, method=6)
                elif target_format == 'WEBP_LOSSLESS':
                    image.save(output, format='WEBP', lossless=True, method=6)
                elif target_format == 'PNG':
                    image.save(output, format='PNG', optimize=True)
                elif target_format == 'TIFF':
                    image.save(output, format='TIFF', compression='lzw')
                elif target_format == 'BMP':
                    if image.mode == 'RGBA':
                        background = Image.new('RGB', image.size, (255, 255, 255))
                        background.paste(image, mask=image.split()[3])
                        image = background
                    image.save(output, format='BMP')
                else:
                    raise ValueError(f"Unsupported format: {target_format}")
                
                output.seek(0)
                return Image.open(output)
            else:
                pil_image = Image.fromarray(image)
                output = BytesIO()
                pil_image.save(output, format=target_format, quality=quality)
                output.seek(0)
                return Image.open(output)
        except Exception as e:
            logger.error(f"Format conversion processing failed: {e}")
            raise


# Removed: PencilSketchService and ObjectRemovalService classes - methods disabled
