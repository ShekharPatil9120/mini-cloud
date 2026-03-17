# Docker Deployment - Testing Checklist

## Pre-Test Setup

- [ ] Docker installed and running: `docker --version` and `docker ps`
- [ ] Django server running: `python3 manage.py runserver`
- [ ] Database migrations applied: `python3 manage.py migrate`
- [ ] API accessible: `curl http://localhost:8000/api/`

## Unit Tests (Manual)

### 1. Project Upload
**Test:** Upload a valid ZIP file
```bash
zip test.zip requirements.txt
curl -F "file=@test.zip" http://localhost:8000/api/upload/
```
- [ ] Returns 200 status
- [ ] Returns project_id
- [ ] Returns project_type (should be 'unknown')
- [ ] File extracted to deployments/extracted/

**Test:** Upload invalid file
```bash
curl -F "file=@notazip.txt" http://localhost:8000/api/upload/
```
- [ ] Returns 400 status
- [ ] Returns error message about ZIP validation

### 2. Django Project Detection
**Test:** Upload a Django project ZIP
```bash
# Create test Django project
django-admin startproject testproject
cd testproject
pip freeze > requirements.txt
cd ..
zip -r testproject.zip testproject/
curl -F "file=@testproject.zip" http://localhost:8000/api/upload/
```
- [ ] Returns project_type = 'django'
- [ ] has_requirements = true (if requirements.txt exists)
- [ ] detected_files includes manage.py

