from __future__ import annotations

from ai_core.models import Plan
from ai_core.validators import PlanValidator

from ai_core.agents.base_agent import BaseAgent
from ai_core.prompts import PlannerPrompt
from ai_core.engine import task_budgets


class PlannerAgent(BaseAgent):

    @property
    def name(self) -> str:
        return "Planner Agent"

    def execute(self, state):

        prompt = PlannerPrompt()

        result = self.engine.generate_json(
            max_tokens=task_budgets.planner(),  # Planner output is bounded - don't reserve more
            system_prompt=prompt.system(),
            user_prompt=prompt.build(state.project),
        )

        if not result["success"]:
            raise RuntimeError(result["error"])

        validation = PlanValidator().validate(result["data"])

        if not validation["success"]:
            raise RuntimeError(f"Invalid plan data: {validation['error']}")

        for note in validation.get("notes", []):
            state.log(f"[Planner] {note}")

        state.plan = Plan.from_dict(validation["data"])

        state.set_progress(50)

        return state
