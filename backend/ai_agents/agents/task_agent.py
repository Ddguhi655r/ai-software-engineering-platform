from ai_agents.agents.base_agent import BaseAgent
from ai_agents.prompts.task_prompt import build_task_prompt
from ai_agents.services.history_service import HistoryService


class TaskAgent(BaseAgent):

    def __init__(self):
        super().__init__()
        self.name = "Task"

    def generate_tasks(self, project, context):
        """
        Generate AI task recommendations for the project.
        """

        # Generate prompt
        prompt = build_task_prompt(context)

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