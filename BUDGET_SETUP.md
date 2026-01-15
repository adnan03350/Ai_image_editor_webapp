# 💰 Budget VPS Setup Guide (€4-6/month)

## Recommended: Contabo VPS (€4.99/month) ⭐ BEST VALUE

**Why Contabo:**
- **Best value:** 4GB RAM for only €4.99/month
- More RAM than Hetzner 2GB option (for just €0.84 more!)
- Better performance for AI models
- 2 vCPU (better than 1 vCPU)
- 50GB SSD (more storage)

**Sign up:** https://www.contabo.com/en/vps/

## Step 1: Create Contabo VPS

1. Go to https://www.contabo.com/en/vps/
2. Sign up (free account)
3. Choose **VPS S SSD** (€4.99/month)
   - **Location:** Choose closest to you (Germany or US)
   - **OS:** Ubuntu 22.04
   - **Specs:** 4GB RAM, 2 vCPU, 50GB SSD
4. Complete purchase
5. Wait for server to be provisioned (5-10 minutes)
6. You'll receive email with:
   - Server IP address
   - Root password (save this!)

## Step 2: Connect to VPS

```bash
ssh root@your-contabo-ip
# Enter the root password from email when prompted
```

## Step 3: Quick Setup (Contabo - 4GB RAM)

Since Contabo has 4GB RAM, you can use the **full configuration** (with PostgreSQL and better performance):

```bash
# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh && sh get-docker.sh
apt install -y docker-compose-plugin python3

# Clone repo
cd /opt
git clone https://github.com/adnan03350/Ai_image_editor_webapp.git
cd Ai_image_editor_webapp

# Create .env file
cp env.production.example .env

# Generate SECRET_KEY
python3 -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
# Copy the output

# Edit .env file
nano .env
```

**Fill in .env with these values:**
```env
DEBUG=False
SECRET_KEY=<paste-generated-key>
ALLOWED_HOSTS=your-contabo-ip,your-domain.com
USE_SQLITE=False
DB_NAME=ai_image_editor
DB_USER=postgres
DB_PASSWORD=<create-strong-password>
DB_HOST=db
DB_PORT=5432
CELERY_BROKER_URL=redis://redis:6379/0
CELERY_RESULT_BACKEND=redis://redis:6379/0
USE_CUDA=False
```

**Save:** `Ctrl+X`, then `Y`, then `Enter`

```bash
# Build and start (use full docker-compose.yml - you have 4GB RAM!)
docker compose build
docker compose up -d

# Wait for services to start
sleep 15

# Run migrations
docker compose exec web python manage.py migrate
docker compose exec web python manage.py collectstatic --noinput

# Create admin
docker compose exec web python manage.py createsuperuser

# Check status
docker compose ps
docker compose logs -f web
```

## Contabo Configuration Features (4GB RAM)

✅ **Full PostgreSQL** (better than SQLite)
✅ **2 Gunicorn workers** (better performance)
✅ **Celery enabled** (async processing)
✅ **No memory limits** (you have 4GB!)
✅ **Better performance** for AI models

## Access Your App

Visit: `http://your-contabo-ip:8000`

## Memory Usage Breakdown (4GB VPS)

- Web service: ~1.5-2GB (with AI models loaded)
- PostgreSQL: ~256MB
- Redis: ~128MB
- Celery: ~512MB
- Nginx: ~64MB
- System: ~200MB
- **Total: ~2.5-3GB** (plenty of headroom!)

## Why Contabo is Best Value

✅ **4GB RAM** - Enough for all features
✅ **2 vCPU** - Better processing power
✅ **50GB SSD** - More storage for models
✅ **Only €4.99/month** - Best price for specs
✅ **Full features** - Can use PostgreSQL, Celery, etc.

## Cost Comparison

| Option | Monthly Cost | RAM | vCPU | Best For |
|--------|-------------|-----|------|----------|
| **Contabo** | **€4.99** | **4GB** | **2** | **⭐ Best value** |
| Hetzner CX11 | €4.15 | 2GB | 1 | Cheapest (but less RAM) |
| Hetzner CX21 | €8.30 | 4GB | 2 | More expensive than Contabo |
| Vultr | $6 | 1GB | 1 | US locations |

## My Recommendation

**Use Contabo VPS S SSD (€4.99/month)** - Best value for your money!

- 4GB RAM is perfect for AI models
- 2 vCPU gives better performance
- Only €0.84 more than Hetzner 2GB option
- Can use full features (PostgreSQL, Celery, etc.)
