"""
Real-ESRGAN Upscaler Module
============================
Production-ready image super-resolution using Real-ESRGAN (x4plus).

Features:
  - Global singleton model: loaded once, reused across all requests.
  - Thread-safe initialisation via double-checked locking.
  - Automatic GPU / CPU detection with graceful fallback.
  - FP16 (half precision) on GPU for faster inference.
  - Tile-based inference to prevent OOM on large images.
  - In-memory processing (no disk I/O for inference).
  - Configurable upscale factor (2x or 4x).
  - Processing-time measurement and logging.

Public API:
  upscale_image_real_esrgan(image_input, outscale=4) -> PIL.Image.Image

Usage:
  from ai_services.real_esrgan import upscale_image_real_esrgan
  result = upscale_image_real_esrgan(pil_image, outscale=4)
"""

import gc
import logging
import os
import sys
import threading
import time
import types
from pathlib import Path

import cv2
import numpy as np
import torch
from PIL import Image

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------
MODEL_NAME = "RealESRGAN_x4plus.pth"
MODEL_URL = (
    "https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/"
    "RealESRGAN_x4plus.pth"
)

# Tile sizes – larger tiles are faster but use more memory.
# GPU can handle 0 (no tiling) for most images; CPU needs tiles.
GPU_TILE_SIZE = 0       # 0 = no tiling (fastest on GPU)
CPU_TILE_SIZE = 384     # 384 px tiles – good balance of speed and quality
TILE_PAD = 10           # overlap pixels between tiles

# Maximum input dimension before we auto-downscale.
# Output = input × 4, so these caps control the max output size.
GPU_MAX_INPUT = 1024    # output ≈ 4096 px
CPU_MAX_INPUT = 768     # output ≈ 3072 px

# ---------------------------------------------------------------------------
# Singleton model holder
# ---------------------------------------------------------------------------
_upscaler = None          # RealESRGANer instance (or None)
_upscaler_lock = threading.Lock()
_upscaler_device = None   # 'cuda' | 'cpu'


def _detect_device() -> torch.device:
    """Return CUDA device if available and usable, otherwise CPU."""
    if torch.cuda.is_available():
        try:
            mem_mb = torch.cuda.get_device_properties(0).total_memory / (1024 ** 2)
            if mem_mb >= 2048:
                logger.info(
                    "Real-ESRGAN: using CUDA (%.0f MB VRAM, FP16=%s)",
                    mem_mb,
                    torch.cuda.get_device_capability(0)[0] >= 7,
                )
                return torch.device("cuda:0")
            logger.warning(
                "Real-ESRGAN: GPU has only %.0f MB VRAM, falling back to CPU", mem_mb
            )
        except Exception as exc:
            logger.warning("Real-ESRGAN: CUDA probe failed (%s), using CPU", exc)
    logger.info("Real-ESRGAN: using CPU device")
    return torch.device("cpu")


def _ensure_degradations_module():
    """
    Patch ``basicsr.data.degradations`` so that Real-ESRGAN imports
    succeed even on newer basicsr versions where the sub-module was
    removed.
    """
    try:
        from scipy import special as sp_special
    except ImportError:
        sp_special = None

    mod = types.ModuleType("degradations")

    if sp_special is not None:
        def circular_lowpass_kernel(cutoff, kernel_size, pad_to=0):
            assert kernel_size % 2 == 1, "Kernel size must be odd."
            kernel = np.fromfunction(
                lambda x, y: cutoff
                * sp_special.j1(
                    cutoff
                    * np.sqrt(
                        (x - (kernel_size - 1) / 2) ** 2
                        + (y - (kernel_size - 1) / 2) ** 2
                    )
                )
                / (
                    2
                    * np.pi
                    * np.sqrt(
                        (x - (kernel_size - 1) / 2) ** 2
                        + (y - (kernel_size - 1) / 2) ** 2
                    )
                ),
                [kernel_size, kernel_size],
            )
            kernel[(kernel_size - 1) // 2, (kernel_size - 1) // 2] = (
                cutoff ** 2 / (4 * np.pi)
            )
            kernel = kernel / np.sum(kernel)
            if pad_to > kernel_size:
                pad_size = (pad_to - kernel_size) // 2
                kernel = np.pad(kernel, ((pad_size, pad_size), (pad_size, pad_size)))
            return kernel

        mod.circular_lowpass_kernel = circular_lowpass_kernel

    try:
        import basicsr.data

        if not hasattr(basicsr.data, "degradations"):
            basicsr.data.degradations = mod
            sys.modules["basicsr.data.degradations"] = mod
        elif not hasattr(basicsr.data.degradations, "circular_lowpass_kernel"):
            if sp_special is not None:
                basicsr.data.degradations.circular_lowpass_kernel = (
                    mod.circular_lowpass_kernel
                )
    except (ImportError, AttributeError):
        sys.modules["basicsr.data.degradations"] = mod


