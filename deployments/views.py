import os
import re
import uuid
import zipfile
import shutil
import threading
import logging
from functools import wraps
from pathlib import Path
from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST, require_http_methods
from django.shortcuts import get_object_or_404

from django.contrib.auth import authenticate
from rest_framework.authtoken.models import Token

from .models import Project, Deployment
from .docker_utils import (
    build_docker_image,
    run_docker_container,
    stop_docker_container,
    get_container_logs,
    find_available_port
)

logger = logging.getLogger(__name__)


def _sanitize_name(name: str) -> str:
    stem = Path(name).stem
    if not stem:
        return 'project'
    return re.sub(r'[^A-Za-z0-9_.-]', '_', stem)


def require_token_or_session(view_func):
    """Allow access if the request is from an authenticated session user or a valid DRF Token.

    Clients should pass the token in the `Authorization` header as:
    `Authorization: Token <token>`
    """
    @wraps(view_func)
    def _wrapped(request, *args, **kwargs):
        # Session-authenticated user allowed
        if hasattr(request, 'user') and getattr(request.user, 'is_authenticated', False):
            return view_func(request, *args, **kwargs)

        auth = request.META.get('HTTP_AUTHORIZATION')
        if not auth:
            return JsonResponse(
                {'status': 'error', 'message': 'Authentication required'},
                status=401,
                headers={'WWW-Authenticate': 'Token realm="mini-cloud"'},
            )

        try:
            method, token_key = auth.split(' ', 1)
            if method.lower() != 'token':
                raise ValueError('Invalid auth scheme')
        except Exception:
            return JsonResponse({'status': 'error', 'message': 'Invalid Authorization header'}, status=400)

        token = Token.objects.select_related('user').filter(key=token_key).first()
        if not token or not token.user.is_active:
            logger.warning('Failed token auth attempt')
            return JsonResponse(
                {'status': 'error', 'message': 'Invalid or disabled token'},
                status=401,
                headers={'WWW-Authenticate': 'Token realm="mini-cloud"'},
            )

        request.user = token.user
        return view_func(request, *args, **kwargs)

    return _wrapped


