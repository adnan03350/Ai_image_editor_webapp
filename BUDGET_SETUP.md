# 💰 Budget VPS Setup Guide (€4-6/month)

## Recommended: Hetzner Cloud (€4.15/month)

**Why Hetzner:**
- Cheapest reliable option
- 2GB RAM (minimum but workable)
- Good performance
- Easy to upgrade later

**Sign up:** https://www.hetzner.com/cloud

## Step 1: Create Hetzner VPS

1. Go to https://www.hetzner.com/cloud
2. Sign up (free account)
3. Create new project
4. Add server:
   - **Location:** Choose closest to you
   - **Image:** Ubuntu 22.04
   - **Type:** CX11 (€4.15/month - 2GB RAM)
   - **SSH Key:** Add your SSH key (or use password)
5. Click "Create & Buy Now"

## Step 2: Connect to VPS

```bash
ssh root@your-hetzner-ip
# Or if using SSH key:
ssh root@your-hetzner-ip -i ~/.ssh/your-key
```

## Step 3: Quick Setup (Budget Mode)

```bash
# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh && sh get-docker.sh
apt install -y docker-compose-plugin python3

# Clone repo
cd /opt
git clone https://github.com/adnan03350/Ai_image_editor_webapp.git
cd Ai_image_editor_webapp

# Create .env (use SQLite to save memory)
cat > .env << EOF
DEBUG=False
SECRET_KEY=$(python3 -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())")
ALLOWED_HOSTS=your-server-ip
USE_SQLITE=True
USE_CUDA=False
EOF

# Use budget docker-compose (less memory)
docker compose -f docker-compose.budget.yml build
docker compose -f docker-compose.budget.yml up -d

# Wait and run migrations
sleep 15
docker compose -f docker-compose.budget.yml exec web python manage.py migrate
docker compose -f docker-compose.budget.yml exec web python manage.py collectstatic --noinput

# Create admin
docker compose -f docker-compose.budget.yml exec web python manage.py createsuperuser
```

## Budget Configuration Features

✅ **Uses SQLite** (no PostgreSQL = less memory)
✅ **1 Gunicorn worker** (less memory)
✅ **No Celery** (process synchronously = less memory)
✅ **Memory limits** set for each service
✅ **Alpine images** (smaller Docker images)

## Access Your App

Visit: `http://your-hetzner-ip:8000`

## Memory Usage Breakdown (2GB VPS)

- Web service: ~1.5GB (with AI models loaded)
- PostgreSQL: ~256MB
- Redis: ~128MB
- Nginx: ~64MB
- System: ~200MB
- **Total: ~2.1GB** (slightly over, but Docker will manage)

## If You Run Out of Memory

1. **Upgrade to 4GB:** Hetzner €8.30/month
2. **Or use SQLite only:** Remove PostgreSQL
3. **Or process smaller images:** Already limited to 1024px

## Upgrade Path

When you have more budget:
1. Upgrade to 4GB RAM VPS (€8.30/month)
2. Use full `docker-compose.yml` (with Celery)
3. Process larger images (up to 2048px)

## Cost Summary

| Option | Monthly Cost | RAM | Works? |
|--------|-------------|-----|--------|
| Hetzner CX11 | €4.15 | 2GB | ✅ Yes (budget mode) |
| Hetzner CX21 | €8.30 | 4GB | ✅ Yes (recommended) |
| Contabo VPS | €4.99 | 4GB | ✅ Yes (best value) |

## My Recommendation

**Start with Hetzner CX11 (€4.15/month)** - It will work with budget configuration!

If you need better performance later, upgrade to CX21 (€8.30/month).
