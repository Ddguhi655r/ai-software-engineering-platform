from __future__ import annotations

from ai_core.models import FileModel

SUPPORTED_DJANGO_GENERATORS = {"django.model", "django.serializer", "django.view", "django.urls", "django.tests"}
SUPPORTED_FASTAPI_GENERATORS = {"fastapi.model", "fastapi.schema", "fastapi.router"}
SUPPORTED_REACT_GENERATORS = {"react.page", "react.component", "react.service"}

STANDARD_FASTAPI_FILES = [
    ("fastapi.model", "models.py"),
    ("fastapi.schema", "schemas.py"),
    ("fastapi.router", "routers.py"),
]

STANDARD_DJANGO_FILES = [
    ("django.model", "models.py"),
    ("django.serializer", "serializers.py"),
    ("django.view", "views.py"),
    ("django.urls", "urls.py"),
    ("django.tests", "tests.py"),
]


class FileMapAugmenter:
    """
    Single responsibility: make the File Map the true single source of
    truth *before* any code is generated.

    - Ensures every backend module has all four standard files
      (models/serializers/views/urls), adding any the AI forgot.
    - Drops any file whose "generator" isn't one this platform actually
      supports (e.g. a speculative "django.pagination" or
      "django.filters" the AI might invent) - Pagination and Permissions
      are deterministically scaffolded shared modules (see
      ProjectScaffolder + ProjectGraphBuilder), not per-module
      AI-generated files, so nothing should ever be generated - or
      *missing* - for them. Anything unsupported is removed here, at
      planning time, rather than discovered as a dangling import after
      the fact.
    """

    def augment(self, file_map: list[FileModel]) -> tuple[list[FileModel], list[str]]:

        notes: list[str] = []

        supported = []
        for file in file_map:
            if (
                file.generator in SUPPORTED_DJANGO_GENERATORS
                or file.generator in SUPPORTED_FASTAPI_GENERATORS
                or file.generator in SUPPORTED_REACT_GENERATORS
                or file.generator == ""
            ):
                supported.append(file)
            else:
                notes.append(
                    f"Removed '{file.path}': generator '{file.generator}' is not "
                    f"supported by this platform (nothing would ever generate it)."
                )

        modules: dict[str, dict[str, FileModel]] = {}
        entities: dict[str, str] = {}

        for file in supported:
            if file.generator in SUPPORTED_DJANGO_GENERATORS or file.generator in SUPPORTED_FASTAPI_GENERATORS:
                modules.setdefault(file.module, {})[file.generator] = file
                if file.entity:
                    entities[file.module] = file.entity

        added: list[FileModel] = []

        for module, present in modules.items():
            entity = entities.get(module, module.capitalize())

            # A module is FastAPI or Django, never both - infer from what
            # the File Map already asked for so a missing file is added in
            # the matching style rather than mixing frameworks.
            is_fastapi = any(g in SUPPORTED_FASTAPI_GENERATORS for g in present)
            standard = STANDARD_FASTAPI_FILES if is_fastapi else STANDARD_DJANGO_FILES
            prefix = f"backend/app/{module}" if is_fastapi else f"backend/{module}"

            for generator, filename in standard:
                if generator in present:
                    continue

                new_file = FileModel(
                    path=f"{prefix}/{filename}",
                    generator=generator,
                    module=module,
                    entity=entity,
                    language="python",
                    description=f"Auto-added by FileMapAugmenter (module was missing {filename}).",
                )
                added.append(new_file)
                notes.append(f"Added missing '{new_file.path}' (module '{module}' had no {filename}).")

        return supported + added, notes
