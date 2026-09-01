from __future__ import annotations

from ai_core.models import Architecture
from ai_core.validators import ArchitectureValidator

from ai_core.agents.base_agent import BaseAgent
from ai_core.prompts import ArchitecturePrompt
from ai_core.engine import task_budgets


class ArchitectureAgent(BaseAgent):

    @property
    def name(self):
        return "Architecture Agent"

    def execute(self, state):

        prompt = ArchitecturePrompt()

        result = self.engine.generate_json(
            max_tokens=task_budgets.architecture(),  # Architecture output is bounded - don't reserve more
            system_prompt=prompt.system(),
            user_prompt=prompt.build(
                state.project,
                state.plan,
            ),
        )

        if not result["success"]:
            raise RuntimeError(result["error"])

        validation = ArchitectureValidator().validate(result["data"])

        if not validation["success"]:
            # Rather than discarding two successful agent runs, rebuild a
            # minimal architecture from the modules the Planner already
            # produced. A weak model (or a truncated response) failing to
            # design entities is recoverable: the modules ARE the entities,
            # and the user reviews and edits all of this before any code is
            # generated anyway.
            rebuilt = self._architecture_from_plan(state)

            if rebuilt is None:
                raise RuntimeError(f"Invalid architecture data: {validation['error']}")

            state.log(
                "[Architecture] The AI returned an unusable architecture "
                f"({validation['error'].split('.')[0]}). Rebuilt a basic one from "
                "the plan's modules - review and edit it before approving."
            )
            validation = ArchitectureValidator().validate(rebuilt)

            if not validation["success"]:
                raise RuntimeError(f"Invalid architecture data: {validation['error']}")

        for note in validation.get("notes", []):
            state.log(f"[Architecture] {note}")

        state.architecture = Architecture.from_dict(
            validation["data"]
        )

        state.set_progress(70)

        return state

    @staticmethod
    def _architecture_from_plan(state):
        """
        Derives a minimal but valid architecture from the plan's modules,
        so a weak/truncated architecture response doesn't waste the whole
        planning run. Returns None when there is genuinely nothing to
        build from.
        """

        modules = []
        if state.plan and state.plan.modules:
            modules = [m.name for m in state.plan.modules if m.name]
        if not modules and state.project:
            modules = list(state.project.modules or [])

        modules = [m for m in modules if m]
        if not modules:
            return None

        entities = []
        components = []
        apis = []

        for raw in modules:
            slug = "".join(ch for ch in raw.lower().replace(" ", "_") if ch.isalnum() or ch == "_")
            if not slug:
                continue
            entity = "".join(part.capitalize() for part in slug.split("_")).rstrip("s") or slug.capitalize()

            entities.append({
                "name": entity,
                "module": slug,
                "description": f"Core record for the {raw} module.",
                "fields": [
                    {"name": "name", "type": "string", "max_length": 200, "required": True},
                    {"name": "description", "type": "text", "required": False},
                ],
                "business_rules": [],
            })
            components.append({
                "name": slug, "type": "backend",
                "description": f"{raw} module", "layer": "backend",
            })
            apis.append({
                "name": f"list_{slug}", "path": f"/api/{slug}/",
                "method": "GET", "description": f"List {raw} records",
            })

        if not entities:
            return None

        return {
            "layers": [
                {"name": "backend", "description": "Django REST API", "order": 1,
                 "components": [c["name"] for c in components]},
                {"name": "frontend", "description": "React UI", "order": 2, "components": []},
            ],
            "components": components,
            "apis": apis,
            "entities": entities,
            "services": [],
            "relationships": [],
        }
