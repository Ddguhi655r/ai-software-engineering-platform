from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class Relationship:
    """
    Represents a relationship between two components.
    """

    source: str
    target: str
    type: str
    description: str = ""

    def to_dict(self) -> dict:
        return {
            "source": self.source,
            "target": self.target,
            "type": self.type,
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Relationship":
        return cls(
            source=data.get("source", ""),
            target=data.get("target", ""),
            type=data.get("type", ""),
            description=data.get("description", ""),
        )
