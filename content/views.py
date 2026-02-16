"""
Views for content hub (blog, guides).
"""
import json
from django.shortcuts import render
from django.http import Http404

from .data import BLOG_POSTS, GUIDES


def _get_by_slug(items, slug):
    for item in items:
        if item['slug'] == slug:
            return item
    return None


def blog_index(request):
    """Blog index - list all posts."""
    context = {
        'posts': BLOG_POSTS,
        'content_word_count': 500,  # Index page has substantial content
    }
    return render(request, 'content/blog_index.html', context)


def blog_post(request, slug):
    """Single blog post."""
    post = _get_by_slug(BLOG_POSTS, slug)
    if not post:
        raise Http404
    article_schema = {
        "@context": "https://schema.org",
        "@type": "Article",
        "headline": post['title'],
        "description": post.get('meta_description', post['title']),
        "datePublished": post.get('date', ''),
        "publisher": {"@type": "Organization", "name": "Colorify.pro", "url": "https://www.colorify.pro"},
    }
    context = {
        'post': post,
        'content_word_count': post['word_count'],
        'article_schema_json': json.dumps(article_schema),
    }
    return render(request, 'content/blog_post.html', context)


def guides_index(request):
    """Guides index - list all guides."""
    context = {
        'guides': GUIDES,
        'content_word_count': 500,
    }
    return render(request, 'content/guides_index.html', context)


def guide_detail(request, slug):
    """Single guide."""
    guide = _get_by_slug(GUIDES, slug)
    if not guide:
        raise Http404
    context = {
        'guide': guide,
        'content_word_count': guide['word_count'],
    }
    return render(request, 'content/guide_detail.html', context)
