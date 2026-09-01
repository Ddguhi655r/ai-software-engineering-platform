from ai_agents.agents.base_agent import BaseAgent
from ai_agents.prompts.planning_prompt import build_planning_prompt
from ai_agents.services.history_service import HistoryService


class PlanningAgent(BaseAgent):

    def __init__(self):
        super().__init__()
        self.name = "Planning"

    def create_plan(self, project, context):
        """
        Generate a professional project plan using AI.
        """

        # Generate prompt
        prompt = build_planning_prompt(context)

        # AI response
        result = self.generate(prompt)

        # Save history
        HistoryService.save(
            project=project,
            agent=self.name,
            prompt=prompt,
            result=result,
        )

        return {
            "agent": self.name,
            "project": project.name,
            "context": context["statistics"],
            **result,
        }