### 3. Deployment Start (Non-Blocking)
**Test:** Start deployment
```bash
curl -X POST http://localhost:8000/api/deploy/PROJECT_ID/
```
- [ ] Returns 200 status
- [ ] Returns deployment_id
- [ ] Returns immediately (doesn't block)
- [ ] Deployment record created in database

### 4. Deployment Status Monitoring
**Test:** Get deployment status during build
```bash
curl http://localhost:8000/api/deploy/PROJECT_ID/
```
- [ ] Returns deployment object
- [ ] Shows status = 'building'
- [ ] build_log contains Docker output
- [ ] Can be polled multiple times

**Test:** Get status after completion
```bash
# Wait 30 seconds
sleep 30
curl http://localhost:8000/api/deploy/PROJECT_ID/ | python -m json.tool
```
- [ ] Shows status = 'running' (if successful)
- [ ] Has port assigned (8000-9000 range)
- [ ] Has container_id
- [ ] No error_message (or empty)

### 5. Port Allocation
**Test:** Multiple deployments use different ports
```bash
curl -X POST http://localhost:8000/api/deploy/PROJECT_ID_1/
sleep 30
curl -X POST http://localhost:8000/api/deploy/PROJECT_ID_2/
sleep 30
curl http://localhost:8000/api/deploy/PROJECT_ID_1/ | grep port
curl http://localhost:8000/api/deploy/PROJECT_ID_2/ | grep port
```
- [ ] Each deployment gets unique port
- [ ] Ports are in 8000-9000 range
- [ ] Ports are different

### 6. Dockerfile Generation
**Test:** Check generated Dockerfile
```bash
# After deployment, check:
cat deployments/extracted/PROJECT_NAME/Dockerfile
```
- [ ] Uses python:3.10-slim
- [ ] Installs system dependencies (gcc)
- [ ] Copies requirements.txt
- [ ] Runs pip install
- [ ] Sets WORKDIR to /app
- [ ] Exposes port 8000

### 7. Container Execution
**Test:** Verify container is running
```bash
docker ps | grep mini-cloud
```
- [ ] Container is running
- [ ] Port is mapped correctly
- [ ] Container has proper name

**Test:** Access the deployed application
```bash
curl http://localhost:PORT/
```
- [ ] Application responds
- [ ] Returns expected output
- [ ] Check container logs: `docker logs CONTAINER_ID`

### 8. Stop Deployment
**Test:** Stop a running deployment
```bash
curl -X POST http://localhost:8000/api/deploy/PROJECT_ID/stop/
```
- [ ] Returns 200 status
- [ ] Returns success message
- [ ] Container stops: `docker ps` no longer shows container
- [ ] Status changes to 'stopped'

**Test:** Stop non-existent deployment
```bash
curl -X POST http://localhost:8000/api/deploy/INVALID_ID/stop/
```
- [ ] Returns 404 status
- [ ] Returns error message

### 9. Error Handling
**Test:** Docker not available
```bash
# Stop Docker temporarily
sudo systemctl stop docker
curl -X POST http://localhost:8000/api/deploy/PROJECT_ID/
sleep 5
curl http://localhost:8000/api/deploy/PROJECT_ID/
# Restart Docker
sudo systemctl start docker
```
- [ ] Status changes to 'failed'
- [ ] error_message contains Docker error info
- [ ] API still responsive

**Test:** Build failure (corrupted project)
```bash
# Create empty ZIP
zip empty.zip
curl -F "file=@empty.zip" http://localhost:8000/api/upload/
curl -X POST http://localhost:8000/api/deploy/PROJECT_ID/
sleep 10
curl http://localhost:8000/api/deploy/PROJECT_ID/
```
- [ ] Status shows 'failed'
- [ ] build_log contains error details
- [ ] error_message is populated

### 10. Logs Capture
**Test:** Build logs are captured
```bash
curl http://localhost:8000/api/deploy/PROJECT_ID/ | jq '.deployment.build_log'
```
- [ ] build_log contains Docker build output
- [ ] Shows image building steps
- [ ] Shows successful build message

**Test:** Run logs are captured
```bash
curl http://localhost:8000/api/deploy/PROJECT_ID/ | jq '.deployment.run_log'
```
- [ ] run_log contains Docker run output
- [ ] Shows container ID

**Test:** Container logs are retrievable
```bash
curl http://localhost:8000/api/deploy/PROJECT_ID/ | jq '.deployment.container_logs'
```
- [ ] container_logs contains output from running app
- [ ] Updates as app runs

## Integration Tests

### 1. Complete Workflow
```bash
# 1. Create test project
python3 example_deploy.py
```
- [ ] Script completes without errors
- [ ] Project uploaded successfully
- [ ] Deployment created
- [ ] Status monitored
- [ ] Application tested
- [ ] Shows success message

### 2. Django Admin
```bash
# Create superuser
python3 manage.py createsuperuser

# Visit http://localhost:8000/admin/
```
- [ ] Can view Projects list
- [ ] Can view Deployments list
- [ ] Can search projects by name
- [ ] Can filter by project type
- [ ] Can view deployment details
- [ ] Logs are displayed in admin
- [ ] Cannot manually add deployments (button disabled)

### 3. Database Integrity
```bash
# Check database
python3 manage.py dbshell
```
- [ ] Project table has uploaded projects
- [ ] Deployment table has deployment records
- [ ] Foreign key relationships intact
- [ ] Timestamps are correct

### 4. Background Processing
```bash
# Time deployment to verify non-blocking
time curl -X POST http://localhost:8000/api/deploy/PROJECT_ID/
```
- [ ] Returns in < 1 second (non-blocking)
- [ ] Deployment continues in background
- [ ] Can make other API calls while building

## Edge Cases

- [ ] Upload empty ZIP
- [ ] Upload ZIP with no requirements.txt
- [ ] Upload ZIP with only manage.py
- [ ] Deploy same project twice (different ports)
- [ ] Stop already stopped container
- [ ] Get status for non-existent project
- [ ] Very large project (>1GB)
- [ ] Project with special characters in name
- [ ] Concurrent deployments

## Performance Tests

- [ ] Deployment completes in < 2 minutes
- [ ] Build log is reasonably sized (< 50KB)
- [ ] API response time < 100ms for status checks
- [ ] Can handle 10+ deployments
- [ ] Port allocation is fast

## Documentation Tests

- [ ] README.md is accurate
- [ ] QUICKSTART.md instructions work
- [ ] DEPLOYMENT.md examples are valid
- [ ] IMPLEMENTATION.md describes implementation
- [ ] Code is well-commented

## Cleanup

After testing:
```bash
# Stop containers
docker stop $(docker ps -q)

# Remove images
docker rmi mini-cloud-*

# Clear extracted projects
rm -rf deployments/extracted/*

# Clear uploads
rm -rf deployments/uploads/*

# Reset database (optional)
rm db.sqlite3
python3 manage.py migrate
```

## Test Report Template

```
Date: ____
Tester: ____
Python Version: python3 --version
Django Version: python3 -c "import django; print(django.__version__)"
Docker Version: docker --version

Tests Passed: ___/30
Tests Failed: ___/30

Critical Issues:
- 

Minor Issues:
- 

Notes:
- 

Recommended Actions:
- 
```

## Sign-Off

- [ ] All core functionality tests pass
- [ ] All integration tests pass
- [ ] No critical errors
- [ ] Documentation is complete and accurate
- [ ] Ready for deployment

**Tested By:** ________________  
**Date:** ________________  
**Status:** ☐ PASS ☐ FAIL
