# Production Deployment Guide

## Quick Start - Choose Your Platform

### 🚀 Option 1: Railway (Easiest - Recommended)

**Time: 15 minutes | Cost: $5-20/month**

1. **Sign up**: https://railway.app
2. **Connect GitHub**: Deploy from `adnan03350/Ai_image_editor_webapp`
3. **Add Services**:
   - PostgreSQL (auto-configured)
   - Redis (or use Upstash)
4. **Set Environment Variables** (see below)
5. **Deploy**: Auto-deploys on git push

**Railway automatically:**
- Detects Dockerfile
- Provides database connection strings
- Handles SSL/HTTPS
- Provides free `.railway.app` domain

---

### 🌐 Option 2: Render

**Time: 20 minutes | Cost: $7-25/month**

1. **Sign up**: https://render.com
2. **Create Web Service**: Connect GitHub repo
3. **Add PostgreSQL & Redis** services
4. **Set Environment Variables**
5. **Deploy**: Auto-deploys on push

---

### 🐳 Option 3: Docker on VPS (Full Control)

**Time: 30-60 minutes | Cost: $5-40/month**

Best for: DigitalOcean, Linode, Vultr, AWS EC2

See detailed steps below.

---

## Step-by-Step: Docker on VPS

### 1. Prepare Your Server

```bash
# Connect to your server
ssh root@your-server-ip

# Update system
sudo apt update && sudo apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# Install Docker Compose
sudo apt install docker-compose-plugin -y

# Logout and login again for docker group to take effect
```

### 2. Clone Repository

```bash
git clone https://github.com/adnan03350/Ai_image_editor_webapp.git
cd Ai_image_editor_webapp
```

### 3. Create Production .env File

```bash
# Copy example
cp .env.example .env

# Generate secret key
python3 -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"

# Edit .env file
nano .env
```

**Required .env settings:**
```env
DEBUG=False
SECRET_KEY=<generated-secret-key>
ALLOWED_HOSTS=your-domain.com,your-server-ip

USE_SQLITE=False
DB_NAME=ai_image_editor
DB_USER=postgres
DB_PASSWORD=<strong-password>
DB_HOST=db
DB_PORT=5432

CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0

STRIPE_PUBLISHABLE_KEY=pk_live_...
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...

CORS_ALLOWED_ORIGINS=https://your-domain.com
```

### 4. Update Nginx Configuration

Edit `nginx.conf`:
- Replace `server_name _;` with `server_name your-domain.com;`
- Uncomment HTTPS section if using SSL

### 5. Build and Start Services

```bash
# Build and start all services
docker-compose up -d --build

# Check status
docker-compose ps

# View logs
docker-compose logs -f
```

### 6. Run Database Migrations

```bash
docker-compose exec web python manage.py migrate
```

### 7. Create Superuser

```bash
docker-compose exec web python manage.py createsuperuser
```

### 8. Collect Static Files

```bash
docker-compose exec web python manage.py collectstatic --noinput
```

### 9. Download AI Models (Optional)

```bash
docker-compose exec web python download_models.py
```

### 10. Set Up SSL with Let's Encrypt

```bash
# Install Certbot
sudo apt install certbot python3-certbot-nginx -y

# Get SSL certificate
sudo certbot certonly --standalone -d your-domain.com

# Copy certificates to project
sudo mkdir -p ssl
sudo cp /etc/letsencrypt/live/your-domain.com/fullchain.pem ssl/cert.pem
sudo cp /etc/letsencrypt/live/your-domain.com/privkey.pem ssl/key.pem
sudo chmod 644 ssl/cert.pem
sudo chmod 600 ssl/key.pem
```

### 11. Update Nginx for HTTPS

Uncomment HTTPS section in `nginx.conf` and update:
- `server_name your-domain.com;`
- Certificate paths

### 12. Restart Services

```bash
docker-compose restart
```

---

