# AI Image Editor

A production-ready Django web application for AI-based image editing using free and open-source models. Features include image enhancement, super-resolution, colorization, denoising, sharpening, background removal, face enhancement, compression, and format conversion.

## Features

- **Super Resolution** - Enhance image resolution up to 4x using Real-ESRGAN
- **Colorization** - Add color to black and white images using DeOldify
- **Denoising** - Remove noise from images using OpenCV
- **Sharpening** - Enhance image sharpness using Pillow
- **Background Removal** - Remove backgrounds using U²-Net
- **Face Enhancement** - Enhance facial features using GFPGAN
- **Image Compression** - Compress images with adjustable quality
- **Format Conversion** - Convert between PNG, JPG, and WEBP formats

## Technology Stack

- **Backend**: Django 4.2+, Django REST Framework
- **AI Models**: Real-ESRGAN, GFPGAN, U²-Net (rembg), OpenCV, Pillow
- **Task Queue**: Celery with Redis
- **Frontend**: Django Templates, Tailwind CSS
- **Database**: PostgreSQL
- **Web Server**: Gunicorn + Nginx
- **Containerization**: Docker & Docker Compose

## System Requirements

### Development Machine
- **CPU**: AMD Ryzen 7 (or equivalent)
- **RAM**: 16GB
- **Storage**: 1TB SSD
- **GPU**: NVIDIA RTX 4050 (6GB VRAM) - Optional, will fallback to CPU
- **OS**: Windows/Linux/macOS

### Production Server
- **OS**: Ubuntu 20.04+ or similar Linux distribution
- **RAM**: 8GB minimum (16GB recommended)
- **Storage**: 100GB+ SSD
- **GPU**: Optional (NVIDIA GPU with CUDA support recommended)
- **Python**: 3.11+

## Installation

### Prerequisites

