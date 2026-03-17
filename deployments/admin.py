from django.contrib import admin
from .models import Project, Deployment


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ('id', 'project_name', 'project_type', 'has_requirements', 'created_at')
    list_filter = ('project_type', 'has_requirements', 'created_at')
    search_fields = ('project_name', 'id')
    readonly_fields = ('id', 'created_at', 'project_path')
    
    fieldsets = (
        ('Project Information', {
            'fields': ('id', 'project_name', 'project_type')
        }),
        ('Configuration', {
            'fields': ('project_path', 'has_requirements')
        }),
        ('Metadata', {
            'fields': ('created_at',)
        }),
    )


@admin.register(Deployment)
class DeploymentAdmin(admin.ModelAdmin):
    list_display = ('id', 'project', 'status', 'port', 'container_id', 'created_at')
    list_filter = ('status', 'created_at', 'project__project_type')
    search_fields = ('id', 'project__project_name', 'container_id')
    readonly_fields = ('id', 'created_at', 'updated_at', 'build_log', 'run_log', 'error_message')
    
    fieldsets = (
        ('Deployment Information', {
            'fields': ('id', 'project', 'status')
        }),
        ('Container Details', {
            'fields': ('port', 'container_id')
        }),
        ('Logs & Errors', {
            'fields': ('build_log', 'run_log', 'error_message'),
            'classes': ('collapse',)
        }),
        ('Metadata', {
            'fields': ('created_at', 'updated_at')
        }),
    )
    
    def has_add_permission(self, request):
        # Deployments are created via API, not admin
        return False
