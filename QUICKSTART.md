# Quick Start Guide

## Prerequisites
- Python 3.11+
- PostgreSQL
- Redis
- Git

## Fast Setup (5 minutes)

### 1. Clone and Setup
```bash
git clone <repository-url>
cd image_project
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Configure Environment
```bash
cp .env.example .env
# Edit .env with your database credentials
```

### 3. Setup Database
```bash
# Create database
createdb ai_image_editor

# Run migrations
python manage.py migrate

# Create superuser
python manage.py createsuperuser
```

### 4. Start Services
```bash
# Terminal 1: Start Redis
redis-server

# Terminal 2: Start Celery
celery -A config worker --loglevel=info

# Terminal 3: Start Django
python manage.py runserver
```

### 5. Access Application
- Open http://localhost:8000
- Register or login
- Upload an image and start processing!

## Docker Quick Start

```bash
# Build and start
docker-compose up --build

# Run migrations
docker-compose exec web python manage.py migrate

# Create superuser
docker-compose exec web python manage.py createsuperuser

# Access at http://localhost:8000
```

## Next Steps
- Download AI models: `python download_models.py`
- Configure GPU (optional): Set `USE_CUDA=True` in `.env`
- Customize settings in `config/settings.py`
- Read full documentation in `README.md`
