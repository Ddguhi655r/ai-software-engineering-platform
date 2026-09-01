from ai_agents.agents.base_agent import BaseAgent
from ai_agents.services.history_service import HistoryService
from ai_agents.prompts.project_prompt import build_project_prompt


class ProjectManagerAgent(BaseAgent):

    def __init__(self):
        super().__init__()
        self.name = "ProjectManager"

    def analyze_project(self, project, context):

        # Build AI prompt
        prompt = build_project_prompt(context)

        # Generate AI response
        print("\n================ PROMPT ================\n")
        print(prompt)
        print("\n========================================\n")

        result = self.generate(prompt)
        print(result)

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