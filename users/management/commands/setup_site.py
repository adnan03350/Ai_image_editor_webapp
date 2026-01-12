"""
Management command to set up the Site for django-allauth.
"""
from django.core.management.base import BaseCommand
from django.contrib.sites.models import Site


class Command(BaseCommand):
    help = 'Set up the Site for django-allauth'

    def add_arguments(self, parser):
        parser.add_argument(
            '--domain',
            type=str,
            default='localhost:8000',
            help='Domain name for the site (default: localhost:8000)',
        )
        parser.add_argument(
            '--name',
            type=str,
            default='AI Image Editor',
            help='Display name for the site (default: AI Image Editor)',
        )

    def handle(self, *args, **options):
        domain = options['domain']
        name = options['name']
        
        site, created = Site.objects.get_or_create(
            pk=1,
            defaults={
                'domain': domain,
                'name': name,
            }
        )
        
        if not created:
            site.domain = domain
            site.name = name
            site.save()
            self.stdout.write(
                self.style.SUCCESS(f'Updated site: {site.domain} - {site.name}')
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(f'Created site: {site.domain} - {site.name}')
            )
