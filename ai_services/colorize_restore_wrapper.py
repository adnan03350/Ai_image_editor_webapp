"""
Wrapper module for Colorization & Restoration models.
Integrates the models from Colorizartion_&_Restoration directory.
"""
import os
import sys
import logging
import types

# CRITICAL: Patch basicsr.data.degradations BEFORE any other imports
# This must be done at the very top to prevent import errors
if 'basicsr.data.degradations' not in sys.modules:
    sys.modules['basicsr.data.degradations'] = types.ModuleType('degradations')
    try:
        import basicsr.data
        if not hasattr(basicsr.data, 'degradations'):
            basicsr.data.degradations = sys.modules['basicsr.data.degradations']
    except (ImportError, AttributeError):
        pass  # basicsr.data might not exist yet, that's okay

import cv2
import numpy as np
from PIL import Image
import torch

logger = logging.getLogger(__name__)

# Path to Colorization & Restoration directory
COLORIZE_RESTORE_DIR = os.path.join(
    os.path.dirname(os.path.dirname(__file__)),
    'Colorizartion_&_Restoration',
    'Colorizartion_&_Restoration'
)

# Global model variables
_colorizer_net = None
_enhancer = None
_eraser = None
_models_loaded = False


def _add_to_path():
    """Add Colorization & Restoration directory to Python path."""
    if COLORIZE_RESTORE_DIR not in sys.path:
        sys.path.insert(0, COLORIZE_RESTORE_DIR)
        codeformer_path = os.path.join(COLORIZE_RESTORE_DIR, 'codeformer')
        if codeformer_path not in sys.path:
            sys.path.insert(0, codeformer_path)


def load_colorizer():
    """Load colorization model (OpenCV DNN Caffe model)."""
    global _colorizer_net
    
    if _colorizer_net is not None:
        return
    
    try:
        _add_to_path()
        # Import the colorizer module directly
        import importlib.util
        colorizer_path = os.path.join(COLORIZE_RESTORE_DIR, 'utils', 'colorizer.py')
        
        if not os.path.exists(colorizer_path):
            logger.warning("Colorization module not found. Using fallback.")
            raise FileNotFoundError("Colorization module not found")
        
        spec = importlib.util.spec_from_file_location("colorizer", colorizer_path)
        colorizer_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(colorizer_module)
        
        # Use the module's colorize_image function
        global _colorize_image_func
        _colorize_image_func = colorizer_module.colorize_image
        logger.info("Colorization model wrapper loaded successfully")
    except Exception as e:
        logger.warning(f"Failed to load colorization model: {e}")
        logger.warning("Will use fallback colorization method")
        _colorizer_net = None


def colorize_image_cv2(image_bgr: np.ndarray) -> np.ndarray:
    """Colorize image using OpenCV DNN Caffe model."""
    try:
        load_colorizer()
        if '_colorize_image_func' in globals():
            return _colorize_image_func(image_bgr)
    except Exception as e:
        logger.warning(f"Colorization failed: {e}, using fallback")
    
    # Fallback: return original image if colorization fails
    return image_bgr


def load_enhancer():
    """Load CodeFormer enhancement model."""
    global _enhancer
    
    if _enhancer is not None:
        return
    
    try:
        _add_to_path()
        # Import the restore module directly
        import importlib.util
        restore_path = os.path.join(COLORIZE_RESTORE_DIR, 'utils', 'resotre.py')
        
        if not os.path.exists(restore_path):
            logger.warning("Restoration module not found. Using fallback.")
            raise FileNotFoundError("Restoration module not found")
        
        spec = importlib.util.spec_from_file_location("resotre", restore_path)
        restore_module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(restore_module)
        
        # Get the enhancer from the module
        restore_module.load_model_once()  # Initialize the enhancer
        _enhancer = restore_module.enhancer
        logger.info("CodeFormer enhancement model loaded successfully")
    except Exception as e:
        logger.warning(f"Failed to load enhancement model: {e}")
        logger.warning("Will continue without enhancement")
        _enhancer = None


def load_eraser():
    """Load scratch removal model (EraseScratches)."""
    global _eraser
    
    if _eraser is not None:
        return
    
    try:
        _add_to_path()
        from zeroscratches import EraseScratches
        
        logger.info("Loading scratch removal model...")
        _eraser = EraseScratches()
        logger.info("Scratch removal model loaded successfully")
    except Exception as e:
        logger.warning(f"Failed to load scratch removal model: {e}")
        logger.warning("Continuing without scratch removal...")
        _eraser = None