def _download_model(model_path: Path) -> None:
    """Download model weights if missing or corrupted."""
    import requests as _requests

    should_download = False

    if not model_path.exists():
        should_download = True
        logger.info("Real-ESRGAN model not found – downloading …")
    else:
        # Quick sanity check: try loading the state dict header
        try:
            ckpt = torch.load(str(model_path), map_location="cpu", weights_only=False)
            if not isinstance(ckpt, dict) or (
                "params" not in ckpt and "params_ema" not in ckpt
            ):
                raise ValueError("checkpoint missing params key")
        except Exception as exc:
            logger.warning("Model file appears corrupted (%s) – re-downloading …", exc)
            should_download = True

    if not should_download:
        return

    model_path.parent.mkdir(parents=True, exist_ok=True)
    resp = _requests.get(MODEL_URL, stream=True, timeout=300)
    resp.raise_for_status()
    total = int(resp.headers.get("content-length", 0))
    downloaded = 0

    with open(model_path, "wb") as fp:
        for chunk in resp.iter_content(chunk_size=8192):
            fp.write(chunk)
            downloaded += len(chunk)
            if total and downloaded % (10 * 1024 * 1024) < 8192:
                logger.info(
                    "Downloading Real-ESRGAN model: %.1f / %.1f MB (%.0f%%)",
                    downloaded / 1e6,
                    total / 1e6,
                    downloaded / total * 100,
                )

    logger.info("Real-ESRGAN model saved to %s", model_path)


def _load_model() -> None:
    """
    Load (or reload) the Real-ESRGAN model into the global singleton.
    Thread-safe via double-checked locking.
    """
    global _upscaler, _upscaler_device

    if _upscaler is not None:
        return  # already loaded

    with _upscaler_lock:
        if _upscaler is not None:
            return  # another thread loaded it while we waited

        t0 = time.time()
        logger.info("Real-ESRGAN: loading model …")

        # 1. Patch compatibility modules
        _ensure_degradations_module()

        # 2. Detect device
        device = _detect_device()
        _upscaler_device = device.type
        is_gpu = device.type == "cuda"

        # 3. Resolve model path
        from django.conf import settings as django_settings

        models_dir = getattr(
            django_settings, "AI_MODELS_DIR", Path(__file__).resolve().parent.parent / "ai_models"
        )
        models_dir = Path(models_dir)
        model_path = models_dir / MODEL_NAME

        # 4. Download if needed
        _download_model(model_path)

        # 5. Build RRDBNet architecture (RealESRGAN_x4plus)
        from basicsr.archs.rrdbnet_arch import RRDBNet

        net = RRDBNet(
            num_in_ch=3,
            num_out_ch=3,
            num_feat=64,
            num_block=23,
            num_grow_ch=32,
            scale=4,
        )

        # 6. Build RealESRGANer wrapper
        from realesrgan import RealESRGANer

        tile = GPU_TILE_SIZE if is_gpu else CPU_TILE_SIZE

        _upscaler = RealESRGANer(
            scale=4,
            model_path=str(model_path),
            model=net,
            tile=tile,
            tile_pad=TILE_PAD,
            pre_pad=0,
            half=is_gpu,  # FP16 on GPU
            gpu_id=0 if is_gpu else None,
        )

        elapsed = time.time() - t0
        logger.info(
            "Real-ESRGAN model loaded in %.1fs (device=%s, tile=%s, half=%s)",
            elapsed,
            _upscaler_device,
            tile,
            is_gpu,
        )


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------

