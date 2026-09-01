from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field


# Deterministic, always-scaffolded shared utility modules (never
# AI-generated, never optional - see ProjectScaffolder). Because their
# path and the exact symbol they define are fixed by code, not decided
# by the AI, they can be safely offered to every view/serializer prompt
# as "available to import" with zero risk of a dangling reference.
COMMON_PAGINATION_IMPORT = ("common.pagination", "StandardResultsSetPagination")
COMMON_PERMISSIONS_IMPORT = ("common.permissions", "IsOwnerOrReadOnly")

# Fixed generation order: a file may only depend on files generated
# before it in this ranking - this IS the Project Graph's edge
# direction (Models -> Serializers -> Views -> URLs -> Admin).
GENERATOR_RANK = {
    "django.model": 0,
    "django.serializer": 1,
    "django.view": 2,
    "django.urls": 3,
    "django.tests": 4,
    # FastAPI: models -> schemas -> routers, the same dependency shape
    # as Django's models -> serializers -> views.
    "fastapi.model": 0,
    "fastapi.schema": 1,
    "fastapi.router": 2,
    "react.service": 0,
    "react.component": 1,
    "react.page": 2,
}


@dataclass
class FileContract:
    """
    The complete, precomputed "contract" for one generated file: the
    exact symbol name(s) it must define, and the exact, closed set of
    local imports it is allowed to use. This is computed entirely in
    Python from the File Map - never decided by the AI - so cross-file
    naming can never drift between the file that defines a symbol and
    the file(s) that reference it.
    """

    path: str
    provides: list[str] = field(default_factory=list)
    allowed_local_imports: list[tuple[str, str]] = field(default_factory=list)  # (module_path, symbol)
    depends_on_paths: list[str] = field(default_factory=list)


