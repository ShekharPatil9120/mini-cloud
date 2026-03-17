# Mini-Cloud Quick Start Guide

## Prerequisites
- Python 3.10+
- Django 5.2
- Docker (for deployment)
- Linux/macOS (Docker requirement)

## Installation

```bash
# Clone or navigate to project
cd mini-cloud

# Install dependencies
pip install -r requirements.txt

# Create migrations
python3 manage.py makemigrations

# Apply migrations
python3 manage.py migrate

# Start development server
python3 manage.py runserver
```

## Quick API Test

```bash
# 1. Upload a project
curl -F "file=@myproject.zip" http://localhost:8000/api/upload/
# Returns: project_id

# 2. Deploy the project (replace PROJECT_ID)
curl -X POST http://localhost:8000/api/deploy/PROJECT_ID/
# Returns: deployment_id

# 3. Check status
curl http://localhost:8000/api/deploy/PROJECT_ID/
# Shows status, port, container ID, logs

# 4. Stop deployment
curl -X POST http://localhost:8000/api/deploy/PROJECT_ID/stop/
```

## Using the Example Script

```bash
# Install requests library
pip install requests

# Run the example (creates test Flask project, deploys it)
python3 example_deploy.py
```

## Project Structure

```
mini-cloud/
├── manage.py                 # Django management
├── requirements.txt          # Python dependencies
├── DEPLOYMENT.md             # Full documentation
├── example_deploy.py         # Example usage script
├── db.sqlite3                # Database
├── minicld/                  # Django project settings
│   ├── settings.py          # Configuration
│   ├── urls.py              # URL routing
│   ├── wsgi.py              # WSGI application
│   └── asgi.py              # ASGI application
└── deployments/              # Main app
    ├── models.py            # Database models
    ├── views.py             # API endpoints
    ├── urls.py              # URL routing
    ├── docker_utils.py      # Docker helpers
    ├── migrations/          # Database migrations
    ├── uploads/             # ZIP uploads storage
    └── extracted/           # Extracted projects
```

## API Endpoints Summary

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/api/upload/` | Upload ZIP file |
| POST | `/api/deploy/<id>/` | Start deployment |
| GET | `/api/deploy/<id>/` | Check deployment status |
| POST | `/api/deploy/<id>/stop/` | Stop running deployment |

## Features

✓ Upload ZIP files with Django/Python projects
✓ Automatic project detection (Django, requirements.txt, etc.)
✓ Dynamic Dockerfile generation
✓ Docker image building with python:3.10-slim
✓ Automatic port allocation (8000-9000)
✓ Background deployment (non-blocking)
✓ Deployment status tracking
✓ Docker build and run logs
✓ Container logs retrieval
✓ Stop running containers

## Deployment Status States

```
pending  → building → running → stopped
                   ↘ failed ↙
```

- **pending**: Queued, waiting to start
- **building**: Docker image being built
- **running**: Container is up and running
- **failed**: Build or run failed (check error_message)
- **stopped**: Container was manually stopped

## Environment

- Base URL: `http://localhost:8000`
- API Base: `http://localhost:8000/api`
- Django Admin: `http://localhost:8000/admin/`

## Troubleshooting

**Docker not found**
```bash
# Install Docker
# macOS: brew install docker
# Ubuntu: sudo apt install docker.io
# Then start Docker daemon
```

**Port unavailable**
- Check existing containers: `docker ps`
- Stop containers: `docker stop <container_id>`
- Or extend port range in `docker_utils.py`

**Database issues**
```bash
# Reset database
rm db.sqlite3
python3 manage.py migrate
```

**View admin panel**
```bash
# Create superuser
python3 manage.py createsuperuser

# Access http://localhost:8000/admin/
```

## For More Information

See [DEPLOYMENT.md](DEPLOYMENT.md) for detailed documentation.
