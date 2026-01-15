#!/bin/bash
# Production Deployment Script
# Run this script on your production server

set -e  # Exit on error

echo "🚀 Starting Production Deployment..."

# Check if Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker is not installed. Please install Docker first."
    exit 1
fi

# Check if Docker Compose is installed
if ! command -v docker-compose &> /dev/null && ! docker compose version &> /dev/null; then
    echo "❌ Docker Compose is not installed. Please install Docker Compose first."
    exit 1
fi

# Check if .env file exists
if [ ! -f .env ]; then
    echo "❌ .env file not found. Please create .env from .env.example"
    exit 1
fi

echo "✅ Prerequisites check passed"

# Build and start services
echo "📦 Building Docker images..."
docker-compose build

echo "🚀 Starting services..."
docker-compose up -d

# Wait for database to be ready
echo "⏳ Waiting for database to be ready..."
sleep 10

# Run migrations
echo "🗄️  Running database migrations..."
docker-compose exec -T web python manage.py migrate --noinput

# Collect static files
echo "📁 Collecting static files..."
docker-compose exec -T web python manage.py collectstatic --noinput

# Create superuser if it doesn't exist
echo "👤 Checking for superuser..."
if ! docker-compose exec -T web python manage.py shell -c "from users.models import User; User.objects.filter(is_superuser=True).exists()" | grep -q "True"; then
    echo "⚠️  No superuser found. Please create one:"
    echo "   docker-compose exec web python manage.py createsuperuser"
fi

# Check service status
echo "📊 Checking service status..."
docker-compose ps

echo "✅ Deployment complete!"
echo ""
echo "📝 Next steps:"
echo "   1. Create superuser: docker-compose exec web python manage.py createsuperuser"
echo "   2. Check logs: docker-compose logs -f"
echo "   3. Visit your domain to verify deployment"
echo ""
