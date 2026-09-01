from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class FileModel:
    """
    Represents a single file within the generated project's file map.
    """

    path: str
    generator: str
    module: str
    language: str
    description: str
    entity: str = ""
    content: str = ""

    def to_dict(self) -> dict:
        return {
            "path": self.path,
            "generator": self.generator,
            "module": self.module,
            "language": self.language,
            "description": self.description,
            "entity": self.entity,
            "content": self.content,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "FileModel":
        return cls(
            path=data.get("path", ""),
            generator=data.get("generator", ""),
            module=data.get("module", ""),
            language=data.get("language", ""),
            description=data.get("description", ""),
            entity=data.get("entity", ""),
            content=data.get("content", ""),
        )
