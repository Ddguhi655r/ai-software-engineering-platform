"""
Backend framework detection.

The platform supports more than one backend framework, and several
components need to agree on which one a project uses: the File Map
prompt, the scaffolder, the verifier and the runner. Deriving it in one
place from the project definition keeps them consistent.
"""

DJANGO = "django"
FASTAPI = "fastapi"

SUPPORTED = (DJANGO, FASTAPI)


def detect(project) -> str:
    """
    Returns the framework slug for a project, defaulting to Django.

    Django remains the default because it is the most complete path
    here; an unrecognised framework falls back to it rather than
    producing a half-supported project.
    """

    if project is None:
        return DJANGO

    backend = getattr(project, "backend", None) or {}

    if isinstance(backend, dict):
        name = (backend.get("framework") or "").lower()
    else:
        name = str(backend).lower()

    if "fastapi" in name or "fast api" in name:
        return FASTAPI

    return DJANGO


def generators_for(framework: str) -> dict[str, str]:
    """The generator key to use for each role in a given framework."""

    if framework == FASTAPI:
        return {
            "model": "fastapi.model",
            "schema": "fastapi.schema",
            "router": "fastapi.router",
        }

    return {
        "model": "django.model",
        "serializer": "django.serializer",
        "view": "django.view",
        "urls": "django.urls",
    }
