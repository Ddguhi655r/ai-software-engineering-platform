import json

from django.http import JsonResponse

from projects.models import Project

from .services.dashboard_service import DashboardService

from .agents import (
    ProjectManagerAgent,
    PlanningAgent,
    TaskAgent,
    RiskAgent,
    ReportAgent,
    MeetingAgent,
)

from .agents.chat_agent import ChatAgent
from .agents.orchestrator import AIOrchestrator


def project_analysis(request, project_id):
    project = Project.objects.get(id=project_id)
    agent = ProjectManagerAgent()
    return JsonResponse(agent.analyze_project(project))


def project_plan(request, project_id):
    project = Project.objects.get(id=project_id)
    agent = PlanningAgent()
    return JsonResponse(agent.create_plan(project))


def task_suggestion(request, project_id):
    project = Project.objects.get(id=project_id)
    agent = TaskAgent()
    return JsonResponse(agent.generate_tasks(project))


def risk_analysis(request, project_id):
    project = Project.objects.get(id=project_id)
    agent = RiskAgent()
    return JsonResponse(agent.analyze_risks(project))


def report_generation(request, project_id):
    project = Project.objects.get(id=project_id)
    agent = ReportAgent()
    return JsonResponse(agent.generate_report(project))


def meeting_summary(request, project_id):
    project = Project.objects.get(id=project_id)
    agent = MeetingAgent()
    return JsonResponse(agent.create_meeting(project))


def full_analysis(request, project_id):
    try:
        service = DashboardService(project_id)
        data = service.get_context()

        return JsonResponse(data)

    except Exception as e:
        return JsonResponse(
            {
                "success": False,
                "error": str(e),
            },
            status=500,
        )


def analyze_full_project(request, project_id):
    try:
        project = Project.objects.get(id=project_id)

        orchestrator = AIOrchestrator()

        result = orchestrator.analyze(project)

        print("\n" + "=" * 100)
        print("FULL AI ANALYSIS RESPONSE")
        print("=" * 100)
        print(json.dumps(result, indent=4, default=str))
        print("=" * 100 + "\n")

        return JsonResponse(result)

    except Exception as e:
        print("\n" + "=" * 100)
        print("FULL AI ANALYSIS ERROR")
        print("=" * 100)
        print(str(e))
        print("=" * 100 + "\n")

        return JsonResponse(
            {
                "success": False,
                "error": str(e),
            },
            status=500,
        )


def chat_with_ai(request, project_id):
    project = Project.objects.get(id=project_id)

    message = request.GET.get(
        "message",
        "Give me a summary of this project."
    )

    agent = ChatAgent()

    return JsonResponse(
        agent.ask(
            project,
            message,
        )
    )