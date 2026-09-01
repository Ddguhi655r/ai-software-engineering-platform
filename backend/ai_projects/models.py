from __future__ import annotations

from django.db import models


# Note: this app deliberately does NOT reuse the name "Project" - that
# name is already used by ai_core.models.Project, a plain dataclass
# representing one stage's output within a single request. ProjectRecord
# here is the real, persistent database row that survives across many
# separate requests, which is the whole point of this app.

AGENT_SEQUENCE = ["ceo", "planner", "architecture", "filemap"]

AGENT_LABELS = {
    "ceo": "CEO Agent",
    "planner": "Planner Agent",
    "architecture": "Architecture Agent",
    "filemap": "File Map Agent",
}


class ProjectRecord(models.Model):
    """
    A persisted, resumable project. Each stage's *accepted* output is
    stored here; AgentRun (below) stores every individual attempt
    (including ones the user rejected via Regenerate).
    """

    idea = models.TextField()

    # "ceo_pending" | "ceo_review" | "ceo_failed" | "planner_pending" | ...
    # | "ready_to_generate" | "generating" | "verifying" | "completed" | "generation_failed"
    status = models.CharField(max_length=40, default="ceo_pending")

    project_data = models.JSONField(null=True, blank=True)
    plan_data = models.JSONField(null=True, blank=True)
    architecture_data = models.JSONField(null=True, blank=True)
    file_map_data = models.JSONField(null=True, blank=True)

    workspace_id = models.CharField(max_length=255, blank=True, default="")
    verified = models.BooleanField(default=False)
    quality_score = models.FloatField(null=True, blank=True)
    verification_report = models.JSONField(null=True, blank=True)
    verification_log = models.JSONField(null=True, blank=True)
    generated_files_data = models.JSONField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return f"ProjectRecord #{self.pk} ({self.status})"


class AgentRun(models.Model):
    """
    One execution attempt of one agent for one project. Regenerating an
    agent creates a NEW row rather than overwriting the old one, so the
    full history (item 4 of the request: start/end time, duration,
    status, per-attempt output) is preserved for the Agent History page.
    """

    project = models.ForeignKey(ProjectRecord, related_name="agent_runs", on_delete=models.CASCADE)
    agent_name = models.CharField(max_length=30)

    STATUS_CHOICES = [
        ("running", "Running"),
        ("completed", "Completed"),
        ("failed", "Failed"),
    ]
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="running")

    output_data = models.JSONField(null=True, blank=True)
    error_message = models.TextField(blank=True, default="")

    is_accepted = models.BooleanField(default=False)
    is_edited = models.BooleanField(default=False)

    started_at = models.DateTimeField(auto_now_add=True)
    completed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["-started_at"]

    def __str__(self) -> str:
        return f"{self.agent_name} run #{self.pk} ({self.status})"

    @property
    def duration_seconds(self) -> float | None:
        if self.completed_at:
            return (self.completed_at - self.started_at).total_seconds()
        return None
