# Quick Production Deployment Guide

## 🚀 Fastest Option: Railway (Recommended)

**Time to deploy: ~15 minutes**

### Step-by-Step:

1. **Go to Railway**: https://railway.app
   - Sign up with GitHub
   - Click "New Project" → "Deploy from GitHub repo"
   - Select: `adnan03350/Ai_image_editor_webapp`

2. **Add PostgreSQL**:
   - Click "+ New" → "Database" → "PostgreSQL"
   - Railway will auto-generate connection details

3. **Add Redis**:
   - Click "+ New" → "Database" → "Redis"
   - Or use external Redis (Upstash free tier)

4. **Configure Environment Variables**:
   - Go to your web service → "Variables"
   - Add these variables:

   ```
   DEBUG=False
   SECRET_KEY=+h%p8t5)$5^=xr!yfjoui)qo0k@tkd)1+^1m0dlv65^vo8z)d#
   ALLOWED_HOSTS=*.railway.app,your-custom-domain.com
   USE_SQLITE=False
   DB_HOST=${{Postgres.PGHOST}}
   DB_NAME=${{Postgres.PGDATABASE}}
   DB_USER=${{Postgres.PGUSER}}
   DB_PASSWORD=${{Postgres.PGPASSWORD}}
   DB_PORT=${{Postgres.PGPORT}}
   CELERY_BROKER_URL=${{Redis.REDIS_URL}}
   CELERY_RESULT_BACKEND=${{Redis.REDIS_URL}}
   ```

5. **Generate New Secret Key** (IMPORTANT):
   ```bash
   python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
   ```
   Copy the output and use it as `SECRET_KEY`

6. **Deploy**:
   - Railway will auto-deploy
   - Wait for build to complete (~5-10 minutes)

7. **Run Setup Commands**:
   - Click on your web service
   - Go to "Deployments" → Click latest deployment → "View Logs"
   - Or use Railway CLI:
   ```bash
   railway run python manage.py migrate
   railway run python manage.py createsuperuser
   railway run python download_models.py
   ```

8. **Get Your URL**:
   - Railway provides: `your-app.railway.app`
   - Or add custom domain in settings

**Cost**: $5/month (500 free hours, then $0.01/hour)

---

## 🎯 Alternative: Render (Free Tier Available)

**Time to deploy: ~20 minutes**

1. **Go to Render**: https://render.com
   - Sign up with GitHub
   - Click "New +" → "Web Service"
   - Connect repository: `adnan03350/Ai_image_editor_webapp`

2. **Configure**:
   - **Environment**: Docker
   - **Build Command**: (leave empty, auto-detected)
   - **Start Command**: 
     ```
     gunicorn --bind 0.0.0.0:$PORT --workers 2 --timeout 300 config.wsgi:application
     ```

3. **Add PostgreSQL**:
   - "New +" → "PostgreSQL"
   - Copy connection string

4. **Add Redis**:
   - "New +" → "Redis"
   - Copy connection URL

5. **Environment Variables**:
   ```
   DEBUG=False
   SECRET_KEY=<generate-new-secret-key>
   ALLOWED_HOSTS=*.onrender.com,your-domain.com
   USE_SQLITE=False
   DB_HOST=<from-postgres-connection-string>
   DB_NAME=<from-postgres-connection-string>
   DB_USER=<from-postgres-connection-string>
   DB_PASSWORD=<from-postgres-connection-string>
   DB_PORT=5432
   CELERY_BROKER_URL=<from-redis-url>
   CELERY_RESULT_BACKEND=<from-redis-url>
   PORT=$PORT
   ```

6. **Deploy**: Click "Create Web Service"

**Cost**: Free tier available (limited hours), then $7/month

---

## 🖥️ VPS Deployment (Full Control)

**Time to deploy: ~30-45 minutes**

### Prerequisites:
- VPS with Ubuntu 20.04+ (DigitalOcean, Linode, Vultr)
- Domain name (optional)

### Quick Deploy Script:

```bash
# On your VPS server
git clone https://github.com/adnan03350/Ai_image_editor_webapp.git
cd Ai_image_editor_webapp

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER

# Install Docker Compose
sudo apt install docker-compose-plugin

# Create .env file
cp .env.example .env
nano .env  # Edit with your settings

# Generate secret key
SECRET_KEY=$(python3 -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())")
sed -i "s/SECRET_KEY=.*/SECRET_KEY=$SECRET_KEY/" .env

# Deploy
chmod +x deploy.sh
./deploy.sh
```

**Cost**: $5-40/month depending on VPS size

---

## ✅ Post-Deployment Checklist

After deployment, verify:

- [ ] Application loads at your URL
- [ ] Can register new user
- [ ] Can login
- [ ] Can upload image
- [ ] Image processing works
- [ ] Static files load (CSS, images)
- [ ] Admin panel accessible at `/admin/`

## 🔧 Troubleshooting

### Application won't start:
- Check logs: `railway logs` or `docker-compose logs web`
- Verify environment variables are set
- Check database connection

### Static files not loading:
- Run: `python manage.py collectstatic --noinput`
- Check Nginx/static file configuration

### Database errors:
- Verify database credentials
- Check if migrations ran: `python manage.py migrate`

## 📞 Need Help?

1. Check `PRODUCTION_DEPLOYMENT.md` for detailed instructions
2. Check service logs
3. Verify all environment variables are set correctly
4. Ensure database and Redis are running

---

## 🎉 Recommended: Start with Railway

Railway is the easiest and fastest way to get your app live. You can always migrate to VPS later if needed.

**Next Steps:**
1. Choose Railway (easiest) or Render (free tier)
2. Follow the steps above
3. Your app will be live in ~15-20 minutes!
