from ai_agents.agents.base_agent import BaseAgent
from ai_agents.prompts.risk_prompt import build_risk_prompt
from ai_agents.services.history_service import HistoryService


class RiskAgent(BaseAgent):

    def __init__(self):
        super().__init__()
        self.name = "Risk"

    def analyze_risks(self, project, context):
        """
        Analyze project risks using AI.
        """

        # Generate prompt
        prompt = build_risk_prompt(context)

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