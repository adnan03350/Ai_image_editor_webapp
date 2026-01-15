# Production Deployment Checklist

This checklist ensures your AI Image Editor is ready for production deployment.

## Pre-Deployment Checks

### ✅ Code Quality
- [x] All imports working correctly
- [x] All URLs resolving correctly
- [x] All models functioning properly
- [x] Database migrations applied
- [x] Static files collected

### ⚠️ Security Settings (CRITICAL)

Before deploying to production, you MUST configure these settings:

1. **SECRET_KEY**: Generate a strong secret key:
   ```python
   python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```
   Set this in your `.env` file or environment variables.

2. **DEBUG**: Set to `False` in production:
   ```env
   DEBUG=False
   ```

3. **ALLOWED_HOSTS**: Add your production domain:
   ```env
   ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com
   ```

4. **Database**: Use PostgreSQL in production (not SQLite):
   ```env
   USE_SQLITE=False
   DB_NAME=your_db_name
   DB_USER=your_db_user
   DB_PASSWORD=your_secure_password
   DB_HOST=your_db_host
   DB_PORT=5432
   ```

5. **Stripe Keys**: Configure your Stripe keys:
   ```env
   STRIPE_PUBLISHABLE_KEY=pk_live_...
   STRIPE_SECRET_KEY=sk_live_...
   STRIPE_WEBHOOK_SECRET=whsec_...
   ```

6. **CORS**: Configure allowed origins:
   ```env
   CORS_ALLOWED_ORIGINS=https://yourdomain.com
   ```

## Environment Variables Required

Create a `.env` file with these variables:

```env
# Django Settings
SECRET_KEY=your-generated-secret-key-here
DEBUG=False
ALLOWED_HOSTS=yourdomain.com,www.yourdomain.com

# Database
USE_SQLITE=False
DB_NAME=ai_image_editor
DB_USER=postgres
DB_PASSWORD=your-secure-password
DB_HOST=localhost
DB_PORT=5432

# Celery/Redis
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0

# Stripe
STRIPE_PUBLISHABLE_KEY=pk_live_...
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...

# CORS
CORS_ALLOWED_ORIGINS=https://yourdomain.com

# Optional: GPU Settings
USE_CUDA=True
GPU_MEMORY_LIMIT=6144
```

## Deployment Steps

### 1. Pre-Deployment
- [ ] Run `python manage.py check --deploy` and fix any warnings
- [ ] Run `python test_project_complete.py` and ensure all tests pass
- [ ] Generate and set SECRET_KEY
- [ ] Set DEBUG=False
- [ ] Configure ALLOWED_HOSTS
- [ ] Set up PostgreSQL database
- [ ] Configure Stripe keys (live keys for production)
- [ ] Set up Redis for Celery

### 2. Database Setup
- [ ] Create PostgreSQL database
- [ ] Run migrations: `python manage.py migrate`
- [ ] Create superuser: `python manage.py createsuperuser`
- [ ] Set up subscription plans: `python manage.py setup_plans`
- [ ] Configure Google OAuth (if using): `python manage.py setup_google_oauth`

### 3. Static Files
- [ ] Run `python manage.py collectstatic --noinput`
- [ ] Verify static files are served correctly

### 4. Celery Setup
- [ ] Start Redis server
- [ ] Start Celery worker: `celery -A config worker --loglevel=info`
- [ ] Start Celery beat (if using scheduled tasks): `celery -A config beat --loglevel=info`

### 5. Server Setup
- [ ] Configure web server (Nginx/Apache)
- [ ] Set up SSL certificate (HTTPS)
- [ ] Configure reverse proxy
- [ ] Test server startup

### 6. Post-Deployment
- [ ] Test user registration
- [ ] Test user login
- [ ] Test image upload
- [ ] Test image processing
- [ ] Test payment flow
- [ ] Test subscription management
- [ ] Verify static files loading
- [ ] Check error logs
- [ ] Set up monitoring

## Security Checklist

- [ ] SECRET_KEY is strong and unique
- [ ] DEBUG=False
- [ ] ALLOWED_HOSTS configured
- [ ] HTTPS enabled
- [ ] SSL certificate valid
- [ ] Database credentials secure
- [ ] Stripe keys are live keys (not test keys)
- [ ] Environment variables not committed to git
- [ ] `.env` file in `.gitignore`
- [ ] Firewall configured
- [ ] Regular backups scheduled

## Monitoring

Set up monitoring for:
- [ ] Application errors (Sentry recommended)
- [ ] Server uptime
- [ ] Database performance
- [ ] Celery task queue
- [ ] Disk space
- [ ] Memory usage

## Backup Strategy

- [ ] Database backups (daily recommended)
- [ ] Media files backup
- [ ] AI models backup (if custom)
- [ ] Test restore procedure

## Testing After Deployment

Test these critical paths:
- [ ] Homepage loads
- [ ] User can register
- [ ] User can login
- [ ] User can upload image
- [ ] Image processing works
- [ ] Payment checkout works
- [ ] Subscription activation works
- [ ] Admin panel accessible
- [ ] Static files load
- [ ] API endpoints work

## Common Issues & Solutions

### Issue: Static files not loading
**Solution**: Run `python manage.py collectstatic --noinput`

### Issue: Database connection error
**Solution**: Check database credentials and ensure database is running

### Issue: Celery not processing tasks
**Solution**: Check Redis connection and ensure Celery worker is running

### Issue: 500 errors
**Solution**: Check DEBUG=False and review error logs

### Issue: CSRF errors
**Solution**: Ensure CSRF_COOKIE_SECURE=True when using HTTPS

## Support Resources

- Django Deployment: https://docs.djangoproject.com/en/stable/howto/deployment/
- Gunicorn: https://gunicorn.org/
- Nginx: https://nginx.org/en/docs/
- Celery: https://docs.celeryproject.org/

## Notes

- Always test in staging environment first
- Keep dependencies updated
- Monitor logs regularly
- Set up automated backups
- Document any custom configurations
