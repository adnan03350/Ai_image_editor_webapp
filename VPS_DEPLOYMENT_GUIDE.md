# 🚀 VPS Deployment Guide - Complete Step-by-Step

## Prerequisites

- VPS with Ubuntu 20.04+ or Debian 11+
- At least 4GB RAM (8GB+ recommended for AI models)
- 20GB+ disk space
- Root or sudo access
- Domain name (optional, but recommended)

## Recommended VPS Providers

1. **DigitalOcean** - $6-12/month (1-2GB RAM), $24/month (4GB RAM)
2. **Linode** - $12/month (2GB RAM), $24/month (4GB RAM)
3. **Vultr** - $6-12/month (1-2GB RAM), $24/month (4GB RAM)
4. **Hetzner** - €4.15/month (2GB RAM), €8.30/month (4GB RAM)

## Step 1: Connect to Your VPS

```bash
ssh root@your-server-ip
# Or if using a non-root user:
ssh username@your-server-ip
```

## Step 2: Update System

```bash
# Update package list
apt update && apt upgrade -y

# Install essential tools
apt install -y curl wget git nano
```

## Step 3: Install Docker

```bash
# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh

# Add current user to docker group (if not root)
usermod -aG docker $USER

# Install Docker Compose plugin
apt install -y docker-compose-plugin

# Verify installation
docker --version
docker compose version
```

## Step 4: Clone Your Repository

```bash
# Clone the repository
cd /opt  # or /home/your-username
git clone https://github.com/adnan03350/Ai_image_editor_webapp.git
cd Ai_image_editor_webapp
```

## Step 5: Create Environment File

```bash
# Copy example file
cp env.production.example .env

# Generate secret key
python3 -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
# Copy the output

# Edit .env file
nano .env
```

**Fill in these values in `.env`:**

```env
# Django Settings
DEBUG=False
SECRET_KEY=<paste-generated-secret-key-here>
ALLOWED_HOSTS=your-domain.com,www.your-domain.com,your-server-ip

# Database (will use Docker PostgreSQL)
USE_SQLITE=False
DB_NAME=ai_image_editor
DB_USER=postgres
DB_PASSWORD=<create-strong-password>
DB_HOST=db
DB_PORT=5432

# Redis (for Celery)
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0

# Stripe (optional - add your keys)
STRIPE_PUBLISHABLE_KEY=
STRIPE_SECRET_KEY=
STRIPE_WEBHOOK_SECRET=

# GPU Settings (set to False if no GPU)
USE_CUDA=False
GPU_MEMORY_LIMIT=6144

# Logging
DJANGO_LOG_LEVEL=INFO
```

**Save and exit:** `Ctrl+X`, then `Y`, then `Enter`

## Step 6: Update Docker Compose for VPS

The `docker-compose.yml` is already configured, but we'll use more workers on VPS:

```bash
# Edit docker-compose.yml to use more workers
nano docker-compose.yml
```

Change the web service command to use more workers (2-4 workers for VPS):

```yaml
web:
  build: .
  command: >
    sh -c "python manage.py migrate &&
           python manage.py collectstatic --noinput &&
           gunicorn --bind 0.0.0.0:8000 --workers 2 --timeout 300 config.wsgi:application"
```

## Step 7: Build and Start Services

```bash
# Build Docker images (this will take 10-15 minutes)
docker compose build

# Start all services
docker compose up -d

# Check if services are running
docker compose ps
```

## Step 8: Run Migrations

```bash
# Wait a few seconds for database to be ready
sleep 10

# Run migrations
docker compose exec web python manage.py migrate

# Collect static files
docker compose exec web python manage.py collectstatic --noinput
```

## Step 9: Create Superuser

```bash
# Create admin user
docker compose exec web python manage.py createsuperuser
```

## Step 10: Configure Nginx (Optional but Recommended)

If you have a domain name:

```bash
# Install Certbot for SSL
apt install -y certbot python3-certbot-nginx

# Edit nginx.conf if needed
nano nginx.conf

# Restart nginx
docker compose restart nginx
```

## Step 11: Set Up SSL (If Using Domain)

```bash
# Get SSL certificate
certbot --nginx -d your-domain.com -d www.your-domain.com

# Auto-renewal is set up automatically
```

## Step 12: Verify Deployment

1. **Check services:**
   ```bash
   docker compose ps
   ```

2. **Check logs:**
   ```bash
   docker compose logs -f web
   ```

3. **Visit your site:**
   - If using domain: `https://your-domain.com`
   - If using IP: `http://your-server-ip:8000`

## Step 13: Set Up Firewall (Important!)

```bash
# Install UFW
apt install -y ufw

# Allow SSH
ufw allow 22/tcp

# Allow HTTP
ufw allow 80/tcp

# Allow HTTPS
ufw allow 443/tcp

# Enable firewall
ufw enable

# Check status
ufw status
```

## Useful Commands

```bash
# View logs
docker compose logs -f web
docker compose logs -f celery

# Restart services
docker compose restart web
docker compose restart celery

# Stop all services
docker compose down

# Start all services
docker compose up -d

# Rebuild after code changes
docker compose build web
docker compose up -d web

# Access Django shell
docker compose exec web python manage.py shell

# Access database
docker compose exec db psql -U postgres -d ai_image_editor
```

## Troubleshooting

### Port Already in Use
```bash
# Check what's using port 8000
lsof -i :8000
# Or
netstat -tulpn | grep 8000
```

### Out of Memory
- Increase VPS RAM
- Reduce Gunicorn workers in docker-compose.yml
- Use smaller images for processing

### Database Connection Failed
```bash
# Check database logs
docker compose logs db

# Restart database
docker compose restart db
```

## Next Steps

1. ✅ Test image processing
2. ✅ Set up domain name (if not done)
3. ✅ Configure SSL certificate
4. ✅ Set up monitoring (optional)
5. ✅ Configure backups (optional)

## Support

If you encounter issues:
1. Check logs: `docker compose logs -f`
2. Check service status: `docker compose ps`
3. Verify environment variables: `docker compose exec web env`
