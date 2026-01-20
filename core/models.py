"""
Models for core app - image processing history.
"""
from django.db import models
from django.conf import settings
import secrets


class ProcessedImage(models.Model):
    """Model to store processed image history."""
    
    PROCESSING_STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('processing', 'Processing'),
        ('completed', 'Completed'),
        ('failed', 'Failed'),
    ]
    
    PROCESS_TYPE_CHOICES = [
        ('enhance', 'Enhancement'),
        ('super_resolution', 'Super Resolution'),
        ('colorize', 'Colorization'),
        ('denoise', 'Denoising'),
        ('sharpen', 'Sharpening'),
        ('remove_background', 'Background Removal'),
        ('face_enhance', 'Face Enhancement'),
        # Kept for backward compatibility with existing migrations/UI (currently disabled in UI)
        ('photo_restoration', 'Old Photo Restoration'),
        ('colorize_restore', 'Colorize and Restore'),
        ('compress', 'Compression'),
        ('convert', 'Format Conversion'),
    ]
    
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='processed_images', null=True, blank=True)
    original_image = models.ImageField(upload_to='originals/')
    processed_image = models.ImageField(upload_to='processed/', null=True, blank=True)
    process_type = models.CharField(max_length=50, choices=PROCESS_TYPE_CHOICES)
    status = models.CharField(max_length=20, choices=PROCESSING_STATUS_CHOICES, default='pending')
    error_message = models.TextField(null=True, blank=True)
    parameters = models.JSONField(default=dict, blank=True)
    task_id = models.CharField(max_length=255, null=True, blank=True)
    # Used to securely allow status/result polling without relying on browser sessions.
    # This fixes production issues where cookies are blocked (HTTP vs HTTPS, iOS quirks, etc.).
    access_token = models.CharField(max_length=128, unique=True, null=True, blank=True, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['status']),
            models.Index(fields=['-created_at']),
        ]
    
    def __str__(self):
        username = self.user.username if self.user else "Anonymous"
        return f"{username} - {self.process_type} - {self.created_at}"

    def save(self, *args, **kwargs):
        if not self.access_token:
            # URL-safe, unguessable token for anonymous polling.
            # (We store it even for authenticated users to keep behavior consistent.)
            self.access_token = secrets.token_urlsafe(32)
        return super().save(*args, **kwargs)
