from django.utils import timezone


class ContextService:

    @staticmethod
    def build(project):

        # ----------------------------------------
        # Fetch Data
        # ----------------------------------------

        tasks = list(
            project.tasks.values(
                "id",
                "project",
                "title",
                "description",
                "assigned_to",
                "status",
                "priority",
                "deadline",
            )
        )

        risks = list(
            project.risks.values(
                "id",
                "project",
                "title",
                "description",
                "risk_level",
                "solution",
            )
        )

        meetings = list(
            project.meetings.values(
                "id",
                "project",
                "title",
                "meeting_date",
                "notes",
            )
        )

        milestones = list(
            project.milestones.values(
                "id",
                "project",
                "title",
                "description",
                "deadline",
                "completed",
            )
        )

        reports = list(
            project.reports.values(
                "id",
                "project",
                "title",
                "content",
                "created_at",
            )
        )

        today = timezone.now().date()

        # ----------------------------------------
        # Task Statistics
        # ----------------------------------------

        total_tasks = len(tasks)

        completed_tasks = sum(
            1 for task in tasks
            if task["status"] == "Completed"
        )

        in_progress_tasks = sum(
            1 for task in tasks
            if task["status"] == "In Progress"
        )

        todo_tasks = sum(
            1 for task in tasks
            if task["status"] == "To Do"
        )

        remaining_tasks = total_tasks - completed_tasks

        progress = 0

        if total_tasks > 0:
            progress = round(
                (completed_tasks / total_tasks) * 100
            )

        # ----------------------------------------
        # Priority Statistics
        # ----------------------------------------

        high_priority_tasks = [
            task for task in tasks
            if task["priority"] == "High"
        ]

        medium_priority_tasks = [
            task for task in tasks
            if task["priority"] == "Medium"
        ]

        low_priority_tasks = [
            task for task in tasks
            if task["priority"] == "Low"
        ]

        # ----------------------------------------
        # Overdue Tasks
        # ----------------------------------------

        overdue_tasks = []

        for task in tasks:

            deadline = task["deadline"]

            if (
                deadline
                and task["status"] != "Completed"
                and deadline < today
            ):
                overdue_tasks.append(task)

        overdue_tasks_count = len(overdue_tasks)

        # ----------------------------------------
        # Risk Statistics
        # ----------------------------------------

        high_risk_count = sum(
            1 for risk in risks
            if risk["risk_level"] == "High"
        )

        medium_risk_count = sum(
            1 for risk in risks
            if risk["risk_level"] == "Medium"
        )

        low_risk_count = sum(
            1 for risk in risks
            if risk["risk_level"] == "Low"
        )

        # ----------------------------------------
        # Milestones
        # ----------------------------------------

        total_milestones = len(milestones)

        completed_milestones = sum(
            1
            for milestone in milestones
            if milestone["completed"]
        )

        milestone_completion_rate = 0

        if total_milestones > 0:
            milestone_completion_rate = round(
                (
                    completed_milestones
                    / total_milestones
                ) * 100
            )

        # ----------------------------------------
        # Health Score
        # ----------------------------------------

        health_score = progress

        health_score -= high_risk_count * 10
        health_score -= medium_risk_count * 5
        health_score -= low_risk_count * 2

        health_score -= overdue_tasks_count * 3

        if health_score < 0:
            health_score = 0

        if health_score > 100:
            health_score = 100

        # ----------------------------------------
        # Context
        # ----------------------------------------

        return {

            "project": {
                "name": project.name,
                "description": project.description,
                "status": project.status,
            },

            "statistics": {

                "total_tasks": total_tasks,
                "completed_tasks": completed_tasks,
                "remaining_tasks": remaining_tasks,
                "in_progress_tasks": in_progress_tasks,
                "todo_tasks": todo_tasks,

                "progress": progress,

                "total_risks": len(risks),
                "total_meetings": len(meetings),
                "total_milestones": total_milestones,
                "total_reports": len(reports),

                "high_priority_tasks": len(high_priority_tasks),
                "medium_priority_tasks": len(medium_priority_tasks),
                "low_priority_tasks": len(low_priority_tasks),

                "overdue_tasks": overdue_tasks_count,
            },

            "health": {

                "health_score": health_score,
                "completion_rate": progress,

                "high_risk_count": high_risk_count,
                "medium_risk_count": medium_risk_count,
                "low_risk_count": low_risk_count,

                "completed_milestones": completed_milestones,
                "milestone_completion_rate": milestone_completion_rate,
            },

            "tasks": tasks,

            "risks": risks,

            "meetings": meetings,

            "milestones": milestones,

            "reports": reports,

            "overdue_tasks": overdue_tasks,

            "high_priority_tasks": high_priority_tasks,

            "medium_priority_tasks": medium_priority_tasks,

            "low_priority_tasks": low_priority_tasks,
        }