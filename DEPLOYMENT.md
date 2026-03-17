# Mini-Cloud Docker Deployment

This document describes the Docker deployment feature for the Mini-Cloud project management system.

## Overview

The deployment system allows you to:
- Upload a ZIP file containing a Python/Django project
- Extract and analyze the project
- Automatically build a Docker image for the project
- Run the container on an available port
- Monitor deployment status and logs
- Stop running deployments

## API Endpoints

### 1. Upload a Project
**POST** `/api/upload/`

Upload a ZIP file containing a project (Django, Python, or generic).

**Request:**
```bash
curl -F "file=@myproject.zip" http://localhost:8000/api/upload/
```

**Response:**
```json
{
    "status": "success",
    "project_id": "abc123def456",
    "project_name": "myproject",
    "project_type": "django",
    "has_requirements": true,
    "detected_files": ["manage.py", "requirements.txt"]
}
```

### 2. Deploy a Project
**POST** `/api/deploy/<project_id>/`

Start a Docker deployment for an uploaded project.

**Request:**
```bash
curl -X POST http://localhost:8000/api/deploy/abc123def456/
```

**Response:**
```json
{
    "status": "success",
    "message": "Deployment started",
    "deployment_id": "deploy123456",
    "project_id": "abc123def456"
}
```

The deployment runs in the background. Check status immediately for initial status, or after a few seconds for completion.

### 3. Check Deployment Status
**GET** `/api/deploy/<project_id>/`

Get the current deployment status for a project.

**Request:**
```bash
curl http://localhost:8000/api/deploy/abc123def456/
```

**Response:**
```json
{
    "status": "success",
    "deployment": {
        "id": "deploy123456",
        "project_id": "abc123def456",
        "deployment_status": "running",
        "port": 8001,
        "container_id": "abc123def456789",
        "error_message": "",
        "build_log": "...",
        "run_log": "...",
        "container_logs": "...",
        "created_at": "2026-01-30T10:30:45.123456Z",
        "updated_at": "2026-01-30T10:31:45.123456Z"
    }
}
```

**Deployment Status Values:**
- `pending` - Deployment queued
- `building` - Docker image is being built
- `running` - Container is running
- `failed` - Deployment failed
- `stopped` - Container was stopped

### 4. Stop a Deployment
**POST** `/api/deploy/<project_id>/stop/`

Stop a running deployment.

**Request:**
```bash
curl -X POST http://localhost:8000/api/deploy/abc123def456/stop/
```

**Response:**
```json
{
    "status": "success",
    "message": "Container stopped",
    "deployment_id": "deploy123456"
}
```

## How It Works

### Upload & Analysis
1. User uploads a ZIP file
2. System extracts the ZIP to `deployments/extracted/`
3. System scans for `manage.py`, `requirements.txt`, and `settings.py`
4. Project metadata is stored in the database
5. Returns `project_id` for use in deployment

### Deployment Process
1. User initiates deployment with `project_id`
2. Deployment record created with status `pending`
3. Background thread starts processing
4. Status changed to `building`
5. Dockerfile is generated dynamically
6. Docker image built using `docker build`
7. Available port found (8000-9000 range)
8. Container started in detached mode with `docker run -d`
9. Status changed to `running` with port and container ID
10. Logs captured from Docker build and run output

### Docker Configuration

#### Generated Dockerfile
The system generates a Dockerfile dynamically based on the project:

```dockerfile
FROM python:3.10-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

# For Django projects
CMD ["gunicorn", "--bind", "0.0.0.0:8000", "minicld.wsgi:application"]

# For other Python projects
CMD ["python", "-m", "http.server", "8000"]
```

#### Port Mapping
- Container always runs on port `8000` internally
- System finds an available port (8000-9000) on the host
- Container is mapped to host via `-p <host_port>:8000`

## File Structure

```
deployments/
├── models.py              # Project and Deployment models
├── views.py               # API endpoints
├── urls.py                # URL routing
├── docker_utils.py        # Docker operations helper
├── migrations/            # Database migrations
├── uploads/               # Uploaded ZIP files
├── extracted/             # Extracted project directories
└── migrations/
    ├── __init__.py
    └── 0001_initial.py    # Initial migration
```

