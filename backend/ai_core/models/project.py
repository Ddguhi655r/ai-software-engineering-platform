from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class Project:
    """
    Represents the software project being generated.

    Field names and to_dict/from_dict mirror the JSON schema declared in
    ai_core.prompts.CEOPrompt, which itself matches what the existing
    frontend (ProjectOverview.jsx) reads: project_name, and nested
    backend/frontend/database objects.
    """

    project_name: str = ""
    description: str = ""
    project_type: str = ""
    backend: dict[str, Any] = field(default_factory=dict)
    frontend: dict[str, Any] = field(default_factory=dict)
    database: dict[str, Any] = field(default_factory=dict)

    modules: list[str] = field(default_factory=list)
    technologies: list[str] = field(default_factory=list)
    features: list[str] = field(default_factory=list)
    requirements: list[str] = field(default_factory=list)

    metadata: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return {
            "project_name": self.project_name,
            "description": self.description,
            "project_type": self.project_type,
            "backend": self.backend,
            "frontend": self.frontend,
            "database": self.database,
            "modules": self.modules,
            "technologies": self.technologies,
            "features": self.features,
            "requirements": self.requirements,
            "metadata": self.metadata,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Project":
        return cls(
            project_name=data.get("project_name", ""),
            description=data.get("description", ""),
            project_type=data.get("project_type", ""),
            backend=data.get("backend") or {},
            frontend=data.get("frontend") or {},
            database=data.get("database") or {},
            modules=data.get("modules", []),
            technologies=data.get("technologies", []),
            features=data.get("features", []),
            requirements=data.get("requirements", []),
            metadata=data.get("metadata", {}),
        )
