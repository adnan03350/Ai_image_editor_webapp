"""
Colorize and Restore Service - Single Pipeline Implementation
Uses ONLY the local trained model from Colorizartion_&_Restoration directory.
NO external APIs, NO placeholders, NO fake processing.
"""
import os
import sys
import logging
import types
from uuid import uuid4
from PIL import Image
import numpy as np
import cv2
import torch
from django.conf import settings

logger = logging.getLogger(__name__)

# Path to local model directory (Docker/Linux: /app/Colorizartion_&_Restoration/Colorizartion_&_Restoration)
MODEL_DIR = os.path.join(
    str(getattr(settings, "BASE_DIR", os.path.dirname(os.path.dirname(__file__)))),
    "Colorizartion_&_Restoration",
    "Colorizartion_&_Restoration",
)


def _tree_view(root: str, max_depth: int = 6, max_entries: int = 400) -> str:
    """Return a deterministic tree view for diagnostics (no external deps)."""
    root = os.path.abspath(root)
    if not os.path.exists(root):
        return f"{root}\n  [MISSING]"
    lines = [root]
    count = 0
    for dirpath, dirnames, filenames in os.walk(root):
        rel = os.path.relpath(dirpath, root)
        depth = 0 if rel == "." else rel.count(os.sep) + 1
        if depth > max_depth:
            dirnames[:] = []
            continue
        dirnames.sort()
        filenames.sort()
        indent = "  " * depth
        if rel != ".":
            lines.append(f"{indent}{os.path.basename(dirpath)}/")
            count += 1
        for fn in filenames:
            lines.append(f"{indent}  {fn}")
            count += 1
            if count >= max_entries:
                lines.append(f"{indent}  ... (truncated)")
                return "\n".join(lines)
    return "\n".join(lines)


def _find_unique_file(root: str, filename: str) -> str:
    """Scan root recursively and return a single matching file path or raise."""
    matches: list[str] = []
    for dirpath, _, filenames in os.walk(root):
        if filename in filenames:
            matches.append(os.path.join(dirpath, filename))
    if not matches:
        raise FileNotFoundError(
            f"Required file '{filename}' not found under {root}\n\nTREE:\n{_tree_view(root)}"
        )
    # Prefer a path that contains "/zeroscratches/" when looking for erase_scratches.py
    if filename == "erase_scratches.py":
        preferred = [m for m in matches if f"{os.sep}zeroscratches{os.sep}" in m]
        if len(preferred) == 1:
            return preferred[0]
        if len(preferred) > 1:
            raise FileNotFoundError(
                "Multiple erase_scratches.py candidates found:\n- "
                + "\n- ".join(preferred)
                + f"\n\nTREE:\n{_tree_view(root)}"
            )
    if len(matches) != 1:
        raise FileNotFoundError(
            f"Multiple '{filename}' files found under {root}:\n- "
            + "\n- ".join(matches)
            + f"\n\nTREE:\n{_tree_view(root)}"
        )
    return matches[0]

# Global model cache
_models_loaded = False
_eraser = None
_colorizer = None
_enhancer = None


def _setup_paths():
    """Add model directories to Python path. CRITICAL: codeformer must be FIRST."""
    # CRITICAL: codeformer path MUST be first to ensure LOCAL basicsr is used
    codeformer_path = os.path.join(MODEL_DIR, 'codeformer')
    if codeformer_path in sys.path:
        sys.path.remove(codeformer_path)
    sys.path.insert(0, codeformer_path)
    
    # Add other paths
    zeroscratches_path = os.path.join(MODEL_DIR, 'zeroscratches')
    if zeroscratches_path in sys.path:
        sys.path.remove(zeroscratches_path)
    sys.path.insert(0, zeroscratches_path)
    
    if MODEL_DIR in sys.path:
        sys.path.remove(MODEL_DIR)
    sys.path.insert(0, MODEL_DIR)


def _patch_basicsr_degradations():
    """Patch basicsr.data.degradations before any basicsr imports."""
    if 'basicsr.data.degradations' not in sys.modules:
        sys.modules['basicsr.data.degradations'] = types.ModuleType('degradations')
        try:
            import basicsr.data
            if not hasattr(basicsr.data, 'degradations'):
                basicsr.data.degradations = sys.modules['basicsr.data.degradations']
        except (ImportError, AttributeError):
            pass


