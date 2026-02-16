"""
URLs for content app (blog, guides).
"""
from django.urls import path
from . import views

app_name = 'content'

urlpatterns = [
    path('blog/', views.blog_index, name='blog_index'),
    path('blog/<slug:slug>/', views.blog_post, name='blog_post'),
    path('guides/', views.guides_index, name='guides_index'),
    path('guides/<slug:slug>/', views.guide_detail, name='guide_detail'),
]
