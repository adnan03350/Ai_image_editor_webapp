"""
URLs for AI services app.
"""
from django.urls import path
from .views import (
    upload_and_process,
    get_process_status,
    enhance_image,
    super_resolution,
    colorize,
    denoise,
    sharpen,
    remove_background,
    enhance_face,
    restore_photo,
    colorize_restore,
    compress,
    convert_format,
)

app_name = 'ai_services'

urlpatterns = [
    path('upload/', upload_and_process, name='upload_and_process'),
    path('status/<int:image_id>/', get_process_status, name='get_process_status'),
    path('enhance/', enhance_image, name='enhance'),
    path('super-resolution/', super_resolution, name='super_resolution'),
    path('colorize/', colorize, name='colorize'),
    path('denoise/', denoise, name='denoise'),
    path('sharpen/', sharpen, name='sharpen'),
    path('remove-background/', remove_background, name='remove_background'),
    path('enhance-face/', enhance_face, name='enhance_face'),
    path('restore-photo/', restore_photo, name='restore_photo'),
    path('colorize-restore/', colorize_restore, name='colorize_restore'),
    path('compress/', compress, name='compress'),
    path('convert/', convert_format, name='convert_format'),
]
