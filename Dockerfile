# Multi-stage build for AI Image Editor
FROM python:3.11-slim

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DEBIAN_FRONTEND=noninteractive \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    libglx-mesa0 \
    libgl1-mesa-dri \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    wget \
    curl \
    git \
    && rm -rf /var/lib/apt/lists/*

# Set work directory
WORKDIR /app

# Install Python dependencies first (better caching)
COPY requirements.txt .
RUN pip install --upgrade pip setuptools wheel && \
    pip install --no-cache-dir -r requirements.txt

# Copy project files (excludes files in .dockerignore)
COPY . .

# Create necessary directories
RUN mkdir -p /app/media /app/staticfiles /app/ai_models

# Expose port
EXPOSE 8000

# Create simple entrypoint script
RUN printf '#!/bin/bash\nset -e\npython manage.py migrate --noinput || true\npython manage.py collectstatic --noinput || true\nexec gunicorn --bind 0.0.0.0:${PORT:-8000} --workers ${GUNICORN_WORKERS:-2} --timeout 300 --max-requests 1000 --max-requests-jitter 50 --access-logfile - --error-logfile - config.wsgi:application\n' > /entrypoint.sh && chmod +x /entrypoint.sh

# Run entrypoint script
CMD ["/entrypoint.sh"]
