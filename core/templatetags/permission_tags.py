"""
Template tags for permission checks.
"""
from django import template

register = template.Library()


@register.filter
def can_use(user, method_name):
    """Check if user can use a method."""
    from core.permissions import can_use_method
    return can_use_method(user, method_name)


@register.filter
def get_item(dictionary, key):
    """Get item from dictionary by key."""
    return dictionary.get(key, False)
