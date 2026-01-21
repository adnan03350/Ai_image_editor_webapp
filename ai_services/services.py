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
    
    def load_model(self):
        """Load Real-ESRGAN model."""
        try:
            from realesrgan import RealESRGANer
            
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
            self.model = RealESRGANer(
                scale=4,
                model_path=str(model_path),
                model=model,  # Use the manually built model architecture
                tile=tile_size,  # Enable smaller tiling for CPU to reduce memory
                tile_pad=10,
                pre_pad=0,
                half=self.device.type == 'cuda',
                gpu_id=0 if self.device.type == 'cuda' else None,
            )
            self.model_loaded = True
            logger.info("Super-resolution service (Real-ESRGAN) loaded successfully")
        except ImportError:
            logger.error("Real-ESRGAN package is required. Install with: pip install realesrgan basicsr")
            raise
        except Exception as e:
            logger.error(f"Failed to load Real-ESRGAN model: {e}")
            raise
    
    def process(self, image, **kwargs):
        """Process image for super-resolution."""
        self._ensure_model_loaded()
        try:
            # Ensure basicsr.data.degradations exists (should already be patched at module level)
            if 'basicsr.data.degradations' not in sys.modules:
                sys.modules['basicsr.data.degradations'] = types.ModuleType('degradations')
                logger.warning("Had to create basicsr.data.degradations in process() - should have been created earlier")
            
            if isinstance(image, Image.Image):
                # Limit input image size to prevent memory issues (max 2048px on longest side)
                # VPS has more memory, so we can handle larger images
                max_size = 2048
                if max(image.size) > max_size:
                    ratio = max_size / max(image.size)
                    new_size = (int(image.size[0] * ratio), int(image.size[1] * ratio))
                    logger.info(f"Resizing large image from {image.size} to {new_size} to reduce memory usage")
                    image = image.resize(new_size, Image.Resampling.LANCZOS)
                
                img_array = np.array(image.convert('RGB'))
            else:
                img_array = image if len(image.shape) == 3 else cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
            
            # Real-ESRGAN expects BGR format
            img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
            
            # Clear memory before processing
            import gc
            gc.collect()
            if self.device.type == 'cuda':
                torch.cuda.empty_cache()
            
            # Process with Real-ESRGAN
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
            
            return Image.fromarray(output_rgb)
        except Exception as e:
            logger.error(f"Super-resolution processing failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            # Cleanup on error
            import gc
            gc.collect()
            if self.device.type == 'cuda':
                torch.cuda.empty_cache()
            raise


class ColorizationService(BaseAIService):
    """
    Service for image colorization.

    Preferred: DeOldify (GAN-based) if available.
    Fallback: OpenCV DNN (Caffe) colorization model, auto-downloaded on first use.
    """
    
    def __init__(self):
        super().__init__()
        self.deoldify_colorizer = None
        self.deoldify_model_type = None
        self._opencv_net = None
    
    def load_model(self):
        """Load DeOldify GAN-based colorization model."""
        if not self.model_loaded:
            try:
                from .deoldify_wrapper import try_load_deoldify
                self.deoldify_colorizer, self.deoldify_model_type = try_load_deoldify()
                if self.deoldify_colorizer:
                    logger.info(f"DeOldify {self.deoldify_model_type} GAN model loaded successfully")
                else:
                    logger.warning("DeOldify not available. For realistic colorization, clone DeOldify repository. See DEOLDIFY_SETUP.md")
            except Exception as e:
                logger.warning(f"DeOldify not available: {e}")
                self.deoldify_colorizer = None
                self.deoldify_model_type = None
            self.model_loaded = True
    
    def process(self, image, **kwargs):
        """Process image for colorization (DeOldify if available, otherwise OpenCV DNN fallback)."""
        self._ensure_model_loaded()
        
        try:
            # Convert to PIL Image if needed
            if not isinstance(image, Image.Image):
                image = Image.fromarray(image)
            
            # Ensure RGB format (DeOldify expects RGB PIL Image)
            if image.mode == 'RGBA':
                # Convert RGBA to RGB with white background
                background = Image.new('RGB', image.size, (255, 255, 255))
                background.paste(image, mask=image.split()[3])
                image = background
            elif image.mode == 'LA':
                # Convert LA to RGB
                rgb_img = Image.new('RGB', image.size, (255, 255, 255))
                rgb_img.paste(image.convert('L'), mask=image.split()[1])
                image = rgb_img
            elif image.mode != 'RGB':
                image = image.convert('RGB')
            
            # Check if image is grayscale (all RGB channels are nearly identical)
            img_array = np.array(image)
            if len(img_array.shape) == 3 and img_array.shape[2] == 3:
                # Calculate variance across color channels
                channel_variance = np.var(img_array, axis=2)
                is_grayscale = channel_variance.mean() < 10  # Threshold for grayscale detection
            else:
                is_grayscale = True
            
            if not is_grayscale:
                logger.info("Image appears to be already colored. Enhancing colors instead.")
                # For already-colored images, just return enhanced version
                return self._enhance_colors(image)
            
            # Colorize (DeOldify preferred; fallback to OpenCV DNN if DeOldify isn't available)
            if self.deoldify_colorizer:
                result = self._colorize_with_deoldify(image)
            else:
                logger.info("DeOldify not available; using OpenCV DNN colorization fallback.")
                result = self._colorize_with_opencv_dnn(image)
            
            if result is None:
                raise RuntimeError("Colorization failed. Please try again with a different image.")
            
            return result
            
        except Exception as e:
            logger.error(f"Colorization processing failed: {e}")
            raise

    def _ensure_opencv_dnn_loaded(self):
        """Load OpenCV DNN colorization model and set required layer blobs."""
        if self._opencv_net is not None:
            return

        # Prefer local model assets shipped with the project (if present),
        # otherwise download into AI_MODELS_DIR on first use.
        assets_dir = settings.AI_MODELS_DIR / "opencv_colorization"
        assets_dir.mkdir(parents=True, exist_ok=True)

        # Some deployments include these assets under the Colorizartion_&_Restoration weights folder.
        local_candidates = [
            getattr(settings, "BASE_DIR", None) / "Colorizartion_&_Restoration" / "Colorizartion_&_Restoration" / "weights" / "caffe_v2"
            if getattr(settings, "BASE_DIR", None) else None,
            getattr(settings, "BASE_DIR", None) / "Colorizartion_&_Restoration" / "weights" / "caffe_v2"
            if getattr(settings, "BASE_DIR", None) else None,
        ]
        local_candidates = [p for p in local_candidates if p is not None]

        def _pick_or_download(filename: str, urls: list[str]):
            for cand in local_candidates:
                try:
                    p = cand / filename
                    if p.exists():
                        logger.info("Using local colorization asset: %s", p)
                        return p
                except Exception:
                    continue

            dest = assets_dir / filename
            if dest.exists():
                return dest

            last_err = None
            for url in urls:
                try:
                    logger.info("Downloading colorization asset %s from %s", filename, url)
                    r = requests.get(url, stream=True, timeout=300)
                    r.raise_for_status()
                    tmp = dest.with_suffix(dest.suffix + ".part")
                    with open(tmp, "wb") as f:
                        for chunk in r.iter_content(chunk_size=1024 * 1024):
                            if chunk:
                                f.write(chunk)
                    tmp.replace(dest)
                    return dest
                except Exception as e:
                    last_err = e
                    continue
            raise RuntimeError(f"Failed to download required colorization asset: {filename}. Error: {last_err}")

        prototxt = _pick_or_download(
            "colorization_deploy_v2.prototxt",
            [
                "https://raw.githubusercontent.com/richzhang/colorization/master/models/colorization_deploy_v2.prototxt",
                "https://github.com/richzhang/colorization/raw/master/models/colorization_deploy_v2.prototxt",
            ],
        )
        caffemodel = _pick_or_download(
            "colorization_release_v2.caffemodel",
            [
                "https://raw.githubusercontent.com/richzhang/colorization/master/models/colorization_release_v2.caffemodel",
                "https://github.com/richzhang/colorization/raw/master/models/colorization_release_v2.caffemodel",
            ],
        )
        pts_in_hull = _pick_or_download(
            "pts_in_hull.npy",
            [
                "https://raw.githubusercontent.com/richzhang/colorization/master/models/pts_in_hull.npy",
                "https://github.com/richzhang/colorization/raw/master/models/pts_in_hull.npy",
            ],
        )

        net = cv2.dnn.readNetFromCaffe(str(prototxt), str(caffemodel))
        pts = np.load(str(pts_in_hull))
        pts = pts.transpose().reshape(2, 313, 1, 1)

        # Set the cluster centers and rebalancing on the network layers
        class8 = net.getLayerId("class8_ab")
        conv8 = net.getLayerId("conv8_313_rh")
        net.getLayer(class8).blobs = [pts.astype("float32")]
        net.getLayer(conv8).blobs = [np.full((1, 313), 2.606, dtype="float32")]

        self._opencv_net = net

    def _colorize_with_opencv_dnn(self, image: Image.Image):
        """Colorize a grayscale image using OpenCV DNN (Caffe) colorization model."""
        self._ensure_opencv_dnn_loaded()
        if self._opencv_net is None:
            return None

        # OpenCV DNN model expects L channel input normalized similarly to the original paper.
        img_rgb = np.array(image.convert("RGB"))
        img_rgb_f = img_rgb.astype("float32") / 255.0
        lab = cv2.cvtColor(img_rgb_f, cv2.COLOR_RGB2LAB)
        L = lab[:, :, 0]

        # Resize L channel to network input
        L_rs = cv2.resize(L, (224, 224))
        L_rs -= 50
        self._opencv_net.setInput(cv2.dnn.blobFromImage(L_rs))
        ab = self._opencv_net.forward()[0, :, :, :].transpose((1, 2, 0))
        ab_us = cv2.resize(ab, (img_rgb.shape[1], img_rgb.shape[0]))

        lab_out = np.concatenate((L[:, :, np.newaxis], ab_us), axis=2)
        rgb_out = cv2.cvtColor(lab_out, cv2.COLOR_LAB2RGB)
        rgb_out = np.clip(rgb_out, 0, 1)
        rgb_out = (rgb_out * 255).astype("uint8")
        return Image.fromarray(rgb_out)
    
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
        """Process image for denoising."""
        self._ensure_model_loaded()
        try:
            if isinstance(image, Image.Image):
                img_array = np.array(image.convert('RGB'))
            else:
                img_array = image if len(image.shape) == 3 else cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
            
            # Apply non-local means denoising
            denoised = cv2.fastNlMeansDenoisingColored(img_array, None, 10, 10, 7, 21)
            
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
        """Process image for sharpening."""
        self._ensure_model_loaded()
        try:
            if isinstance(image, Image.Image):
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
    
    def load_model(self):
        """Load U²-Net model for background removal."""
        try:
            import rembg
            self.remove_func = rembg.remove
            self.model_loaded = True
            logger.info("Background removal service (U²-Net) loaded successfully")
        except ImportError:
            logger.error("rembg package is required. Install with: pip install rembg onnxruntime")
            raise
        except Exception as e:
            logger.error(f"Failed to load background removal model: {e}")
            raise
    
    def process(self, image, **kwargs):
        """Process image for background removal."""
        self._ensure_model_loaded()
        try:
            if isinstance(image, Image.Image):
                # Convert PIL to bytes for rembg
                img_bytes = BytesIO()
                image.save(img_bytes, format='PNG')
                img_bytes.seek(0)
                output_bytes = self.remove_func(img_bytes.read())
                return Image.open(BytesIO(output_bytes)).convert('RGBA')
            else:
                # Convert numpy array to PIL first
                pil_image = Image.fromarray(image)
                img_bytes = BytesIO()
                pil_image.save(img_bytes, format='PNG')
                img_bytes.seek(0)
                output_bytes = self.remove_func(img_bytes.read())
                return Image.open(BytesIO(output_bytes)).convert('RGBA')
        except Exception as e:
            logger.error(f"Background removal processing failed: {e}")
            raise


class FaceEnhancementService(BaseAIService):
    """Service for face enhancement using GFPGAN."""
    
    def load_model(self):
        """Load GFPGAN model for face enhancement."""
        try:
            from gfpgan import GFPGANer
            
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
            
            self.model = GFPGANer(
                model_path=str(model_path),
                upscale=1,
                arch='clean',
                channel_multiplier=2,
                bg_upsampler=None,
                device=str(self.device),
            )
            self.model_loaded = True
            logger.info("Face enhancement service (GFPGAN) loaded successfully")
        except ImportError:
            logger.error("GFPGAN package is required. Install with: pip install gfpgan")
            raise
        except Exception as e:
            logger.error(f"Failed to load GFPGAN model: {e}")
            raise
    
    def process(self, image, **kwargs):
        """Process image for face enhancement."""
        self._ensure_model_loaded()
        try:
            face_enhance_strength = kwargs.get('face_enhance_strength', 1.0)
            
            if isinstance(image, Image.Image):
                img_array = np.array(image.convert('RGB'))
            else:
                img_array = image if len(image.shape) == 3 else cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
            
            h, w = img_array.shape[:2]
            
            # Resize if too large for GFPGAN (optimize for RTX 4050 6GB VRAM)
            max_dim = 1024
            if max(h, w) > max_dim:
                scale = max_dim / max(h, w)
                new_w, new_h = int(w * scale), int(h * scale)
                img_resized = cv2.resize(img_array, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
            else:
                img_resized = img_array
                new_w, new_h = w, h
            
            # Apply GFPGAN face enhancement
            _, _, enhanced = self.model.enhance(
                img_resized,
                has_aligned=False,
                only_center_face=False,
                paste_back=True
            )
            
            # Resize back if needed
            if (new_w, new_h) != (w, h):
                enhanced = cv2.resize(enhanced, (w, h), interpolation=cv2.INTER_LANCZOS4)
            
            # Apply strength control (blend with original)
            if face_enhance_strength < 1.0:
                enhanced = (enhanced.astype(np.float32) * face_enhance_strength + 
                           img_array.astype(np.float32) * (1 - face_enhance_strength))
                enhanced = np.clip(enhanced, 0, 255).astype(np.uint8)
            
            return Image.fromarray(enhanced)
        except Exception as e:
            logger.error(f"Face enhancement processing failed: {e}")
            raise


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

            # Call the single pipeline function
            result = self.colorize_restore_func(image)
            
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
