from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class ApiEndpoint:
    """
    Represents an API endpoint.
    """

    name: str
    path: str
    method: str
    description: str = ""
    authentication: bool = False

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "path": self.path,
            "method": self.method,
            "description": self.description,
            "authentication": self.authentication,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "ApiEndpoint":
        return cls(
            name=data.get("name", ""),
            path=data.get("path", ""),
            method=data.get("method", "GET"),
            description=data.get("description", ""),
            authentication=data.get("authentication", False),
        )
