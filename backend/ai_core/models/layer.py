from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class Layer:
    """
    Represents an architecture layer.
    """

    name: str
    description: str = ""
    order: int = 0
    components: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "description": self.description,
            "order": self.order,
            "components": self.components,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Layer":
        return cls(
            name=data.get("name", ""),
            description=data.get("description", ""),
            order=data.get("order", 0),
            components=data.get("components", []),
        )
