# Docker Installation - Quick Reference

## One-Line Installation

```bash
sudo bash install-docker.sh
```

## What Gets Installed

| Component | Purpose |
|-----------|---------|
| docker-ce | Docker Engine (core) |
| docker-ce-cli | Docker command-line interface |
| containerd.io | Container runtime |
| docker-buildx-plugin | Multi-architecture image builder |
| docker-compose-plugin | Docker Compose (docker compose command) |

## Installation Steps (Automated)

1. ✅ Update system packages
2. ✅ Install dependencies (curl, ca-certificates, gnupg, lsb-release)
3. ✅ Add Docker GPG security key
4. ✅ Add Docker's official repository
5. ✅ Install Docker Engine and components
6. ✅ Enable Docker service (auto-start)
7. ✅ Add user to docker group (run without sudo)
8. ✅ Verify installation

**Total Time**: ~3-5 minutes on fresh system

## After Installation

```bash
# Log out and back in
exit

# Test Docker
docker run hello-world
docker --version
docker compose version
```

## Useful Commands After Setup

```bash
# Show Docker version
docker --version

# Show Docker info
docker info

# List running containers
docker ps

# List all containers (including stopped)
docker ps -a

# List Docker images
docker images

# Test Docker Compose
docker compose version

# Build a Docker image
docker build -t myapp:1.0 .

# Run a container
docker run -d -p 8000:8000 myapp:1.0

# Stop a container
docker stop CONTAINER_ID

# View container logs
docker logs CONTAINER_ID
```

## Verification Checklist

After running the script, verify:

```bash
# ✓ Docker command exists
which docker

# ✓ Docker version
docker --version

# ✓ Docker service running
sudo systemctl status docker

# ✓ User in docker group
groups $USER

# ✓ Docker works without sudo (after logout/login)
docker ps

# ✓ Docker Compose works
docker compose version

# ✓ Can pull and run images
docker run hello-world
```

## Troubleshooting

### Issue: "Command not found: docker"
**Solution**: 
```bash
# Re-run the script
sudo bash install-docker.sh

# Or check if it's in PATH
echo $PATH
```

### Issue: "Permission denied while trying to connect to Docker daemon"
**Solution**:
```bash
# Log out and log back in
exit

# If still failing, add user to group
sudo usermod -aG docker $USER

# Then log out/in again
```

### Issue: "Docker daemon not responding"
**Solution**:
```bash
# Check if service is running
sudo systemctl status docker

# Restart the service
sudo systemctl restart docker

# Check logs
sudo journalctl -u docker -n 50
```

### Issue: "Failed to add repository"
**Solution**:
```bash
# Check internet connection
ping download.docker.com

# Update package lists
sudo apt update

# Try the script again
sudo bash install-docker.sh
```

## Script Features

✅ **Idempotent** - Safe to run multiple times  
✅ **Error Handling** - Exits on any error  
✅ **Colored Output** - Easy to read status  
✅ **Fast Verification** - Checks before installing  
✅ **User Friendly** - Clear messages throughout  
✅ **Group Management** - Run Docker without sudo  
✅ **Service Management** - Auto-start on boot  
✅ **Official Repos** - Uses Docker's official sources  

## Script Safety

- ✅ Uses official Docker GPG keys
- ✅ Installs from official repositories
- ✅ Verifies package authenticity
- ✅ Only modifies system where necessary
- ✅ Proper error handling throughout
- ✅ Clear before/after state

## System Requirements

- **OS**: Ubuntu 20.04+ (Focal, Jammy, Noble, etc.)
- **Disk**: ~2GB free space
- **RAM**: 2GB+ recommended
- **Network**: Internet connection
- **Privileges**: sudo/root access

## Integration with Mini-Cloud

After Docker is installed, you can use it with your mini-cloud deployment system:

```bash
# Start mini-cloud server
python3 manage.py runserver

# In another terminal, run deployments
python3 example_deploy.py

# Docker will automatically be available for deployments
```

## Environment Setup

After successful installation:

```bash
# Docker socket location
/var/run/docker.sock

# Docker config directory
~/.docker/

# Docker data location
/var/lib/docker/

# Docker service
docker.service (systemd)
```

## Common Next Steps

```bash
# 1. Pull an Ubuntu image
docker pull ubuntu

# 2. Run an interactive container
docker run -it ubuntu /bin/bash

# 3. Create a Dockerfile
cat > Dockerfile << 'EOF'
FROM python:3.10-slim
WORKDIR /app
COPY . .
RUN pip install -r requirements.txt
CMD ["python", "app.py"]
EOF

# 4. Build an image
docker build -t myapp:1.0 .

# 5. Run your image
docker run -d -p 8000:8000 myapp:1.0
```

## Script Execution Examples

### Basic Usage
```bash
sudo bash install-docker.sh
```

### Save Log Output
```bash
sudo bash install-docker.sh | tee install.log
```

### Run Silently
```bash
sudo bash install-docker.sh > /dev/null 2>&1
```

### Debug Mode
```bash
sudo bash -x install-docker.sh
```

## References

- Docker Official Docs: https://docs.docker.com/engine/install/ubuntu/
- Ubuntu Docs: https://ubuntu.com/
- Mini-Cloud Docs: See DEPLOYMENT.md

## Support Files

| File | Purpose |
|------|---------|
| install-docker.sh | The installation script |
| INSTALL_DOCKER.md | Detailed guide (this file) |
| QUICKSTART.md | Mini-Cloud quick start |
| DEPLOYMENT.md | Deployment system docs |
| docker_utils.py | Docker integration code |

---

**Ready to install Docker?**

```bash
sudo bash install-docker.sh
```

**Questions?** See INSTALL_DOCKER.md for detailed guide.
