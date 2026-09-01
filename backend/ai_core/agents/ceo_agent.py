from __future__ import annotations

from ai_core.models import Project
from ai_core.validators import ProjectValidator

from ai_core.agents.base_agent import BaseAgent
from ai_core.prompts import CEOPrompt
from ai_core.engine import task_budgets


class CEOAgent(BaseAgent):
    """
    CEO Agent.

    Responsible for analyzing the user's idea and producing
    a structured Project model.
    """

    @property
    def name(self) -> str:
        return "CEO Agent"

    def execute(self, state):

        prompt = CEOPrompt()

        result = self.engine.generate_json(
            max_tokens=task_budgets.ceo(),  # CEO output is bounded - don't reserve more
            system_prompt=prompt.system(),
            user_prompt=prompt.build(state.idea),
        )

        if not result["success"]:
            raise RuntimeError(result["error"])

        validation = ProjectValidator().validate(result["data"])

        if not validation["success"]:
            raise RuntimeError(f"Invalid project data: {validation['error']}")

        for note in validation.get("notes", []):
            state.log(f"[CEO] {note}")

        state.project = Project.from_dict(validation["data"])

        state.set_progress(20)

        return state
