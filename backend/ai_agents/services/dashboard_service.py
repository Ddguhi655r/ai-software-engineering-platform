from projects.models import Project
from .context_service import ContextService


class DashboardService:

    def __init__(self, project_id):
        self.project = Project.objects.get(id=project_id)

    def get_context(self):
        return ContextService.build(self.project)