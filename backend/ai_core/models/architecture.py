from __future__ import annotations

from dataclasses import dataclass, field

from .api_endpoint import ApiEndpoint
from .component import Component
from .database import Database
from .entity import Entity
from .layer import Layer
from .relationship import Relationship
from .service import Service


@dataclass(slots=True)
class Architecture:
    """
    Represents the complete software architecture.
    """

    layers: list[Layer] = field(default_factory=list)
    components: list[Component] = field(default_factory=list)
    apis: list[ApiEndpoint] = field(default_factory=list)
    database: Database | None = None
    entities: list[Entity] = field(default_factory=list)
    services: list[Service] = field(default_factory=list)
    relationships: list[Relationship] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "layers": [layer.to_dict() for layer in self.layers],
            "components": [component.to_dict() for component in self.components],
            "apis": [api.to_dict() for api in self.apis],
            "database": self.database.to_dict() if self.database else None,
            "entities": [entity.to_dict() for entity in self.entities],
            "services": [service.to_dict() for service in self.services],
            "relationships": [relationship.to_dict() for relationship in self.relationships],
        }

    @classmethod
    def from_dict(cls, data: dict) -> "Architecture":
        return cls(
            layers=[Layer.from_dict(item) for item in data.get("layers", [])],
            components=[Component.from_dict(item) for item in data.get("components", [])],
            apis=[ApiEndpoint.from_dict(item) for item in data.get("apis", [])],
            database=Database.from_dict(data["database"]) if data.get("database") else None,
            entities=[Entity.from_dict(item) for item in data.get("entities", [])],
            services=[Service.from_dict(item) for item in data.get("services", [])],
            relationships=[Relationship.from_dict(item) for item in data.get("relationships", [])],
        )

    def validate(self) -> None:
        """
        Validate the architecture.
        """
        if not self.components:
            raise ValueError("Architecture must contain at least one component.")
        if self.database is None:
            raise ValueError("Architecture must contain a database.")

    @staticmethod
    def _find_by_name(items: list, name: str):
        target = name.lower()
        for item in items:
            if item.name.lower() == target:
                return item
        return None

    def get_component(self, name: str) -> Component | None:
        return self._find_by_name(self.components, name)

    def get_layer(self, name: str) -> Layer | None:
        return self._find_by_name(self.layers, name)

    def get_service(self, name: str) -> Service | None:
        return self._find_by_name(self.services, name)

    def get_api(self, path: str, method: str | None = None) -> ApiEndpoint | None:
        for api in self.apis:
            if api.path != path:
                continue
            if method and api.method.lower() != method.lower():
                continue
            return api
        return None

    def get_relationships(self, component_name: str) -> list[Relationship]:
        target = component_name.lower()
        return [
            relationship
            for relationship in self.relationships
            if relationship.source.lower() == target or relationship.target.lower() == target
        ]

    def backend_components(self) -> list[Component]:
        return [component for component in self.components if component.type.lower() == "backend"]

    def frontend_components(self) -> list[Component]:
        return [component for component in self.components if component.type.lower() == "frontend"]

    def has_component(self, name: str) -> bool:
        return self.get_component(name) is not None

    def add_component(self, component: Component) -> None:
        if not self.has_component(component.name):
            self.components.append(component)

    def remove_component(self, name: str) -> None:
        target = name.lower()
        self.components = [component for component in self.components if component.name.lower() != target]

    def get_entity(self, name: str) -> Entity | None:
        """
        Finds the designed entity for a given name (case-insensitive).
        Code generators use this to obtain the real field design instead
        of inventing fields.
        """
        target = (name or "").lower()
        for entity in self.entities:
            if entity.name.lower() == target:
                return entity
        return None

    def apis_for_module(self, module: str) -> list[ApiEndpoint]:
        """
        API endpoints whose path belongs to a given module, so a view
        generator can implement the endpoints actually designed for it.
        """
        needle = f"/{(module or '').lower()}"
        return [api for api in self.apis if needle in (api.path or "").lower()]
