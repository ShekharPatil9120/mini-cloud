from django.db import models
import json


class Project(models.Model):
    """Represents an uploaded project"""
    id = models.CharField(max_length=255, primary_key=True)
    project_name = models.CharField(max_length=255)
    project_type = models.CharField(max_length=50)  # 'django', 'unknown'
    project_path = models.TextField()
    has_requirements = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.project_name} ({self.project_type})"


class Deployment(models.Model):
    """Represents a deployment of a project"""
    STATUS_CHOICES = [
        ('pending', 'Pending'),
        ('building', 'Building'),
        ('running', 'Running'),
        ('failed', 'Failed'),
        ('stopped', 'Stopped'),
    ]

    id = models.CharField(max_length=255, primary_key=True)
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name='deployments')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    port = models.IntegerField(null=True, blank=True)
    container_id = models.CharField(max_length=255, blank=True)
    build_log = models.TextField(blank=True)
    run_log = models.TextField(blank=True)
    error_message = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Deployment {self.id} - {self.status}"
