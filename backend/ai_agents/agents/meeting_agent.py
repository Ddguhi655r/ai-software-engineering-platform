from ai_agents.agents.base_agent import BaseAgent
from ai_agents.prompts.meeting_prompt import build_meeting_prompt
from ai_agents.services.history_service import HistoryService


class MeetingAgent(BaseAgent):

    def __init__(self):
        super().__init__()
        self.name = "Meeting"

    def create_meeting(self, project, context):
        """
        Generate AI meeting analysis and recommendations.
        """

        # Generate prompt
        prompt = build_meeting_prompt(context)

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