@csrf_exempt
@require_token_or_session
@require_POST
def upload_project(request):
    uploaded = request.FILES.get('file') or request.FILES.get('zip')
    if not uploaded:
        logger.warning('Upload attempt with no file from %s', request.META.get('REMOTE_ADDR'))
        return JsonResponse({'status': 'error', 'message': 'No file provided'}, status=400)

    logger.info('Upload attempt by user=%s filename=%s', getattr(getattr(request, 'user', None), 'username', None), getattr(uploaded, 'name', None))

    upload_dir = getattr(settings, 'DEPLOYMENTS_UPLOAD_DIR', settings.BASE_DIR / 'deployments' / 'uploads')
    extract_root = getattr(settings, 'DEPLOYMENTS_EXTRACT_DIR', settings.BASE_DIR / 'deployments' / 'extracted')

    # Normalize to string paths
    upload_dir = str(upload_dir) if isinstance(upload_dir, Path) else upload_dir
    extract_root = str(extract_root) if isinstance(extract_root, Path) else extract_root

    os.makedirs(upload_dir, exist_ok=True)
    os.makedirs(extract_root, exist_ok=True)

    original_name = uploaded.name
    unique_name = f"{uuid.uuid4().hex}_{original_name}"
    dest_path = os.path.join(upload_dir, unique_name)

    with open(dest_path, 'wb+') as dst:
        for chunk in uploaded.chunks():
            dst.write(chunk)

    logger.info('Saved uploaded file to %s', dest_path)

    try:
        is_zip = zipfile.is_zipfile(dest_path)
    except Exception as e:
        logger.exception('Error checking zipfile: %s', e)
        is_zip = False

    if not is_zip:
        logger.warning('Uploaded file is not a zip: %s', dest_path)
        try:
            os.remove(dest_path)
        except Exception:
            pass
        return JsonResponse({'status': 'error', 'message': 'Uploaded file is not a valid ZIP'}, status=400)

    # Determine project name and extraction path
    project_base = _sanitize_name(original_name)
    project_dir = os.path.join(extract_root, project_base)
    if os.path.exists(project_dir):
        project_dir = f"{project_dir}_{uuid.uuid4().hex[:8]}"
    try:
        os.makedirs(project_dir, exist_ok=False)
    except FileExistsError:
        # fall back to unique name
        project_dir = f"{project_dir}_{uuid.uuid4().hex[:8]}"
        os.makedirs(project_dir, exist_ok=True)

    # Try extracting and handle corrupted archives safely
    try:
        with zipfile.ZipFile(dest_path, 'r') as zf:
            zf.extractall(project_dir)
    except (zipfile.BadZipFile, RuntimeError, OSError) as e:
        logger.exception('Known extraction failure for %s: %s', dest_path, e)
        # Cleanup partial extraction and uploaded file
        try:
            shutil.rmtree(project_dir)
        except Exception:
            pass
        try:
            os.remove(dest_path)
        except Exception:
            pass
        return JsonResponse({'status': 'error', 'message': 'ZIP file is corrupted or could not be extracted'}, status=400)
    except Exception as e:
        logger.exception('Unexpected extraction failure for %s: %s', dest_path, e)
        try:
            shutil.rmtree(project_dir)
        except Exception:
            pass
        return JsonResponse({'status': 'error', 'message': f'Extraction failed: {e}'}, status=500)

    # Detect key project files
    targets = {'manage.py': False, 'requirements.txt': False, 'settings.py': False}
    detected = []
    for root, dirs, files in os.walk(project_dir):
        for f in files:
            fname = f.lower()
            if fname == 'manage.py' and not targets['manage.py']:
                targets['manage.py'] = True
                detected.append(os.path.relpath(os.path.join(root, f), start=project_dir))
            elif fname == 'requirements.txt' and not targets['requirements.txt']:
                targets['requirements.txt'] = True
                detected.append(os.path.relpath(os.path.join(root, f), start=project_dir))
            elif fname == 'settings.py' and not targets['settings.py']:
                targets['settings.py'] = True
                detected.append(os.path.relpath(os.path.join(root, f), start=project_dir))

    project_type = 'django' if targets['manage.py'] else 'unknown'
    has_requirements = bool(targets['requirements.txt'])

    project_name = os.path.basename(project_dir)
    project_id = uuid.uuid4().hex

    # Store project in database
    try:
        Project.objects.create(
            id=project_id,
            project_name=project_name,
            project_type=project_type,
            project_path=project_dir,
            has_requirements=has_requirements,
        )
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': f'Failed to save project: {str(e)}'
        }, status=500)

    return JsonResponse({
        'status': 'success',
        'project_id': project_id,
        'project_name': project_name,
        'project_type': project_type,
        'has_requirements': has_requirements,
        'detected_files': detected,
    })


def _deploy_background(deployment_id: str, project: Project) -> None:
    """Background task to build and run Docker container"""
    deployment = Deployment.objects.get(id=deployment_id)
    
    try:
        # Update status to building
        deployment.status = 'building'
        deployment.save()
        
        # Build Docker image
        image_name = f"mini-cloud-{project.id[:8]}:latest"
        success, build_log = build_docker_image(project.project_path, image_name)
        
        deployment.build_log = build_log
        deployment.save()
        
        if not success:
            deployment.status = 'failed'
            deployment.error_message = f"Docker build failed: {build_log}"
            deployment.save()
            return
        
        # Find available port
        try:
            port = find_available_port(start_port=8000, max_port=9000)
        except RuntimeError as e:
            deployment.status = 'failed'
            deployment.error_message = str(e)
            deployment.save()
            return
        
        # Run Docker container
        success, run_log, container_id = run_docker_container(image_name, port)
        
        deployment.run_log = run_log
        deployment.port = port
        deployment.container_id = container_id or ""
        deployment.save()
        
        if success and container_id:
            deployment.status = 'running'
            deployment.save()
        else:
            deployment.status = 'failed'
            deployment.error_message = f"Docker run failed: {run_log}"
            deployment.save()
    
    except Exception as e:
        deployment.status = 'failed'
        deployment.error_message = f"Deployment error: {str(e)}"
        deployment.save()


