# Deployment Checklist

## Pre-Deployment

- [ ] Set `DEBUG=False` in `.env`
- [ ] Set strong `SECRET_KEY` in `.env`
- [ ] Configure `ALLOWED_HOSTS` with your domain
- [ ] Set secure database passwords
- [ ] Configure Redis connection
- [ ] Set up SSL certificates (for HTTPS)
- [ ] Configure CORS settings if needed
- [ ] Set GPU settings if using CUDA

## Database Setup

- [ ] Create PostgreSQL database
- [ ] Run migrations: `python manage.py migrate`
- [ ] Create superuser: `python manage.py createsuperuser`
- [ ] Set up database backups

## Model Setup

- [ ] Download AI models: `python download_models.py`
- [ ] Verify model files in `ai_models/` directory
- [ ] Test model loading (optional)

## Static Files

- [ ] Collect static files: `python manage.py collectstatic --noinput`
- [ ] Verify static files in `staticfiles/` directory
- [ ] Configure Nginx for static file serving

## Services

- [ ] Start PostgreSQL
- [ ] Start Redis
- [ ] Start Celery worker: `celery -A config worker --loglevel=info`
- [ ] Start Django/Gunicorn server
- [ ] Configure Nginx reverse proxy

## Docker Deployment

- [ ] Build Docker images: `docker-compose build`
- [ ] Start containers: `docker-compose up -d`
- [ ] Run migrations: `docker-compose exec web python manage.py migrate`
- [ ] Create superuser: `docker-compose exec web python manage.py createsuperuser`
- [ ] Download models: `docker-compose exec web python download_models.py`
- [ ] Verify all containers are running: `docker-compose ps`

## Testing

- [ ] Test user registration
- [ ] Test user login
- [ ] Test image upload
- [ ] Test each processing option
- [ ] Test image download
- [ ] Test history page
- [ ] Test API endpoints (if using API)
- [ ] Test error handling
- [ ] Test large file uploads
- [ ] Test GPU/CPU fallback (if applicable)

## Monitoring

- [ ] Set up log rotation
- [ ] Configure monitoring (optional)
- [ ] Set up error tracking (optional)
- [ ] Configure backup schedule

## Security

- [ ] Enable HTTPS
- [ ] Configure firewall rules
- [ ] Set up rate limiting (optional)
- [ ] Review security headers
- [ ] Verify file upload restrictions
- [ ] Test CSRF protection

## Performance

- [ ] Enable Gzip compression
- [ ] Configure caching (optional)
- [ ] Optimize database queries
- [ ] Monitor memory usage
- [ ] Monitor GPU usage (if applicable)

## Documentation

- [ ] Update domain in documentation
- [ ] Document custom configurations
- [ ] Create runbook for operations

## Final Verification

- [ ] All services running
- [ ] Application accessible
- [ ] No errors in logs
- [ ] User authentication working
- [ ] Image processing working
- [ ] File uploads working
- [ ] Downloads working
- [ ] History page working

## Rollback Plan

- [ ] Document rollback procedure
- [ ] Keep backup of previous version
- [ ] Test rollback procedure

## Post-Deployment

- [ ] Monitor application logs
- [ ] Monitor error rates
- [ ] Monitor performance metrics
- [ ] Gather user feedback
- [ ] Document any issues
