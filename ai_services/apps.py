"""
App configuration for ai_services.
"""
from django.apps import AppConfig


class AiServicesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'ai_services'
    
    def ready(self):
        """Preload all AI models when Django starts (non-blocking)."""
        import logging
        import threading
        import time
        
        logger = logging.getLogger(__name__)
        
        # Only preload in production/worker processes, not during migrations
        import sys
        if 'migrate' in sys.argv or 'makemigrations' in sys.argv or 'collectstatic' in sys.argv:
            logger.info("Skipping model preload during migrations/static collection")
            return
        
        try:
            # Import here to avoid circular imports
            from .model_manager import preload_all_models
            
            # Preload models in background thread to avoid blocking startup
            def preload_async():
                try:
                    # Small delay to ensure Django is fully initialized
                    time.sleep(2)
                    preload_all_models()
                except Exception as e:
                    logger.error(f"Error preloading models: {e}")
                    import traceback
                    logger.error(traceback.format_exc())
                    # Don't crash - models will load on first request
            
            # Start preloading in background (daemon thread won't block shutdown)
            thread = threading.Thread(target=preload_async, daemon=True, name="ModelPreloader")
            thread.start()
            logger.info("Model preloading started in background thread (non-blocking)")
            
        except Exception as e:
            logger.warning(f"Could not start model preloading: {e}")
            # Don't crash - models will load on first request
