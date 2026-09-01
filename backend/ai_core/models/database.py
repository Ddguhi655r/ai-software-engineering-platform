from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(slots=True)
class Database:
    """
    Represents a database configuration.
    """

    name: str
    engine: str
    description: str = ""
    tables: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "engine": self.engine,
            "description": self.description,
            "tables": self.tables,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Database":
        return cls(
            name=data.get("name", ""),
            engine=data.get("engine", ""),
            description=data.get("description", ""),
            tables=data.get("tables", []),
        )