def _load_models():
    """Load all models once. Uses ONLY local models from MODEL_DIR."""
    global _models_loaded, _eraser, _colorizer, _enhancer
    
    if _models_loaded:
        return
    
    # Check if model directory exists
    if not os.path.exists(MODEL_DIR):
        error_msg = f"Model directory not found: {MODEL_DIR}. Please ensure Colorizartion_&_Restoration directory exists in the project root."
        logger.error(error_msg)
        raise FileNotFoundError(error_msg)

    # HARD BLOCK: no runtime downloads. We force offline + local cache inside MODEL_DIR.
    # If weights are missing, the code will FAIL FAST with a clear error.
    hf_cache_dir = os.path.join(MODEL_DIR, "weights", "huggingface")
    os.makedirs(hf_cache_dir, exist_ok=True)
    os.environ["HF_HOME"] = hf_cache_dir
    os.environ["HF_HUB_CACHE"] = hf_cache_dir
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    os.environ["HF_DATASETS_OFFLINE"] = "1"
    
    try:
        _setup_paths()
        _patch_basicsr_degradations()
        
        logger.info("=" * 60)
        logger.info("Loading Colorize & Restore models from local directory...")
        logger.info(f"Model directory: {MODEL_DIR}")
        logger.info(f"Directory exists: {os.path.exists(MODEL_DIR)}")
        logger.info("=" * 60)
        
        # Load scratch removal model (EraseScratches)
        logger.info("Loading scratch removal model (EraseScratches)...")
        try:
            # Required local entrypoint
            erase_scratches_file = os.path.join(MODEL_DIR, "zeroscratches", "erase_scratches.py")
            if not os.path.exists(erase_scratches_file):
                # Scan the real filesystem under MODEL_DIR to locate it
                erase_scratches_file = _find_unique_file(MODEL_DIR, "erase_scratches.py")
            
            # HARD BLOCK: prevent HuggingFace runtime downloads. The zeroscratches implementation
            # imports `snapshot_download` at import time. We patch it before exec_module.
            try:
                import huggingface_hub  # type: ignore
                def _snapshot_download_local_only(repo_id: str, *args, **kwargs):  # noqa: ANN001
                    local_snapshot = os.path.join(MODEL_DIR, "weights", "zeroscratches_snapshot")
                    if not os.path.isdir(local_snapshot):
                        raise FileNotFoundError(
                            "ZeroScratches snapshot missing: "
                            f"{local_snapshot}\n\nTREE:\n{_tree_view(os.path.join(MODEL_DIR, 'weights'))}"
                        )
                    # FAIL FAST: ZeroScratches requires these exact files under the snapshot folder
                    required = [
                        os.path.join(local_snapshot, "detection", "FT_Epoch_latest.pt"),
                        os.path.join(local_snapshot, "restoration", "VAE_A_quality", "latest_net_G.pth"),
                        os.path.join(local_snapshot, "restoration", "VAE_B_scratch", "latest_net_G.pth"),
                        os.path.join(local_snapshot, "restoration", "mapping_Patch_Attention", "latest_net_mapping_net.pth"),
                    ]
                    missing = [p for p in required if not os.path.exists(p)]
                    if missing:
                        raise FileNotFoundError(
                            "ZeroScratches snapshot is incomplete. Missing:\n- "
                            + "\n- ".join(missing)
                            + f"\n\nTREE:\n{_tree_view(local_snapshot)}"
                        )
                    return local_snapshot
                huggingface_hub.snapshot_download = _snapshot_download_local_only  # type: ignore[attr-defined]
            except Exception:
                # If huggingface_hub isn't importable, the module import will fail anyway.
                pass

            import importlib.util
            spec = importlib.util.spec_from_file_location("erase_scratches_local", erase_scratches_file)
            erase_module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(erase_module)
            _eraser = erase_module.EraseScratches()
            logger.info("[OK] Scratch removal model loaded successfully")
        except Exception as e:
            logger.error(f"[ERROR] Failed to load scratch removal model: {e}")
            raise RuntimeError(f"Failed to load scratch removal model: {e}") from e
        
        # Load colorizer model
        logger.info("Loading colorization model...")
        try:
            colorizer_file = os.path.join(MODEL_DIR, "utils", "colorizer.py")
            if not os.path.exists(colorizer_file):
                colorizer_file = _find_unique_file(MODEL_DIR, "colorizer.py")

            # FAIL FAST: required OpenCV DNN assets must be present locally
            weights_dir = os.path.join(MODEL_DIR, "weights", "caffe_v2")
            required = [
                os.path.join(weights_dir, "colorization_deploy_v2.prototxt"),
                os.path.join(weights_dir, "colorization_release_v2.caffemodel"),
                os.path.join(weights_dir, "pts_in_hull.npy"),
            ]
            missing = [p for p in required if not os.path.exists(p)]
            if missing:
                raise FileNotFoundError(
                    "Missing local colorization weights:\n- "
                    + "\n- ".join(missing)
                    + f"\n\nTREE:\n{_tree_view(os.path.join(MODEL_DIR, 'weights'))}"
                )
            
            import importlib.util
            spec = importlib.util.spec_from_file_location("colorizer_local", colorizer_file)
            colorizer_module = importlib.util.module_from_spec(spec)
            
            # Set up paths for colorizer to find weights
            original_cwd = os.getcwd()
            try:
                # Change to model directory so colorizer can find weights
                os.chdir(MODEL_DIR)
                spec.loader.exec_module(colorizer_module)
            finally:
                os.chdir(original_cwd)
            
            _colorizer = colorizer_module.colorize_image
            logger.info("[OK] Colorization model loaded successfully")
        except Exception as e:
            logger.error(f"[ERROR] Failed to load colorization model: {e}")
            import traceback
            logger.error(traceback.format_exc())
            raise RuntimeError(f"Failed to load colorization model: {e}") from e
        
        # Load face enhancement model (CodeFormer)
        logger.info("Loading face enhancement model (CodeFormer)...")
        try:
            restore_file = os.path.join(MODEL_DIR, "utils", "resotre.py")
            if not os.path.exists(restore_file):
                restore_file = _find_unique_file(MODEL_DIR, "resotre.py")
            
            # CRITICAL: Ensure codeformer path is FIRST in sys.path BEFORE any imports
            codeformer_path = os.path.join(MODEL_DIR, "codeformer")
            if not os.path.isdir(codeformer_path):
                raise FileNotFoundError(f"CodeFormer folder not found at {codeformer_path}")
            if codeformer_path in sys.path:
                sys.path.remove(codeformer_path)
            sys.path.insert(0, codeformer_path)
            logger.info(f"Ensured codeformer path is first: {codeformer_path}")
            
            # CRITICAL: Patch installed basicsr.utils.misc to add get_device if missing
            # This ensures retinaface.py can import get_device even if installed package is used
            try:
                import basicsr.utils.misc as installed_misc
                if not hasattr(installed_misc, 'get_device'):
                    # Import local get_device from codeformer
                    local_misc_path = os.path.join(codeformer_path, 'basicsr', 'utils', 'misc.py')
                    if os.path.exists(local_misc_path):
                        import importlib.util
                        local_spec = importlib.util.spec_from_file_location("local_misc", local_misc_path)
                        local_misc = importlib.util.module_from_spec(local_spec)
                        local_spec.loader.exec_module(local_misc)
                        if hasattr(local_misc, 'get_device'):
                            installed_misc.get_device = local_misc.get_device
                            logger.info("Patched installed basicsr.utils.misc with get_device from local codeformer")
                    else:
                        # Fallback: create get_device function
                        def get_device_fallback(gpu_id=None):
                            if gpu_id is None:
                                gpu_str = ''
                            elif isinstance(gpu_id, int):
                                gpu_str = f':{gpu_id}'
                            else:
                                raise TypeError('Input should be int value.')
                            return torch.device('cuda' + gpu_str if torch.cuda.is_available() else 'cpu')
                        installed_misc.get_device = get_device_fallback
                        logger.info("Added get_device fallback to installed basicsr.utils.misc")
            except Exception as e:
                logger.warning(f"Could not patch installed basicsr.utils.misc: {e}")
            
            # Clear ALL basicsr modules from sys.modules to force reload from local codeformer
            for module_name in list(sys.modules.keys()):
                if module_name == "basicsr" or module_name.startswith("basicsr."):
                    del sys.modules[module_name]
            
            try:
                import importlib
                importlib.import_module("basicsr.archs.codeformer_arch")
                logger.info("Registered CodeFormer arch from local codeformer basicsr")
            except Exception as e:
                logger.warning(f"Could not import local CodeFormer arch: {e}")

            # HARD BLOCK: prevent CodeFormer weight downloads via basicsr download_util.
            # Map known URLs to local files under MODEL_DIR/weights.
            try:
                import basicsr.utils.download_util as download_util  # type: ignore
                def _load_file_from_url_local_only(url: str, model_dir: str, progress: bool = True, file_name=None):  # noqa: ANN001
                    # We only support the specific CodeFormer URLs used in resotre.py.
                    fname = os.path.basename(url)
                    local_dir = os.path.join(MODEL_DIR, model_dir)
                    local_path = os.path.join(local_dir, fname)
                    if not os.path.exists(local_path):
                        raise FileNotFoundError(
                            f"Missing local weight file: {local_path}\n\nTREE:\n{_tree_view(os.path.join(MODEL_DIR, 'weights'))}"
                        )
                    return local_path
                download_util.load_file_from_url = _load_file_from_url_local_only  # type: ignore[attr-defined]
            except Exception:
                pass
            
            # Apply patch before executing module
            _patch_basicsr_degradations()
            
            import importlib.util
            spec = importlib.util.spec_from_file_location("restore_local", restore_file)
            restore_module = importlib.util.module_from_spec(spec)
            
            spec.loader.exec_module(restore_module)
            
            # Initialize enhancer
            restore_module.load_model_once()
            _enhancer = restore_module.enhancer
            logger.info("[OK] Face enhancement model loaded successfully")
        except Exception as e:
            logger.error(f"[ERROR] Failed to load face enhancement model: {e}")
            import traceback
            logger.error(traceback.format_exc())
            raise RuntimeError(f"Failed to load face enhancement model: {e}") from e
        
        _models_loaded = True
        logger.info("=" * 60)
        logger.info("All models loaded successfully!")
        logger.info("=" * 60)
        
    except Exception as e:
        logger.error("=" * 60)
        logger.error(f"CRITICAL: Failed to load models: {e}")
        import traceback
        logger.error(traceback.format_exc())
        logger.error("=" * 60)
        raise RuntimeError(f"Model loading failed: {e}") from e