## Models

### Project
Stores metadata about uploaded projects:
- `id` - UUID
- `project_name` - Name of the project
- `project_type` - 'django' or 'unknown'
- `project_path` - Filesystem path to extracted project
- `has_requirements` - Boolean indicating presence of requirements.txt
- `created_at` - Timestamp

### Deployment
Tracks deployment attempts and status:
- `id` - UUID
- `project` - Foreign key to Project
- `status` - pending/building/running/failed/stopped
- `port` - Exposed port number
- `container_id` - Docker container ID
- `build_log` - Docker build output
- `run_log` - Docker run output
- `error_message` - Error details if failed
- `created_at`, `updated_at` - Timestamps

## Requirements

### System Requirements
- Docker installed and running
- Python 3.10+
- Django 5.2+
- SQLite (included)

### Python Dependencies
Install with:
```bash
pip install Django==5.2.9
```

## Setup Instructions

1. **Create migrations** (if not already done):
```bash
python3 manage.py makemigrations
```

2. **Apply migrations**:
```bash
python3 manage.py migrate
```

3. **Start development server**:
```bash
python3 manage.py runserver
```

4. **Test the API**:
```bash
# Upload a project
curl -F "file=@myproject.zip" http://localhost:8000/api/upload/

# Deploy it (replace PROJECT_ID)
curl -X POST http://localhost:8000/api/deploy/PROJECT_ID/

# Check status
curl http://localhost:8000/api/deploy/PROJECT_ID/
```

## Implementation Details

### Background Processing
Deployments run in background threads to avoid blocking the API:

```python
import threading
thread = threading.Thread(
    target=_deploy_background,
    args=(deployment_id, project),
    daemon=True
)
thread.start()
```

### Docker Command Execution
Uses Python's `subprocess` module to execute Docker commands:

```python
result = subprocess.run(
    ['docker', 'build', '-t', image_name, project_path],
    capture_output=True,
    text=True,
    timeout=300
)
```

### Port Discovery
Scans localhost ports 8000-9000 to find available ports:

```python
def find_available_port(start_port=8000, max_port=9000):
    for port in range(start_port, max_port):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        result = sock.connect_ex(('127.0.0.1', port))
        sock.close()
        if result != 0:
            return port
```

## Error Handling

### Common Issues

**Docker not installed:**
```
Build error: [Errno 2] No such file or directory: 'docker'
```
Solution: Install Docker on your system

**Port unavailable:**
```
RuntimeError: No available ports found
```
Solution: Stop some containers or extend the port range (8000-9000)

**Requirements not found:**
The system generates a Dockerfile with or without dependencies. Non-Django projects will run with `python -m http.server`.

**Build timeout:**
```
Docker build timed out (5 minutes)
```
Solution: Check Docker logs, simplify project, or increase timeout in docker_utils.py

## Testing

### Example: Deploy a Simple Flask App

1. Create a test project:
```bash
mkdir flask-test && cd flask-test
echo "Flask==2.3.0" > requirements.txt
cat > app.py << 'EOF'
from flask import Flask
app = Flask(__name__)

@app.route('/')
def hello():
    return 'Hello from Flask!'

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000)
EOF
zip -r ../flask-test.zip .
```

2. Upload and deploy:
```bash
PROJECT=$(curl -s -F "file=@flask-test.zip" http://localhost:8000/api/upload/ | grep -o '"project_id":"[^"]*"' | cut -d'"' -f4)
DEPLOY=$(curl -s -X POST http://localhost:8000/api/deploy/$PROJECT/ | grep -o '"deployment_id":"[^"]*"' | cut -d'"' -f4)
sleep 5
curl -s http://localhost:8000/api/deploy/$PROJECT/ | python -m json.tool
```

## Future Enhancements

- [ ] Add support for custom port ranges
- [ ] Add environment variable configuration
- [ ] Add container resource limits (CPU, memory)
- [ ] Add health checks
- [ ] Add automatic restart on failure
- [ ] Add container logs streaming
- [ ] Add deployment history
- [ ] Add rollback capability
- [ ] Add webhook notifications
- [ ] Add authentication/authorization

## License

MIT
