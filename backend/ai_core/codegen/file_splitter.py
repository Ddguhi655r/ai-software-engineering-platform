from __future__ import annotations

import ast
from dataclasses import dataclass


@dataclass
class SplitSuggestion:
    """One oversized file and why splitting it would help."""

    path: str
    lines: int
    classes: int
    functions: int
    reason: str

    def describe(self) -> str:
        return f"{self.path} ({self.lines} lines, {self.classes} classes): {self.reason}"


class FileSplitter:
    """
    Detects generated files that have grown large enough to hurt
    maintainability, and splits a module's entities across separate files
    when the File Map plans several in one place.

    Two distinct jobs, deliberately kept apart:

    1. `plan_splits` runs BEFORE generation. When a module is designed
       with several entities, it maps each entity to its own file rather
       than letting one prompt produce a single sprawling module. Doing
       it at planning time keeps every generated file within a
       comfortable token budget and gives each one a focused contract.

    2. `review` runs AFTER generation and only reports. It never rewrites
       code: splitting a file post-hoc would break the imports other
       generated files already contain, so the honest thing is to
       surface it as a warning the developer can act on.
    """

    # A Django/FastAPI module beyond this is usually doing too much.
    MAX_LINES = 400
    MAX_CLASSES = 6
    MAX_FUNCTIONS = 25

    # Below this, splitting adds indirection without benefit.
    MIN_ENTITIES_TO_SPLIT = 3

    # ------------------------------------------------------------------
    # 1. Planning-time splitting
    # ------------------------------------------------------------------

    def plan_splits(self, file_map: list, architecture) -> tuple[list, list[str]]:
        """
        Returns (possibly expanded file_map, notes).

        A module with several entities gets one model file per entity,
        under a package directory, instead of a single large module.
        """

        if architecture is None or not getattr(architecture, "entities", None):
            return file_map, []

        entities_by_module: dict[str, list] = {}
        for entity in architecture.entities:
            if entity.module:
                entities_by_module.setdefault(entity.module, []).append(entity)

        crowded = {
            module: entities
            for module, entities in entities_by_module.items()
            if len(entities) >= self.MIN_ENTITIES_TO_SPLIT
        }

        if not crowded:
            return file_map, []

        notes: list[str] = []
        expanded: list = []

        from ai_core.models import FileModel

        for file in file_map:
            module_entities = crowded.get(file.module)

            # Only model files are split. Serializers/views/routers stay
            # in one place per module: they are thin, and splitting them
            # would multiply the import surface for no real gain.
            is_model = file.generator in ("django.model", "fastapi.model")

            if not module_entities or not is_model:
                expanded.append(file)
                continue

            directory = file.path.rsplit("/", 1)[0]

            for entity in module_entities:
                expanded.append(FileModel(
                    path=f"{directory}/models/{entity.name.lower()}.py",
                    generator=file.generator,
                    module=file.module,
                    entity=entity.name,
                    language=file.language,
                    description=f"{entity.name} model (split from a multi-entity module).",
                ))

            # A package __init__ re-exports every model, so existing
            # imports like `from .models import X` keep working.
            expanded.append(FileModel(
                path=f"{directory}/models/__init__.py",
                generator="",
                module=file.module,
                entity="",
                language="python",
                description="Re-exports the module's models.",
                content=self._models_init(module_entities),
            ))

            notes.append(
                f"Split '{file.path}' into {len(module_entities)} files "
                f"({', '.join(e.name for e in module_entities)}) because the "
                f"module defines several entities."
            )

        return expanded, notes

    @staticmethod
    def _models_init(entities) -> str:
        imports = "\n".join(
            f"from .{entity.name.lower()} import {entity.name}"
            for entity in entities
        )
        exports = ", ".join(f'"{entity.name}"' for entity in entities)

        return (
            '"""\nModels for this module, split one per file.\n\n'
            "Re-exported here so `from .models import X` keeps working for\n"
            'every other file in the project.\n"""\n\n'
            f"{imports}\n\n"
            f"__all__ = [{exports}]\n"
        )

    # ------------------------------------------------------------------
    # 2. Post-generation review (report only)
    # ------------------------------------------------------------------

    def review(self, generated_files: list) -> list[SplitSuggestion]:
        suggestions: list[SplitSuggestion] = []

        for file in generated_files:
            if not file.content or not file.path.endswith(".py"):
                continue

            lines = file.content.count("\n") + 1
            try:
                tree = ast.parse(file.content)
            except SyntaxError:
                continue

            classes = sum(1 for n in ast.walk(tree) if isinstance(n, ast.ClassDef))
            functions = sum(
                1 for n in tree.body
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
            )

            reasons = []
            if lines > self.MAX_LINES:
                reasons.append(f"over {self.MAX_LINES} lines")
            if classes > self.MAX_CLASSES:
                reasons.append(f"{classes} classes in one file")
            if functions > self.MAX_FUNCTIONS:
                reasons.append(f"{functions} top-level functions")

            if reasons:
                suggestions.append(SplitSuggestion(
                    path=file.path, lines=lines, classes=classes,
                    functions=functions,
                    reason=" and ".join(reasons)
                    + " - consider splitting it into a package.",
                ))

        return suggestions
