from pathlib import Path
from datetime import datetime
import re


class WorkspaceManager:
    """
    Responsible for creating and managing project workspaces.
    """

    def __init__(self, base_directory="AI_Workspaces"):
        self.base_directory = Path(base_directory).resolve()
        self.base_directory.mkdir(exist_ok=True)

    def _safe_name(self, name: str) -> str:
        """
        Convert project name into a safe folder name.
        """
        name = re.sub(r"[^\w\s-]", "", name)
        name = re.sub(r"\s+", "_", name.strip())
        return name or "project"

    def create_workspace(self, project_name: str):
        """
        Create a new workspace folder.
        """
        safe_name = self._safe_name(project_name)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

        workspace_path = self.base_directory / f"{safe_name}_{timestamp}"
        workspace_path.mkdir(parents=True, exist_ok=True)

        return {
            "success": True,
            "name": project_name,
            "path": str(workspace_path),
        }

    def exists(self, path: str):
        return Path(path).exists()

    def list_workspaces(self):
        if not self.base_directory.exists():
            return []

        return [
            folder.name
            for folder in self.base_directory.iterdir()
            if folder.is_dir()
        ]