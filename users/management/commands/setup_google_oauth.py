"""
Management command to set up Google OAuth Social Application.
"""
from django.core.management.base import BaseCommand
from django.contrib.sites.models import Site
from allauth.socialaccount.models import SocialApp
import os


class Command(BaseCommand):
    help = 'Set up Google OAuth Social Application from environment variables'

    def add_arguments(self, parser):
        parser.add_argument(
            '--client-id',
            type=str,
            help='Google OAuth Client ID (or set GOOGLE_OAUTH_CLIENT_ID env var)',
        )
        parser.add_argument(
            '--client-secret',
            type=str,
            help='Google OAuth Client Secret (or set GOOGLE_OAUTH_CLIENT_SECRET env var)',
        )

    def handle(self, *args, **options):
        # Get credentials from arguments or environment variables
        client_id = options.get('client_id') or os.environ.get('GOOGLE_OAUTH_CLIENT_ID')
        client_secret = options.get('client_secret') or os.environ.get('GOOGLE_OAUTH_CLIENT_SECRET')
        
        if not client_id or not client_secret:
            self.stdout.write(
                self.style.ERROR(
                    'Error: Google OAuth credentials not provided.\n'
                    'Either use --client-id and --client-secret arguments, or\n'
                    'set GOOGLE_OAUTH_CLIENT_ID and GOOGLE_OAUTH_CLIENT_SECRET environment variables.'
                )
            )
            self.stdout.write(
                self.style.WARNING(
                    '\nAlternatively, you can add the Social Application manually:\n'
                    '1. Go to /admin/socialaccount/socialapp/\n'
                    '2. Click "Add social application"\n'
                    '3. Provider: Google\n'
                    '4. Enter your Client ID and Secret\n'
                    '5. Select your site and save'
                )
            )
            return
        
        # Get the site
        try:
            site = Site.objects.get(pk=1)
        except Site.DoesNotExist:
            self.stdout.write(
                self.style.ERROR('Error: Site not found. Run "python manage.py setup_site" first.')
            )
            return
        
        # Create or update Social Application
        social_app, created = SocialApp.objects.get_or_create(
            provider='google',
            defaults={
                'name': 'Google',
                'client_id': client_id,
                'secret': client_secret,
            }
        )
        
        if not created:
            social_app.client_id = client_id
            social_app.secret = client_secret
            social_app.save()
            self.stdout.write(
                self.style.SUCCESS(f'Updated Google OAuth Social Application')
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(f'Created Google OAuth Social Application')
            )
        
        # Add site to social app
        if site not in social_app.sites.all():
            social_app.sites.add(site)
            self.stdout.write(
                self.style.SUCCESS(f'Linked to site: {site.domain}')
            )
        
        self.stdout.write(
            self.style.SUCCESS(
                f'\n[SUCCESS] Google OAuth is now configured!\n'
                f'   Client ID: {client_id[:20]}...\n'
                f'   Site: {site.domain}\n'
                f'\nYou can now test Google sign-in at /auth/login/'
            )
        )
