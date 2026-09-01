from ai_agents.agents.base_agent import BaseAgent
from ai_agents.prompts.report_prompt import build_report_prompt
from ai_agents.services.history_service import HistoryService


class ReportAgent(BaseAgent):

    def __init__(self):
        super().__init__()
        self.name = "Report"

    def generate_report(self, project, context):
        """
        Generate a professional AI project report.
        """

        # Generate prompt
        prompt = build_report_prompt(context)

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