#!/bin/bash
# Run script for AI Image Editor

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Set default environment variables if not set
export DJANGO_SETTINGS_MODULE=${DJANGO_SETTINGS_MODULE:-config.settings}
export PORT=${PORT:-8000}

# Check if Redis is running
if ! redis-cli ping > /dev/null 2>&1; then
    echo "Warning: Redis is not running. Starting Redis..."
    redis-server --daemonize yes
fi

# Run migrations
echo "Running migrations..."
python manage.py migrate

# Collect static files
echo "Collecting static files..."
python manage.py collectstatic --noinput

# Start services
echo "Starting services..."
echo "1. Starting Celery worker in background..."
celery -A config worker --loglevel=info --detach

echo "2. Starting Django development server..."
python manage.py runserver 0.0.0.0:${PORT}
