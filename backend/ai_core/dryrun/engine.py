"""
Runs the whole pipeline with no AI provider at all.

Every failure in this project so far has been one of two kinds: the
provider refused, or the pipeline broke. They look identical from the
outside - a run that produces nothing - and telling them apart has
repeatedly cost a day and a day's free quota, because the only way to
test the second kind was to spend the first kind's budget getting past
it.

This substitutes the engine and nothing else. The file contracts, the
generators, the scaffolder, the verification pipeline, the packaging and
the download all execute for real against a fixed plan, so a green dry
run means the machine is fine and the next failure is the provider's.
A red one is a real defect, found for free and in seconds.

The code returned below is deliberately minimal but genuinely valid:
verification runs migrations and imports every module, and placeholder
text that merely looked like code would fail for reasons that teach
nothing.
"""

from __future__ import annotations

import json
import re

from ai_core.engine.ai_engine import AIEngine

# A small but complete plan. Two entities with a relationship between
# them is the smallest shape that still exercises foreign keys, the
# cross-module import whitelist and the relationship validator.
DRY_RUN_PLAN = {
    "project": {
        "project_name": "dry-run-check",
        "description": "A fixed project used to verify the pipeline offline.",
        "backend": {"framework": "django"},
    },
    "plan": {
        "modules": [
            {"name": "authors", "description": "People who write books"},
            {"name": "books", "description": "Books in the catalogue"},
        ],
        "milestones": [],
        "tasks": [],
    },
    "architecture": {
        "database": {"name": "dry_run_db", "engine": "sqlite", "tables": []},
        "entities": [
            {
                "name": "author",
                "module": "authors",
                "description": "A person who writes books.",
                "fields": [
                    {"name": "full_name", "type": "string", "required": True,
                     "max_length": 150},
                    {"name": "country", "type": "string", "required": False,
                     "max_length": 80},
                ],
                "business_rules": [],
            },
            {
                "name": "book",
                "module": "books",
                "description": "A book in the catalogue.",
                "fields": [
                    {"name": "title", "type": "string", "required": True,
                     "max_length": 200},
                    {"name": "published_year", "type": "integer", "required": False},
                    {"name": "author", "type": "foreignkey", "required": True,
                     "related_entity": "author"},
                ],
                "business_rules": [],
            },
        ],
        "relationships": [
            {
                "source": "author",
                "target": "book",
                "type": "OneToMany",
                "description": "An author may have many books",
            }
        ],
        "services": [],
    },
}


