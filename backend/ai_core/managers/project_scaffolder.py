from __future__ import annotations

from ai_core.branding.presets import css_variables, normalise
from ai_core.docs.generator import (
    api_reference_markdown,
    data_model_markdown,
    erd_mermaid,
    readme_markdown,
)
from ai_core.framework import detect
from ai_core.models import FileModel
from ai_core.managers.test_builder import TestBuilder


class ProjectScaffolder:
    """
    Deterministically builds the "boilerplate" of a runnable project
    around the AI-generated source files: manage.py, config/, one
    Django app skeleton per backend module, requirements.txt,
    .env.example, a React app shell with routing wired to the
    AI-generated pages, Docker/CI files, and a top-level README.

    This is intentionally NOT AI-generated: boilerplate is identical
    across projects, and generating it deterministically is faster,
    free, and immune to AI hallucination breaking Docker/YAML syntax.

    None of the files here execute anything. No management command is
    ever run automatically (by design/decision).
    """

    def scaffold(self, state) -> list[FileModel]:

        project = state.project
        modules = self._collect_modules(state.file_map)
        entities = self._collect_module_entities(state.file_map)
        page_modules = self._collect_page_modules(state.file_map)

        files: list[FileModel] = []

        self._architecture = state.architecture
        files += self._backend_scaffold(project, modules, entities)
        files += self._frontend_scaffold(project, page_modules, state)
        files += self._infra_scaffold(project, modules, state)

        return files

    # --------------------------------------------------
    # Helpers
    # --------------------------------------------------

    @staticmethod
    def _collect_modules(file_map) -> list[str]:
        """
        Unique, ordered list of Django app names referenced by the
        backend-generated files.
        """

        modules = []

        for file in file_map:
            if file.generator.startswith("django.") and file.module:
                if file.module not in modules:
                    modules.append(file.module)

        return modules

    @staticmethod
    def _collect_page_modules(file_map) -> list[str]:
        """
        Modules that actually have a react.page entry in the File Map -
        this, not the backend module list, is what App.jsx's routing
        must be built from. Wiring a route to a page that was never
        actually planned/generated is exactly the "File Map isn't the
        single source of truth" class of bug.
        """

        page_modules = []
        for file in file_map:
            if file.generator == "react.page" and file.module:
                if file.module not in page_modules:
                    page_modules.append(file.module)
        return page_modules

    @staticmethod
    def _collect_module_entities(file_map) -> dict[str, str]:
        """
        Module -> entity name (e.g. "tasks" -> "Task"), used to
        deterministically register the right model in admin.py without
        needing the AI to write admin.py at all.
        """

        entities: dict[str, str] = {}

        for file in file_map:
            if file.generator == "django.model" and file.module and file.entity:
                entities[file.module] = file.entity

        return entities


    @staticmethod
    def _jsx_text(value: str) -> str:
        """
        Branding text goes straight into generated JSX, so braces and
        quotes must not be able to terminate the expression around it.
        normalise() has already stripped tags and control characters;
        this covers what is left.
        """
        return (
            str(value)
            .replace("\\", "")
            .replace('"', "&quot;")
            .replace("{", "")
            .replace("}", "")
        )

    def _brand_block(self, branding: dict, project_name: str) -> str:
        name = self._jsx_text(branding.get("brand_name") or project_name or "App")
        tagline = self._jsx_text(branding.get("tagline", ""))
        logo = self._jsx_text(branding.get("logo_url", ""))

        parts = []
        if logo:
            parts.append(f'      <img src="{logo}" alt="{name} logo" />')
        parts.append("      <div>")
        parts.append(f'        <div className="app-brand">{name}</div>')
        if tagline:
            parts.append(f'        <div className="app-tagline">{tagline}</div>')
        parts.append("      </div>")
        return "\n".join(parts)

    def _footer_items(self, branding: dict) -> str:
        """Only the contact details actually supplied - no empty labels."""
        rows = []

        phone = self._jsx_text(branding.get("phone", ""))
        email = self._jsx_text(branding.get("email", ""))
        address = self._jsx_text(branding.get("address", ""))
        website = self._jsx_text(branding.get("website", ""))
        brand = self._jsx_text(branding.get("brand_name", ""))

        if brand:
            rows.append(f"      <span>&copy; {brand}</span>")
        if phone:
            rows.append(f'      <a href="tel:{phone}">{phone}</a>')
        if email:
            rows.append(f'      <a href="mailto:{email}">{email}</a>')
        if website:
            rows.append(
                f'      <a href="{website}" target="_blank" rel="noreferrer">{website}</a>'
            )
        if address:
            rows.append(f"      <span>{address}</span>")

        return "\n".join(rows)


    @staticmethod
    def _launcher_bat(project) -> str:
        """
        A double-clickable launcher for the delivered project.

        Framework-aware: a Django project needs `migrate` before it will
        answer at all, and skipping it produces "no such table", which
        reads like a broken delivery rather than a missing step.
        """

        from ai_core.framework import detect

        if detect(project) == "fastapi":
            start = 'venv\\Scripts\\python.exe -m uvicorn app.main:app --reload'
            prepare = "REM FastAPI creates its tables on startup."
        else:
            start = "venv\\Scripts\\python.exe manage.py runserver"
            prepare = (
                "backend\\venv\\Scripts\\python.exe backend\\manage.py "
                "migrate --noinput >nul 2>&1"
            )

        return f"""@echo off
REM Double-click to run this project. It installs what is missing,
REM prepares the database, starts both servers and opens the browser.

setlocal
cd /d "%~dp0"

echo(
echo  Starting {project.project_name or "the project"}...
echo(

python --version >nul 2>&1
if errorlevel 1 (
    echo  [X] Python is not installed, or not on your PATH.
    echo      Get it from https://www.python.org/downloads/
    echo      Tick "Add Python to PATH" during installation.
    pause
    exit /b 1
)

node --version >nul 2>&1
if errorlevel 1 (
    echo  [X] Node.js is not installed, or not on your PATH.
    echo      Get the LTS version from https://nodejs.org
    pause
    exit /b 1
)

if not exist "backend\\venv\\Scripts\\python.exe" (
    echo  Setting up the backend. This happens once.
    python -m venv backend\\venv
)

backend\\venv\\Scripts\\python.exe -m pip install --quiet -r backend\\requirements.txt
if errorlevel 1 (
    echo  [X] Could not install the backend packages.
    echo      Check your internet connection and try again.
    pause
    exit /b 1
)

{prepare}

if not exist "frontend\\node_modules" (
    echo  Setting up the interface. This happens once and takes a few minutes.
    pushd frontend
    call npm install
    popd
)

start "Backend"   cmd /k "cd /d "%~dp0backend" && {start}"
start "Interface" cmd /k "cd /d "%~dp0frontend" && npm run dev"

timeout /t 8 /nobreak >nul
start "" http://localhost:5173

echo(
echo  Running. Interface: http://localhost:5173
echo  Two other windows opened - close them to stop.
echo(
pause
"""

    @staticmethod
    def _launcher_sh(project) -> str:
        """The same sequence for macOS and Linux."""

        from ai_core.framework import detect

        if detect(project) == "fastapi":
            start = "venv/bin/python -m uvicorn app.main:app --reload"
            prepare = "# FastAPI creates its tables on startup."
        else:
            start = "venv/bin/python manage.py runserver"
            prepare = (
                "(cd backend && venv/bin/python manage.py migrate --noinput >/dev/null)"
            )

        return f"""#!/usr/bin/env bash
# Run this project:  ./start.sh      (first time: chmod +x start.sh)
set -u
cd "$(dirname "$0")"

command -v python3 >/dev/null 2>&1 || {{ echo " [X] Python 3 is not installed."; exit 1; }}
command -v node    >/dev/null 2>&1 || {{ echo " [X] Node.js is not installed."; exit 1; }}

[ -x backend/venv/bin/python ] || python3 -m venv backend/venv
backend/venv/bin/python -m pip install --quiet -r backend/requirements.txt \\
    || {{ echo " [X] Could not install the backend packages."; exit 1; }}

{prepare}

[ -d frontend/node_modules ] || (cd frontend && npm install)

(cd backend && {start}) &
BACKEND=$!
(cd frontend && npm run dev) &
FRONTEND=$!

# Ctrl-C stops both, so neither is left holding its port.
trap 'kill "$BACKEND" "$FRONTEND" 2>/dev/null; exit 0' INT TERM

sleep 8
command -v open >/dev/null 2>&1 && open http://localhost:5173
command -v xdg-open >/dev/null 2>&1 && xdg-open http://localhost:5173 >/dev/null 2>&1

echo
echo " Running. Interface: http://localhost:5173"
echo " Press Ctrl-C to stop both."
wait
"""

    @staticmethod
    def _static(path: str, content: str) -> FileModel:
        return FileModel(
            path=path,
            generator="",
            module="",
            language="",
            description="Generated by ProjectScaffolder",
            content=content,
        )

    # --------------------------------------------------
    # Backend (Django) scaffold
    # --------------------------------------------------

    def _backend_scaffold(self, project, modules: list[str], entities: dict[str, str]) -> list[FileModel]:

        files = []

        installed_apps = "\n".join(f"    \"{module}\"," for module in modules)
        url_includes = "\n".join(
            f"    path(\"api/{module}/\", include(\"{module}.urls\")),"
            for module in modules
        )

        files.append(self._static("backend/manage.py", f'''#!/usr/bin/env python
"""Django's command-line utility for administrative tasks."""
import os
import sys


def main():
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you sure it's installed and "
            "available on your PYTHONPATH environment variable? Did you "
            "forget to activate a virtual environment?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
'''))

        files.append(self._static("backend/config/__init__.py", ""))

        files.append(self._static("backend/config/settings.py", f'''import os
from datetime import timedelta
from pathlib import Path

from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "django-insecure-dev-only-change-me-in-production",
)

DEBUG = os.environ.get("DJANGO_DEBUG", "true").lower() == "true"

ALLOWED_HOSTS = [
    h.strip()
    for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")
    if h.strip()
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework_simplejwt",
    "rest_framework_simplejwt.token_blacklist",
    "corsheaders",

    # "common" must be an installed app, not just a package: its
    # management/commands (seed_data) are only discoverable by Django
    # when the app is registered here.
    "common",
    "accounts",
{installed_apps}
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {{
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {{
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        }},
    }},
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {{
    "default": {{
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }}
}}

AUTH_PASSWORD_VALIDATORS = [
    {{"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"}},
    {{"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"}},
    {{"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"}},
    {{"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"}},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

REST_FRAMEWORK = {{
    # Authenticated by default. Individual views can opt out with
    # permission_classes = [AllowAny] where public access is intended.
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ],
    "DEFAULT_PAGINATION_CLASS": "common.pagination.StandardResultsSetPagination",
    "PAGE_SIZE": 20,
}}

SIMPLE_JWT = {{
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=60),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
}}

CORS_ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
]
if DEBUG:
    CORS_ALLOW_ALL_ORIGINS = True
'''))

        files.append(self._static("backend/config/urls.py", f'''from django.contrib import admin
from django.urls import path, include

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("accounts.urls")),
{url_includes}
]
'''))

        files.append(self._static("backend/config/wsgi.py", '''import os

from django.core.wsgi import get_wsgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

application = get_wsgi_application()
'''))

        files.append(self._static("backend/config/asgi.py", '''import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

application = get_asgi_application()
'''))

        files.append(self._static("backend/requirements.txt", '''Django>=5.0,<6.1
djangorestframework>=3.15
djangorestframework-simplejwt>=5.3
django-cors-headers>=4.4
python-dotenv>=1.0
'''))

        files.append(self._static("backend/.env.example", '''DJANGO_SECRET_KEY=
DJANGO_DEBUG=true
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
'''))

        # Deterministic shared modules every view is allowed to import
        # from (see ai_core.codegen.project_graph). Fixed content, fixed
        # location - never AI-generated, so there is zero risk of a
        # dangling import to these.
        files.append(self._static("backend/common/__init__.py", ""))

        files.append(self._static("backend/common/apps.py", '''from django.apps import AppConfig


class CommonConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "common"
'''))

        files.append(self._static("backend/common/pagination.py", '''from rest_framework.pagination import PageNumberPagination


class StandardResultsSetPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = "page_size"
    max_page_size = 100
'''))

        files.append(self._static("backend/common/permissions.py", '''from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsOwnerOrReadOnly(BasePermission):
    """
    Generic object-level permission: read access for anyone, write
    access only for the object's owner (looked up via a conventional
    `owner` or `user` attribute, when present - otherwise defaults to
    allowing write access, since not every model has an owner concept).
    """

    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return True

        owner = getattr(obj, "owner", None) or getattr(obj, "user", None)
        if owner is None:
            return True

        return owner == request.user
'''))

        files.append(self._static("backend/common/utils.py", '''"""
Shared helpers available to every app in this project.

This module is generated deterministically (never AI-written), so any
file may import from it safely.
"""

from django.utils.text import slugify


def unique_slugify(instance, value, slug_field_name="slug"):
    """
    Generate a slug for `value` that is unique for the model of
    `instance`, appending -2, -3, ... on collision.
    """

    model = instance.__class__
    base_slug = slugify(value) or "item"
    slug = base_slug
    counter = 2

    queryset = model.objects.all()
    if instance.pk:
        queryset = queryset.exclude(pk=instance.pk)

    while queryset.filter(**{slug_field_name: slug}).exists():
        slug = f"{base_slug}-{counter}"
        counter += 1

    return slug


def success_response(data=None, message=""):
    """Uniform success payload for API responses."""
    return {"success": True, "message": message, "data": data}


def error_response(message, errors=None):
    """Uniform error payload for API responses."""
    return {"success": False, "message": message, "errors": errors or {}}
'''))



        # ---------- Authentication (deterministic, no AI) ----------
        # A generated project with no login is not usable in the real
        # world. JWT auth is scaffolded rather than AI-written because it
        # is identical in every project and must be correct.
        files.append(self._static("backend/accounts/__init__.py", ""))
        files.append(self._static("backend/accounts/migrations/__init__.py", ""))

        files.append(self._static("backend/accounts/apps.py", '''from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "accounts"
'''))

        files.append(self._static("backend/accounts/serializers.py", '''from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, validators=[validate_password])
    password_confirm = serializers.CharField(write_only=True)

    class Meta:
        model = User
        fields = ["id", "username", "email", "password", "password_confirm",
                  "first_name", "last_name"]

    def validate(self, attrs):
        if attrs["password"] != attrs.pop("password_confirm"):
            raise serializers.ValidationError(
                {"password_confirm": "The two passwords do not match."}
            )
        return attrs

    def create(self, validated_data):
        return User.objects.create_user(**validated_data)


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "username", "email", "first_name", "last_name",
                  "is_staff", "date_joined"]
        read_only_fields = ["id", "is_staff", "date_joined"]
'''))

        files.append(self._static("backend/accounts/views.py", '''from django.contrib.auth import get_user_model
from rest_framework import generics, permissions, status
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken

from .serializers import RegisterSerializer, UserSerializer

User = get_user_model()


class RegisterView(generics.CreateAPIView):
    """Creates an account and returns tokens, so the client can sign in
    immediately instead of making a second request."""

    queryset = User.objects.all()
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]

    def create(self, request, *args, **kwargs):
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()

        refresh = RefreshToken.for_user(user)
        return Response(
            {
                "user": UserSerializer(user).data,
                "refresh": str(refresh),
                "access": str(refresh.access_token),
            },
            status=status.HTTP_201_CREATED,
        )


class MeView(generics.RetrieveUpdateAPIView):
    """The signed-in user's own profile."""

    serializer_class = UserSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_object(self):
        return self.request.user


class LogoutView(APIView):
    """Blacklists the refresh token so it cannot be reused."""

    permission_classes = [permissions.IsAuthenticated]

    def post(self, request):
        try:
            RefreshToken(request.data["refresh"]).blacklist()
        except KeyError:
            return Response({"detail": "A refresh token is required."},
                            status=status.HTTP_400_BAD_REQUEST)
        except Exception:
            return Response({"detail": "That token is invalid or already expired."},
                            status=status.HTTP_400_BAD_REQUEST)
        return Response({"detail": "Signed out."}, status=status.HTTP_205_RESET_CONTENT)
'''))

        files.append(self._static("backend/accounts/urls.py", '''from django.urls import path
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView

from .views import RegisterView, MeView, LogoutView

urlpatterns = [
    path("register/", RegisterView.as_view(), name="register"),
    path("login/", TokenObtainPairView.as_view(), name="login"),
    path("refresh/", TokenRefreshView.as_view(), name="token-refresh"),
    path("logout/", LogoutView.as_view(), name="logout"),
    path("me/", MeView.as_view(), name="me"),
]
'''))

        # ---------- Seed data (deterministic, no AI) ----------
        # A generated project that starts completely empty is hard to
        # evaluate - every list page shows "no records". This management
        # command populates realistic sample rows by inspecting each
        # model's real fields, so it works for ANY generated schema
        # without the AI having to write per-project fixtures.
        files.append(self._static("backend/common/management/__init__.py", ""))
        files.append(self._static("backend/common/management/commands/__init__.py", ""))
        files.append(self._static("backend/common/management/commands/seed_data.py", '''"""
Populate the database with realistic sample data.

Usage:  python manage.py seed_data [--count 10] [--flush]

Field values are derived from each model's actual field types, so this
works for any schema without hand-written fixtures.
"""

import random
from datetime import timedelta

from django.apps import apps
from django.core.management.base import BaseCommand
from django.utils import timezone

FIRST_NAMES = ["Amir", "Sara", "Noor", "Omar", "Lina", "Yusuf", "Maya", "Adam",
               "Hana", "Karim", "Layla", "Zaid", "Rana", "Sami", "Dina"]
LAST_NAMES = ["Hassan", "Ali", "Khalid", "Ibrahim", "Nasser", "Farouk",
              "Mansour", "Salem", "Aziz", "Haddad"]
WORDS = ["alpha", "beta", "core", "prime", "nova", "delta", "orbit", "vertex",
         "summit", "atlas", "zenith", "quantum"]

SKIP_FIELDS = {"id", "created_at", "updated_at", "password", "last_login",
               "date_joined", "is_superuser", "is_staff", "is_active"}


class Command(BaseCommand):
    help = "Populate the database with realistic sample data."

    def add_arguments(self, parser):
        parser.add_argument("--count", type=int, default=10,
                            help="Rows to create per model (default: 10).")
        parser.add_argument("--flush", action="store_true",
                            help="Delete existing rows first.")

    def handle(self, *args, **options):
        count = options["count"]
        models = self._project_models()

        if not models:
            self.stdout.write(self.style.WARNING("No project models found."))
            return

        if options["flush"]:
            for model in reversed(models):
                deleted, _ = model.objects.all().delete()
                self.stdout.write(f"Cleared {deleted} rows from {model.__name__}")

        # Models without foreign keys first, so relations can point at
        # rows that already exist.
        models.sort(key=lambda m: sum(
            1 for f in m._meta.get_fields()
            if getattr(f, "many_to_one", False) or getattr(f, "one_to_one", False)
        ))

        for model in models:
            created = 0
            for index in range(count):
                try:
                    model.objects.create(**self._values_for(model, index))
                    created += 1
                except Exception as exc:
                    self.stdout.write(self.style.WARNING(
                        f"  {model.__name__}: skipped a row ({exc})"
                    ))
                    break
            self.stdout.write(self.style.SUCCESS(
                f"Created {created} x {model.__name__}"
            ))

        self.stdout.write(self.style.SUCCESS("\\nSample data ready."))

    # ------------------------------------------------------------------

    @staticmethod
    def _project_models():
        """Models belonging to this project's own apps only."""
        skip_apps = {"admin", "auth", "contenttypes", "sessions", "messages",
                     "staticfiles", "rest_framework", "corsheaders",
                     "token_blacklist"}
        return [
            model for model in apps.get_models()
            if model._meta.app_label not in skip_apps
            and not model._meta.abstract
        ]

    def _values_for(self, model, index):
        values = {}

        for field in model._meta.get_fields():
            if not getattr(field, "concrete", False):
                continue
            if field.name in SKIP_FIELDS or getattr(field, "auto_created", False):
                continue
            if getattr(field, "auto_now", False) or getattr(field, "auto_now_add", False):
                continue
            if field.has_default() and not field.many_to_one:
                continue
            if getattr(field, "null", False) and getattr(field, "blank", False):
                continue

            value = self._value_for_field(field, index)
            if value is not None:
                values[field.name] = value

        return values

    def _value_for_field(self, field, index):
        internal = field.get_internal_type()
        name = field.name.lower()

        if field.many_to_one or field.one_to_one:
            related = field.related_model.objects.order_by("?").first()
            return related

        if getattr(field, "choices", None):
            return random.choice([c[0] for c in field.choices])

        if internal == "EmailField":
            return f"{random.choice(FIRST_NAMES).lower()}{index}@example.com"
        if internal == "URLField":
            return f"https://example.com/{random.choice(WORDS)}-{index}"
        if internal == "BooleanField":
            return random.choice([True, False])
        if internal in ("IntegerField", "PositiveIntegerField", "SmallIntegerField",
                        "BigIntegerField", "PositiveSmallIntegerField"):
            return random.randint(1, 500)
        if internal in ("DecimalField", "FloatField"):
            return round(random.uniform(10, 5000), 2)
        if internal == "DateField":
            return (timezone.now() - timedelta(days=random.randint(0, 900))).date()
        if internal == "DateTimeField":
            return timezone.now() - timedelta(days=random.randint(0, 365))
        if internal == "TimeField":
            return (timezone.now() - timedelta(minutes=random.randint(0, 600))).time()
        if internal == "TextField":
            return " ".join(random.sample(WORDS, 6)).capitalize() + "."

        if internal in ("CharField", "SlugField"):
            max_length = getattr(field, "max_length", 100) or 100
            if any(k in name for k in ("first", "given")):
                value = random.choice(FIRST_NAMES)
            elif any(k in name for k in ("last", "family", "surname")):
                value = random.choice(LAST_NAMES)
            elif "name" in name or "title" in name:
                value = f"{random.choice(FIRST_NAMES)} {random.choice(LAST_NAMES)}"
            elif "phone" in name or "mobile" in name:
                value = f"+60{random.randint(100000000, 199999999)}"
            elif "address" in name or "street" in name:
                value = f"{random.randint(1, 200)} {random.choice(WORDS).capitalize()} Street"
            elif "code" in name or "sku" in name or "number" in name:
                value = f"{random.choice(WORDS).upper()[:3]}-{1000 + index}"
            elif "status" in name or "state" in name:
                value = random.choice(["active", "pending", "completed"])
            else:
                value = f"{random.choice(WORDS).capitalize()} {index + 1}"
            return value[:max_length]

        return None
'''))

        # Per-app boilerplate (the AI-generated models.py/serializers.py/
        # views.py/urls.py get written alongside these by FileManager).
        for module in modules:
            class_name = "".join(part.capitalize() for part in module.split("_"))
            entity = entities.get(module)

            files.append(self._static(f"backend/{module}/__init__.py", ""))

            files.append(self._static(f"backend/{module}/apps.py", f'''from django.apps import AppConfig


class {class_name}Config(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "{module}"
'''))

            if entity:
                admin_content = f'''from django.contrib import admin

from .models import {entity}


@admin.register({entity})
class {entity}Admin(admin.ModelAdmin):
    pass
'''
            else:
                admin_content = '''from django.contrib import admin  # noqa: F401

# No entity was recorded for this module, so nothing could be
# registered automatically.
'''

            files.append(self._static(f"backend/{module}/admin.py", admin_content))

            files.append(self._static(
                f"backend/{module}/tests.py",
                TestBuilder().build(module, entity, self._architecture),
            ))

            files.append(self._static(f"backend/{module}/migrations/__init__.py", ""))

        return files

    # --------------------------------------------------
    # Frontend (React) scaffold
    # --------------------------------------------------

    def _frontend_scaffold(
        self, project, page_modules: list[str], state=None
    ) -> list[FileModel]:

        files = []

        project_name = project.project_name or "Generated Project"

        # Module screens require a signed-in user; the guard redirects to
        # /login rather than letting the page render and fail with 401.
        branding = normalise(getattr(state, "branding", None) or {})

        routes = "\n".join(
            f'        <Route path="/{module}" element={{<RequireAuth><{module.capitalize()}Page /></RequireAuth>}} />'
            for module in page_modules
        )
        imports = "\n".join(
            f'import {module.capitalize()}Page from "./pages/{module.capitalize()}Page";'
            for module in page_modules
        )
        nav_links = "\n".join(
            f'        <Link to="/{module}">{module.capitalize()}</Link>'
            for module in page_modules
        )
        brand_block = self._brand_block(branding, project.project_name)
        footer_items = self._footer_items(branding)

        files.append(self._static("frontend/package.json", f'''{{
  "name": "{project.project_name or "generated-frontend"}",
  "private": true,
  "version": "0.0.1",
  "type": "module",
  "scripts": {{
    "dev": "vite",
    "build": "vite build",
    "preview": "vite preview"
  }},
  "dependencies": {{
    "axios": "^1.7.0",
    "react": "^18.3.0",
    "react-dom": "^18.3.0",
    "react-router-dom": "^6.26.0"
  }},
  "devDependencies": {{
    "@vitejs/plugin-react": "^4.3.0",
    "vite": "^5.4.0"
  }}
}}
'''))

        files.append(self._static("frontend/vite.config.js", '''import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

export default defineConfig({
  plugins: [react()],
});
'''))

        files.append(self._static("frontend/index.html", f'''<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <title>{project_name}</title>
  </head>
  <body>
    <div id="root"></div>
    <script type="module" src="/src/main.jsx"></script>
  </body>
</html>
'''))

        files.append(self._static("frontend/src/theme.css", css_variables(branding)))

        files.append(self._static("frontend/src/main.jsx", '''import React from "react";
import ReactDOM from "react-dom/client";
import "./theme.css";
import App from "./App";

ReactDOM.createRoot(document.getElementById("root")).render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);
'''))

        files.append(self._static("frontend/src/App.jsx", f'''import {{ BrowserRouter, Routes, Route, Link, Navigate }} from "react-router-dom";

import LoginPage from "./pages/LoginPage";
import RequireAuth from "./components/RequireAuth";
import {{ isSignedIn, logout }} from "./api/auth";

{imports}

function Nav() {{
  if (!isSignedIn()) return null;

  return (
    <header className="app-header">
{brand_block}
      <nav className="app-nav">
{nav_links}
      </nav>
      <span style={{{{ flex: 1 }}}} />
      <button
        className="btn"
        onClick={{async () => {{
          await logout();
          window.location.href = "/login";
        }}}}
      >
        Sign out
      </button>
    </header>
  );
}}

function Footer() {{
  return (
    <footer className="app-footer">
{footer_items}
    </footer>
  );
}}

function App() {{
  return (
    <BrowserRouter>
      <Nav />

      <Routes>
        <Route path="/login" element={{<LoginPage />}} />
{routes}
        <Route path="*" element={{<Navigate to="/login" replace />}} />
      </Routes>

      <Footer />
    </BrowserRouter>
  );
}}

export default App;
'''))


        # ---------- Shared API client (deterministic, no AI) ----------
        # Every generated service must attach the JWT and refresh it when
        # it expires. Leaving that to per-module AI-written services means
        # each one reimplements it slightly differently - and any that
        # forgets produces a UI where every request fails with 401.
        files.append(self._static("frontend/src/api/client.js", '''import axios from "axios";

const BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:8000";

export const TOKEN_KEY = "access_token";
export const REFRESH_KEY = "refresh_token";

const client = axios.create({
  baseURL: BASE_URL,
  headers: { "Content-Type": "application/json" },
});

// Attach the access token to every request.
client.interceptors.request.use((config) => {
  const token = localStorage.getItem(TOKEN_KEY);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// On a 401, try the refresh token once before giving up, so a short-lived
// access token doesn't log the user out mid-session.
let refreshing = null;

client.interceptors.response.use(
  (response) => response,
  async (error) => {
    const original = error.config;

    if (error.response?.status !== 401 || original?._retried) {
      return Promise.reject(error);
    }

    const refresh = localStorage.getItem(REFRESH_KEY);
    if (!refresh) {
      return Promise.reject(error);
    }

    original._retried = true;

    try {
      // Share one refresh across concurrent 401s instead of firing several.
      refreshing =
        refreshing ||
        axios.post(`${BASE_URL}/api/auth/refresh/`, { refresh });

      const { data } = await refreshing;
      refreshing = null;

      localStorage.setItem(TOKEN_KEY, data.access);
      original.headers.Authorization = `Bearer ${data.access}`;
      return client(original);
    } catch (refreshError) {
      refreshing = null;
      localStorage.removeItem(TOKEN_KEY);
      localStorage.removeItem(REFRESH_KEY);
      return Promise.reject(refreshError);
    }
  }
);

export default client;
'''))

        files.append(self._static("frontend/src/api/auth.js", '''import client, { TOKEN_KEY, REFRESH_KEY } from "./client";

export async function register(payload) {
  const { data } = await client.post("/api/auth/register/", payload);
  storeTokens(data);
  return data;
}

export async function login(username, password) {
  const { data } = await client.post("/api/auth/login/", { username, password });
  storeTokens(data);
  return data;
}

export async function logout() {
  const refresh = localStorage.getItem(REFRESH_KEY);
  try {
    if (refresh) {
      await client.post("/api/auth/logout/", { refresh });
    }
  } finally {
    // Clear locally even if the server call fails - the user asked to
    // sign out and must not be left appearing signed in.
    localStorage.removeItem(TOKEN_KEY);
    localStorage.removeItem(REFRESH_KEY);
  }
}

export async function getCurrentUser() {
  const { data } = await client.get("/api/auth/me/");
  return data;
}

export function isSignedIn() {
  return Boolean(localStorage.getItem(TOKEN_KEY));
}

function storeTokens(data) {
  if (data.access) localStorage.setItem(TOKEN_KEY, data.access);
  if (data.refresh) localStorage.setItem(REFRESH_KEY, data.refresh);
}
'''))


        # ---------- Auth UI (deterministic, no AI) ----------
        # Without a login screen the generated backend's authentication is
        # unreachable from the browser, so the app would appear broken.
        files.append(self._static("frontend/src/pages/LoginPage.jsx", '''import { useState } from "react";
import { useNavigate } from "react-router-dom";

import { login, register } from "../api/auth";

export default function LoginPage() {
  const navigate = useNavigate();
  const [mode, setMode] = useState("login");
  const [form, setForm] = useState({ username: "", password: "", email: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const update = (field) => (event) =>
    setForm({ ...form, [field]: event.target.value });

  const submit = async (event) => {
    event.preventDefault();
    setBusy(true);
    setError("");

    try {
      if (mode === "login") {
        await login(form.username, form.password);
      } else {
        await register({
          username: form.username,
          email: form.email,
          password: form.password,
          password_confirm: form.password,
        });
      }
      navigate("/");
    } catch (err) {
      // Show the server's own validation message rather than a generic
      // failure - it tells the user what to actually fix.
      const data = err.response?.data;
      setError(
        typeof data === "string"
          ? data
          : Object.values(data || {}).flat().join(" ") ||
            "Something went wrong. Please try again."
      );
    } finally {
      setBusy(false);
    }
  };

  return (
    <div style={{ maxWidth: 380, margin: "80px auto", fontFamily: "system-ui" }}>
      <h1 style={{ marginBottom: 4 }}>
        {mode === "login" ? "Sign in" : "Create an account"}
      </h1>
      <p style={{ color: "#666", marginTop: 0 }}>
        {mode === "login"
          ? "Enter your credentials to continue."
          : "Register to start using the app."}
      </p>

      <form onSubmit={submit}>
        <label style={{ display: "block", marginTop: 16 }}>
          Username
          <input
            value={form.username}
            onChange={update("username")}
            required
            style={inputStyle}
          />
        </label>

        {mode === "register" && (
          <label style={{ display: "block", marginTop: 12 }}>
            Email
            <input
              type="email"
              value={form.email}
              onChange={update("email")}
              required
              style={inputStyle}
            />
          </label>
        )}

        <label style={{ display: "block", marginTop: 12 }}>
          Password
          <input
            type="password"
            value={form.password}
            onChange={update("password")}
            required
            style={inputStyle}
          />
        </label>

        {error && (
          <p style={{ color: "#c00", marginTop: 12 }} role="alert">
            {error}
          </p>
        )}

        <button type="submit" disabled={busy} style={buttonStyle}>
          {busy ? "Please wait..." : mode === "login" ? "Sign in" : "Register"}
        </button>
      </form>

      <button
        type="button"
        onClick={() => setMode(mode === "login" ? "register" : "login")}
        style={{ marginTop: 16, background: "none", border: "none", color: "#4f46e5", cursor: "pointer" }}
      >
        {mode === "login"
          ? "Need an account? Register"
          : "Already have an account? Sign in"}
      </button>
    </div>
  );
}

const inputStyle = {
  display: "block",
  width: "100%",
  padding: "10px 12px",
  marginTop: 6,
  border: "1px solid #ccc",
  borderRadius: 8,
  fontSize: 15,
};

const buttonStyle = {
  width: "100%",
  marginTop: 20,
  padding: "11px 16px",
  border: "none",
  borderRadius: 8,
  background: "#4f46e5",
  color: "#fff",
  fontSize: 15,
  fontWeight: 600,
  cursor: "pointer",
};
'''))

        files.append(self._static("frontend/src/components/RequireAuth.jsx", '''import { Navigate, useLocation } from "react-router-dom";

import { isSignedIn } from "../api/auth";

/**
 * Redirects to the login page when there is no access token, so
 * protected screens never render and then fail with 401.
 */
export default function RequireAuth({ children }) {
  const location = useLocation();

  if (!isSignedIn()) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  return children;
}
'''))

        files.append(self._static("frontend/.env.example", '''VITE_API_BASE_URL=http://localhost:8000
'''))

        return files

    # --------------------------------------------------
    # Infrastructure (Docker / CI / README)
    # --------------------------------------------------

    def _infra_scaffold(
        self, project, modules: list[str], state=None
    ) -> list[FileModel]:

        files = []
        project_name = project.project_name or "Generated Project"

        files.append(self._static("backend/Dockerfile", '''FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
'''))

        files.append(self._static("frontend/Dockerfile", '''FROM node:20-slim

WORKDIR /app

COPY package.json .
RUN npm install

COPY . .

EXPOSE 5173

CMD ["npm", "run", "dev", "--", "--host", "0.0.0.0"]
'''))

        # Every client receiving this project faces the same four
        # commands in two terminals that this platform's own users
        # struggled with, and a mistyped one produces an error that
        # looks like the project itself is broken.
        files.append(self._static("START.bat", self._launcher_bat(project)))
        files.append(self._static("start.sh", self._launcher_sh(project)))

        files.append(self._static("docker-compose.yml", '''services:
  backend:
    build: ./backend
    ports:
      - "8000:8000"
    volumes:
      - ./backend:/app
    env_file:
      - ./backend/.env

  frontend:
    build: ./frontend
    ports:
      - "5173:5173"
    volumes:
      - ./frontend:/app
    depends_on:
      - backend
'''))

        files.append(self._static(".github/workflows/ci.yml", '''name: CI

on:
  push:
    branches: [main]
  pull_request:
    branches: [main]

jobs:
  backend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install -r backend/requirements.txt
      - run: python backend/manage.py check
        env:
          DJANGO_SECRET_KEY: ci-secret-key

  frontend:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-node@v4
        with:
          node-version: "20"
      - run: npm install
        working-directory: frontend
      - run: npm run build
        working-directory: frontend
'''))

        files.append(self._static(".gitignore", '''__pycache__/
*.pyc
.env
.venv/
db.sqlite3
staticfiles/
media/
node_modules/
dist/
.DS_Store
*.log
'''))

        modules_list = "\n".join(f"- `{module}`" for module in modules) or "- (none)"

        architecture = getattr(state, "architecture", None)
        # detect() reads the project definition, not the workspace state.
        framework = detect(project)

        # Documentation is built from the plan the agents already
        # produced, so it cannot drift from the code beside it and costs
        # no extra model calls.
        files.append(
            self._static(
                "README.md",
                readme_markdown(project, architecture, modules, framework),
            )
        )

        data_model = data_model_markdown(architecture)
        if data_model:
            files.append(self._static("docs/DATA_MODEL.md", data_model))

        erd = erd_mermaid(architecture)
        if erd:
            files.append(self._static("docs/ERD.md", erd))

        api_reference = api_reference_markdown(architecture, modules, framework)
        if api_reference:
            files.append(self._static("docs/API.md", api_reference))

        return files
