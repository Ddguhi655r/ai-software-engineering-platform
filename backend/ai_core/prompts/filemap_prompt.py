from ai_core.framework import detect, FASTAPI
from ai_core.prompts.base_prompt import BasePrompt


class FileMapPrompt(BasePrompt):
    """
    Generates the file map for all AI-generatable source files.

    Infrastructure/boilerplate files (manage.py, config/, requirements.txt,
    Dockerfile, docker-compose.yml, README.md, .env.example, migrations)
    are NOT requested here - they are produced deterministically by
    ai_core.managers.project_scaffolder.ProjectScaffolder, which is more
    reliable than asking the AI to hand-write boilerplate/infra files.
    """

    def build(
        self,
        project,
        plan,
        architecture,
    ):

        framework = detect(project)

        if framework == FASTAPI:
            framework_block = (
                "This project uses FastAPI. Use ONLY these generators:\n"
                "  fastapi.model   -> backend/app/<module>/models.py   (SQLAlchemy)\n"
                "  fastapi.schema  -> backend/app/<module>/schemas.py  (Pydantic v2)\n"
                "  fastapi.router  -> backend/app/<module>/routers.py  (APIRouter)\n"
                "Every module needs all three. Do NOT use any django.* generator.\n"
                "Do not request main.py, database.py, auth.py or config.py - those\n"
                "are generated deterministically."
            )
        else:
            framework_block = (
                "This project uses Django REST Framework. Use ONLY these generators:\n"
                "  django.model      -> backend/<module>/models.py\n"
                "  django.serializer -> backend/<module>/serializers.py\n"
                "  django.view       -> backend/<module>/views.py\n"
                "  django.urls       -> backend/<module>/urls.py\n"
                "Every module needs all four. Do NOT use any fastapi.* generator."
            )

        return f"""
{self.system()}

You are an expert Software Architect.

Generate the file map for all SOURCE CODE files (backend + frontend).

Return ONLY valid JSON.

Schema:

[
    {{
        "path":"",
        "generator":"",
        "module":"",
        "entity":"",
        "language":"",
        "description":""
    }}
]

Rules:

- JSON only.
- No markdown.
- No explanations.
- "entity" is the domain entity/model this file belongs to (e.g. "User", "Product"). Leave it as an empty string for files not tied to a single entity (e.g. a routing file).
- "module" is the lowercase Django app name this file belongs to (e.g. "patients", "billing"). For frontend files, use the related backend module name.
- "generator" MUST be exactly one of the following registered identifiers:
    - django.model
    - django.serializer
    - django.view
    - django.urls
    - react.page
    - react.component
    - react.service
- "path" MUST follow these exact conventions:
    - Django files: "backend/{{module}}/models.py", "backend/{{module}}/serializers.py", "backend/{{module}}/views.py", "backend/{{module}}/urls.py"
    - React pages: "frontend/src/pages/{{Module}}Page.jsx" - the module name capitalized, followed by the literal word "Page" (e.g. module "patients" -> "frontend/src/pages/PatientsPage.jsx"). Exactly one page per module.
    - React components: "frontend/src/components/{{ComponentName}}.jsx"
    - React services: "frontend/src/services/{{module}}Service.js"

Include, for EVERY backend module in the architecture:
- models.py
- serializers.py
- views.py
- urls.py

Include, for the frontend:
- Exactly one page per backend module, named "{{Module}}Page.jsx" as described above
- Reusable components actually used by those pages
- One API service file per backend module, responsible for calling its endpoints

Do not include infrastructure files (Dockerfile, docker-compose.yml, README.md, requirements.txt, migrations, manage.py, settings.py, apps.py, admin.py) - these are generated separately, deterministically.

{framework_block}

Do NOT request pagination, permissions, filters, mixins, utils, constants, or signals files. Pagination (StandardResultsSetPagination) and permissions (IsOwnerOrReadOnly) are already provided as shared modules (common.pagination, common.permissions) that every view may import directly - do not create per-module versions of them. There is currently no generator for filters/mixins/utils/constants/signals files; do not reference them anywhere.

Project

{project}

Plan

{plan}

Architecture

{architecture}
"""
