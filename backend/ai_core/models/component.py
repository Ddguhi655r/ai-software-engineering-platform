from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class Component:
    """
    Represents a software component.
    """

    name: str
    type: str
    description: str = ""
    layer: str = ""
    technologies: list[str] = field(default_factory=list)
    responsibilities: list[str] = field(default_factory=list)
    dependencies: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "type": self.type,
            "description": self.description,
            "layer": self.layer,
            "technologies": self.technologies,
            "responsibilities": self.responsibilities,
            "dependencies": self.dependencies,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Component":
        return cls(
            name=data.get("name", ""),
            type=data.get("type", ""),
            description=data.get("description", ""),
            layer=data.get("layer", ""),
            technologies=data.get("technologies", []),
            responsibilities=data.get("responsibilities", []),
            dependencies=data.get("dependencies", []),
        )
