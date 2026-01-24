"""
Base service class for AI image processing services.
"""
import logging
import torch
from django.conf import settings
from PIL import Image
import numpy as np
import io

logger = logging.getLogger(__name__)


class BaseAIService:
    """Base class for AI image processing services."""
    
    def __init__(self):
        self.device = self._get_device()
        self.model = None
        self.model_loaded = False
    
    def _get_device(self):
        """Get the appropriate device (CUDA or CPU) with memory management and FP16 support."""
        if settings.USE_CUDA and torch.cuda.is_available():
            try:
                # Check available GPU memory (reduced threshold for better compatibility)
                gpu_memory_mb = torch.cuda.get_device_properties(0).total_memory / (1024 ** 2)
                min_memory = min(settings.GPU_MEMORY_LIMIT, 2048)  # Use at least 2GB or configured limit
                
                if gpu_memory_mb >= min_memory:
                    device = torch.device('cuda:0')
                    # Set memory fraction to avoid OOM
                    torch.cuda.set_per_process_memory_fraction(
                        0.85,  # Use 85% of GPU memory (more conservative)
                        device=0
                    )
                    # Enable FP16 for faster inference if supported
                    if torch.cuda.is_available() and torch.cuda.get_device_capability(0)[0] >= 7:
                        logger.info(f"Using CUDA device with {gpu_memory_mb:.0f}MB memory (FP16 supported)")
                    else:
                        logger.info(f"Using CUDA device with {gpu_memory_mb:.0f}MB memory")
                    return device
                else:
                    logger.warning(f"GPU memory ({gpu_memory_mb:.0f}MB) below limit ({min_memory}MB), using CPU")
            except Exception as e:
                logger.warning(f"CUDA initialization failed: {e}, falling back to CPU")
        
        logger.info("Using CPU device")
        return torch.device('cpu')
    
    def load_model(self):
        """Load the model. Override in subclasses."""
        raise NotImplementedError
    
    def _ensure_model_loaded(self):
        """Ensure model is loaded."""
        if not self.model_loaded:
            self.load_model()
    
    def process(self, image, **kwargs):
        """Process the image. Override in subclasses."""
        raise NotImplementedError
    
    def _image_to_tensor(self, image):
        """Convert PIL Image to tensor."""
        if isinstance(image, Image.Image):
            # Convert to RGB if necessary
            if image.mode != 'RGB':
                image = image.convert('RGB')
            # Convert to numpy array
            np_image = np.array(image)
            # Convert to tensor and normalize
            tensor = torch.from_numpy(np_image).float() / 255.0
            # Change from HWC to CHW format
            tensor = tensor.permute(2, 0, 1).unsqueeze(0)
            return tensor.to(self.device)
        return image
    
    def _tensor_to_image(self, tensor):
        """Convert tensor to PIL Image."""
        if isinstance(tensor, torch.Tensor):
            # Move to CPU if on GPU
            tensor = tensor.cpu()
            # Remove batch dimension if present
            if tensor.dim() == 4:
                tensor = tensor.squeeze(0)
            # Change from CHW to HWC format
            tensor = tensor.permute(1, 2, 0)
            # Denormalize and clip
            tensor = torch.clamp(tensor * 255.0, 0, 255)
            # Convert to numpy
            np_image = tensor.numpy().astype(np.uint8)
            # Convert to PIL Image
            return Image.fromarray(np_image)
        return tensor
    
    def _resize_image_if_needed(self, image, max_size=1024, preserve_quality=True):
        """
        Smart resize: Automatically downscale large images for optimal processing.
        Preserves aspect ratio. User never sees rejection - this is transparent optimization.
        Returns: (resized_image, was_resized, original_size)
        """
        if isinstance(image, Image.Image):
            w, h = image.size
            original_size = (w, h)
            
            if max(w, h) <= max_size:
                return image, False, original_size
            
            # Calculate new size maintaining aspect ratio
            if w > h:
                new_w = max_size
                new_h = int(h * (max_size / w))
            else:
                new_h = max_size
                new_w = int(w * (max_size / h))
            
            # Use high-quality resampling
            resample = Image.Resampling.LANCZOS if preserve_quality else Image.Resampling.BILINEAR
            logger.debug(f"Auto-optimizing image: {w}x{h} -> {new_w}x{new_h} (transparent to user)")
            return image.resize((new_w, new_h), resample), True, original_size
        return image, False, None
    
    def _upscale_result_if_needed(self, result_image, original_size, target_size=None):
        """
        Upscale result back to original or target size if needed.
        Only used when we want to maintain output resolution.
        """
        if not isinstance(result_image, Image.Image) or not original_size:
            return result_image
        
        target = target_size or original_size
        if result_image.size == target:
            return result_image
        
        logger.debug(f"Upscaling result: {result_image.size} -> {target}")
        return result_image.resize(target, Image.Resampling.LANCZOS)
    
    def _cleanup_memory(self):
        """Clean up GPU memory."""
        if self.device.type == 'cuda':
            torch.cuda.empty_cache()
            torch.cuda.synchronize()
    
    def __del__(self):
        """Cleanup when service is destroyed."""
        if self.model is not None:
            del self.model
            self.model = None
        self._cleanup_memory()
