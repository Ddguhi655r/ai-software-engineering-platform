from .base_validator import BaseValidator


class ArchitectureValidator(BaseValidator):
    """
    Validates the Architecture Agent's JSON.

    Deliberately repairs recoverable omissions instead of rejecting the
    whole response. An architecture that is missing "database" but has
    good entities, layers and APIs is far more useful repaired than
    discarded - throwing it away wastes a slow, successful planning run
    and shows the user an error they cannot act on.

    Only a response that is structurally unusable (not an object, or no
    entities AND no components - i.e. nothing to build) is rejected.
    """

    # Collections that can simply default to empty when absent.
    LIST_FIELDS = ["layers", "components", "apis", "services", "relationships", "entities"]

    @staticmethod
    def _looks_like_entities(value) -> bool:
        """A list whose members carry the fields an entity has."""
        return (
            isinstance(value, list)
            and bool(value)
            and all(isinstance(item, dict) for item in value)
            and any("fields" in item or "name" in item for item in value)
        )

    @classmethod
    def _unwrap(cls, architecture):
        """
        Finds the architecture inside whatever the model wrapped it in.

        A real run rebuilt a whole architecture from scratch because the
        model returned {"architecture": {...}} - the right content,
        rejected for its packaging. Searching by content rather than by
        key name avoids guessing what a model will call it.
        """

        # The entities on their own, with no object around them. The
        # error said only "must be a JSON object", which hid the fact
        # that the content was there and usable.
        if cls._looks_like_entities(architecture):
            return {"entities": architecture, "relationships": []}

        if not isinstance(architecture, dict):
            return architecture

        # A single entity, sent bare instead of in a list of one.
        if "fields" in architecture and "name" in architecture:
            return {"entities": [architecture], "relationships": []}

        # Entities keyed by name rather than listed.
        if architecture and all(isinstance(v, dict) for v in architecture.values()):
            named = [
                {**value, "name": value.get("name", key)}
                for key, value in architecture.items()
                if "fields" in value
            ]
            if len(named) == len(architecture):
                return {"entities": named, "relationships": []}

        # Already the real thing if it carries architecture content.
        if any(key in architecture for key in ("entities", "components", "database")):
            return architecture

        for value in architecture.values():
            if isinstance(value, dict) and any(
                key in value for key in ("entities", "components", "database")
            ):
                return value

        return architecture

    def validate(self, architecture):

        architecture = self._unwrap(architecture)

        if not isinstance(architecture, dict):
            shape = type(architecture).__name__
            return {
                "success": False,
                "error": f"Architecture must be a JSON object. Received {shape}.",
            }

        repaired = dict(architecture)
        notes = []

        for field in self.LIST_FIELDS:
            value = repaired.get(field)
            if not isinstance(value, list):
                if value is not None:
                    notes.append(f"'{field}' was not a list; replaced with an empty list.")
                elif field in ("layers", "components", "apis"):
                    notes.append(f"'{field}' was missing; defaulted to an empty list.")
                repaired[field] = []

        database = repaired.get("database")
        if not isinstance(database, dict) or not database:
            # Infer a sensible default from the entities that were
            # designed, so the rest of the pipeline (and the generated
            # settings) still has something coherent to work with.
            tables = [
                entity.get("module") or entity.get("name", "").lower()
                for entity in repaired["entities"]
                if isinstance(entity, dict)
            ]
            repaired["database"] = {
                "name": "app_db",
                "engine": "postgresql",
                "tables": [t for t in tables if t],
            }
            notes.append(
                "'database' was missing; inferred it from the designed entities."
            )

        # Relationship integrity: a foreignkey pointing at an entity that
        # doesn't exist becomes a broken Django model reference later,
        # which only surfaces at runtime as fields.E300. Catching it here
        # - while the plan is still editable - is far cheaper.
        entity_names = {
            e.get("name") for e in repaired["entities"]
            if isinstance(e, dict) and e.get("name")
        }
        relationship_count = 0

        for entity in repaired["entities"]:
            if not isinstance(entity, dict):
                continue
            kept_fields = []
            for field in entity.get("fields", []) or []:
                if not isinstance(field, dict):
                    continue
                if (field.get("type") or "").lower() == "foreignkey":
                    target = field.get("related_entity")
                    if not target or target not in entity_names:
                        notes.append(
                            f"Dropped '{entity['name']}.{field.get('name')}': it "
                            f"points at '{target or '(nothing)'}', which is not an "
                            f"entity in this architecture."
                        )
                        continue
                    relationship_count += 1
                kept_fields.append(field)
            entity["fields"] = kept_fields

        if len(entity_names) > 1 and relationship_count == 0:
            notes.append(
                f"This architecture has {len(entity_names)} entities but no "
                f"relationships between them - the generated project will be a "
                f"set of unconnected tables. Consider adding foreign keys "
                f"before approving."
            )

        if not repaired["entities"] and not repaired["components"]:
            return {
                "success": False,
                "error": (
                    "The architecture contains neither entities nor components, "
                    "so there is nothing to generate. This usually means the AI "
                    "response was truncated - try again, or use a shorter project "
                    "description."
                ),
            }

        return {
            "success": True,
            "data": repaired,
            "notes": notes,
        }
