"""
Permission checks for image processing methods.

For now, the web app is **fully free** and all methods are available.
We only require authentication when a user attempts to upload/process an image.
"""


def can_use_method(user, method_name):
    """All methods are available (free mode)."""
    return True


def get_allowed_methods(user):
    """
    Get list of method names that the user can use.
    
    Args:
        user: Django User object
    
    Returns:
        list: List of method names the user can access
    """
    all_methods = [
        'super_resolution',
        'colorize',
        'colorize_restore',
        'face_enhance',
        'remove_background',
        'denoise',
        'sharpen',
        'compress',
        'convert',
    ]
    
    return all_methods
