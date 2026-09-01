from __future__ import annotations

from django.shortcuts import get_object_or_404
from rest_framework.decorators import api_view
from rest_framework.response import Response

from .models import ProjectRecord, AgentRun, AGENT_SEQUENCE, AGENT_LABELS
from .orchestrator import InteractiveOrchestrator


def _serialize_run(run: AgentRun) -> dict:
    return {
        "id": run.id,
        "agent_name": run.agent_name,
        "agent_label": AGENT_LABELS.get(run.agent_name, run.agent_name),
        "status": run.status,
        "output_data": run.output_data,
        "error_message": run.error_message,
        "is_accepted": run.is_accepted,
        "is_edited": run.is_edited,
        "started_at": run.started_at.isoformat(),
        "completed_at": run.completed_at.isoformat() if run.completed_at else None,
        "duration_seconds": run.duration_seconds,
    }


def _serialize_project(project: ProjectRecord) -> dict:

    latest_runs = {}
    for agent_name in AGENT_SEQUENCE:
        run = project.agent_runs.filter(agent_name=agent_name).order_by("-started_at").first()
        if run:
            latest_runs[agent_name] = _serialize_run(run)

    return {
        "id": project.id,
        "idea": project.idea,
        "status": project.status,
        "project_data": project.project_data,
        "plan_data": project.plan_data,
        "architecture_data": project.architecture_data,
        "file_map_data": project.file_map_data,
        "latest_runs": latest_runs,
        "workspace_id": project.workspace_id,
        "verified": project.verified,
        "quality_score": project.quality_score,
        "verification_report": project.verification_report,
        "verification_log": project.verification_log,
        "verification_log": project.verification_log,
        "generated_files_data": project.generated_files_data,
    }


@api_view(["POST"])
def create_project(request):

    idea = request.data.get("idea", "").strip()
    if not idea:
        return Response({"success": False, "message": "Project idea is required."}, status=400)

    project = InteractiveOrchestrator().start_project(idea)
    return Response({"success": True, "project": _serialize_project(project)})


@api_view(["GET"])
def get_project(request, project_id: int):
    project = get_object_or_404(ProjectRecord, id=project_id)
    return Response({"success": True, "project": _serialize_project(project)})


@api_view(["GET"])
def agent_history(request, project_id: int):
    project = get_object_or_404(ProjectRecord, id=project_id)
    runs = project.agent_runs.order_by("started_at")
    return Response({"success": True, "runs": [_serialize_run(r) for r in runs]})


@api_view(["POST"])
def regenerate_agent(request, project_id: int, agent_name: str):

    if agent_name not in AGENT_SEQUENCE:
        return Response({"success": False, "message": f"Unknown agent '{agent_name}'."}, status=404)

    project = get_object_or_404(ProjectRecord, id=project_id)
    InteractiveOrchestrator().regenerate_agent(project, agent_name)
    project.refresh_from_db()
    return Response({"success": True, "project": _serialize_project(project)})


@api_view(["PATCH"])
def edit_agent(request, project_id: int, agent_name: str):

    if agent_name not in AGENT_SEQUENCE:
        return Response({"success": False, "message": f"Unknown agent '{agent_name}'."}, status=404)

    output_data = request.data.get("output_data")
    if output_data is None:
        return Response({"success": False, "message": "output_data is required."}, status=400)

    project = get_object_or_404(ProjectRecord, id=project_id)

    was_already_accepted = project.agent_runs.filter(
        agent_name=agent_name, is_accepted=True
    ).exists()

    orchestrator = InteractiveOrchestrator()

    if was_already_accepted:
        # Editing a stage that was already accepted (and downstream
        # stages may already exist) - everything after it must be
        # invalidated and re-run, per the interactive-editing requirement.
        orchestrator.edit_and_rerun_from(project, agent_name, output_data)
    else:
        orchestrator.edit_agent_output(project, agent_name, output_data)

    project.refresh_from_db()
    return Response({"success": True, "project": _serialize_project(project)})


@api_view(["POST"])
def accept_agent(request, project_id: int, agent_name: str):

    if agent_name not in AGENT_SEQUENCE:
        return Response({"success": False, "message": f"Unknown agent '{agent_name}'."}, status=404)

    project = get_object_or_404(ProjectRecord, id=project_id)

    try:
        InteractiveOrchestrator().accept_agent(project, agent_name)
    except ValueError as ex:
        return Response({"success": False, "message": str(ex)}, status=400)

    project.refresh_from_db()
    return Response({"success": True, "project": _serialize_project(project)})


@api_view(["POST"])
def generate_project(request, project_id: int):

    project = get_object_or_404(ProjectRecord, id=project_id)

    if project.status != "ready_to_generate":
        return Response(
            {
                "success": False,
                "message": (
                    f"Project is not ready to generate (status: "
                    f"'{project.status}'). The File Map must be accepted first."
                ),
            },
            status=400,
        )

    InteractiveOrchestrator().generate_project(project)
    project.refresh_from_db()
    return Response({"success": True, "project": _serialize_project(project)})
