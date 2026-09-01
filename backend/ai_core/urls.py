from django.urls import path

from .views import (
    plan_project,
    session_detail,
    approve_session,
    reject_session,
    create_project,
    ask_assistant,
    download_project,
    run_project,
    stop_project,
    project_status,
    brand_templates,
    dry_run_check,
    extend_session,
    resume_session,
    inspect_data,
    delete_brand_template,
    list_sessions,
    delete_session,
    cancel_session,
)

urlpatterns = [
    # Generation history
    path("dry-run/", dry_run_check, name="dry-run"),
    path(
        "sessions/<int:session_id>/extend/",
        extend_session,
        name="extend-session",
    ),
    path(
        "sessions/<int:session_id>/resume/",
        resume_session,
        name="resume-session",
    ),
    path("inspect-data/", inspect_data, name="inspect-data"),
    path("brand-templates/", brand_templates, name="brand-templates"),
    path(
        "brand-templates/<int:template_id>/delete/",
        delete_brand_template,
        name="delete-brand-template",
    ),
    path("sessions/", list_sessions, name="list-sessions"),
    path("sessions/<int:session_id>/delete/", delete_session, name="delete-session"),

    # Human-in-the-loop flow
    path("plan/", plan_project, name="plan-project"),
    path("sessions/<int:session_id>/", session_detail, name="session-detail"),
    path("sessions/<int:session_id>/approve/", approve_session, name="approve-session"),
    path("sessions/<int:session_id>/reject/", reject_session, name="reject-session"),
    path("sessions/<int:session_id>/cancel/", cancel_session, name="cancel-session"),

    # Single-shot flow (no review pause)
    path("create-project/", create_project, name="create-project"),

    # RAG assistant
    path("assistant/", ask_assistant, name="ask-assistant"),

    # Download
    path("download/<str:workspace_id>/", download_project, name="download-project"),

    # Run the generated project locally
    path("run/<str:workspace_id>/", run_project, name="run-project"),
    path("run/<str:workspace_id>/stop/", stop_project, name="stop-project"),
    path("run/<str:workspace_id>/status/", project_status, name="project-status"),
]