class ProjectGraphBuilder:
    """
    Single responsibility: turn the flat File Map into (a) a dependency
    graph enforcing Models -> Serializers -> Views -> URLs generation
    order, and (b) a precise, closed import contract per file, computed
    deterministically from entity names - never left to the AI to
    invent. This is what makes cross-file consistency (ViewSet names
    matching between views.py and urls.py, Serializer names matching
    between models.py and serializers.py, etc.) correct by construction
    instead of something Validation has to discover after the fact.
    """

    def build(self, file_map: list, architecture=None) -> dict[str, FileContract]:

        by_module: dict[str, dict[str, object]] = defaultdict(dict)

        fastapi_modules: dict[str, dict[str, object]] = defaultdict(dict)

        for file in file_map:
            if file.generator == "fastapi.model":
                fastapi_modules[file.module]["model"] = file
            elif file.generator == "fastapi.schema":
                fastapi_modules[file.module]["schema"] = file
            elif file.generator == "fastapi.router":
                fastapi_modules[file.module]["router"] = file

        for file in file_map:
            if file.generator == "django.model":
                # A module may have several model files when its entities
                # were split one-per-file, so they are collected as a list
                # instead of overwriting a single slot.
                by_module[file.module].setdefault("models", []).append(file)
                by_module[file.module]["model"] = file
            elif file.generator == "django.serializer":
                by_module[file.module]["serializer"] = file
            elif file.generator == "django.view":
                by_module[file.module]["view"] = file
            elif file.generator == "django.urls":
                by_module[file.module]["urls"] = file
            elif file.generator == "django.tests":
                by_module[file.module]["tests"] = file

        contracts: dict[str, FileContract] = {}

        for module, files in by_module.items():
            entities = self._entities_for(files, module, architecture)

            model_names = list(entities)
            serializer_names = [f"{name}Serializer" for name in entities]
            viewset_names = [f"{name}ViewSet" for name in entities]

            # Kept for the single-entity wording used in prompts below.
            entity = entities[0]

            # Each model file provides exactly the entity it was planned
            # for. When a module's entities were split one-per-file this
            # yields one contract per file; otherwise it is the single
            # module model.
            for model_file in files.get("models", []):
                contracts[model_file.path] = FileContract(
                    path=model_file.path,
                    provides=[model_file.entity] if model_file.entity else model_names,
                )

            if "serializer" in files:
                own = files["serializer"].entity or entity
                serializer_name = f"{own}Serializer"
                model_name = own
                imports = []
                deps = []
                if "model" in files:
                    imports.extend((f"{module}.models", name) for name in model_names)
                    deps.append(files["model"].path)
                contracts[files["serializer"].path] = FileContract(
                    path=files["serializer"].path,
                    provides=serializer_names,
                    allowed_local_imports=imports,
                    depends_on_paths=deps,
                )

            if "view" in files:
                own = files["view"].entity or entity
                viewset_name = f"{own}ViewSet"
                model_name = own
                serializer_name = f"{own}Serializer"
                imports = [COMMON_PAGINATION_IMPORT, COMMON_PERMISSIONS_IMPORT]
                deps = []
                if "model" in files:
                    imports.extend((f"{module}.models", name) for name in model_names)
                    deps.append(files["model"].path)
                if "serializer" in files:
                    imports.extend(
                        (f"{module}.serializers", name) for name in serializer_names
                    )
                    deps.append(files["serializer"].path)
                contracts[files["view"].path] = FileContract(
                    path=files["view"].path,
                    provides=viewset_names,
                    allowed_local_imports=imports,
                    depends_on_paths=deps,
                )

            if "urls" in files:
                imports = []
                deps = []
                if "view" in files:
                    imports.extend((f"{module}.views", name) for name in viewset_names)
                    deps.append(files["view"].path)
                contracts[files["urls"].path] = FileContract(
                    path=files["urls"].path,
                    provides=[],
                    allowed_local_imports=imports,
                    depends_on_paths=deps,
                )

            if "tests" in files:
                imports = []
                deps = []
                if "model" in files:
                    imports.extend((f"{module}.models", name) for name in model_names)
                    deps.append(files["model"].path)
                if "serializer" in files:
                    imports.extend(
                        (f"{module}.serializers", name) for name in serializer_names
                    )
                    deps.append(files["serializer"].path)
                if "view" in files:
                    imports.extend((f"{module}.views", name) for name in viewset_names)
                    deps.append(files["view"].path)
                contracts[files["tests"].path] = FileContract(
                    path=files["tests"].path,
                    provides=[],
                    allowed_local_imports=imports,
                    depends_on_paths=deps,
                )

        for module, files in fastapi_modules.items():
            entity = self._entity_name(files, module)

            if "model" in files:
                contracts[files["model"].path] = FileContract(
                    path=files["model"].path,
                    provides=[entity],
                )

            if "schema" in files:
                imports, deps = [], []
                if "model" in files:
                    imports.append((f"app.{module}.models", entity))
                    deps.append(files["model"].path)
                contracts[files["schema"].path] = FileContract(
                    path=files["schema"].path,
                    provides=[f"{entity}Read"],
                    allowed_local_imports=imports,
                    depends_on_paths=deps,
                )

            if "router" in files:
                imports = [
                    ("app.database", "get_db"),
                    ("app.auth", "get_current_user"),
                ]
                deps = []
                if "model" in files:
                    imports.append((f"app.{module}.models", entity))
                    deps.append(files["model"].path)
                if "schema" in files:
                    imports.append((f"app.{module}.schemas", f"{entity}Read"))
                    imports.append((f"app.{module}.schemas", f"{entity}Create"))
                    imports.append((f"app.{module}.schemas", f"{entity}Update"))
                    deps.append(files["schema"].path)
                contracts[files["router"].path] = FileContract(
                    path=files["router"].path,
                    provides=["router"],
                    allowed_local_imports=imports,
                    depends_on_paths=deps,
                )

        return contracts

    def topological_order(self, file_map: list) -> list:
        """
        Sorts the file map so every file is generated only after
        everything it depends on (Models -> Serializers -> Views ->
        URLs; and, per component type, Services -> Components -> Pages
        on the frontend side).
        """

        return sorted(file_map, key=lambda f: GENERATOR_RANK.get(f.generator, 99))

    @staticmethod
    def _entities_for(files: dict, module: str, architecture) -> list[str]:
        """
        Every entity this module owns, in a stable order.

        A module frequently contains several related records (an Order
        and an OrderItem, a Book and a Review). Contracting only the
        first meant the rest were generated with no agreed name, so
        cross-file references to them could not be guaranteed. Reading
        the full list from the architecture is what lets one models.py
        legitimately define several models while keeping every name
        pinned.
        """

        names: list[str] = []

        if architecture is not None:
            for entity in getattr(architecture, "entities", []):
                if entity.module == module and entity.name:
                    names.append(entity.name)

        if not names:
            # No architecture supplied: recover the list from the model
            # files themselves. When a module's models were split each
            # file carries its own entity, so this yields the full set
            # rather than collapsing to whichever file was seen last.
            for model_file in files.get("models", []):
                if model_file.entity and model_file.entity not in names:
                    names.append(model_file.entity)

        if not names:
            names = [ProjectGraphBuilder._entity_name(files, module)]

        return names

    @staticmethod
    def _entity_name(files: dict, module: str) -> str:
        for key in ("model", "serializer", "view", "urls", "schema", "router"):
            file = files.get(key)
            if file and file.entity:
                return file.entity
        return module.capitalize()
