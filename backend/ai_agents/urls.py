from django.urls import path

from .views import (
    project_analysis,
    project_plan,
    task_suggestion,
    risk_analysis,
    report_generation,
    meeting_summary,
    full_analysis,
    analyze_full_project,
    chat_with_ai,
)

urlpatterns = [
    path("analyze/<int:project_id>/", project_analysis),
    path("plan/<int:project_id>/", project_plan),
    path("tasks/<int:project_id>/", task_suggestion),
    path("risks/<int:project_id>/", risk_analysis),
    path("report/<int:project_id>/", report_generation),
    path("meeting/<int:project_id>/", meeting_summary),
    path("dashboard/<int:project_id>/", full_analysis),
    path("full-analysis/<int:project_id>/", analyze_full_project),
    path("chat/<int:project_id>/", chat_with_ai),
]