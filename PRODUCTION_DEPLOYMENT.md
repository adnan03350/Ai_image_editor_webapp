# Production Deployment Guide

This guide covers deploying the AI Image Editor to production on various platforms.

## Quick Platform Comparison

| Platform | Difficulty | Cost | Best For |
|----------|-----------|------|----------|
| **Railway** | ⭐ Easy | $5-20/mo | Quick deployment, auto-scaling |
| **Render** | ⭐ Easy | $7-25/mo | Simple setup, free tier available |
| **DigitalOcean App Platform** | ⭐⭐ Medium | $12-25/mo | Docker support, good docs |
| **VPS (Ubuntu)** | ⭐⭐⭐ Hard | $5-40/mo | Full control, custom setup |
| **AWS/GCP/Azure** | ⭐⭐⭐⭐ Very Hard | Variable | Enterprise, complex needs |

## Option 1: Railway (Recommended - Easiest)

Railway is the easiest platform for deploying Django apps with Docker.

### Steps:

1. **Sign up at Railway**: https://railway.app

2. **Install Railway CLI** (optional):
   ```bash
   npm i -g @railway/cli
   railway login
   ```

3. **Create New Project**:
   - Go to Railway dashboard
   - Click "New Project"
   - Select "Deploy from GitHub repo"
   - Choose your repository: `adnan03350/Ai_image_editor_webapp`

4. **Configure Environment Variables**:
   - Go to your service → Variables
   - Add all variables from `.env.example`
   - **Important**: Generate a strong SECRET_KEY:
     ```python
     python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
     ```

5. **Add Services**:
   - **PostgreSQL**: Add PostgreSQL service (Railway provides this)
   - **Redis**: Add Redis service (or use Upstash Redis)
   - **Web**: Your Django app (auto-detected from Dockerfile)

6. **Configure Database**:
   - Railway provides connection strings automatically
   - Update `DB_HOST`, `DB_USER`, `DB_PASSWORD` from Railway's PostgreSQL service

7. **Deploy**:
   - Railway will auto-deploy on git push
   - Or manually trigger from dashboard

8. **Run Setup Commands**:
   ```bash
   railway run python manage.py migrate
   railway run python manage.py createsuperuser
   railway run python download_models.py
   railway run python manage.py collectstatic --noinput
   ```

9. **Get Your Domain**:
   - Railway provides a free `.railway.app` domain
   - Or add your custom domain in settings

### Railway Pricing:
- **Hobby Plan**: $5/month (500 hours free, then $0.01/hour)
- **Pro Plan**: $20/month (unlimited hours)

---

## Option 2: Render

Render is another easy platform with a free tier.

### Steps:

1. **Sign up at Render**: https://render.com

2. **Create New Web Service**:
   - Connect your GitHub repository
   - Select "Docker" as environment
   - Build command: (auto-detected)
   - Start command: `gunicorn --bind 0.0.0.0:$PORT --workers 2 --timeout 300 config.wsgi:application`

3. **Add PostgreSQL Database**:
   - Create new PostgreSQL database
   - Note the connection string

4. **Add Redis**:
   - Create new Redis instance
   - Note the connection URL

5. **Configure Environment Variables**:
   - Add all variables from `.env.example`
   - Set `PORT` to `$PORT` (Render provides this)

6. **Deploy**:
   - Render auto-deploys on git push

### Render Pricing:
- **Free Tier**: Limited hours/month
- **Starter**: $7/month
- **Standard**: $25/month

---

## Option 3: DigitalOcean App Platform

Good balance of ease and control.

### Steps:

1. **Sign up at DigitalOcean**: https://www.digitalocean.com

2. **Create App**:
   - Connect GitHub repository
   - Select "Docker" as source type
   - DigitalOcean will detect `Dockerfile`

3. **Add Database**:
   - Add PostgreSQL managed database
   - Add Redis managed database

4. **Configure Environment Variables**:
   - Add all from `.env.example`

5. **Deploy**:
   - Auto-deploys on git push

### DigitalOcean Pricing:
- **Basic**: $12/month
- **Professional**: $25/month

---

## Option 4: VPS (Ubuntu Server) - Full Control

Deploy on your own VPS server (DigitalOcean, Linode, AWS EC2, etc.)

