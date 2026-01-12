# Contributing to AI Image Editor

Thank you for your interest in contributing to AI Image Editor!

## Development Setup

1. Fork the repository
2. Clone your fork
3. Create a virtual environment
4. Install dependencies: `pip install -r requirements.txt`
5. Set up environment variables: `cp .env.example .env`
6. Run migrations: `python manage.py migrate`
7. Create superuser: `python manage.py createsuperuser`
8. Start Redis: `redis-server`
9. Start Celery: `celery -A config worker --loglevel=info`
10. Start server: `python manage.py runserver`

## Code Style

- Follow PEP 8 Python style guide
- Use Django coding style conventions
- Write docstrings for all functions and classes
- Keep functions focused and single-purpose
- Add type hints where appropriate

## Testing

- Write tests for new features
- Ensure all tests pass before submitting
- Test on both CPU and GPU (if available)

## Submitting Changes

1. Create a feature branch
2. Make your changes
3. Write/update tests
4. Update documentation if needed
5. Submit a pull request with a clear description

## Areas for Contribution

- Additional AI models
- Performance optimizations
- UI/UX improvements
- Documentation
- Bug fixes
- Test coverage

Thank you for contributing!
