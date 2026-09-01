from __future__ import annotations

from dataclasses import dataclass, field


# Import name -> pip package name, for every case where they differ.
IMPORT_TO_PACKAGE = {
    "rest_framework": "djangorestframework",
    "django_filters": "django-filter",
    "PIL": "Pillow",
    "yaml": "PyYAML",
    "dotenv": "python-dotenv",
    "cv2": "opencv-python",
    "jwt": "PyJWT",
    "dateutil": "python-dateutil",
    "bs4": "beautifulsoup4",
    "environ": "django-environ",
    "storages": "django-storages",
    "celery": "celery",
    "redis": "redis",
    "requests": "requests",
    "boto3": "boto3",
    "graphene": "graphene-django",
    "channels": "channels",
    "drf_yasg": "drf-yasg",
    "rest_framework_simplejwt": "djangorestframework-simplejwt",
    "corsheaders": "django-cors-headers",

    # FastAPI projects. The table was Django-only, so a generated
    # FastAPI backend scored 29% here: nearly every import fell through
    # to "assume the pip name matches the import name". That guess is
    # wrong for exactly the packages below, and a wrong guess lands in
    # requirements.txt and breaks the install.
    "jose": "python-jose[cryptography]",
    "passlib": "passlib[bcrypt]",
    "multipart": "python-multipart",
    "sqlalchemy": "SQLAlchemy",
    "psycopg2": "psycopg2-binary",
    "dns": "dnspython",
    "email_validator": "email-validator",
    "jinja2": "Jinja2",
    "OpenSSL": "pyOpenSSL",
    "attr": "attrs",
    "pkg_resources": "setuptools",
    "serial": "pyserial",
    "docx": "python-docx",
    "pptx": "python-pptx",
    "fitz": "PyMuPDF",
    "magic": "python-magic",
    "slugify": "python-slugify",
    "jwt_extended": "flask-jwt-extended",
    "sklearn": "scikit-learn",
    "skimage": "scikit-image",
    "google": "google-api-python-client",
    "dateparser": "dateparser",
}

# Packages whose pip name is simply the import name. These are not
# guesses, so counting them as "unrecognized" both understated the
# score and produced a warning telling the user to verify something
# that was already correct.
SAME_NAME_PACKAGES = {
    "fastapi", "uvicorn", "pydantic", "pydantic_settings", "starlette",
    "httpx", "aiofiles", "alembic", "bcrypt", "cryptography", "pytest",
    "gunicorn", "whitenoise", "pandas", "numpy", "matplotlib", "scipy",
    "openpyxl", "reportlab", "stripe", "twilio", "sendgrid", "pymongo",
    "psycopg", "asyncpg", "tenacity", "structlog", "orjson", "ujson",
    "anyio", "typer", "rich", "click", "jinja", "markdown", "bleach",
}

# Already guaranteed present by the platform's own scaffolded
# requirements.txt - never re-added as an "extra".
BASE_PACKAGES = {"django", "rest_framework", "corsheaders", "dotenv"}


@dataclass
class DependencyResolution:
    resolved_packages: set[str] = field(default_factory=set)
    unknown_imports: set[str] = field(default_factory=set)


class DependencyResolver:
    """
    Single responsibility: map the raw import names found by ASTAnalyzer
    to real pip package names, via an explicit internal table - never by
    asking the AI. Any import name with no known mapping is still
    included (best-effort, assuming import name == package name, which
    is correct most of the time) but is also reported as "unknown" so it
    surfaces in the verification report rather than failing silently.
    """

    def resolve(self, external_imports: set[str]) -> DependencyResolution:

        resolution = DependencyResolution()

        for name in external_imports:
            if name in BASE_PACKAGES:
                continue

            if name in IMPORT_TO_PACKAGE:
                resolution.resolved_packages.add(IMPORT_TO_PACKAGE[name])
            elif name in SAME_NAME_PACKAGES:
                resolution.resolved_packages.add(name)
            else:
                resolution.unknown_imports.add(name)
                # Best-effort fallback so the build isn't blocked purely
                # because the mapping table doesn't know this name yet.
                resolution.resolved_packages.add(name)

        return resolution
