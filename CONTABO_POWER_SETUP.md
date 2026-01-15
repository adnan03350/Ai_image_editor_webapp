# 🚀 Contabo Power VPS Setup (6 vCPU, 12GB RAM)

## Your VPS Specs
- **6 vCPU Cores** - Excellent performance
- **12 GB RAM** - Plenty for AI models
- **100 GB NVMe** - Fast storage
- **Price:** $7.95/month - Great deal!

## Step 1: Wait for Email

You'll receive an email with:
- Server IP address
- Root password
- SSH access details

**Wait time:** Usually 30 minutes (up to 3 hours)

## Step 2: Connect to Your VPS

Once you get the email:

```bash
ssh root@your-contabo-ip
# Enter the root password from email
```

## Step 3: Full Setup (Optimized for 12GB RAM)

```bash
# Update system
apt update && apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh && sh get-docker.sh
apt install -y docker-compose-plugin python3

# Clone repository
cd /opt
git clone https://github.com/adnan03350/Ai_image_editor_webapp.git
cd Ai_image_editor_webapp

# Create .env file
cp env.production.example .env

# Generate SECRET_KEY
python3 -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
# Copy the output

# Edit .env
nano .env
```

**Fill in .env:**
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
GUNICORN_WORKERS=4
```

**Save:** `Ctrl+X`, `Y`, `Enter`

```bash
# Build Docker images (10-15 minutes)
docker compose build

# Start all services
docker compose up -d

# Wait for services
sleep 20

# Run migrations
docker compose exec web python manage.py migrate
docker compose exec web python manage.py collectstatic --noinput

# Create admin user
docker compose exec web python manage.py createsuperuser

# Check status
docker compose ps
docker compose logs -f web
```

## Optimizations for Your Powerful VPS

### 1. Increase Gunicorn Workers

Edit `docker-compose.yml`:
```yaml
gunicorn --workers 4 --timeout 300  # Use 4 workers (you have 6 vCPU!)
```

Or set in `.env`:
```env
GUNICORN_WORKERS=4
```

### 2. Process Larger Images

With 12GB RAM, you can process larger images. Edit `ai_services/services.py`:
```python
max_size = 4096  # Instead of 2048px
```

### 3. Enable All Features

✅ PostgreSQL (full database)
✅ Celery (async processing)
✅ Multiple workers
✅ Large image processing
✅ No memory limits

## Access Your App

Visit: `http://your-contabo-ip:8000`

## Performance Expectations

With 12GB RAM and 6 vCPU:
- ✅ Fast image processing
- ✅ Multiple concurrent users
- ✅ No memory issues
- ✅ Smooth AI model loading
- ✅ Better response times

## Useful Commands

```bash
# View logs
docker compose logs -f web
docker compose logs -f celery

# Restart services
docker compose restart

# Check resource usage
docker stats

# Access Django shell
docker compose exec web python manage.py shell
```

## Next Steps

1. ✅ Wait for provisioning email (30 min - 3 hours)
2. ✅ Connect via SSH
3. ✅ Follow setup steps above
4. ✅ Test image processing
5. ✅ Set up domain name (optional)
6. ✅ Configure SSL (optional)

## Troubleshooting

If you have issues:
- Check logs: `docker compose logs -f`
- Check status: `docker compose ps`
- Verify .env: `docker compose exec web env`

Your VPS is powerful enough to handle everything smoothly! 🚀
