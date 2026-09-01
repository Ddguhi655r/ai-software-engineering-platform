from __future__ import annotations

from pathlib import Path


class FileManager:
    """
    File Writer.

    Responsible for writing generated files (FileModel instances with
    populated `.content`) to disk under a given workspace root.
    """

    def __init__(self, workspace_root: str):
        self.workspace_root = Path(workspace_root).resolve()

    def _resolve_safe_path(self, relative_path: str) -> Path:
        """
        Resolve `relative_path` under the workspace root, rejecting
        absolute paths or any path that would escape the workspace
        (e.g. via '..' segments) to prevent path-traversal writes.
        """

        candidate = (self.workspace_root / relative_path).resolve()

        if self.workspace_root not in candidate.parents and candidate != self.workspace_root:
            raise ValueError(
                f"Refusing to write outside the workspace: {relative_path}"
            )

        return candidate

    def write_file(self, file) -> str:
        """
        Write a single FileModel to disk. Returns the absolute path written.
        """

        target_path = self._resolve_safe_path(file.path)

        target_path.parent.mkdir(parents=True, exist_ok=True)

        target_path.write_text(file.content or "", encoding="utf-8")

        return str(target_path)

    def write_files(self, files) -> list[str]:
        """
        Write a list of FileModel instances to disk.
        Returns the list of absolute paths written.
        """

        return [self.write_file(file) for file in files]
