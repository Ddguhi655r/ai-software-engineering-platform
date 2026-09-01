from ai_agents.models import AIAnalysis


class HistoryService:

    @staticmethod
    def save(
        project,
        agent,
        prompt,
        result,
    ):
        """
        Save AI analysis into database.
        """

        AIAnalysis.objects.create(
            project=project,
            agent=agent,
            prompt=prompt,
            response=result.get("response", {}),
            execution_time=result.get("execution_time", 0),
            success=result.get("success", False),
        )