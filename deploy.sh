#!/bin/bash
# Production Deployment Script for VPS

set -e

echo "🚀 Starting production deployment..."

# Check if .env exists
if [ ! -f .env ]; then
    echo "❌ .env file not found!"
    echo "📝 Creating .env from .env.example..."
    cp .env.example .env
    echo "⚠️  Please edit .env with your production settings before continuing!"
    exit 1
fi

# Generate secret key if not set
if grep -q "your-secret-key-here" .env; then
    echo "🔑 Generating new SECRET_KEY..."
    SECRET_KEY=$(python3 -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())")
    sed -i "s/SECRET_KEY=.*/SECRET_KEY=$SECRET_KEY/" .env
    echo "✅ Secret key generated"
fi

# Build and start containers
echo "🐳 Building Docker images..."
docker-compose build

echo "🚀 Starting services..."
docker-compose up -d

# Wait for services to be ready
echo "⏳ Waiting for services to start..."
sleep 10

# Run migrations
echo "📊 Running database migrations..."
docker-compose exec -T web python manage.py migrate

# Collect static files
echo "📦 Collecting static files..."
docker-compose exec -T web python manage.py collectstatic --noinput

# Check if superuser exists, if not create one
echo "👤 Checking for superuser..."
if ! docker-compose exec -T web python manage.py shell -c "from users.models import User; User.objects.filter(is_superuser=True).exists()" | grep -q "True"; then
    echo "👤 Creating superuser..."
    docker-compose exec web python manage.py createsuperuser
else
    echo "✅ Superuser already exists"
fi

# Download models if not already downloaded
echo "🤖 Checking AI models..."
if [ ! -d "ai_models" ] || [ -z "$(ls -A ai_models)" ]; then
    echo "📥 Downloading AI models..."
    docker-compose exec -T web python download_models.py
else
    echo "✅ AI models already downloaded"
fi

# Show status
echo ""
echo "✅ Deployment complete!"
echo ""
echo "📊 Service status:"
docker-compose ps

echo ""
echo "🌐 Your application should be available at:"
echo "   - HTTP: http://$(hostname -I | awk '{print $1}')"
echo "   - Or your configured domain"
echo ""
echo "📝 Next steps:"
echo "   1. Set up SSL certificate (Let's Encrypt)"
echo "   2. Configure your domain DNS"
echo "   3. Update ALLOWED_HOSTS in .env"
echo "   4. Test the application"
echo ""
echo "📋 Useful commands:"
echo "   - View logs: docker-compose logs -f"
echo "   - Restart: docker-compose restart"
echo "   - Stop: docker-compose down"
echo "   - Update: git pull && docker-compose up -d --build"
