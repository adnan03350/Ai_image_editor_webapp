"""
AI image processing services.
"""
# Import compatibility fix FIRST before any other imports that might use basicsr
from . import torchvision_compat  # noqa: F401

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
            
            # Initialize RealESRGANer with the manually built model
            self.model = RealESRGANer(
                scale=4,
                model_path=str(model_path),
                model=model,  # Use the manually built model architecture
                tile=0,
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
            if isinstance(image, Image.Image):
                img_array = np.array(image.convert('RGB'))
            else:
                img_array = image if len(image.shape) == 3 else cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
            
            # Real-ESRGAN expects BGR format
            img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
            
            # Process with Real-ESRGAN
            output, _ = self.model.enhance(img_bgr, outscale=4)
            
            # Convert back to RGB
            output_rgb = cv2.cvtColor(output, cv2.COLOR_BGR2RGB)
            
            return Image.fromarray(output_rgb)
        except Exception as e:
            logger.error(f"Super-resolution processing failed: {e}")
            raise


class ColorizationService(BaseAIService):
    """Service for image colorization using DeOldify (GAN-based) with proper preprocessing/postprocessing."""
    
    def __init__(self):
        super().__init__()
        self.deoldify_colorizer = None
        self.deoldify_model_type = None
    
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
        """Process image for colorization using DeOldify GAN model."""
        self._ensure_model_loaded()
        
        if not self.deoldify_colorizer:
            raise RuntimeError(
                "DeOldify is not installed. For realistic GAN-based colorization, "
                "please clone the DeOldify repository. See DEOLDIFY_SETUP.md for instructions."
            )
        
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
            
            # Colorize using DeOldify GAN model
            result = self._colorize_with_deoldify(image)
            
            if result is None:
                raise RuntimeError("DeOldify colorization failed. Please check DeOldify installation.")
            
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


class OldPhotoRestorationService(BaseAIService):
    """Service for old photo restoration using GAN-based models only (LaMa for inpainting, GFPGAN/CodeFormer for faces)."""
    
    def __init__(self):
        super().__init__()
        self.lama_model = None
        self.gfpgan_model = None
        self.codeformer_model = None
    
    def load_model(self):
        """Load GAN-based models for restoration: LaMa (inpainting), GFPGAN (faces), CodeFormer (optional, identity preservation)."""
        if not self.model_loaded:
            # Load GFPGAN for face restoration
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
                
                self.gfpgan_model = GFPGANer(
                    model_path=str(model_path),
                    upscale=1,
                    arch='clean',
                    channel_multiplier=2,
                    bg_upsampler=None,
                    device=str(self.device),
                )
                logger.info("GFPGAN loaded for face restoration")
            except ImportError:
                logger.warning("GFPGAN not available for face restoration")
                self.gfpgan_model = None
            except Exception as e:
                logger.warning(f"Failed to load GFPGAN: {e}")
                self.gfpgan_model = None
            
            # Try to load CodeFormer (optional, for identity preservation)
            try:
                self.codeformer_model = self._load_codeformer_model()
                if self.codeformer_model:
                    logger.info("CodeFormer loaded for identity-preserving face restoration")
            except Exception as e:
                logger.debug(f"CodeFormer not available (optional): {e}")
                self.codeformer_model = None
            
            # Try to load LaMa for GAN-based inpainting (scratch/crack/tear removal ONLY)
            try:
                self.lama_model = self._load_lama_model()
                if self.lama_model:
                    logger.info("LaMa GAN model loaded for scratch/damage removal")
                else:
                    logger.warning("LaMa not available. Install with: pip install lama-cleaner")
            except Exception as e:
                logger.warning(f"LaMa not available: {e}. Install with: pip install lama-cleaner")
                self.lama_model = None
            
            if not self.gfpgan_model and not self.codeformer_model:
                raise RuntimeError("At least one face restoration model (GFPGAN or CodeFormer) is required")
            
            self.model_loaded = True
    
    def _load_lama_model(self):
        """Load LaMa GAN model for inpainting scratches/cracks/tears only (not global smoothing)."""
        try:
            from lama_cleaner.model_manager import ModelManager
            
            # Initialize LaMa model manager (GAN-based inpainting)
            model_manager = ModelManager(
                name="lama",
                device=self.device,
                hf_access_token=None,
                disable_nsfw=False,
                cpu_offload=False,
                enable_xformers=False,
                enable_freeu=False,
                freeu_config=None,
            )
            
            if hasattr(model_manager, 'model') and model_manager.model is not None:
                return model_manager
            else:
                logger.warning("LaMa model manager loaded but model is None")
                return None
        except ImportError:
            logger.debug("lama-cleaner not installed. Install with: pip install lama-cleaner")
            return None
        except Exception as e:
            logger.debug(f"LaMa loading error: {e}")
            return None
    
    def _load_codeformer_model(self):
        """Load CodeFormer model (optional) for identity-preserving face restoration."""
        try:
            # CodeFormer is optional - requires additional setup
            # Placeholder for future integration
            return None
        except Exception:
            return None
    
    def process(self, image, **kwargs):
        """
        Process image for old photo restoration using GAN-based models only.
        Pipeline: LaMa (damage inpainting) -> GFPGAN/CodeFormer (face restoration)
        NO OpenCV filters (denoising, smoothing, sharpening, etc.)
        """
        self._ensure_model_loaded()
        
        try:
            # Preprocessing: Convert to RGB numpy array
            if isinstance(image, Image.Image):
                original_size = image.size
                img_array = np.array(image.convert('RGB'))
            else:
                original_size = (image.shape[1], image.shape[0])
                img_array = image if len(image.shape) == 3 else cv2.cvtColor(image, cv2.COLOR_GRAY2RGB)
            
            h, w = img_array.shape[:2]
            
            # Step 1: Damage removal using LaMa GAN (scratch/crack/tear inpainting ONLY)
            if self.lama_model:
                try:
                    img_array = self._inpaint_damage_with_lama(img_array)
                    logger.info("Damage removed using LaMa GAN")
                except Exception as e:
                    logger.warning(f"LaMa inpainting failed: {e}, continuing without damage removal")
            else:
                logger.warning("LaMa not available - skipping damage removal")
            
            # Step 2: Face restoration using GFPGAN or CodeFormer (GAN-based only)
            # Resize if too large for GPU memory (RTX 4050 6GB VRAM optimization)
            max_dim = 1024
            if max(h, w) > max_dim:
                scale = max_dim / max(h, w)
                new_w, new_h = int(w * scale), int(h * scale)
                img_resized = cv2.resize(img_array, (new_w, new_h), interpolation=cv2.INTER_LINEAR)
            else:
                img_resized = img_array.copy()
                new_w, new_h = w, h
            
            # Try CodeFormer first (if available, better identity preservation)
            if self.codeformer_model:
                try:
                    img_resized = self._restore_face_with_codeformer(img_resized, fidelity_weight=0.7)
                    logger.info("Face restored using CodeFormer")
                except Exception as e:
                    logger.warning(f"CodeFormer failed: {e}, falling back to GFPGAN")
                    if self.gfpgan_model:
                        img_resized = self._restore_face_with_gfpgan(img_resized)
                        logger.info("Face restored using GFPGAN (fallback)")
            elif self.gfpgan_model:
                try:
                    img_resized = self._restore_face_with_gfpgan(img_resized)
                    logger.info("Face restored using GFPGAN")
                except Exception as e:
                    logger.warning(f"GFPGAN face restoration failed: {e}")
            
            # Resize back to original if needed
            if (new_w, new_h) != (w, h):
                img_array = cv2.resize(img_resized, (w, h), interpolation=cv2.INTER_LANCZOS4)
            else:
                img_array = img_resized
            
            # Postprocessing: Ensure valid RGB values (clamp to [0, 255])
            img_array = np.clip(img_array, 0, 255).astype(np.uint8)
            
            # Return as PIL Image
            return Image.fromarray(img_array)
            
        except Exception as e:
            logger.error(f"Old photo restoration failed: {e}")
            import traceback
            logger.debug(traceback.format_exc())
            raise
    
    def _inpaint_damage_with_lama(self, img_array):
        """Remove scratches/cracks/tears using LaMa GAN inpainting (damage areas only, not global smoothing)."""
        from lama_cleaner.schema import HDStrategy
        
        # Generate mask for damage only (scratches, cracks, tears)
        damage_mask = self._generate_damage_mask(img_array)
        
        if damage_mask.sum() == 0:
            # No damage detected
            return img_array
        
        # Convert to BGR for LaMa (OpenCV format)
        img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
        
        # Use LaMa GAN model for inpainting (HDStrategy.ORIGINAL for best quality)
        try:
            # LaMa ModelManager.process() expects: image (BGR), mask, hd_strategy
            result_bgr = self.lama_model.process(
                img_bgr,
                damage_mask,
                HDStrategy.ORIGINAL
            )
            
            # Convert back to RGB
            result_rgb = cv2.cvtColor(result_bgr, cv2.COLOR_BGR2RGB)
            return result_rgb
        except Exception as e:
            logger.warning(f"LaMa processing failed: {e}")
            raise
    
    def _generate_damage_mask(self, img_array):
        """
        Generate comprehensive mask for scratches, cracks, tears, and background damage.
        Uses edge-based and threshold-based detection, excluding face regions.
        """
        # Convert to grayscale for damage detection
        gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
        
        # Method 1: Threshold-based detection for bright/dark damage (catches large tears/voids)
        # Bright cracks/tears (white damage) - lower threshold for more detection
        _, bright_damage = cv2.threshold(gray, 180, 255, cv2.THRESH_BINARY)  # Lowered from 200
        
        # Dark tears/voids (dark damage like the upper-right void)
        _, dark_damage_inv = cv2.threshold(gray, 70, 255, cv2.THRESH_BINARY_INV)  # Increased from 60
        # Exclude very dark areas that are likely just shadows/normal dark areas
        _, very_dark = cv2.threshold(gray, 10, 255, cv2.THRESH_BINARY)  # Lowered from 15
        dark_damage = cv2.bitwise_and(dark_damage_inv, cv2.bitwise_not(very_dark))
        
        # Combine bright and dark damage
        threshold_mask = cv2.bitwise_or(bright_damage, dark_damage)
        
        # Method 2: Edge-based detection (Canny for scratch edges) - more sensitive
        edges = cv2.Canny(gray, 15, 60)  # Even lower thresholds for maximum edge detection
        
        # Method 3: Thin lines/scratch detection using blackhat morphology
        # Horizontal scratches (wider kernels for better detection)
        kernel_h = cv2.getStructuringElement(cv2.MORPH_RECT, (45, 1))  # Increased from 40
        blackhat_h = cv2.morphologyEx(gray, cv2.MORPH_BLACKHAT, kernel_h)
        
        # Vertical scratches
        kernel_v = cv2.getStructuringElement(cv2.MORPH_RECT, (1, 45))  # Increased from 40
        blackhat_v = cv2.morphologyEx(gray, cv2.MORPH_BLACKHAT, kernel_v)
        
        # Diagonal scratches (common in old photos)
        kernel_d1 = cv2.getStructuringElement(cv2.MORPH_RECT, (35, 35))  # Increased from 30
        blackhat_d1 = cv2.morphologyEx(gray, cv2.MORPH_BLACKHAT, kernel_d1)
        kernel_d2 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (25, 25))  # Increased from 20
        blackhat_d2 = cv2.morphologyEx(gray, cv2.MORPH_BLACKHAT, kernel_d2)
        
        # Combine all directional blackhat operations
        blackhat = cv2.add(cv2.add(blackhat_h, blackhat_v), cv2.add(blackhat_d1, blackhat_d2))
        
        # Adaptive threshold for scratch detection (more sensitive)
        _, scratch_mask_blackhat = cv2.threshold(blackhat, 8, 255, cv2.THRESH_BINARY)  # Lowered from 10
        
        # Method 4: Fine cracks/spiderweb patterns (smaller kernels) - more sensitive
        kernel_fine = cv2.getStructuringElement(cv2.MORPH_RECT, (18, 18))  # Increased from 15
        blackhat_fine = cv2.morphologyEx(gray, cv2.MORPH_BLACKHAT, kernel_fine)
        _, fine_crack_mask = cv2.threshold(blackhat_fine, 5, 255, cv2.THRESH_BINARY)  # Lowered from 6
        
        # Method 5: Additional fine scratch detection with very small kernels
        kernel_very_fine = cv2.getStructuringElement(cv2.MORPH_RECT, (8, 8))
        blackhat_very_fine = cv2.morphologyEx(gray, cv2.MORPH_BLACKHAT, kernel_very_fine)
        _, very_fine_mask = cv2.threshold(blackhat_very_fine, 4, 255, cv2.THRESH_BINARY)
        
        # Method 6: Adaptive threshold for dark artifacts/tears
        adaptive_thresh = cv2.adaptiveThreshold(
            gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY_INV, 13, 4  # Adjusted parameters
        )
        
        # Combine all detection methods
        damage_mask = cv2.bitwise_or(threshold_mask, scratch_mask_blackhat)
        damage_mask = cv2.bitwise_or(damage_mask, fine_crack_mask)
        damage_mask = cv2.bitwise_or(damage_mask, very_fine_mask)  # Add very fine detection
        damage_mask = cv2.bitwise_or(damage_mask, edges)
        damage_mask = cv2.bitwise_or(damage_mask, adaptive_thresh)
        
        # Minimal noise removal to preserve all damage detection
        kernel_open = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (1, 1))  # Smaller kernel
        damage_mask = cv2.morphologyEx(damage_mask, cv2.MORPH_OPEN, kernel_open)
        
        # Dilate very aggressively to ensure complete coverage of ALL damage
        kernel_dilate = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (9, 9))  # Larger kernel
        damage_mask = cv2.dilate(damage_mask, kernel_dilate, iterations=4)  # More iterations
        
        # Exclude face regions to prevent distortion (apply after dilation)
        face_mask = self._detect_face_regions(img_array)
        if face_mask is not None:
            # Expand face mask for safety margin (larger margin to protect face)
            face_mask_expanded = cv2.dilate(face_mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (30, 30)), iterations=2)
            # Remove face regions from damage mask
            damage_mask = cv2.bitwise_and(damage_mask, cv2.bitwise_not(face_mask_expanded))
        
        return damage_mask
    
    def _detect_face_regions(self, img_array):
        """
        Detect face regions to exclude from inpainting mask.
        Returns binary mask of face regions (255 = face, 0 = background).
        """
        try:
            # Use facexlib (already a dependency for GFPGAN) for face detection
            from facexlib.detection import init_detection_model
            import torch
            
            # Initialize face detector (retinaface is used by GFPGAN)
            detector = init_detection_model('retinaface_resnet50', device=self.device)
            
            # Convert to BGR for detector
            img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
            
            # Detect faces
            with torch.no_grad():
                faces = detector.detect_faces(img_bgr, 0.97)
            
            if len(faces) == 0:
                return None
            
            # Create mask for face regions
            h, w = img_array.shape[:2]
            face_mask = np.zeros((h, w), dtype=np.uint8)
            
            for face in faces:
                # face format: [x1, y1, x2, y2, score, landmarks...]
                if len(face) >= 4:
                    x1, y1, x2, y2 = int(face[0]), int(face[1]), int(face[2]), int(face[3])
                    # Ensure coordinates are within image bounds
                    x1, y1 = max(0, x1), max(0, y1)
                    x2, y2 = min(w, x2), min(h, y2)
                    # Fill face rectangle
                    face_mask[y1:y2, x1:x2] = 255
            
            return face_mask
        except Exception as e:
            logger.debug(f"Face detection failed (will not exclude faces from mask): {e}")
            return None
    
    def _restore_face_with_gfpgan(self, img_array):
        """
        Restore faces using GFPGAN (GAN-based, proper face detection and alignment).
        Uses controlled strength to enhance facial details naturally without over-smoothing.
        """
        # GFPGAN expects BGR format
        img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
        
        # Apply GFPGAN enhancement (handles face detection, alignment, and restoration internally)
        # Returns: (cropped_faces, restored_faces, restored_img)
        # weight=0.3 provides more natural restoration, preserving identity better
        _, _, restored_bgr = self.gfpgan_model.enhance(
            img_bgr,
            has_aligned=False,
            only_center_face=False,
            paste_back=True,  # Paste restored faces back to original image
            weight=0.3  # Lower weight (0.3) = more natural, preserves identity better
        )
        
        # Convert back to RGB
        restored_rgb = cv2.cvtColor(restored_bgr, cv2.COLOR_BGR2RGB)
        return restored_rgb
    
    def _restore_face_with_codeformer(self, img_array, fidelity_weight=0.7):
        """
        Restore faces using CodeFormer (GAN + Transformer, identity-preserving).
        fidelity_weight: 0.0-1.0, higher = more identity preservation, lower = more restoration
        """
        # CodeFormer integration placeholder
        # Actual implementation would require CodeFormer package installation
        # For now, fallback to GFPGAN
        if self.gfpgan_model:
            return self._restore_face_with_gfpgan(img_array)
        return img_array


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
    """Service that combines colorization and photo restoration in one pipeline."""
    
    def __init__(self):
        super().__init__()
        self.colorization_service = None
        self.restoration_service = None
    
    def load_model(self):
        """Load both colorization and restoration models."""
        try:
            # Initialize colorization service
            self.colorization_service = ColorizationService()
            self.colorization_service.load_model()
            
            # Initialize restoration service
            self.restoration_service = OldPhotoRestorationService()
            self.restoration_service.load_model()
            
            self.model_loaded = True
            logger.info("Colorize and Restore service loaded successfully")
        except Exception as e:
            logger.error(f"Failed to load Colorize and Restore service: {e}")
            raise
    
    def process(self, image, **kwargs):
        """
        Process image: first restore (remove damage, enhance faces), then colorize.
        This order makes sense because restoration cleans up the image first,
        making colorization work on a cleaner input.
        """
        self._ensure_model_loaded()
        
        try:
            # Step 1: Restore the photo first (remove scratches, enhance faces)
            logger.info("Step 1: Restoring photo (removing damage, enhancing faces)...")
            restored_image = self.restoration_service.process(image, **kwargs)
            
            # Step 2: Colorize the restored image
            logger.info("Step 2: Colorizing restored photo...")
            colorized_image = self.colorization_service.process(restored_image, **kwargs)
            
            return colorized_image
        except Exception as e:
            logger.error(f"Colorize and Restore processing failed: {e}")
            raise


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