def _resize_if_needed(img: Image.Image, max_dim: int) -> tuple:
    """
    Down-scale ``img`` so its longest side ≤ ``max_dim``, preserving aspect
    ratio.  Returns ``(resized_image, was_resized, original_size)``.
    """
    w, h = img.size
    if max(w, h) <= max_dim:
        return img, False, (w, h)

    scale = max_dim / max(w, h)
    new_w = max(1, int(w * scale))
    new_h = max(1, int(h * scale))
    logger.debug("Real-ESRGAN: auto-resize %dx%d → %dx%d", w, h, new_w, new_h)
    return img.resize((new_w, new_h), Image.Resampling.LANCZOS), True, (w, h)


def _free_memory(is_gpu: bool) -> None:
    """Best-effort memory cleanup."""
    gc.collect()
    if is_gpu:
        try:
            torch.cuda.empty_cache()
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def upscale_image_real_esrgan(
    image_input,
    outscale: int = 4,
) -> Image.Image:
    """
    Upscale an image using Real-ESRGAN.

    Parameters
    ----------
    image_input : PIL.Image.Image | np.ndarray
        Input image (RGB PIL Image or HWC uint8 numpy array).
    outscale : int, optional
        Upscale factor.  Accepted values: **2** or **4** (default 4).

    Returns
    -------
    PIL.Image.Image
        The upscaled RGB image.

    Raises
    ------
    ValueError
        If ``outscale`` is not 2 or 4, or input format is unsupported.
    RuntimeError
        If inference fails after GPU→CPU fallback.
    """
    if outscale not in (2, 4):
        raise ValueError(f"outscale must be 2 or 4, got {outscale}")

    # ------------------------------------------------------------------
    # 1. Ensure global model is loaded
    # ------------------------------------------------------------------
    _load_model()

    is_gpu = _upscaler_device == "cuda"
    t_start = time.time()

    # ------------------------------------------------------------------
    # 2. Normalise input to RGB PIL Image
    # ------------------------------------------------------------------
    if isinstance(image_input, np.ndarray):
        if image_input.ndim == 2:
            image_input = cv2.cvtColor(image_input, cv2.COLOR_GRAY2RGB)
        elif image_input.shape[2] == 4:
            image_input = cv2.cvtColor(image_input, cv2.COLOR_BGRA2RGB)
        image_input = Image.fromarray(image_input)

    if not isinstance(image_input, Image.Image):
        raise ValueError(
            f"Unsupported input type: {type(image_input)}. "
            "Expected PIL.Image.Image or numpy.ndarray."
        )

    # Ensure RGB
    if image_input.mode == "RGBA":
        bg = Image.new("RGB", image_input.size, (255, 255, 255))
        bg.paste(image_input, mask=image_input.split()[3])
        image_input = bg
    elif image_input.mode != "RGB":
        image_input = image_input.convert("RGB")

    # ------------------------------------------------------------------
    # 3. Smart resize – cap input but GUARANTEE output > original
    # ------------------------------------------------------------------
    orig_w, orig_h = image_input.size
    max_dim = GPU_MAX_INPUT if is_gpu else CPU_MAX_INPUT

    # The output will be input_dim * outscale.  We must ensure:
    #   (a) input_dim <= max_dim  (memory safety)
    #   (b) output_dim >= original_dim  (user gets a bigger image)
    # If (b) would be violated, increase the allowed input size so the
    # output is at least as large as the original.
    min_input_needed = max(orig_w, orig_h) / outscale
    effective_max = max(max_dim, int(min_input_needed) + 1)

    img_resized, was_resized, original_size = _resize_if_needed(image_input, effective_max)

    logger.info(
        "Real-ESRGAN: input %dx%d%s → upscale %dx (device=%s, expected output ≈ %dx%d)",
        orig_w,
        orig_h,
        f" (resized to {img_resized.size[0]}x{img_resized.size[1]})" if was_resized else "",
        outscale,
        _upscaler_device,
        img_resized.size[0] * outscale,
        img_resized.size[1] * outscale,
    )

    # ------------------------------------------------------------------
    # 4. Convert to BGR numpy (Real-ESRGAN expects BGR)
    # ------------------------------------------------------------------
    img_bgr = cv2.cvtColor(np.array(img_resized), cv2.COLOR_RGB2BGR)

    # Free PIL objects we no longer need
    del img_resized
    _free_memory(is_gpu)

    # ------------------------------------------------------------------
    # 5. Run inference (with GPU → CPU fallback)
    # ------------------------------------------------------------------
    output_bgr = _run_inference(img_bgr, outscale, is_gpu)

    del img_bgr
    _free_memory(is_gpu)

    # ------------------------------------------------------------------
    # 6. Convert result back to RGB PIL Image
    # ------------------------------------------------------------------
    output_rgb = cv2.cvtColor(output_bgr, cv2.COLOR_BGR2RGB)
    del output_bgr

    result = Image.fromarray(output_rgb)
    del output_rgb
    gc.collect()

    elapsed = time.time() - t_start
    logger.info(
        "Real-ESRGAN: completed in %.1fs – output %dx%d",
        elapsed,
        result.size[0],
        result.size[1],
    )

    return result


