"""
Compatibility fix for torchvision with basicsr.
This module must be imported before realesrgan/basicsr to fix the functional_tensor import.
"""
import sys
import types

def patch_torchvision_for_basicsr():
    """Patch torchvision.transforms to add functional_tensor submodule if missing."""
    try:
        import torchvision.transforms as transforms
        import torchvision.transforms.functional as functional
        
        # Create functional_tensor as a submodule pointing to functional
        # This works because basicsr uses: from torchvision.transforms.functional_tensor import rgb_to_grayscale
        # In newer versions, rgb_to_grayscale is in torchvision.transforms.functional
        
        # Check if functional_tensor submodule already exists
        if not hasattr(transforms, 'functional_tensor'):
            # Create a new module that routes to functional
            functional_tensor = types.ModuleType('functional_tensor')
            # Copy rgb_to_grayscale function from functional
            if hasattr(functional, 'rgb_to_grayscale'):
                functional_tensor.rgb_to_grayscale = functional.rgb_to_grayscale
            # If _functional_tensor exists, use it instead
            elif hasattr(transforms, '_functional_tensor'):
                functional_tensor = transforms._functional_tensor
            else:
                # Fallback: copy all functions that might be needed
                for attr in dir(functional):
                    if not attr.startswith('_'):
                        try:
                            setattr(functional_tensor, attr, getattr(functional, attr))
                        except:
                            pass
            
            # Attach as submodule
            transforms.functional_tensor = functional_tensor
            # Also add to sys.modules so imports work
            sys.modules['torchvision.transforms.functional_tensor'] = functional_tensor
            
    except ImportError:
        pass  # torchvision not installed, skip
    except Exception as e:
        # Silently fail if patch doesn't work
        import logging
        logging.getLogger(__name__).warning(f"Could not patch torchvision: {e}")

# Apply patch immediately when module is imported
patch_torchvision_for_basicsr()
