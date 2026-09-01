from django.urls import path

from . import views

urlpatterns = [
    path("", views.create_project, name="interactive-create-project"),
    path("<int:project_id>/", views.get_project, name="interactive-get-project"),
    path("<int:project_id>/agents/", views.agent_history, name="interactive-agent-history"),
    path(
        "<int:project_id>/agents/<str:agent_name>/regenerate/",
        views.regenerate_agent,
        name="interactive-regenerate-agent",
    ),
    path(
        "<int:project_id>/agents/<str:agent_name>/edit/",
        views.edit_agent,
        name="interactive-edit-agent",
    ),
    path(
        "<int:project_id>/agents/<str:agent_name>/accept/",
        views.accept_agent,
        name="interactive-accept-agent",
    ),
    path(
        "<int:project_id>/generate/",
        views.generate_project,
        name="interactive-generate-project",
    ),
]
