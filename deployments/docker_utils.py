import os
import subprocess
import socket
from pathlib import Path
from typing import Tuple, Optional


def find_available_port(start_port: int = 8000, max_port: int = 9000) -> int:
    """Find an available port on the system"""
    for port in range(start_port, max_port):
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            result = sock.connect_ex(('127.0.0.1', port))
            sock.close()
            if result != 0:
                return port
        except Exception:
            continue
    raise RuntimeError("No available ports found")


def generate_dockerfile(project_path: str) -> str:
    """Generate a Dockerfile for the project"""
    # Check if requirements.txt exists
    req_file = os.path.join(project_path, 'requirements.txt')
    install_deps = ""
    if os.path.exists(req_file):
        install_deps = "COPY requirements.txt .\nRUN pip install --no-cache-dir -r requirements.txt\n"

    # Check if it's a Django project
    is_django = os.path.exists(os.path.join(project_path, 'manage.py'))
    cmd = "CMD [\"gunicorn\", \"--bind\", \"0.0.0.0:8000\", \"minicld.wsgi:application\"]"
    if not is_django:
        cmd = "CMD [\"python\", \"-m\", \"http.server\", \"8000\"]"

    dockerfile = f"""FROM python:3.10-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \\
    gcc \\
    && rm -rf /var/lib/apt/lists/*

{install_deps}
COPY . .

EXPOSE 8000

{cmd}
"""
    return dockerfile


def build_docker_image(project_path: str, image_name: str) -> Tuple[bool, str]:
    """Build a Docker image for the project"""
    try:
        # Generate Dockerfile
        dockerfile_path = os.path.join(project_path, 'Dockerfile')
        dockerfile_content = generate_dockerfile(project_path)
        
        with open(dockerfile_path, 'w') as f:
            f.write(dockerfile_content)
        
        # Build the image
        cmd = [
            'docker', 'build',
            '-t', image_name,
            project_path
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=300
        )
        
        if result.returncode == 0:
            return True, result.stdout + result.stderr
        else:
            return False, result.stderr
    
    except subprocess.TimeoutExpired:
        return False, "Docker build timed out (5 minutes)"
    except Exception as e:
        return False, f"Build error: {str(e)}"


def run_docker_container(image_name: str, port: int) -> Tuple[bool, str, Optional[str]]:
    """Run a Docker container and return container ID"""
    try:
        cmd = [
            'docker', 'run',
            '-d',  # Detached mode
            '-p', f'{port}:8000',
            '--restart=unless-stopped',
            image_name
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode == 0:
            container_id = result.stdout.strip()
            return True, result.stdout, container_id
        else:
            return False, result.stderr, None
    
    except subprocess.TimeoutExpired:
        return False, "Docker run timed out", None
    except Exception as e:
        return False, f"Run error: {str(e)}", None


def stop_docker_container(container_id: str) -> Tuple[bool, str]:
    """Stop a running Docker container"""
    try:
        cmd = ['docker', 'stop', container_id]
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30
        )
        
        if result.returncode == 0:
            return True, result.stdout
        else:
            return False, result.stderr
    
    except Exception as e:
        return False, f"Stop error: {str(e)}"


def get_container_logs(container_id: str) -> str:
    """Get logs from a running container"""
    try:
        cmd = ['docker', 'logs', container_id]
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=10
        )
        return result.stdout + result.stderr
    except Exception as e:
        return f"Error retrieving logs: {str(e)}"