### Prerequisites:
- Ubuntu 20.04+ server
- Domain name (optional but recommended)
- SSH access

### Steps:

1. **Connect to Server**:
   ```bash
   ssh root@your-server-ip
   ```

2. **Update System**:
   ```bash
   sudo apt update && sudo apt upgrade -y
   ```

3. **Install Docker**:
   ```bash
   curl -fsSL https://get.docker.com -o get-docker.sh
   sudo sh get-docker.sh
   sudo usermod -aG docker $USER
   ```

4. **Install Docker Compose**:
   ```bash
   sudo apt install docker-compose-plugin
   ```

5. **Clone Repository**:
   ```bash
   git clone https://github.com/adnan03350/Ai_image_editor_webapp.git
   cd Ai_image_editor_webapp
   ```

6. **Create .env File**:
   ```bash
   cp .env.example .env
   nano .env  # Edit with your settings
   ```

7. **Generate Secret Key**:
   ```bash
   python3 -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```

8. **Update .env**:
   - Set `DEBUG=False`
   - Set `SECRET_KEY` (from step 7)
   - Set `ALLOWED_HOSTS=your-domain.com,your-ip`
   - Set database passwords

9. **Build and Start**:
   ```bash
   docker-compose up -d --build
   ```

10. **Run Migrations**:
    ```bash
    docker-compose exec web python manage.py migrate
    ```

11. **Create Superuser**:
    ```bash
    docker-compose exec web python manage.py createsuperuser
    ```

12. **Download Models**:
    ```bash
    docker-compose exec web python download_models.py
    ```

13. **Set Up SSL (Let's Encrypt)**:
    ```bash
    sudo apt install certbot python3-certbot-nginx
    sudo certbot --nginx -d your-domain.com
    ```

14. **Update Nginx Config**:
    - Edit `nginx.conf` with your domain
    - Uncomment HTTPS section
    - Update SSL certificate paths

15. **Restart Services**:
    ```bash
    docker-compose restart
    ```

### VPS Providers:
- **DigitalOcean**: $6-40/month
- **Linode**: $5-40/month
- **Vultr**: $6-40/month
- **AWS EC2**: Pay-as-you-go

---

## Post-Deployment Checklist

After deploying, verify:

- [ ] Application is accessible
- [ ] HTTPS is working (if using custom domain)
- [ ] User registration works
- [ ] User login works
- [ ] Image upload works
- [ ] Image processing works
- [ ] Static files are loading
- [ ] Database is connected
- [ ] Redis/Celery is working
- [ ] Admin panel is accessible
- [ ] Error logging is working

## Monitoring

### Recommended Tools:
- **Sentry**: Error tracking (free tier available)
- **Uptime Robot**: Uptime monitoring (free)
- **Google Analytics**: User analytics

## Backup Strategy

1. **Database Backups**:
   ```bash
   # Automated backup script
   docker-compose exec db pg_dump -U postgres ai_image_editor > backup_$(date +%Y%m%d).sql
   ```

2. **Media Files**: Backup `/media` directory regularly

3. **Model Files**: Backup `/ai_models` directory (if custom models)

## Troubleshooting

### Common Issues:

1. **502 Bad Gateway**:
   - Check if Django server is running
   - Check logs: `docker-compose logs web`

2. **Static Files Not Loading**:
   - Run: `python manage.py collectstatic --noinput`
   - Check Nginx static file configuration

3. **Database Connection Error**:
   - Verify database credentials in `.env`
   - Check if database service is running

4. **Celery Not Working**:
   - Check Redis connection
   - Verify Celery worker is running: `docker-compose logs celery`

## Security Best Practices

1. ✅ Use strong SECRET_KEY
2. ✅ Set DEBUG=False
3. ✅ Use HTTPS
4. ✅ Configure ALLOWED_HOSTS
5. ✅ Use strong database passwords
6. ✅ Enable firewall (UFW on Ubuntu)
7. ✅ Keep dependencies updated
8. ✅ Regular backups
9. ✅ Monitor logs for errors
10. ✅ Use environment variables for secrets

## Need Help?

- Check logs: `docker-compose logs -f`
- Check service status: `docker-compose ps`
- Restart services: `docker-compose restart`
- View Django logs: `docker-compose logs web`