## Environment Variables Checklist

Copy these to your platform's environment variables:

```env
# Required
DEBUG=False
SECRET_KEY=<generate-new-key>
ALLOWED_HOSTS=your-domain.com

# Database
USE_SQLITE=False
DB_NAME=ai_image_editor
DB_USER=postgres
DB_PASSWORD=<strong-password>
DB_HOST=<database-host>
DB_PORT=5432

# Redis
CELERY_BROKER_URL=redis://<redis-host>:6379/0
CELERY_RESULT_BACKEND=redis://<redis-host>:6379/0

# Stripe
STRIPE_PUBLISHABLE_KEY=pk_live_...
STRIPE_SECRET_KEY=sk_live_...
STRIPE_WEBHOOK_SECRET=whsec_...

# CORS
CORS_ALLOWED_ORIGINS=https://your-domain.com

# Optional
USE_CUDA=True
GPU_MEMORY_LIMIT=6144
PORT=8000
```

---

## Post-Deployment Verification

### 1. Check Application
- [ ] Visit your domain - homepage loads
- [ ] User registration works
- [ ] User login works
- [ ] Image upload works
- [ ] Image processing works
- [ ] Static files load (CSS, JS, images)

### 2. Check Admin Panel
- [ ] Visit `/admin/`
- [ ] Login with superuser
- [ ] All models are accessible

### 3. Check Services
```bash
# Check all services are running
docker-compose ps

# Check logs for errors
docker-compose logs web
docker-compose logs celery
docker-compose logs db
docker-compose logs redis
```

### 4. Test Image Processing
- [ ] Upload test image
- [ ] Try Super Resolution
- [ ] Try Colorize & Restore
- [ ] Try Face Enhancement
- [ ] Check results are generated

---

## Maintenance Commands

```bash
# View logs
docker-compose logs -f web
docker-compose logs -f celery

# Restart services
docker-compose restart

# Update code
git pull
docker-compose up -d --build

# Run migrations
docker-compose exec web python manage.py migrate

# Create backup
docker-compose exec db pg_dump -U postgres ai_image_editor > backup_$(date +%Y%m%d).sql

# Access Django shell
docker-compose exec web python manage.py shell

# Access database
docker-compose exec db psql -U postgres ai_image_editor
```

---

## Security Checklist

- [ ] `DEBUG=False` in production
- [ ] Strong `SECRET_KEY` generated
- [ ] `ALLOWED_HOSTS` configured
- [ ] HTTPS/SSL enabled
- [ ] Strong database passwords
- [ ] Stripe keys are production keys (pk_live_, sk_live_)
- [ ] Environment variables set (not hardcoded)
- [ ] Firewall configured (UFW on Ubuntu)
- [ ] Regular backups scheduled

---

## Troubleshooting

### Application not accessible
```bash
# Check if services are running
docker-compose ps

# Check logs
docker-compose logs web

# Check nginx
docker-compose logs nginx
```

### Database connection error
```bash
# Check database is running
docker-compose ps db

# Check database logs
docker-compose logs db

# Verify .env DB settings
```

### Static files not loading
```bash
# Recollect static files
docker-compose exec web python manage.py collectstatic --noinput

# Check nginx static file config
docker-compose exec nginx nginx -t
```

### Celery not working
```bash
# Check celery logs
docker-compose logs celery

# Check redis connection
docker-compose exec redis redis-cli ping
```

---

## Need Help?

1. Check logs: `docker-compose logs -f`
2. Check service status: `docker-compose ps`
3. Restart services: `docker-compose restart`
4. View specific service: `docker-compose logs web`

---

## Next Steps

1. ✅ Set up monitoring (Sentry, Uptime Robot)
2. ✅ Configure backups (automated database backups)
3. ✅ Set up domain email (for user notifications)
4. ✅ Configure CDN (for static/media files)
5. ✅ Set up analytics (Google Analytics)