1. **Python 3.11+** - [Download](https://www.python.org/downloads/)
2. **PostgreSQL 12+** - [Download](https://www.postgresql.org/download/)
3. **Redis** - [Download](https://redis.io/download)
4. **Docker & Docker Compose** (for containerized deployment) - [Download](https://www.docker.com/)

### Local Development Setup

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd image_project
   ```

2. **Create virtual environment**
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```

3. **Install dependencies**
   ```bash
   pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

5. **Set up database**
   ```bash
   # Create PostgreSQL database
   createdb ai_image_editor
   
   # Run migrations
   python manage.py migrate
   ```

6. **Create superuser**
   ```bash
   python manage.py createsuperuser
   ```

7. **Download AI models**
   ```bash
   python download_models.py
   ```

8. **Run Redis** (required for Celery)
   ```bash
   redis-server
   ```

9. **Start development server**
   ```bash
   # Terminal 1: Django server
   python manage.py runserver
   
   # Terminal 2: Celery worker
   celery -A config worker --loglevel=info
   ```

10. **Access the application**
    - Web interface: http://localhost:8000
    - Admin panel: http://localhost:8000/admin

### Docker Setup

1. **Build and start containers**
   ```bash
   docker-compose up --build
   ```

2. **Run migrations**
   ```bash
   docker-compose exec web python manage.py migrate
   ```

3. **Create superuser**
   ```bash
   docker-compose exec web python manage.py createsuperuser
   ```

4. **Download models** (inside container)
   ```bash
   docker-compose exec web python download_models.py
   ```

5. **Access the application**
   - Web interface: http://localhost:8000
   - Admin panel: http://localhost:8000/admin

## GPU Configuration

### CUDA Setup (NVIDIA GPU)

1. **Install NVIDIA drivers**
   ```bash
   # Ubuntu
   sudo apt update
   sudo apt install nvidia-driver-535
   ```

2. **Install CUDA Toolkit**
   ```bash
   # Follow NVIDIA CUDA installation guide
   # https://developer.nvidia.com/cuda-downloads
   ```

3. **Verify CUDA installation**
   ```bash
   nvidia-smi
   ```

4. **Install PyTorch with CUDA support**
   ```bash
   pip install torch torchvision --index-url https://download.pytorch.org/whl/cu118
   ```

5. **Configure environment variables**
   ```bash
   # In .env file
   USE_CUDA=True
   GPU_MEMORY_LIMIT=6144  # 6GB in MB
   ```

### CPU Fallback

The application automatically detects GPU availability and falls back to CPU if:
- CUDA is not available
- GPU memory is below the configured limit
- GPU initialization fails

## Configuration

### Environment Variables

Create a `.env` file in the project root with the following variables:

```env
# Django Settings
SECRET_KEY=your-secret-key-here
DEBUG=False
ALLOWED_HOSTS=your-domain.com,www.your-domain.com

# Database
DB_NAME=ai_image_editor
DB_USER=postgres
DB_PASSWORD=your-secure-password
DB_HOST=localhost
DB_PORT=5432

# Celery
CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0

# GPU Settings
USE_CUDA=True
GPU_MEMORY_LIMIT=6144

# CORS
CORS_ALLOWED_ORIGINS=https://your-domain.com
```

### Django Settings

Key settings are configured in `config/settings.py`. Important configurations:

- **File Upload Limit**: 50MB (configurable in settings.py)
- **GPU Memory Management**: Automatic fallback and memory fraction control
- **Celery Worker**: Restarts after each task to free memory
- **Static Files**: Collected to `staticfiles/` directory

## Deployment

### Ubuntu VPS Deployment

1. **Update system**
   ```bash
   sudo apt update && sudo apt upgrade -y
   ```

2. **Install Docker**
   ```bash
   curl -fsSL https://get.docker.com -o get-docker.sh
   sudo sh get-docker.sh
   sudo usermod -aG docker $USER
   ```

3. **Install Docker Compose**
   ```bash
   sudo apt install docker-compose-plugin
   ```

4. **Clone and configure**
   ```bash
   git clone <repository-url>
   cd image_project
   cp .env.example .env
   nano .env  # Edit configuration
   ```

5. **Set up SSL certificates** (recommended)
   ```bash
   sudo apt install certbot python3-certbot-nginx
   # Follow certbot instructions for your domain
   ```

6. **Update Nginx configuration**
   ```bash
   # Edit nginx.conf to include SSL configuration
   # Update server_name with your domain
   ```

7. **Build and start**
   ```bash
   docker-compose up -d --build
   ```

8. **Run migrations**
   ```bash
   docker-compose exec web python manage.py migrate
   ```

9. **Create superuser**
   ```bash
   docker-compose exec web python manage.py createsuperuser
   ```

10. **Download models**
    ```bash
    docker-compose exec web python download_models.py
    ```

11. **Collect static files**
    ```bash
    docker-compose exec web python manage.py collectstatic --noinput
    ```

### Production Settings

1. **Set DEBUG=False** in `.env`
2. **Configure ALLOWED_HOSTS** with your domain
3. **Set a strong SECRET_KEY**
4. **Configure SSL/HTTPS** in Nginx
5. **Set up database backups**
6. **Configure log rotation**
7. **Set up monitoring** (optional)

## Usage

### Web Interface

1. **Register/Login**: Create an account or login
2. **Upload Image**: Drag and drop or click to upload
3. **Select Process**: Choose the desired image processing option
4. **Configure Options**: Adjust settings (quality, format, etc.)
5. **Process**: Click "Process Image" and wait for completion
6. **Download**: Download the processed image

### API Usage

#### Upload and Process Image

```bash
curl -X POST http://localhost:8000/api/ai/upload/ \
  -H "Authorization: Token YOUR_TOKEN" \
  -F "image=@/path/to/image.jpg" \
  -F "process_type=super_resolution" \
  -F "parameters={\"output_format\":\"PNG\"}"
```

#### Check Processing Status

```bash
curl -X GET http://localhost:8000/api/ai/status/1/ \
  -H "Authorization: Token YOUR_TOKEN"
```

#### Get Image History

```bash
curl -X GET http://localhost:8000/api/images/ \
  -H "Authorization: Token YOUR_TOKEN"
```

## Project Structure

```
image_project/
├── config/              # Django project settings
│   ├── settings.py      # Main settings file
│   ├── urls.py          # URL configuration
│   ├── wsgi.py          # WSGI configuration
│   └── celery.py        # Celery configuration
├── core/                # Core app
│   ├── models.py        # ProcessedImage model
│   ├── views.py         # Views (API + templates)
│   └── urls.py          # URL routing
├── users/               # User authentication
│   ├── models.py        # User model
│   ├── views.py         # Authentication views
│   └── urls.py          # Auth URLs
├── ai_services/         # AI processing services
│   ├── base_service.py  # Base service class
│   ├── services.py      # AI service implementations
│   ├── tasks.py         # Celery tasks
│   └── urls.py          # API endpoints
├── templates/           # Django templates
│   ├── base.html        # Base template
│   └── core/            # Core app templates
├── static/              # Static files (CSS, JS)
├── media/               # Uploaded media files
├── ai_models/           # AI model files
├── Dockerfile           # Docker configuration
├── docker-compose.yml   # Docker Compose setup
├── nginx.conf           # Nginx configuration
├── requirements.txt     # Python dependencies
└── README.md            # This file
```

## Troubleshooting

### GPU Not Detected

1. **Check NVIDIA drivers**: `nvidia-smi`
2. **Verify CUDA**: `nvcc --version`
3. **Check PyTorch CUDA**: `python -c "import torch; print(torch.cuda.is_available())"`
4. **Set USE_CUDA=False** to force CPU mode

### Out of Memory Errors

1. **Reduce GPU memory limit** in `.env`
2. **Process smaller images**
3. **Increase Celery worker restart frequency**
4. **Use CPU mode** for less memory-intensive operations

### Celery Not Processing Tasks

1. **Check Redis is running**: `redis-cli ping`
2. **Check Celery worker logs**: `docker-compose logs celery`
3. **Verify CELERY_BROKER_URL** in `.env`

### Model Download Issues

1. **Manual download**: Download models from GitHub releases
2. **Place in `ai_models/` directory**
3. **Ensure proper file permissions**

## Performance Optimization

- **GPU Memory Management**: Automatic fallback and memory fraction control
- **Model Caching**: Models are loaded once and reused
- **Lazy Loading**: Models loaded only when needed
- **Batch Processing**: Adjust tile sizes based on available memory
- **Worker Restart**: Celery workers restart after each task to free memory

## AdSense & SEO

### Which Pages Show Ads

AdSense script is loaded **only** on publisher-content pages with 400+ words:

- `/about-us/` · About Us
- `/how-it-works/` · How It Works
- `/faq/` · Frequently Asked Questions
- `/blog/` · Blog index
- `/blog/<slug>/` · Individual blog posts
- `/guides/` · Guides index
- `/guides/<slug>/` · Individual guides
- `/editorial-policy/` · Editorial Policy

**No ads** on: dashboard, method detail, upload, result, history, pricing, payment, login, register, account, settings, tools, modals, or loading screens.

### How to Request AdSense Review

1. **Content**: Ensure 10+ blog posts and 6+ guides exist; FAQ has 25+ questions; About and How It Works are 800+ words each.
2. **Trust pages**: Link `/privacy-policy/`, `/terms-and-conditions/`, `/contact-us/`, `/editorial-policy/` in footer.
3. **SEO**: Add `GOOGLE_SITE_VERIFICATION` to `.env` (value from Search Console). Submit sitemap at `https://www.colorify.pro/sitemap.xml`.
4. **robots.txt**: Verify `/robots.txt` disallows tool/account paths; allows content pages.
5. **Request review**: Apply at [Google AdSense](https://www.google.com/adsense/). Mention that ads appear only on content pages with substantial text.

## Security Considerations

- **File Upload Validation**: Size limits and format validation
- **CSRF Protection**: Enabled for all forms
- **Authentication**: Token-based API authentication
- **HTTPS**: Configure SSL certificates for production
- **Secret Key**: Use strong, unique secret key
- **Database**: Use strong passwords and restrict access

## License

This project is open source and available under the MIT License.

## Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## Support

For issues and questions:
1. Check the troubleshooting section
2. Review the documentation
3. Open an issue on GitHub

## Acknowledgments

- Real-ESRGAN by xinntao
- GFPGAN by Tencent ARC
- U²-Net by rembg
- DeOldify for colorization inspiration
