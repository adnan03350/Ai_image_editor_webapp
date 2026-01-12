"""
DeOldify Integration Wrapper

DeOldify is a free, open-source colorization model that produces realistic colors.
To use DeOldify, you need to:

1. Clone the DeOldify repository:
   git clone https://github.com/jantic/DeOldify.git
   cd DeOldify
   
2. Install dependencies (fastai is already installed)
   
3. Download models (they will auto-download on first use)

This wrapper attempts to use DeOldify if available, otherwise falls back to enhanced colorization.
"""
import logging
import os
import sys
from pathlib import Path

logger = logging.getLogger(__name__)

def try_load_deoldify():
    """
    Try to load DeOldify model.
    Returns (colorizer, model_type) or (None, None) if not available.
    
    Note: DeOldify requires manual setup by cloning the repository.
    See DEOLDIFY_SETUP.md for detailed instructions.
    """
    try:
        import torch
        from django.conf import settings
        
        # Try to find DeOldify - check common locations
        deoldify_paths = [
            Path(__file__).parent.parent / 'DeOldify',  # Project root
            Path(settings.BASE_DIR) / 'DeOldify',  # Django base dir
            Path.cwd() / 'DeOldify',  # Current working directory
        ]
        
        deoldify_path = None
        for path in deoldify_paths:
            if path.exists() and (path / 'deoldify').exists():
                deoldify_path = path
                break
        
        if not deoldify_path:
            logger.debug("DeOldify not found. For realistic colorization, see DEOLDIFY_SETUP.md")
            return None, None
        
        # Add DeOldify to path
        if str(deoldify_path) not in sys.path:
            sys.path.insert(0, str(deoldify_path))
        
        # Try to import DeOldify
        from deoldify import device
        from deoldify.device_id import DeviceId
        from deoldify.visualize import get_image_colorizer
        
        # Set device (CPU or GPU)
        torch_device = DeviceId.CPU if not torch.cuda.is_available() else DeviceId.GPU0
        models_dir = deoldify_path / 'models'
        models_dir.mkdir(exist_ok=True)
        device.set(device=torch_device)
        
        # Try to load ColorizeArtistic model (more vibrant, good for general images)
        # get_image_colorizer expects root_folder to be the DeOldify directory
        from pathlib import Path as PathLib
        root_folder = PathLib(str(deoldify_path))
        try:
            colorizer = get_image_colorizer(root_folder=root_folder, artistic=True)
            logger.info("DeOldify ColorizeArtistic model loaded successfully")
            return colorizer, 'artistic'
        except Exception as e:
            logger.debug(f"Failed to load ColorizeArtistic: {e}, trying Stable model")
            try:
                colorizer = get_image_colorizer(root_folder=root_folder, artistic=False)
                logger.info("DeOldify ColorizeStable model loaded successfully")
                return colorizer, 'stable'
            except Exception as e2:
                logger.debug(f"Failed to load DeOldify Stable model: {e2}")
                return None, None
                
    except ImportError as e:
        logger.debug(f"DeOldify not available (expected if not installed): {e}")
        return None, None
    except Exception as e:
        logger.debug(f"Error loading DeOldify: {e}")
        return None, None
