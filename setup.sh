#!/bin/bash
# Setup script for AI Image Editor

set -e

echo "AI Image Editor Setup Script"
echo "=============================="

# Check Python version
echo "Checking Python version..."
python3 --version

# Create virtual environment
echo "Creating virtual environment..."
python3 -m venv venv
source venv/bin/activate

# Upgrade pip
echo "Upgrading pip..."
pip install --upgrade pip

# Install dependencies
echo "Installing dependencies..."
pip install -r requirements.txt

# Create .env file if it doesn't exist
if [ ! -f .env ]; then
    echo "Creating .env file..."
    cp .env.example .env
    echo "Please edit .env file with your configuration"
fi

# Create necessary directories
echo "Creating directories..."
mkdir -p media originals processed
mkdir -p staticfiles
mkdir -p ai_models

# Run migrations
echo "Running migrations..."
python manage.py migrate

# Collect static files
echo "Collecting static files..."
python manage.py collectstatic --noinput

# Download models (optional)
read -p "Do you want to download AI models now? (y/n) " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "Downloading AI models..."
    python download_models.py
fi

echo ""
echo "Setup complete!"
echo "Next steps:"
echo "1. Edit .env file with your configuration"
echo "2. Create a superuser: python manage.py createsuperuser"
echo "3. Start Redis: redis-server"
echo "4. Start Celery: celery -A config worker --loglevel=info"
echo "5. Start Django: python manage.py runserver"
