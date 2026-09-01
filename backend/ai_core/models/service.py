from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class Service:
    """
    Represents a business or application service.
    """

    name: str
    type: str
    description: str = ""
    dependencies: list[str] = field(default_factory=list)
    responsibilities: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "type": self.type,
            "description": self.description,
            "dependencies": self.dependencies,
            "responsibilities": self.responsibilities,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Service":
        return cls(
            name=data.get("name", ""),
            type=data.get("type", ""),
            description=data.get("description", ""),
            dependencies=data.get("dependencies", []),
            responsibilities=data.get("responsibilities", []),
        )
