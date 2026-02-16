"""
SEO views: robots.txt, sitemap.xml.
"""
from django.http import HttpResponse
from django.contrib.sitemaps import Sitemap
from django.urls import reverse
from content.data import BLOG_POSTS, GUIDES


def robots_txt(request):
    """Dynamic robots.txt: allow content pages, disallow tool/account pages."""
    base_url = 'https://www.colorify.pro'
    if request.get_host() and 'colorify' in request.get_host():
        base_url = f"https://{request.get_host()}"
    content = f"""User-agent: *
Allow: /

Disallow: /dashboard
Disallow: /methods/
Disallow: /result/
Disallow: /history/
Disallow: /process/
Disallow: /auth/
Disallow: /accounts/
Disallow: /api/
Disallow: /admin/

Sitemap: {base_url}/sitemap.xml
"""
    return HttpResponse(content, content_type='text/plain')


class StaticSitemap(Sitemap):
    """Static content pages for sitemap."""
    changefreq = 'monthly'
    priority = 0.8

    def items(self):
        return [
            ('core:dashboard', {}),
            ('core:about_us', {}),
            ('core:how_it_works', {}),
            ('core:faq', {}),
            ('core:contact_us', {}),
            ('core:privacy_policy', {}),
            ('core:terms_and_conditions', {}),
            ('core:editorial_policy', {}),
            ('content:blog_index', {}),
            ('content:guides_index', {}),
        ]

    def location(self, item):
        return reverse(item[0], kwargs=item[1])


class BlogSitemap(Sitemap):
    """Blog post sitemap."""
    changefreq = 'weekly'
    priority = 0.7

    def items(self):
        return BLOG_POSTS

    def location(self, item):
        return f"/blog/{item['slug']}/"

    def lastmod(self, item):
        from datetime import datetime
        try:
            return datetime.strptime(item.get('date', '2024-02-01'), '%Y-%m-%d')
        except (ValueError, TypeError):
            return None


class GuidesSitemap(Sitemap):
    """Guides sitemap."""
    changefreq = 'monthly'
    priority = 0.8

    def items(self):
        return GUIDES

    def location(self, item):
        return f"/guides/{item['slug']}/"