def enhance_image(pil_image: Image.Image) -> Image.Image:
    """Enhance image: remove scratches and enhance faces."""
    try:
        _add_to_path()
        import importlib.util
        restore_path = os.path.join(COLORIZE_RESTORE_DIR, 'utils', 'resotre.py')
        
        if os.path.exists(restore_path):
            spec = importlib.util.spec_from_file_location("resotre", restore_path)
            restore_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(restore_module)
            return restore_module.enhance_image(pil_image)
        else:
            logger.warning("Restoration module not found, returning original image")
            return pil_image
    except Exception as e:
        logger.warning(f"Enhancement failed: {e}, returning original image")
        return pil_image


# Cache the loaded module to avoid reloading
# Initialize as None - will be set when module loads successfully
_restore_module_cache = None


def full_restore_image(pil_image: Image.Image) -> Image.Image:
    """
    Full restoration pipeline: scratch removal + colorization + enhancement.
    This is the main function for ColorizeAndRestoreService.
    Uses the full_restore_image function from the Colorization & Restoration module.
    """
    global _restore_module_cache
    
    logger.info("=" * 60)
    logger.info("full_restore_image wrapper called")
    logger.info(f"Input image: size={pil_image.size}, mode={pil_image.mode}")
    logger.info("=" * 60)
    
    try:
        _add_to_path()
        import importlib.util
        restore_path = os.path.join(COLORIZE_RESTORE_DIR, 'utils', 'resotre.py')
        
        if not os.path.exists(restore_path):
            logger.error("Restoration module not found at: " + restore_path)
            logger.error(f"Expected path: {os.path.abspath(restore_path)}")
            raise FileNotFoundError(f"Restoration module not found at {restore_path}")
        
        # Load module once and cache it
        # Clear cache if it exists but doesn't have the function (broken module)
        # global already declared at top of function
        if _restore_module_cache is not None:
            if not hasattr(_restore_module_cache, 'full_restore_image'):
                logger.warning("Cached module is broken (missing full_restore_image), clearing cache...")
                _restore_module_cache = None
        
        if _restore_module_cache is None:
            logger.info(f"Loading restoration module from: {restore_path}")
            
            # Pre-check: Try to import basicsr.utils to see if dependencies are available
            # This will fail early if lpips is missing
            try:
                _add_to_path()
                codeformer_path = os.path.join(COLORIZE_RESTORE_DIR, 'codeformer')
                if codeformer_path not in sys.path:
                    sys.path.insert(0, codeformer_path)
                
                # Patch basicsr.data.degradations before importing basicsr.utils
                import types
                if 'basicsr.data.degradations' not in sys.modules:
                    sys.modules['basicsr.data.degradations'] = types.ModuleType('degradations')
                    try:
                        import basicsr.data
                        if not hasattr(basicsr.data, 'degradations'):
                            basicsr.data.degradations = sys.modules['basicsr.data.degradations']
                    except (ImportError, AttributeError):
                        pass  # basicsr.data might not exist yet, that's okay
                
                logger.info("Pre-checking dependencies (basicsr.utils)...")
                import importlib
                basicsr_utils = importlib.import_module('basicsr.utils')
                logger.info("[OK] Dependencies check passed - basicsr.utils imported successfully")
            except (ImportError, ModuleNotFoundError) as precheck_err:
                error_str = str(precheck_err)
                logger.error("=" * 60)
                logger.error("PRE-CHECK FAILED: Missing dependencies detected!")
                logger.error(f"Error: {precheck_err}")
                logger.error("=" * 60)
                logger.error("The module requires 'basicsr.utils' which depends on 'lpips'.")
                logger.error("")
                logger.error("REQUIRED ACTION:")
                if 'lpips' in error_str.lower():
                    logger.error("  pip install lpips")
                else:
                    logger.error("  pip install lpips  # Required for basicsr")
                logger.error("")
                logger.error("After installing, RESTART your Django server.")
                logger.error("=" * 60)
                raise RuntimeError(f"Missing dependency detected: {precheck_err}. Please install: pip install lpips (then restart server)") from precheck_err
            
            spec = importlib.util.spec_from_file_location("resotre", restore_path)
            _restore_module_cache = importlib.util.module_from_spec(spec)
            
            # CRITICAL: Apply patch AGAIN right before executing the module
            # The module's imports happen during execution, so we need the patch in place
            import types
            if 'basicsr.data.degradations' not in sys.modules:
                sys.modules['basicsr.data.degradations'] = types.ModuleType('degradations')
            try:
                import basicsr.data
                if not hasattr(basicsr.data, 'degradations'):
                    basicsr.data.degradations = sys.modules['basicsr.data.degradations']
            except (ImportError, AttributeError):
                pass  # basicsr.data might not exist yet
            
            # Execute the module - this will fail if imports fail
            try:
                logger.info("Executing restoration module...")
                logger.info(f"Module file path: {restore_path}")
                logger.info(f"File exists: {os.path.exists(restore_path)}")
                
                # Execute the module
                spec.loader.exec_module(_restore_module_cache)
                logger.info("Restoration module executed (checking for functions...)")
                
                # Immediately check what was loaded
                module_attrs = [attr for attr in dir(_restore_module_cache) if not attr.startswith('_')]
                logger.info(f"Module attributes after execution ({len(module_attrs)} total): {module_attrs[:20]}...")  # Show first 20
                
                # Check for common functions/classes that should exist
                expected_attrs = ['full_restore_image', 'enhance_image', 'load_model_once', 'CodeFormerEnhancer', 'enhancer']
                missing_attrs = [attr for attr in expected_attrs if not hasattr(_restore_module_cache, attr)]
                if missing_attrs:
                    logger.error(f"CRITICAL: Expected attributes not found: {missing_attrs}")
                    logger.error(f"Available attributes: {module_attrs}")
                else:
                    logger.info("[OK] All expected attributes found in module")
                
                # CRITICAL: Verify full_restore_image exists before proceeding
                if not hasattr(_restore_module_cache, 'full_restore_image'):
                    logger.error("=" * 60)
                    logger.error("CRITICAL ERROR: full_restore_image function not found after module execution!")
                    logger.error(f"Module was executed but function is missing.")
                    logger.error(f"Available attributes: {module_attrs}")
                    logger.error("=" * 60)
                    # Don't cache a broken module
                    _restore_module_cache = None
                    raise AttributeError("Module executed but full_restore_image function not found. Module execution may have stopped early.")
                
            except (ImportError, ModuleNotFoundError) as import_err:
                # Module execution stopped due to missing dependencies
                error_str = str(import_err)
                logger.error("=" * 60)
                logger.error("CRITICAL: Module execution failed due to missing dependencies!")
                logger.error(f"Error: {import_err}")
                logger.error("=" * 60)
                logger.error("The module started loading but stopped when trying to import dependencies.")
                logger.error("This means the function definitions were never executed.")
                logger.error("")
                logger.error("REQUIRED: Install missing dependencies:")
                if 'lpips' in error_str.lower():
                    logger.error("  pip install lpips")
                else:
                    logger.error("  pip install lpips  # Usually required")
                    logger.error(f"  Also check: {error_str}")
                logger.error("")
                logger.error("After installing, restart your Django server.")
                logger.error("=" * 60)
                raise RuntimeError(f"Module execution failed: {import_err}. The restoration module requires dependencies that are not installed. Please install: pip install lpips (and restart server)") from import_err
            except Exception as exec_err:
                # Other execution errors
                logger.error(f"Module execution failed with unexpected error: {exec_err}")
                import traceback
                logger.error(traceback.format_exc())
                raise RuntimeError(f"Failed to execute restoration module: {exec_err}") from exec_err
            
            # Verify the module loaded completely by checking for the function
            if not hasattr(_restore_module_cache, 'full_restore_image'):
                available = [attr for attr in dir(_restore_module_cache) if not attr.startswith('_')]
                logger.error("=" * 60)
                logger.error("ERROR: Module executed but 'full_restore_image' function not found!")
                logger.error(f"Available attributes in module: {available}")
                logger.error("=" * 60)
                logger.error("This means the module execution stopped before reaching the function definition.")
                logger.error("")
                
                # Clear the cache so we don't keep using a broken module
                _restore_module_cache = None
                logger.warning("Cleared module cache - will retry on next call")
                
                # Try to read the source file to verify the function exists
                try:
                    with open(restore_path, 'r', encoding='utf-8') as f:
                        source = f.read()
                        if 'def full_restore_image' in source:
                            logger.error("[OK] Function 'full_restore_image' EXISTS in source file")
                            logger.error("[ERROR] But it was NOT executed/defined in the module")
                            logger.error("This confirms the module execution stopped before this function definition.")
                            logger.error("")
                            logger.error("The module likely failed during the import phase (line 15: basicsr.utils).")
                            logger.error("This happens when 'lpips' is not installed.")
                        else:
                            logger.error("[ERROR] Function 'full_restore_image' NOT FOUND in source file!")
                            logger.error("The source file may be different than expected.")
                except Exception as read_err:
                    logger.error(f"Could not read source file: {read_err}")
                
                logger.error("")
                logger.error("SOLUTION:")
                logger.error("1. Install missing dependencies: pip install lpips")
                logger.error("2. Restart your Django server")
                logger.error("3. Try processing again")
                logger.error("=" * 60)
                raise AttributeError(f"Module incomplete: full_restore_image not found. Available: {available}. The module execution stopped before function definitions. Install: pip install lpips")
            
            logger.info("Restoration module loaded and verified successfully")
        
        restore_module = _restore_module_cache
        
        # Double-check the function exists before calling
        if not hasattr(restore_module, 'full_restore_image'):
            logger.error("=" * 60)
            logger.error("CRITICAL: full_restore_image function not found in cached module!")
            logger.error(f"Available attributes: {[attr for attr in dir(restore_module) if not attr.startswith('_')]}")
            logger.error("Clearing cache and raising error...")
            logger.error("=" * 60)
            # global already declared at top of function, just clear the cache
            _restore_module_cache = None
            raise AttributeError("full_restore_image function not found in module. Module may not have loaded correctly.")
        
        # Use the full_restore_image function from the module
        logger.info("Calling full_restore_image from Colorization & Restoration module")
        try:
            logger.info(f"About to call restore_module.full_restore_image with image size={pil_image.size}")
            logger.info(f"Function exists: {hasattr(restore_module, 'full_restore_image')}")
            result = restore_module.full_restore_image(pil_image)
            logger.info(f"full_restore_image completed successfully. Result: size={result.size}, mode={result.mode}")
            # Verify result is different from input
            if result is pil_image:
                logger.warning("WARNING: Result is the same object as input! This should not happen.")
            elif result.size == pil_image.size and hasattr(result, 'tobytes') and hasattr(pil_image, 'tobytes'):
                # Check if images are identical
                if result.tobytes() == pil_image.tobytes():
                    logger.warning("WARNING: Result image bytes are identical to input! Processing may have failed.")
            return result
        except AssertionError as e:
            # AssertionError from face restoration - return colorized image without enhancement
            logger.warning(f"AssertionError in full_restore_image (face restoration failed): {e}")
            import traceback
            logger.warning(traceback.format_exc())
            # Try to get just the colorized image (without face enhancement)
            try:
                import cv2
                import numpy as np
                # Use the colorize function from this module
                img_bgr = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
                colorized_bgr = colorize_image_cv2(img_bgr)
                colorized_pil = Image.fromarray(cv2.cvtColor(colorized_bgr, cv2.COLOR_BGR2RGB))
                logger.info("Returning colorized image (without face enhancement) due to AssertionError")
                return colorized_pil
            except Exception as e2:
                logger.warning(f"Failed to get colorized image, returning original: {e2}")
                return pil_image  # Return original image as fallback
    except FileNotFoundError as e:
        logger.error(f"File not found: {e}")
        raise
    except AttributeError as e:
        logger.error(f"Attribute error: {e}")
        raise
    except ImportError as e:
        logger.error(f"Import error - missing dependency: {e}")
        logger.error("Please install missing dependencies. Try: pip install lpips")
        raise RuntimeError(f"Missing dependency for Colorization & Restoration models: {e}. Please install: pip install lpips") from e
    except AssertionError as e:
        # Catch AssertionError that wasn't caught above
        logger.warning(f"AssertionError in full_restore_image wrapper: {e}")
        import traceback
        logger.warning(traceback.format_exc())
        # Try to at least colorize the image
        try:
            logger.warning("Attempting colorization only as fallback...")
            import cv2
            import numpy as np
            img_bgr = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
            colorized_bgr = colorize_image_cv2(img_bgr)
            colorized_pil = Image.fromarray(cv2.cvtColor(colorized_bgr, cv2.COLOR_BGR2RGB))
            logger.info("Returning colorized image (without enhancement) due to AssertionError")
            return colorized_pil
        except Exception as e2:
            logger.error(f"Colorization fallback also failed: {e2}")
            # Return original image as last resort
            return pil_image
    except Exception as e:
        logger.error(f"Full restoration failed: {e}")
        import traceback
        logger.error(traceback.format_exc())
        # Try to at least colorize the image before raising
        try:
            logger.warning("Attempting colorization only as fallback...")
            import cv2
            import numpy as np
            img_bgr = cv2.cvtColor(np.array(pil_image), cv2.COLOR_RGB2BGR)
            colorized_bgr = colorize_image_cv2(img_bgr)
            colorized_pil = Image.fromarray(cv2.cvtColor(colorized_bgr, cv2.COLOR_BGR2RGB))
            logger.info("Returning colorized image (without full restoration) due to error")
            return colorized_pil
        except Exception as e2:
            logger.error(f"Colorization fallback also failed: {e2}")
            # Don't fallback silently - raise the error so we know what's wrong
            raise RuntimeError(f"Failed to use Colorization & Restoration models: {e}") from e
