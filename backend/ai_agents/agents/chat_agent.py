from ai_agents.agents.base_agent import BaseAgent
from ai_agents.prompts.chat_prompt import build_chat_prompt
from ai_agents.services.history_service import HistoryService


class ChatAgent(BaseAgent):

    def __init__(self):
        super().__init__()
        self.name = "Chat"

    def ask(self, project, context, message):
        """
        Answer user questions about the project using AI.
        """

        # Generate prompt
        prompt = build_chat_prompt(context, message)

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