@csrf_exempt
@require_http_methods(["POST", "GET"])
def deploy_project(request, project_id: str):
    """
    Deploy a project using Docker
    
    POST /api/deploy/<project_id>/ - Start deployment
    GET /api/deploy/<project_id>/ - Get deployment status
    """
    
    # Get the project
    project = get_object_or_404(Project, id=project_id)
    
    if request.method == 'POST':
        # Start a new deployment
        deployment_id = uuid.uuid4().hex
        
        try:
            deployment = Deployment.objects.create(
                id=deployment_id,
                project=project,
                status='pending'
            )
            
            # Start background deployment task
            thread = threading.Thread(
                target=_deploy_background,
                args=(deployment_id, project),
                daemon=True
            )
            thread.start()
            
            return JsonResponse({
                'status': 'success',
                'message': 'Deployment started',
                'deployment_id': deployment_id,
                'project_id': project_id,
            })
        
        except Exception as e:
            return JsonResponse({
                'status': 'error',
                'message': f'Failed to start deployment: {str(e)}'
            }, status=500)
    
    elif request.method == 'GET':
        # Get latest deployment status
        try:
            # Get the latest deployment for this project
            deployment = Deployment.objects.filter(project=project).latest('created_at')
            
            response = {
                'status': 'success',
                'deployment': {
                    'id': deployment.id,
                    'project_id': project_id,
                    'deployment_status': deployment.status,
                    'port': deployment.port,
                    'container_id': deployment.container_id,
                    'error_message': deployment.error_message,
                    'created_at': deployment.created_at.isoformat(),
                    'updated_at': deployment.updated_at.isoformat(),
                }
            }
            
            # Include logs if available
            if deployment.build_log:
                response['deployment']['build_log'] = deployment.build_log[:1000]  # Last 1000 chars
            if deployment.run_log:
                response['deployment']['run_log'] = deployment.run_log[:1000]
            
            # If running, fetch current container logs
            if deployment.status == 'running' and deployment.container_id:
                try:
                    logs = get_container_logs(deployment.container_id)
                    response['deployment']['container_logs'] = logs[:500]
                except Exception:
                    pass
            
            return JsonResponse(response)
        
        except Deployment.DoesNotExist:
            return JsonResponse({
                'status': 'success',
                'message': 'No deployments yet',
                'deployment': None
            })
        except Exception as e:
            return JsonResponse({
                'status': 'error',
                'message': f'Failed to get deployment status: {str(e)}'
            }, status=500)


@csrf_exempt
@require_http_methods(["POST"])
def stop_deployment(request, project_id: str):
    """Stop a running deployment"""
    
    project = get_object_or_404(Project, id=project_id)
    
    try:
        # Get the latest deployment
        deployment = Deployment.objects.filter(
            project=project,
            status='running'
        ).latest('created_at')
        
        if not deployment.container_id:
            return JsonResponse({
                'status': 'error',
                'message': 'No running container found'
            }, status=400)
        
        # Stop the container
        success, log = stop_docker_container(deployment.container_id)
        
        if success:
            deployment.status = 'stopped'
            deployment.run_log = log
            deployment.save()
            
            return JsonResponse({
                'status': 'success',
                'message': 'Container stopped',
                'deployment_id': deployment.id,
            })
        else:
            return JsonResponse({
                'status': 'error',
                'message': f'Failed to stop container: {log}'
            }, status=500)
    
    except Deployment.DoesNotExist:
        return JsonResponse({
            'status': 'error',
            'message': 'No running deployment found'
        }, status=404)
    except Exception as e:
        return JsonResponse({
            'status': 'error',
            'message': f'Error: {str(e)}'
        }, status=500)
