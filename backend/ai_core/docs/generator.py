"""
Documentation shipped inside every generated project.

A generated project used to arrive as code and nothing else. Someone
receiving eighty files and a `manage.py` has no way to answer the first
questions anyone asks - how do I run this, what does it store, how does
another application talk to it - without asking the person who generated
it. That turns a delivered system into an ongoing support obligation.

Everything here is derived from the plan the agents already produced:
the entities, their fields, the relationships and the file map. No model
is called and nothing is invented, so the documentation cannot drift
from the code beside it, costs nothing to produce, and reads the same
for the same input every time.
"""

from __future__ import annotations

# Field types as a reader would describe them, not as the ORM spells them.
_TYPE_WORDS = {
    "string": "Text",
    "text": "Long text",
    "integer": "Whole number",
    "float": "Decimal number",
    "decimal": "Decimal number",
    "boolean": "Yes/No",
    "date": "Date",
    "datetime": "Date and time",
    "time": "Time",
    "email": "Email address",
    "url": "Web address",
    "file": "File upload",
    "image": "Image upload",
    "choice": "Choice",
    "foreignkey": "Link",
    "json": "Structured data",
    "uuid": "Unique code",
}

# Crow's foot notation, written the way each end is actually read.
_CARDINALITY = {
    "onetoone": ("1", "1"),
    "onetomany": ("1", "N"),
    "manytoone": ("N", "1"),
    "manytomany": ("N", "N"),
}


def _entities(architecture) -> list:
    return list(getattr(architecture, "entities", None) or [])


def _relationships(architecture) -> list:
    return list(getattr(architecture, "relationships", None) or [])


def _human(name: str) -> str:
    return str(name or "").replace("_", " ").strip().capitalize()


def _type_word(field) -> str:
    kind = str(getattr(field, "type", "") or "").lower()

    if kind == "foreignkey":
        related = getattr(field, "related_entity", "")
        return f"Link to {_human(related)}" if related else "Link"

    if kind == "choice":
        choices = list(getattr(field, "choices", None) or [])
        if choices:
            return "One of: " + ", ".join(str(c) for c in choices[:6])

    return _TYPE_WORDS.get(kind, "Text")


def data_model_markdown(architecture) -> str:
    """
    The database, described as tables of fields.

    A reader who knows the subject but not the schema is the one most
    likely to notice something missing, so the columns are the questions
    they would ask: what is it called, what kind of value, is it
    required, must it be unique.
    """

    entities = _entities(architecture)
    if not entities:
        return ""

    lines = [
        "# Data model",
        "",
        "What the system stores. One table per kind of record.",
        "",
    ]

    for entity in entities:
        lines.append(f"## {_human(entity.name)}")
        lines.append("")

        description = getattr(entity, "description", "")
        if description:
            lines.extend([description, ""])

        fields = list(getattr(entity, "fields", None) or [])
        if fields:
            lines.append("| Field | Type | Required | Unique |")
            lines.append("| --- | --- | --- | --- |")
            for field in fields:
                required = "Yes" if getattr(field, "required", False) else "No"
                unique = "Yes" if getattr(field, "unique", False) else "No"
                lines.append(
                    f"| {_human(field.name)} | {_type_word(field)} "
                    f"| {required} | {unique} |"
                )
            lines.append("")

        rules = list(getattr(entity, "business_rules", None) or [])
        if rules:
            lines.append("**Rules**")
            lines.append("")
            lines.extend(f"- {rule}" for rule in rules)
            lines.append("")

    relationships = _relationships(architecture)
    if relationships:
        lines.extend(["## How the records relate", ""])
        for relation in relationships:
            source = _human(relation.source)
            target = _human(relation.target)
            kind = str(getattr(relation, "type", "") or "").lower().replace("_", "")
            left, right = _CARDINALITY.get(kind, ("", ""))
            arrow = f"{left} → {right}" if left else "→"
            note = getattr(relation, "description", "")
            lines.append(f"- **{source} {arrow} {target}**" + (f" — {note}" if note else ""))
        lines.append("")

    return "\n".join(lines)


def erd_mermaid(architecture) -> str:
    """
    The entity relationship diagram, as Mermaid.

    Mermaid rather than an image file: it renders on GitHub and in most
    editors without a build step, stays diffable in version control, and
    needs no drawing library in the generated project.
    """

    entities = _entities(architecture)
    if not entities:
        return ""

    lines = ["# Entity relationship diagram", "", "```mermaid", "erDiagram"]

    for entity in entities:
        name = str(entity.name).upper()
        lines.append(f"    {name} {{")
        for field in list(getattr(entity, "fields", None) or [])[:12]:
            kind = str(getattr(field, "type", "string") or "string").lower()
            # Mermaid attribute types must be single tokens.
            token = "".join(ch for ch in kind if ch.isalnum()) or "string"
            safe = "".join(ch for ch in str(field.name) if ch.isalnum() or ch == "_")
            if safe:
                lines.append(f"        {token} {safe}")
        lines.append("    }")

    for relation in _relationships(architecture):
        kind = str(getattr(relation, "type", "") or "").lower().replace("_", "")
        source = str(relation.source).upper()
        target = str(relation.target).upper()
        if not source or not target:
            continue

        if kind == "onetoone":
            connector = "||--||"
        elif kind == "manytomany":
            connector = "}o--o{"
        elif kind == "manytoone":
            connector = "}o--||"
        else:
            connector = "||--o{"

        label = (
            "".join(
                ch
                for ch in str(getattr(relation, "description", "") or "relates to")
                if ch.isalnum() or ch == " "
            ).strip()[:40]
            or "relates to"
        )
        lines.append(f"    {source} {connector} {target} : \"{label}\"")

    lines.extend(["```", ""])
    return "\n".join(lines)


