"""
App configuration for ai_services.
"""
from django.apps import AppConfig


class AiServicesConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'ai_services'
    
    def ready(self):
        """Preload all AI models when Django starts."""
        import logging
        logger = logging.getLogger(__name__)
        
        try:
            # Import here to avoid circular imports
            from .model_manager import preload_all_models
            
            # Preload models in background thread to avoid blocking startup
            import threading
            def preload_async():
                try:
                    preload_all_models()
                except Exception as e:
                    logger.error(f"Error preloading models: {e}")
            
            # Start preloading in background
            thread = threading.Thread(target=preload_async, daemon=True)
            thread.start()
            logger.info("Model preloading started in background thread")
            
        except Exception as e:
            logger.warning(f"Could not preload models: {e}")