def get_colorizer_only():
    """
    Load ONLY the OpenCV DNN Caffe colorizer from the local model folder.
    Returns a callable: (image_bgr: np.ndarray) -> np.ndarray
    """
    global _colorizer
    if _colorizer is not None:
        return _colorizer

    if not os.path.isdir(MODEL_DIR):
        raise FileNotFoundError(f"MODEL_DIR not found: {MODEL_DIR}")

    colorizer_file = os.path.join(MODEL_DIR, "utils", "colorizer.py")
    if not os.path.exists(colorizer_file):
        colorizer_file = _find_unique_file(MODEL_DIR, "colorizer.py")

    weights_dir = os.path.join(MODEL_DIR, "weights", "caffe_v2")
    required = [
        os.path.join(weights_dir, "colorization_deploy_v2.prototxt"),
        os.path.join(weights_dir, "colorization_release_v2.caffemodel"),
        os.path.join(weights_dir, "pts_in_hull.npy"),
    ]
    missing = [p for p in required if not os.path.exists(p)]
    if missing:
        raise FileNotFoundError(
            "Missing local colorization weights:\n- "
            + "\n- ".join(missing)
            + f"\n\nTREE:\n{_tree_view(os.path.join(MODEL_DIR, 'weights'))}"
        )

    import importlib.util
    spec = importlib.util.spec_from_file_location("colorizer_local_only", colorizer_file)
    mod = importlib.util.module_from_spec(spec)
    old_cwd = os.getcwd()
    try:
        os.chdir(MODEL_DIR)
        spec.loader.exec_module(mod)
    finally:
        os.chdir(old_cwd)

    if not hasattr(mod, "colorize_image"):
        raise RuntimeError(f"colorize_image not found in {colorizer_file}")
    _colorizer = mod.colorize_image
    return _colorizer


