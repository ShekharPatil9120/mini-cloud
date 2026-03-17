# API Reference - Mini-Cloud Deployment

## Base URL
```
http://localhost:8000/api
```

---

## Endpoints

### 1. Upload Project
Upload a ZIP file containing a project.

```
POST /upload/
```

#### Request
- **Content-Type:** `multipart/form-data`
- **Parameter:** `file` (required) - ZIP file

#### Example
```bash
curl -F "file=@myproject.zip" http://localhost:8000/api/upload/
```

#### Response (Success - 200)
```json
{
    "status": "success",
    "project_id": "abc123def456789",
    "project_name": "myproject",
    "project_type": "django",
    "has_requirements": true,
    "detected_files": ["manage.py", "requirements.txt", "settings.py"]
}
```

#### Response (Error - 400)
```json
{
    "status": "error",
    "message": "Uploaded file is not a valid ZIP"
}
```

---

### 2. Start Deployment
Deploy a project using Docker.

```
POST /deploy/<project_id>/
```

#### Parameters
- `project_id` (required, path) - UUID from upload response

#### Request Body
None (empty POST)

#### Example
```bash
curl -X POST http://localhost:8000/api/deploy/abc123def456789/
```

#### Response (Success - 200)
```json
{
    "status": "success",
    "message": "Deployment started",
    "deployment_id": "deploy_abc123",
    "project_id": "abc123def456789"
}
```

#### Response (Error - 404)
```json
{
    "status": "error",
    "message": "Project not found"
}
```

#### Response (Error - 500)
```json
{
    "status": "error",
    "message": "Failed to start deployment: <error details>"
}
```

---

### 3. Get Deployment Status
Retrieve the current status of a deployment.

```
GET /deploy/<project_id>/
```

#### Parameters
- `project_id` (required, path) - UUID from upload response

#### Example
```bash
curl http://localhost:8000/api/deploy/abc123def456789/
```

#### Response (Success - 200, Building)
```json
{
    "status": "success",
    "deployment": {
        "id": "deploy_abc123",
        "project_id": "abc123def456789",
        "deployment_status": "building",
        "port": null,
        "container_id": "",
        "error_message": "",
        "build_log": "Sending build context to Docker daemon...\nStep 1/7...",
        "run_log": "",
        "created_at": "2026-01-30T10:30:45.123456Z",
        "updated_at": "2026-01-30T10:30:50.654321Z"
    }
}
```

#### Response (Success - 200, Running)
```json
{
    "status": "success",
    "deployment": {
        "id": "deploy_abc123",
        "project_id": "abc123def456789",
        "deployment_status": "running",
        "port": 8001,
        "container_id": "abc123def456789abcdef",
        "error_message": "",
        "build_log": "Successfully tagged mini-cloud-abc1:latest",
        "run_log": "abc123def456789abcdef",
        "container_logs": "Starting Flask server...",
        "created_at": "2026-01-30T10:30:45.123456Z",
        "updated_at": "2026-01-30T10:31:15.654321Z"
    }
}
```

#### Response (Success - 200, Failed)
```json
{
    "status": "success",
    "deployment": {
        "id": "deploy_abc123",
        "project_id": "abc123def456789",
        "deployment_status": "failed",
        "port": null,
        "container_id": "",
        "error_message": "Docker build failed: fatal error in app.py",
        "build_log": "ERROR: fatal error in app.py on line 5",
        "run_log": "",
        "created_at": "2026-01-30T10:30:45.123456Z",
        "updated_at": "2026-01-30T10:30:55.654321Z"
    }
}
```

#### Response (Success - 200, No Deployments)
```json
{
    "status": "success",
    "message": "No deployments yet",
    "deployment": null
}
```

---

### 4. Stop Deployment
Stop a running deployment container.

```
POST /deploy/<project_id>/stop/
```

#### Parameters
- `project_id` (required, path) - UUID from upload response

#### Example
```bash
curl -X POST http://localhost:8000/api/deploy/abc123def456789/stop/
```

#### Response (Success - 200)
```json
{
    "status": "success",
    "message": "Container stopped",
    "deployment_id": "deploy_abc123"
}
```

#### Response (Error - 400)
```json
{
    "status": "error",
    "message": "No running container found"
}
```

#### Response (Error - 404)
```json
{
    "status": "error",
    "message": "No running deployment found"
}
```

---

## Status Values

The `deployment_status` field can have these values:

