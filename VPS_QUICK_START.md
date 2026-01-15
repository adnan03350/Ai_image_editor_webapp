# 🚀 VPS Quick Start - 5 Minute Setup

## Prerequisites
- VPS with Ubuntu/Debian
- SSH access
- 4GB+ RAM recommended

## Quick Commands

```bash
# 1. Connect to VPS
ssh root@your-server-ip

# 2. Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh && sh get-docker.sh
apt install -y docker-compose-plugin

# 3. Clone repo
cd /opt
git clone https://github.com/adnan03350/Ai_image_editor_webapp.git
cd Ai_image_editor_webapp

# 4. Create .env file
cp env.production.example .env
nano .env  # Edit with your settings (see below)

# 5. Generate SECRET_KEY
python3 -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
# Copy output to .env SECRET_KEY

# 6. Build and start
docker compose build
docker compose up -d

# 7. Run migrations
sleep 10
docker compose exec web python manage.py migrate
docker compose exec web python manage.py collectstatic --noinput

# 8. Create admin
docker compose exec web python manage.py createsuperuser

# 9. Check status
docker compose ps
docker compose logs -f web
```

## Minimum .env Configuration

```env
DEBUG=False
SECRET_KEY=<generated-key>
ALLOWED_HOSTS=your-server-ip,your-domain.com
USE_SQLITE=False
DB_NAME=ai_image_editor
DB_USER=postgres
DB_PASSWORD=<strong-password>
DB_HOST=db
DB_PORT=5432
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0
USE_CUDA=False
```

## Access Your App

- **Without domain:** `http://your-server-ip:8000`
- **With Nginx:** `http://your-server-ip` (port 80)

## Next Steps

1. Set up domain name (optional)
2. Configure SSL with Let's Encrypt
3. Set up firewall: `ufw allow 80,443,22/tcp && ufw enable`

See `VPS_DEPLOYMENT_GUIDE.md` for detailed instructions.
