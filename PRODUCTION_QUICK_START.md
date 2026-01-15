# 🚀 Production Quick Start Guide

## Choose Your Deployment Method

### Method 1: Railway (Easiest - 5 minutes)

1. Go to https://railway.app
2. Click "New Project" → "Deploy from GitHub repo"
3. Select: `adnan03350/Ai_image_editor_webapp`
4. Railway auto-detects Dockerfile
5. Add PostgreSQL service (Railway provides)
6. Add Redis service (or use Upstash)
7. Set environment variables (see below)
8. Deploy! ✅

**Environment Variables for Railway:**
```
DEBUG=False
SECRET_KEY=<generate-new>
ALLOWED_HOSTS=*.railway.app
USE_SQLITE=False
DB_HOST=<from-postgres-service>
DB_NAME=<from-postgres-service>
DB_USER=<from-postgres-service>
DB_PASSWORD=<from-postgres-service>
CELERY_BROKER_URL=<from-redis-service>
CELERY_RESULT_BACKEND=<from-redis-service>
STRIPE_PUBLISHABLE_KEY=pk_live_...
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...
```

---

### Method 2: Render (10 minutes)

1. Go to https://render.com
2. New → Web Service
3. Connect GitHub: `adnan03350/Ai_image_editor_webapp`
4. Environment: **Docker**
5. Build Command: (auto-detected)
6. Start Command: `gunicorn --bind 0.0.0.0:$PORT --workers 2 --timeout 300 config.wsgi:application`
7. Add PostgreSQL database
8. Add Redis instance
9. Set environment variables
10. Deploy! ✅

---

### Method 3: Docker on VPS (30 minutes)

**Prerequisites:**
- Ubuntu 20.04+ server
- Domain name (optional)
- SSH access

**Steps:**

```bash
# 1. Connect to server
ssh root@your-server-ip

# 2. Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# 3. Install Docker Compose
sudo apt install docker-compose-plugin -y

# 4. Clone repository
git clone https://github.com/adnan03350/Ai_image_editor_webapp.git
cd Ai_image_editor_webapp

# 5. Create .env file
cp .env.example .env
nano .env  # Edit with your settings

# 6. Generate secret key
python3 -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
# Copy output to .env SECRET_KEY

# 7. Deploy
chmod +x deploy_production.sh
./deploy_production.sh

# 8. Create superuser
docker-compose exec web python manage.py createsuperuser

# 9. Set up SSL (if using domain)
sudo apt install certbot python3-certbot-nginx -y
sudo certbot certonly --standalone -d your-domain.com
# Copy certificates to ssl/ directory
# Update nginx.conf with your domain
# Restart: docker-compose restart
```

---

## Required Environment Variables

Create `.env` file with these:

```env
# Django
DEBUG=False
SECRET_KEY=<generate-with-command-below>
ALLOWED_HOSTS=your-domain.com,your-ip

# Database
USE_SQLITE=False
DB_NAME=ai_image_editor
DB_USER=postgres
DB_PASSWORD=<strong-password>
DB_HOST=db  # or your-db-host
DB_PORT=5432

# Redis
CELERY_BROKER_URL=redis://redis:6379/0  # or your-redis-url
CELERY_RESULT_BACKEND=redis://redis:6379/0

# Stripe
STRIPE_PUBLISHABLE_KEY=pk_live_...
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...

# CORS
CORS_ALLOWED_ORIGINS=https://your-domain.com
```

**Generate Secret Key:**
```bash
python3 -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

---

## Post-Deployment Checklist

- [ ] Application accessible
- [ ] HTTPS working (if using domain)
- [ ] User registration works
- [ ] User login works
- [ ] Image upload works
- [ ] Image processing works
- [ ] Admin panel accessible (`/admin/`)
- [ ] Static files loading
- [ ] Database connected
- [ ] Celery/Redis working

---

## Quick Commands

```bash
# View logs
docker-compose logs -f

# Restart services
docker-compose restart

# Run migrations
docker-compose exec web python manage.py migrate

# Create superuser
docker-compose exec web python manage.py createsuperuser

# Collect static files
docker-compose exec web python manage.py collectstatic --noinput

# Check status
docker-compose ps
```

---

## Need Help?

- Check logs: `docker-compose logs -f web`
- Check service status: `docker-compose ps`
- Restart: `docker-compose restart`
- Full guide: See `PRODUCTION_SETUP.md`
