"""
Model Manager - Preloads all AI models at startup for maximum performance.
Ensures models are loaded once and reused across all requests.
"""
import logging
import threading
import torch
from django.conf import settings

logger = logging.getLogger(__name__)

# Global model cache - loaded once at startup
_model_cache = {}
_model_lock = threading.Lock()
_models_loaded = False


def preload_all_models():
    """
    Preload all AI models at server startup.
    This ensures models are ready immediately when requests arrive.
    """
    global _models_loaded, _model_cache
    
    if _models_loaded:
        logger.info("Models already preloaded, skipping...")
        return
    
    with _model_lock:
        if _models_loaded:
            return
        
        logger.info("=" * 60)
        logger.info("PRELOADING ALL AI MODELS FOR MAXIMUM PERFORMANCE")
        logger.info("=" * 60)
        
        try:
            # Preload Super Resolution model
            try:
                from .services import SuperResolutionService
                service = SuperResolutionService()
                service.load_model()
                _model_cache['super_resolution'] = service
                logger.info("✅ Super Resolution model preloaded")
            except Exception as e:
                logger.warning(f"⚠️  Super Resolution model preload failed: {e}")
            
            # Preload Background Removal model
            try:
                from .services import BackgroundRemovalService
                service = BackgroundRemovalService()
                service.load_model()
                _model_cache['remove_background'] = service
                logger.info("✅ Background Removal model preloaded")
            except Exception as e:
                logger.warning(f"⚠️  Background Removal model preload failed: {e}")
            
            # Preload Colorization model
            try:
                from .services import ColorizationService
                service = ColorizationService()
                service.load_model()
                _model_cache['colorize'] = service
                logger.info("✅ Colorization model preloaded")
            except Exception as e:
                logger.warning(f"⚠️  Colorization model preload failed: {e}")
            
            # Preload Background Removal model (already has shared session, just ensure it's loaded)
            try:
                from .services import BackgroundRemovalService
                service = BackgroundRemovalService()
                service.load_model()
                _model_cache['remove_background'] = service
                logger.info("✅ Background Removal model preloaded")
            except Exception as e:
                logger.warning(f"⚠️  Background Removal model preload failed: {e}")
            
            # Preload Colorize & Restore models
            try:
                from .colorize_and_restore import _load_models
                _load_models()
                _model_cache['colorize_restore'] = True
                logger.info("✅ Colorize & Restore models preloaded")
            except Exception as e:
                logger.warning(f"⚠️  Colorize & Restore models preload failed: {e}")
            
            # Preload Face Enhancement model (if available)
            try:
                from .services import FaceEnhancementService
                service = FaceEnhancementService()
                service.load_model()
                _model_cache['face_enhancement'] = service
                logger.info("✅ Face Enhancement model preloaded")
            except Exception as e:
                logger.warning(f"⚠️  Face Enhancement model preload failed: {e}")
            
            # Warm up GPU if available
            if torch.cuda.is_available():
                try:
                    # Warm up GPU with a dummy tensor operation
                    dummy = torch.randn(1, 3, 64, 64).cuda()
                    _ = dummy * 2
                    del dummy
                    torch.cuda.empty_cache()
                    logger.info("✅ GPU warmed up and ready")
                except Exception as e:
                    logger.warning(f"⚠️  GPU warmup failed: {e}")
            
            _models_loaded = True
            logger.info("=" * 60)
            logger.info("✅ ALL MODELS PRELOADED - READY FOR REQUESTS")
            logger.info("=" * 60)
            
        except Exception as e:
            logger.error(f"❌ Critical error during model preloading: {e}")
            import traceback
            logger.error(traceback.format_exc())


def get_cached_service(service_name):
    """Get a preloaded service instance from cache."""
    return _model_cache.get(service_name)


def is_model_loaded(service_name):
    """Check if a model is preloaded."""
    return service_name in _model_cache