def _colorize_and_restore_image(image: Image.Image) -> Image.Image:
    """
    Single pipeline function: Colorize AND Restore image in one pass.
    
    Input: Black & white OR damaged image (PIL Image)
    Output: Colorized AND restored image (PIL Image)
    
    Pipeline:
    1. Remove scratches and damage
    2. Colorize the image
    3. Enhance faces (if detected)
    
    Uses ONLY local trained models from Colorizartion_&_Restoration directory.
    NO external APIs, NO placeholders.
    
    Args:
        image: PIL Image (RGB mode)
        
    Returns:
        PIL Image: Processed image (RGB mode)
        
    Raises:
        RuntimeError: If model loading or processing fails
        ValueError: If input image is invalid
    """
    # Validate input
    if not isinstance(image, Image.Image):
        raise ValueError("Input must be a PIL Image")
    
    if image.mode != 'RGB':
        image = image.convert('RGB')
    
    # Load models (only once)
    try:
        _load_models()
    except Exception as e:
        raise RuntimeError(f"Failed to load models: {e}") from e
    
    logger.info("=" * 60)
    logger.info("Starting Colorize & Restore pipeline...")
    logger.info(f"Input: size={image.size}, mode={image.mode}")
    logger.info("=" * 60)
    
    try:
        # STEP 1: Remove scratches and damage
        logger.info("STEP 1: Removing scratches and damage...")
        try:
            scratched_array = _eraser.erase(image)
            
            # Convert to PIL Image
            if scratched_array.dtype != np.uint8:
                if scratched_array.max() <= 1.0:
                    scratched_array = (scratched_array * 255).astype(np.uint8)
                else:
                    scratched_array = scratched_array.astype(np.uint8)
            
            if len(scratched_array.shape) == 3 and scratched_array.shape[2] == 3:
                scratched_removed = Image.fromarray(scratched_array, 'RGB')
            else:
                scratched_removed = Image.fromarray(scratched_array)
            
            logger.info(f"[OK] Scratch removal completed: {scratched_removed.size}")
        except Exception as e:
            logger.error(f"[ERROR] Scratch removal failed: {e}")
            raise RuntimeError(f"Scratch removal failed: {e}") from e
        
        # STEP 2: Colorize the image
        logger.info("STEP 2: Colorizing image...")
        try:
            img_bgr = cv2.cvtColor(np.array(scratched_removed), cv2.COLOR_RGB2BGR)
            
            # Ensure colorizer is loaded
            if _colorizer is None:
                raise RuntimeError("Colorizer model not loaded")
            
            # Call colorizer (uses local OpenCV DNN Caffe model)
            colorized_bgr = _colorizer(img_bgr)
            
            # Verify output
            if colorized_bgr is None:
                raise RuntimeError("Colorizer returned None")
            
            if not isinstance(colorized_bgr, np.ndarray):
                raise RuntimeError(f"Colorizer returned invalid type: {type(colorized_bgr)}")
            
            colorized_pil = Image.fromarray(cv2.cvtColor(colorized_bgr, cv2.COLOR_BGR2RGB))
            logger.info(f"[OK] Colorization completed: {colorized_pil.size}")
        except Exception as e:
            logger.error(f"[ERROR] Colorization failed: {e}")
            import traceback
            logger.error(traceback.format_exc())
            raise RuntimeError(f"Colorization failed: {e}") from e
        
        # STEP 3: Enhance faces (if detected)
        logger.info("STEP 3: Enhancing faces...")
        try:
            result = _enhancer.enhance(colorized_pil, upscale=1)
            logger.info(f"[OK] Face enhancement completed: {result.size}")
        except Exception as e:
            logger.warning(f"[WARNING] Face enhancement failed (continuing with colorized image): {e}")
            # If face enhancement fails, return colorized image
            result = colorized_pil
        
        # Verify result
        if result is None:
            raise RuntimeError("Processing returned None")
        
        if not isinstance(result, Image.Image):
            raise RuntimeError(f"Processing returned invalid type: {type(result)}")
        
        # Ensure RGB mode
        if result.mode != 'RGB':
            result = result.convert('RGB')
        
        logger.info("=" * 60)
        logger.info("Colorize & Restore pipeline completed successfully!")
        logger.info(f"Output: size={result.size}, mode={result.mode}")
        logger.info("=" * 60)
        
        return result
        
    except RuntimeError as e:
        # Re-raise RuntimeErrors as-is (they already have good messages)
        # But avoid double-wrapping if it already says "Processing failed"
        if "Processing failed" in str(e):
            raise  # Re-raise as-is to avoid double-wrapping
        raise RuntimeError(f"Colorize & Restore: {str(e)}") from e
    except FileNotFoundError as e:
        error_msg = f"Model files not found: {e}. Please ensure Colorizartion_&_Restoration directory exists with all required model files."
        logger.error("=" * 60)
        logger.error(error_msg)
        import traceback
        logger.error(traceback.format_exc())
        logger.error("=" * 60)
        raise RuntimeError(error_msg) from e
    except Exception as e:
        # Get the actual error message, avoiding double-wrapping
        actual_error = str(e)
        if "Processing failed" in actual_error:
            # Already wrapped, use as-is
            error_msg = actual_error
        else:
            error_msg = f"Colorize & Restore processing failed: {actual_error}"
        logger.error("=" * 60)
        logger.error(f"Unexpected error in colorize_and_restore: {e}")
        import traceback
        logger.error(traceback.format_exc())
        logger.error("=" * 60)
        raise RuntimeError(error_msg) from e


