from django.urls import path
from .views import upload_project, deploy_project, stop_deployment

urlpatterns = [
    path('upload/', upload_project, name='upload_project'),
    path('deploy/<str:project_id>/', deploy_project, name='deploy_project'),
    path('deploy/<str:project_id>/stop/', stop_deployment, name='stop_deployment'),
]