class DryRunEngine(AIEngine):
    """
    A stand-in for AIEngine that answers from fixed data.

    It subclasses AIEngine and overrides only chat(). generate_json()
    and generate_markdown() are built on chat(), so inheriting them
    means the dry run exercises the real JSON parsing and retry path
    rather than a simplified copy that could disagree with it - which
    would defeat the purpose of a rehearsal.
    """

    # Each planning agent is identified by a key only its own prompt
    # asks for, checked most specific first. Matching on the prompt
    # rather than on call order means the agents can be reordered
    # without silently returning the wrong section.
    _PLANNING_KEYS = (
        ('"generator"', "files"),        # File Map
        ('"business_rules"', "architecture"),
        ('"milestones"', "plan"),        # Planner
        ('"project_name"', "project"),   # CEO
    )

    def __init__(self, *args, **kwargs):
        # Deliberately does not call super().__init__(): that builds a
        # provider chain, and the whole point is to touch no network.
        self.calls = 0

    # -- planning -------------------------------------------------

    def chat(self, system_prompt: str, user_prompt: str, max_tokens=None):
        self.calls += 1
        combined = f"{system_prompt}\n{user_prompt}".lower()

        for marker, section in self._PLANNING_KEYS:
            if marker in combined:
                return {"success": True, "data": json.dumps(self._section(section))}

        return {"success": True, "data": json.dumps(DRY_RUN_PLAN["project"])}

    def _section(self, section: str):
        if section == "project":
            return DRY_RUN_PLAN["project"]
        if section == "plan":
            return DRY_RUN_PLAN["plan"]
        if section == "architecture":
            return DRY_RUN_PLAN["architecture"]
        # The validator expects a bare list here, not an object
        # wrapping one - confirmed against FileMapValidator rather
        # than assumed from the prompt's example.
        return self._file_map()

    @staticmethod
    def _file_map() -> list[dict]:
        """The file list the File Map agent would return for this plan."""
        files = []
        for entity in DRY_RUN_PLAN["architecture"]["entities"]:
            module = entity["module"]
            for generator, filename in (
                ("django.model", "models.py"),
                ("django.serializer", "serializers.py"),
                ("django.view", "views.py"),
                ("django.urls", "urls.py"),
            ):
                files.append({
                    "path": f"backend/{module}/{filename}",
                    "generator": generator,
                    "module": module,
                    "entity": entity["name"],
                    "language": "python",
                    "description": f"{module} {filename}",
                })
            files.append({
                "path": f"frontend/src/pages/{module.capitalize()}Page.jsx",
                "generator": "react.page",
                "module": module,
                "entity": entity["name"],
                "language": "javascript",
                "description": f"{module} screen",
            })
        return files

    # -- code generation ------------------------------------------

    def generate_code(self, system_prompt: str, user_prompt: str, max_tokens=None):
        """
        Returns valid source for whichever file the prompt describes.

        The contract in the prompt already fixes the exact symbol names,
        so this reads them back rather than guessing: a class named
        differently would fail verification for a reason that has
        nothing to do with the machine being tested.
        """

        self.calls += 1
        prompt = f"{system_prompt}\n{user_prompt}"

        return {"success": True, "data": self._code_for(prompt)}

    def _code_for(self, prompt: str) -> str:
        # The prompt states the contract verbatim - "named exactly:
        # `Author`" - so the required names are read from it rather
        # than guessed. A guessed name fails validation for a reason
        # that has nothing to do with the pipeline being tested.
        names = self._required_names(prompt)
        symbol = names[0] if names else ""
        path = self._find(prompt, r"([\w./-]+\.(?:py|jsx|js))")
        lowered = prompt.lower()

        if "react" in lowered or path.endswith((".jsx", ".js")):
            return self._react(path or "Page.jsx")

        if "urls.py" in lowered or "urlpatterns" in lowered:
            return self._urls(prompt, symbol)

        if "testcase" in lowered or "tests.py" in lowered:
            return self._tests(prompt, symbol)

        # A view prompt always mentions its serializer, so the file
        # being generated is decided by its own name first. Checking
        # "serializer" earlier wrote a serializer into views.py.
        if "views.py" in lowered or symbol.endswith("ViewSet"):
            return self._view(prompt, symbol)

        if "serializers.py" in lowered or symbol.endswith("Serializer"):
            return self._serializer(prompt, symbol)

        return self._model(prompt, names)

    @staticmethod
    def _required_names(prompt: str) -> list[str]:
        """Every class the contract requires, in the order it lists them."""
        match = re.search(r"named exactly:\s*(.+)", prompt)
        if not match:
            return []
        return re.findall(r"`([A-Za-z_]\w*)`", match.group(1))

    @staticmethod
    def _find(text: str, pattern: str, default: str = "") -> str:
        match = re.search(pattern, text)
        return match.group(1) if match else default

    def _entity_for(self, prompt: str, hint: str = "") -> dict:
        """
        Which planned entity this file belongs to.

        The contract name decides it. Searching the prompt text alone
        matched whichever entity was mentioned first, and every prompt
        mentions them all - which produced a books/views.py importing
        `author` from its own models file.
        """

        entities = DRY_RUN_PLAN["architecture"]["entities"]

        if hint:
            base = re.sub(r"(Serializer|ViewSet|Tests?)$", "", hint)
            for entity in entities:
                if entity["name"].lower() == base.lower():
                    return entity

        # Fall back to the file path, which names the module.
        path = self._find(prompt, r"([\w./-]+\.(?:py|jsx))")
        for entity in entities:
            if f"/{entity['module']}/" in path or entity["module"] in path:
                return entity

        return entities[0]

    def _model(self, prompt: str, names: list[str]) -> str:
        """
        One class per name the contract requires.

        A module can legitimately own several entities, and generating
        only the first leaves later files importing a name that was
        never written - which is a failure of this stand-in, not of the
        pipeline it exists to test.
        """

        entity = self._entity_for(prompt, names[0] if names else "")
        required = names or [entity["name"]]

        lines = ["from django.db import models", ""]
        for name in required:
            lines.extend(self._model_class(name, entity))

        return "\n".join(lines) + "\n"

    def _model_class(self, name: str, entity: dict) -> list[str]:

        lines = ["", f"class {name}(models.Model):"]

        for field in entity["fields"]:
            kind = field["type"]
            if kind == "integer":
                lines.append(
                    f"    {field['name']} = models.IntegerField(null=True, blank=True)"
                )
            elif kind == "foreignkey":
                related = field.get("related_entity", "author")
                module = next(
                    (
                        e["module"]
                        for e in DRY_RUN_PLAN["architecture"]["entities"]
                        if e["name"] == related
                    ),
                    "authors",
                )
                lines.append(
                    f"    {field['name']} = models.ForeignKey("
                    f'"{module}.{related}", on_delete=models.CASCADE, '
                    f'related_name="{entity["module"]}")'
                )
            else:
                length = field.get("max_length", 200)
                blank = "" if field.get("required") else ", blank=True"
                lines.append(
                    f"    {field['name']} = models.CharField(max_length={length}{blank})"
                )

        lines.extend(
            [
                "    created_at = models.DateTimeField(auto_now_add=True)",
                "",
                "    def __str__(self):",
                f"        return str(self.{entity['fields'][0]['name']})",
                "",
            ]
        )
        return lines

    def _serializer(self, prompt: str, symbol: str) -> str:
        entity = self._entity_for(prompt, symbol)
        name = symbol or f"{entity['name']}Serializer"
        # The serializer's own name fixes the model it wraps, so the
        # import matches whatever the model file was told to define.
        model = name[: -len("Serializer")] if name.endswith("Serializer") else entity["name"]

        return "\n".join(
            [
                "from rest_framework import serializers",
                "",
                f"from .models import {model}",
                "",
                "",
                f"class {name}(serializers.ModelSerializer):",
                "    class Meta:",
                f"        model = {model}",
                '        fields = "__all__"',
                "",
            ]
        )

    def _view(self, prompt: str, symbol: str) -> str:
        entity = self._entity_for(prompt, symbol)
        name = symbol or f"{entity['name']}ViewSet"
        model = name[: -len("ViewSet")] if name.endswith("ViewSet") else entity["name"]

        return "\n".join(
            [
                "from rest_framework import viewsets",
                "",
                f"from .models import {model}",
                f"from .serializers import {model}Serializer",
                "",
                "",
                f"class {name}(viewsets.ModelViewSet):",
                f"    queryset = {model}.objects.all()",
                f"    serializer_class = {model}Serializer",
                "",
            ]
        )

    def _urls(self, prompt: str, symbol: str = "") -> str:
        # urls.py has its own contract naming the view it must register,
        # so it is read from the prompt rather than rebuilt from the
        # entity - the two disagree whenever a module owns more than one.
        # The urls prompt does not use the "named exactly:" phrasing the
        # other files do - it lists the ViewSets it allows and repeats
        # the name in backticks. Match that, and take the module from
        # the prompt's own "Module:" line rather than inferring it.
        view = self._find(prompt, r"`([A-Za-z_]\w*ViewSet)`") or next(
            iter(re.findall(r"\b([A-Za-z_]\w*ViewSet)\b", prompt)), ""
        )
        module = self._find(prompt, r"Module:\s*\n?\s*([\w-]+)")
        entity = self._entity_for(prompt, view or symbol)
        module = module or entity["module"]
        # urls.py imports the view, so take the view name the contract
        # gave that file rather than rebuilding it from the entity.
        model = view or f"{entity['name']}ViewSet"

        return "\n".join(
            [
                "from django.urls import include, path",
                "from rest_framework.routers import DefaultRouter",
                "",
                f"from .views import {model}",
                "",
                "router = DefaultRouter()",
                # The root urls.py already mounts this app at its module
                # path, so registering the module name again would give
                # /api/books/books/.
                f'router.register(r"", {model}, basename="{entity["name"]}")',
                "",
                "urlpatterns = [",
                "    path(\"\", include(router.urls)),",
                "]",
                "",
            ]
        )

    def _tests(self, prompt: str, symbol: str) -> str:
        entity = self._entity_for(prompt, symbol)
        name = symbol or f"{entity['name'].capitalize()}Tests"

        return "\n".join(
            [
                "from django.test import TestCase",
                "",
                f"from .models import {entity['name']}",
                "",
                "",
                f"class {name}(TestCase):",
                "    def test_model_can_be_created_and_read_back(self):",
                f"        record = {entity['name']}.objects.create(",
                f"            {entity['fields'][0]['name']}=\"dry run\",",
                "        )",
                f"        self.assertEqual({entity['name']}.objects.count(), 1)",
                f"        self.assertEqual(record.{entity['fields'][0]['name']}, \"dry run\")",
                "",
            ]
        )

    def _react(self, path: str) -> str:
        component = re.sub(r"\W", "", path.rsplit("/", 1)[-1].split(".")[0]) or "Page"

        return "\n".join(
            [
                'import { useEffect, useState } from "react";',
                "",
                'import client from "../api/client";',
                "",
                f"function {component}() {{",
                "  const [items, setItems] = useState([]);",
                "  const [error, setError] = useState(\"\");",
                "",
                "  useEffect(() => {",
                "    client",
                '      .get("/")',
                "      .then((response) => setItems(response.data.results || response.data))",
                "      .catch(() => setError(\"Could not load data.\"));",
                "  }, []);",
                "",
                "  return (",
                '    <div className="page">',
                f"      <h1>{component}</h1>",
                "      {error && <p>{error}</p>}",
                "      <ul>",
                "        {items.map((item) => (",
                "          <li key={item.id}>{item.id}</li>",
                "        ))}",
                "      </ul>",
                "    </div>",
                "  );",
                "}",
                "",
                f"export default {component};",
                "",
            ]
        )
