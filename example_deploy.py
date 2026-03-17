#!/usr/bin/env python3
"""
Example script demonstrating Mini-Cloud deployment API usage.
"""

import requests
import json
import time
import sys
from pathlib import Path

API_BASE = "http://localhost:8000/api"


def create_test_project(name="test_flask", temp_dir="/tmp"):
    """Create a simple test project"""
    import zipfile
    import os
    
    temp_dir = Path(temp_dir)
    project_dir = temp_dir / name
    
    # Create project structure
    project_dir.mkdir(parents=True, exist_ok=True)
    
    # Create requirements.txt
    requirements = """Flask==2.3.0
Werkzeug==2.3.0"""
    (project_dir / "requirements.txt").write_text(requirements)
    
    # Create app.py
    app_code = '''from flask import Flask, jsonify
import os

app = Flask(__name__)

@app.route('/')
def hello():
    return jsonify({
        'message': 'Hello from Mini-Cloud!',
        'container': os.environ.get('HOSTNAME', 'unknown')
    })

@app.route('/health')
def health():
    return jsonify({'status': 'ok'})

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=8000, debug=False)
'''
    (project_dir / "app.py").write_text(app_code)
    
    # Create ZIP
    zip_path = temp_dir / f"{name}.zip"
    with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
        for file_path in project_dir.rglob('*'):
            if file_path.is_file():
                arcname = file_path.relative_to(project_dir)
                zf.write(file_path, arcname)
    
    return zip_path


def upload_project(zip_path):
    """Upload a project ZIP file"""
    print(f"\n1. Uploading project from {zip_path}...")
    
    with open(zip_path, 'rb') as f:
        response = requests.post(
            f"{API_BASE}/upload/",
            files={'file': f}
        )
    
    if response.status_code != 200:
        print(f"❌ Upload failed: {response.text}")
        return None
    
    data = response.json()
    print(f"✓ Upload successful!")
    print(f"  Project ID: {data['project_id']}")
    print(f"  Project Name: {data['project_name']}")
    print(f"  Project Type: {data['project_type']}")
    print(f"  Has Requirements: {data['has_requirements']}")
    print(f"  Detected Files: {', '.join(data['detected_files'])}")
    
    return data['project_id']


def deploy_project(project_id):
    """Start a deployment"""
    print(f"\n2. Starting deployment for project {project_id}...")
    
    response = requests.post(f"{API_BASE}/deploy/{project_id}/")
    
    if response.status_code != 200:
        print(f"❌ Deployment start failed: {response.text}")
        return None
    
    data = response.json()
    print(f"✓ Deployment started!")
    print(f"  Deployment ID: {data['deployment_id']}")
    
    return data['deployment_id']


def get_deployment_status(project_id, deployment_id=None):
    """Get current deployment status"""
    response = requests.get(f"{API_BASE}/deploy/{project_id}/")
    
    if response.status_code != 200:
        print(f"❌ Status check failed: {response.text}")
        return None
    
    data = response.json()
    deployment = data.get('deployment')
    
    if not deployment:
        print("ℹ️  No deployments yet")
        return None
    
    return deployment


def monitor_deployment(project_id, max_wait=120, check_interval=5):
    """Monitor deployment progress"""
    print(f"\n3. Monitoring deployment status (max wait: {max_wait}s)...")
    
    start_time = time.time()
    last_status = None
    
    while time.time() - start_time < max_wait:
        deployment = get_deployment_status(project_id)
        
        if not deployment:
            time.sleep(check_interval)
            continue
        
        current_status = deployment['deployment_status']
        
        # Print status if changed
        if current_status != last_status:
            status_emoji = {
                'pending': '⏳',
                'building': '🔨',
                'running': '✓',
                'failed': '❌',
                'stopped': '⏹️'
            }
            emoji = status_emoji.get(current_status, '?')
            print(f"  {emoji} Status: {current_status}")
            last_status = current_status
            
            if current_status == 'building':
                if deployment.get('build_log'):
                    print(f"     Build: {deployment['build_log'][-200:]}")
        
        if current_status == 'running':
            print(f"✓ Deployment successful!")
            print(f"  Container ID: {deployment['container_id']}")
            print(f"  Exposed Port: {deployment['port']}")
            print(f"  Access at: http://localhost:{deployment['port']}/")
            return deployment
        
        elif current_status == 'failed':
            print(f"❌ Deployment failed!")
            print(f"  Error: {deployment.get('error_message', 'Unknown error')}")
            if deployment.get('build_log'):
                print(f"  Build Log: {deployment['build_log'][-500:]}")
            return None
        
        time.sleep(check_interval)
    
    print(f"⏱️  Timeout waiting for deployment")
    deployment = get_deployment_status(project_id)
    return deployment


def test_application(port):
    """Test the running application"""
    print(f"\n4. Testing application on http://localhost:{port}/...")
    
    try:
        response = requests.get(f"http://localhost:{port}/", timeout=5)
        if response.status_code == 200:
            print(f"✓ Application responding!")
            print(f"  Response: {response.json()}")
            return True
    except requests.exceptions.RequestException as e:
        print(f"⚠️  Could not reach application: {e}")
        print(f"   (May still be starting up)")
    
    return False


def main():
    """Run the example"""
    print("=" * 60)
    print("Mini-Cloud Deployment Example")
    print("=" * 60)
    
    # Check API is available
    try:
        response = requests.get(f"{API_BASE}/../", timeout=2)
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to API at {API_BASE}")
        print("   Make sure Django dev server is running: python3 manage.py runserver")
        sys.exit(1)
    
    # Create test project
    print("\n0. Creating test project...")
    zip_path = create_test_project()
    print(f"✓ Test project created at {zip_path}")
    
    # Upload
    project_id = upload_project(zip_path)
    if not project_id:
        return
    
    # Deploy
    deployment_id = deploy_project(project_id)
    if not deployment_id:
        return
    
    # Monitor
    deployment = monitor_deployment(project_id)
    if not deployment:
        return
    
    # Test application
    if deployment['port']:
        time.sleep(3)  # Give container a moment to fully start
        test_application(deployment['port'])
    
    print("\n" + "=" * 60)
    print("✓ Example complete!")
    print("=" * 60)


if __name__ == '__main__':
    main()
