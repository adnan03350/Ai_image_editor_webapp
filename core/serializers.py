"""
Serializers for core app.
"""
from rest_framework import serializers
from .models import ProcessedImage


class ProcessedImageSerializer(serializers.ModelSerializer):
    """Serializer for ProcessedImage model."""
    original_image_url = serializers.SerializerMethodField()
    processed_image_url = serializers.SerializerMethodField()
    access_token = serializers.CharField(read_only=True)
    
    class Meta:
        model = ProcessedImage
        fields = (
            'id', 'original_image', 'processed_image', 'original_image_url',
            'processed_image_url', 'process_type', 'status', 'error_message',
            'parameters', 'task_id', 'access_token', 'created_at', 'completed_at'
        )
        read_only_fields = ('status', 'error_message', 'task_id', 'created_at', 'completed_at')
    
    def get_original_image_url(self, obj):
        """Return secure URL (ownership-checked) for original image."""
        if obj.original_image and obj.id:
            request = self.context.get('request')
            if request:
                from django.urls import reverse
                return request.build_absolute_uri(
                    reverse('core:serve_result_image', kwargs={'image_id': obj.id, 'image_type': 'original'})
                )
        return None
    
    def get_processed_image_url(self, obj):
        """Return secure URL (ownership-checked) for processed image."""
        if obj.processed_image and obj.id:
            request = self.context.get('request')
            if request:
                from django.urls import reverse
                return request.build_absolute_uri(
                    reverse('core:serve_result_image', kwargs={'image_id': obj.id, 'image_type': 'processed'})
                )
        return None


class ImageUploadSerializer(serializers.Serializer):
    """Serializer for image upload."""
    image = serializers.ImageField()
    process_type = serializers.ChoiceField(choices=ProcessedImage.PROCESS_TYPE_CHOICES)
    parameters = serializers.JSONField(required=False, default=dict)