| Status | Meaning | Next State |
|--------|---------|-----------|
| `pending` | Waiting to start | `building` |
| `building` | Building Docker image | `running` or `failed` |
| `running` | Container is executing | `stopped` |
| `failed` | Build or runtime error | (terminal) |
| `stopped` | Container was stopped | (terminal) |

---

## Data Models

### Project Object
```json
{
    "id": "string (UUID)",
    "project_name": "string",
    "project_type": "string (django|unknown)",
    "project_path": "string (filesystem path)",
    "has_requirements": "boolean",
    "created_at": "ISO 8601 datetime"
}
```

### Deployment Object
```json
{
    "id": "string (UUID)",
    "project_id": "string (UUID)",
    "deployment_status": "string (pending|building|running|failed|stopped)",
    "port": "integer or null (8000-9000)",
    "container_id": "string (Docker container ID)",
    "build_log": "string (Docker build output)",
    "run_log": "string (Docker run output)",
    "container_logs": "string (Application output)",
    "error_message": "string (Error details if failed)",
    "created_at": "ISO 8601 datetime",
    "updated_at": "ISO 8601 datetime"
}
```

---

## Common Patterns

### Poll Deployment Until Running
```bash
#!/bin/bash
project_id="abc123def456789"
max_attempts=60  # 5 minutes with 5s intervals

for i in $(seq 1 $max_attempts); do
    status=$(curl -s http://localhost:8000/api/deploy/$project_id/ | grep -o '"deployment_status":"[^"]*"' | cut -d'"' -f4)
    
    echo "Attempt $i: Status = $status"
    
    if [ "$status" = "running" ]; then
        echo "Deployment running!"
        curl -s http://localhost:8000/api/deploy/$project_id/ | python -m json.tool
        break
    elif [ "$status" = "failed" ]; then
        echo "Deployment failed!"
        curl -s http://localhost:8000/api/deploy/$project_id/ | python -m json.tool
        break
    fi
    
    sleep 5
done
```

### Upload and Deploy in Sequence
```bash
#!/bin/bash

# Upload
echo "Uploading..."
response=$(curl -s -F "file=@myproject.zip" http://localhost:8000/api/upload/)
project_id=$(echo $response | python -c "import sys, json; print(json.load(sys.stdin)['project_id'])")

echo "Project ID: $project_id"

# Deploy
echo "Deploying..."
curl -X POST http://localhost:8000/api/deploy/$project_id/

# Check status
echo "Checking status..."
sleep 10
curl -s http://localhost:8000/api/deploy/$project_id/ | python -m json.tool
```

### Get Running Port
```bash
#!/bin/bash
project_id="abc123def456789"

port=$(curl -s http://localhost:8000/api/deploy/$project_id/ | \
    python -c "import sys, json; d=json.load(sys.stdin).get('deployment', {}); print(d.get('port', 'N/A'))")

echo "Application running on port: $port"
curl http://localhost:$port/
```

---

## Error Codes

| HTTP Code | Meaning |
|-----------|---------|
| 200 | Success |
| 400 | Bad request (invalid ZIP, no running deployment) |
| 404 | Project not found |
| 500 | Server error (deployment start failed) |

---

## Rate Limiting
No rate limiting applied in MVP version.

## CORS
CSRF protection enabled. Use proper headers for requests.

## Authentication
No authentication required in MVP version.

---

## Example Workflow

```
1. POST /upload/
   ↓ project_id

2. POST /deploy/<project_id>/
   ↓ deployment_id (returns immediately)

3. GET /deploy/<project_id>/
   ↓ status = "building" → (wait) → status = "running"

4. curl http://localhost:<port>/
   ↓ Application response

5. POST /deploy/<project_id>/stop/
   ↓ status = "stopped"
```

---

## Live Testing

```bash
# Test with curl
API="http://localhost:8000/api"

# Create a test ZIP
echo "print('Hello')" > test.py
echo "requests==2.31.0" > requirements.txt
zip -q test.zip test.py requirements.txt

# Upload
curl -F "file=@test.zip" $API/upload/

# [Copy project_id from response]

# Deploy
curl -X POST $API/deploy/abc123def456789/

# Monitor (repeat every 5 seconds)
curl $API/deploy/abc123def456789/ | python -m json.tool

# Stop when running
curl -X POST $API/deploy/abc123def456789/stop/
```

---

For more details, see [DEPLOYMENT.md](DEPLOYMENT.md)
