"""
Admin configuration for core app.
"""
from django.contrib import admin
from .models import ProcessedImage


@admin.register(ProcessedImage)
class ProcessedImageAdmin(admin.ModelAdmin):
    """Admin for ProcessedImage model."""
    list_display = ('user', 'process_type', 'status', 'created_at', 'completed_at')
    list_filter = ('status', 'process_type', 'created_at')
    search_fields = ('user__username', 'process_type')
    readonly_fields = ('created_at', 'completed_at', 'task_id')