def _run_inference(img_bgr: np.ndarray, outscale: int, is_gpu: bool) -> np.ndarray:
    """
    Run Real-ESRGAN inference.  If GPU fails (OOM etc.), transparently
    retry on CPU.
    """
    try:
        with torch.no_grad():
            output, _ = _upscaler.enhance(img_bgr, outscale=outscale)
        return output
    except (torch.cuda.OutOfMemoryError, RuntimeError) as exc:
        if not is_gpu:
            raise RuntimeError(f"Real-ESRGAN CPU inference failed: {exc}") from exc

        logger.warning(
            "Real-ESRGAN: GPU inference failed (%s) – retrying on CPU …", exc
        )
        _free_memory(True)

        # Rebuild upscaler on CPU for this request
        return _cpu_fallback_inference(img_bgr, outscale)


def _cpu_fallback_inference(img_bgr: np.ndarray, outscale: int) -> np.ndarray:
    """One-off CPU inference when GPU fails."""
    from basicsr.archs.rrdbnet_arch import RRDBNet
    from realesrgan import RealESRGANer
    from django.conf import settings as django_settings

    models_dir = Path(
        getattr(django_settings, "AI_MODELS_DIR", Path(__file__).resolve().parent.parent / "ai_models")
    )
    model_path = models_dir / MODEL_NAME

    net = RRDBNet(
        num_in_ch=3, num_out_ch=3, num_feat=64,
        num_block=23, num_grow_ch=32, scale=4,
    )

    cpu_upscaler = RealESRGANer(
        scale=4,
        model_path=str(model_path),
        model=net,
        tile=CPU_TILE_SIZE,
        tile_pad=TILE_PAD,
        pre_pad=0,
        half=False,
        gpu_id=None,
    )

    with torch.no_grad():
        output, _ = cpu_upscaler.enhance(img_bgr, outscale=outscale)

    del cpu_upscaler
    gc.collect()
    return output


# ---------------------------------------------------------------------------
# Model lifecycle helpers (used by model_manager / preload)
# ---------------------------------------------------------------------------

def preload_model() -> None:
    """Eagerly load the model (call at server startup)."""
    _load_model()


def is_loaded() -> bool:
    """Return True if the model singleton is ready."""
    return _upscaler is not None
