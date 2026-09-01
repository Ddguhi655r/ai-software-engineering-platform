from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(slots=True)
class EntityField:
    """
    One concrete field on a domain entity, described precisely enough
    that a Django model field can be generated from it deterministically
    rather than invented by the AI at code-generation time.
    """

    name: str
    type: str = "string"          # string|text|integer|decimal|boolean|date|datetime|email|url|choice|foreignkey
    required: bool = True
    unique: bool = False
    max_length: int | None = None
    choices: list[str] = field(default_factory=list)
    related_entity: str = ""       # for foreignkey
    description: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "type": self.type,
            "required": self.required,
            "unique": self.unique,
            "max_length": self.max_length,
            "choices": self.choices,
            "related_entity": self.related_entity,
            "description": self.description,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "EntityField":
        return cls(
            name=data.get("name", ""),
            type=(data.get("type") or "string").lower(),
            required=data.get("required", True),
            unique=data.get("unique", False),
            max_length=data.get("max_length"),
            choices=data.get("choices") or [],
            related_entity=data.get("related_entity", "") or "",
            description=data.get("description", ""),
        )


@dataclass(slots=True)
class Entity:
    """
    A domain entity (which becomes one Django model) together with its
    real fields and relationships.

    This is the piece that was missing: without it, code generators were
    told only an entity's NAME, so every generated model was a generic
    stub. With it, models/serializers/views are generated from an actual
    data design.
    """

    name: str
    module: str = ""
    description: str = ""
    fields: list[EntityField] = field(default_factory=list)
    business_rules: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "module": self.module,
            "description": self.description,
            "fields": [f.to_dict() for f in self.fields],
            "business_rules": self.business_rules,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Entity":
        return cls(
            name=data.get("name", ""),
            module=data.get("module", ""),
            description=data.get("description", ""),
            fields=[EntityField.from_dict(f) for f in data.get("fields", [])],
            business_rules=data.get("business_rules", []),
        )

    def describe_for_prompt(self) -> str:
        """
        Human-readable field spec embedded directly into code-generation
        prompts, so the AI implements THIS design instead of guessing.
        """

        if not self.fields:
            return "(no fields specified)"

        lines = []
        for f in self.fields:
            parts = [f"- {f.name}: {f.type}"]
            if f.type == "foreignkey" and f.related_entity:
                parts.append(f"-> {f.related_entity}")
            if f.max_length:
                parts.append(f"max_length={f.max_length}")
            if f.choices:
                parts.append(f"choices={f.choices}")
            if f.unique:
                parts.append("unique")
            if not f.required:
                parts.append("optional")
            if f.description:
                parts.append(f"# {f.description}")
            lines.append(" ".join(parts))

        if self.business_rules:
            lines.append("")
            lines.append("Business rules:")
            lines.extend(f"- {rule}" for rule in self.business_rules)

        return "\n".join(lines)