def api_reference_markdown(architecture, modules: list[str], framework: str) -> str:
    """
    The REST endpoints, as a table per module.

    Routes are not guessed: every module is scaffolded from the same
    router, so the paths below are the ones the generated code registers.
    """

    if not modules:
        return ""

    auth_paths = (
        [
            ("POST", "/api/auth/register/", "Create an account"),
            ("POST", "/api/auth/login/", "Sign in, returns access and refresh tokens"),
            ("POST", "/api/auth/refresh/", "Exchange a refresh token for a new access token"),
            ("POST", "/api/auth/logout/", "Invalidate the refresh token"),
            ("GET", "/api/auth/me/", "The signed-in user"),
        ]
        if framework == "django"
        else [
            ("POST", "/auth/register", "Create an account"),
            ("POST", "/auth/login", "Sign in, returns an access token"),
            ("GET", "/auth/me", "The signed-in user"),
        ]
    )

    lines = [
        "# API reference",
        "",
        "Every endpoint except registration and login requires a bearer token:",
        "",
        "```",
        "Authorization: Bearer <access token>",
        "```",
        "",
        "## Authentication",
        "",
        "| Method | Path | Purpose |",
        "| --- | --- | --- |",
    ]
    lines.extend(f"| {method} | `{path}` | {purpose} |" for method, path, purpose in auth_paths)
    lines.append("")

    by_module = {}
    for entity in _entities(architecture):
        by_module.setdefault(getattr(entity, "module", "") or "", []).append(entity)

    for module in modules:
        base = f"/api/{module}/" if framework == "django" else f"/{module}"
        lines.extend([f"## {_human(module)}", ""])

        for entity in by_module.get(module, []):
            required = [
                _human(f.name)
                for f in list(getattr(entity, "fields", None) or [])
                if getattr(f, "required", False)
            ]
            if required:
                lines.append(
                    f"Required fields when creating a {_human(entity.name)}: "
                    + ", ".join(required[:8])
                )
                lines.append("")

        item = f"{base}<id>/" if framework == "django" else f"{base}/{{id}}"
        lines.extend(
            [
                "| Method | Path | Purpose |",
                "| --- | --- | --- |",
                f"| GET | `{base}` | List all |",
                f"| POST | `{base}` | Create one |",
                f"| GET | `{item}` | Fetch one |",
                f"| PUT | `{item}` | Replace one |",
                f"| PATCH | `{item}` | Update some fields |",
                f"| DELETE | `{item}` | Delete one |",
                "",
            ]
        )

    return "\n".join(lines)


def readme_markdown(project, architecture, modules: list[str], framework: str) -> str:
    """The first file anyone opens: what this is, and how to run it."""

    name = getattr(project, "project_name", "") or "Generated project"
    description = getattr(project, "description", "") or ""
    entities = _entities(architecture)

    if framework == "fastapi":
        backend_steps = [
            "cd backend",
            "python -m venv venv",
            "venv\\Scripts\\activate      # Windows",
            "# source venv/bin/activate  # macOS / Linux",
            "pip install -r requirements.txt",
            "uvicorn app.main:app --reload",
        ]
        api_note = "Interactive API docs: http://localhost:8000/docs"
    else:
        backend_steps = [
            "cd backend",
            "python -m venv venv",
            "venv\\Scripts\\activate      # Windows",
            "# source venv/bin/activate  # macOS / Linux",
            "pip install -r requirements.txt",
            "python manage.py migrate",
            "python manage.py seed_data    # optional sample rows",
            "python manage.py runserver",
        ]
        api_note = "The API runs at http://localhost:8000"

    lines = [
        f"# {name}",
        "",
        description,
        "",
        "## What it does",
        "",
    ]

    if entities:
        lines.append("Keeps track of:")
        lines.append("")
        for entity in entities:
            note = getattr(entity, "description", "")
            lines.append(f"- **{_human(entity.name)}**" + (f" — {note}" if note else ""))
        lines.append("")

    lines.extend(
        [
            "## Running it",
            "",
            "### Backend",
            "",
            "```bash",
            *backend_steps,
            "```",
            "",
            api_note,
            "",
            "### Frontend",
            "",
            "```bash",
            "cd frontend",
            "npm install",
            "npm run dev",
            "```",
            "",
            "Open http://localhost:5173",
            "",
            "## Signing in",
            "",
            "Every endpoint except registration and login requires an account.",
            "Create one from the sign-in screen, or through the register endpoint",
            "in `docs/API.md`.",
            "",
            "## Documentation",
            "",
            "- `docs/DATA_MODEL.md` — every record the system stores",
            "- `docs/ERD.md` — the same thing as a diagram",
            "- `docs/API.md` — every endpoint and what it expects",
            "",
            "## Running the tests",
            "",
            "```bash",
            "cd backend",
            "python manage.py test" if framework == "django" else "pytest",
            "```",
            "",
        ]
    )

    return "\n".join(lines)