def colorize_and_restore(image_path: str) -> str:
    """
    1. Scratch removal
    2. Restoration
    3. Colorization
    Returns final image path
    """
    import traceback
    
    if not image_path or not os.path.isfile(image_path):
        raise FileNotFoundError(f"Input image_path not found: {image_path}")

    # Load models (fail fast if missing)
    try:
        _load_models()
    except Exception as e:
        logger.error(f"Failed to load models for colorize_restore: {e}")
        logger.error(traceback.format_exc())
        raise RuntimeError(f"Model loading failed: {e}") from e

    img = None
    try:
        img = Image.open(image_path).convert("RGB")
        
        # Smart optimization: Auto-resize large images before processing
        max_dim = max(img.size)
        if max_dim > 1024:  # Resize if larger than 1024px for faster processing
            scale = 1024 / max_dim
            new_size = (int(img.size[0] * scale), int(img.size[1] * scale))
            logger.info(f"Auto-optimizing colorize_restore input: {img.size} -> {new_size}")
            img = img.resize(new_size, Image.Resampling.LANCZOS)
        
        # STEP 1: scratches
        logger.info("STEP 1: Removing scratches...")
        try:
            scratched_array = _eraser.erase(img)
            if scratched_array.dtype != np.uint8:
                scratched_array = (scratched_array * 255).astype(np.uint8) if scratched_array.max() <= 1.0 else scratched_array.astype(np.uint8)
            scratched = Image.fromarray(scratched_array, "RGB") if (len(scratched_array.shape) == 3 and scratched_array.shape[2] == 3) else Image.fromarray(scratched_array)
            logger.info("STEP 1: Scratch removal completed")
        except Exception as e:
            logger.error(f"STEP 1 failed (scratch removal): {e}")
            logger.error(traceback.format_exc())
            raise RuntimeError(f"Scratch removal failed: {e}") from e

        # STEP 2: restoration/enhancement
        logger.info("STEP 2: Restoring/enhancing image...")
        restored = scratched
        try:
            restored = _enhancer.enhance(scratched, upscale=1)
            logger.info("STEP 2: Restoration completed")
        except Exception as e:
            logger.error(f"STEP 2 failed (restoration): {e}")
            logger.error(traceback.format_exc())
            # Continue with scratched image if restoration fails
            logger.warning("Continuing with scratched image (restoration failed)")
            restored = scratched

        # STEP 3: colorization
        logger.info("STEP 3: Colorizing image...")
        try:
            img_bgr = cv2.cvtColor(np.array(restored.convert("RGB")), cv2.COLOR_RGB2BGR)
            if _colorizer is None:
                raise RuntimeError("Colorizer model not loaded")
            colorized_bgr = _colorizer(img_bgr)
            if colorized_bgr is None or not isinstance(colorized_bgr, np.ndarray):
                raise RuntimeError("Colorizer returned invalid output")
            out_img = Image.fromarray(cv2.cvtColor(colorized_bgr, cv2.COLOR_BGR2RGB)).convert("RGB")
            logger.info("STEP 3: Colorization completed")
        except Exception as e:
            logger.error(f"STEP 3 failed (colorization): {e}")
            logger.error(traceback.format_exc())
            raise RuntimeError(f"Colorization failed: {e}") from e

        # Save output
        out_dir = os.path.join(str(getattr(settings, "MEDIA_ROOT", "/app/media")), "tmp_colorize_restore")
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, f"colorize_restore_{uuid4().hex}.png")
        out_img.save(out_path, format="PNG", optimize=True)
        logger.info(f"Colorize & Restore completed successfully: {out_path}")
        return out_path
    except Exception as e:
        logger.error(f"Unexpected error in colorize_and_restore: {e}")
        logger.error(traceback.format_exc())
        raise
    finally:
        try:
            if img is not None:
                img.close()
        except Exception:
            pass
