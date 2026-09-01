"""
Django ORM models for the platform itself (NOT for generated projects).

These live in ai_core.db (rather than ai_core.models) because
ai_core.models is the package of plain dataclasses that flow between
the agents. Keeping ORM models in a separate package avoids the
name collision that previously made the old ai_core/models.py
permanently unreachable and unmigrated.
"""

from __future__ import annotations

from django.db import models


class SessionStatus(models.TextChoices):
    PLANNING = "planning", "Planning"
    AWAITING_APPROVAL = "awaiting_approval", "Awaiting Approval"
    GENERATING = "generating", "Generating"
    COMPLETED = "completed", "Completed"
    FAILED = "failed", "Failed"


class GenerationSession(models.Model):
    """
    Persists one project-generation run across the human-in-the-loop
    pause. The planning phase (CEO -> Planner -> Architecture ->
    FileMap) writes its result here and stops; a later, separate HTTP
    request resumes code generation only after the user approves.

    Storing this in the database (rather than in-memory) is what makes
    the pause survive server restarts and multiple browser tabs.
    """

    idea = models.TextField()
    status = models.CharField(
        max_length=32, choices=SessionStatus.choices, default=SessionStatus.PLANNING,
    )

    # Planning output (the dataclasses' to_dict() forms), which the user
    # is allowed to edit before approving.
    project = models.JSONField(null=True, blank=True)
    plan = models.JSONField(null=True, blank=True)
    architecture = models.JSONField(null=True, blank=True)
    file_map = models.JSONField(default=list, blank=True)

    # Theme preset and the client's own name, logo and contact details.
    # Kept beside the plan because it is reviewed and edited in the same
    # step, and because delivering the same system to two customers
    # differs only by what is stored here.
    branding = models.JSONField(default=dict, blank=True)

    # Files already generated, kept so an interrupted run can pick up
    # where it stopped. Generation is the expensive half - a quota that
    # runs out on the fiftieth file used to discard the other forty-nine
    # and charge for them again on the next attempt.
    generated_files = models.JSONField(default=list, blank=True)

    # Live progress, written while generation runs so the browser can
    # poll it. Generation is one request that takes minutes; without
    # this the user watches a silent spinner, assumes it has hung, and
    # closes the tab - which is the most common way a run is lost.
    progress = models.IntegerField(default=0)
    progress_message = models.CharField(max_length=200, blank=True)

    # Post-generation results.
    workspace_id = models.CharField(max_length=200, blank=True)
    verified = models.BooleanField(default=False)
    quality_score = models.FloatField(default=0.0)
    verification_report = models.JSONField(null=True, blank=True)
    logs = models.JSONField(default=list, blank=True)
    error = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Generation Session"
        verbose_name_plural = "Generation Sessions"

    def __str__(self) -> str:
        return f"Session {self.pk}: {self.idea[:50]} ({self.status})"

    @property
    def is_awaiting_approval(self) -> bool:
        return self.status == SessionStatus.AWAITING_APPROVAL


class KnowledgeDocument(models.Model):
    """
    A chunk of platform documentation, used by the RAG assistant to
    answer questions about how to use this platform. Content is seeded
    from ai_core.rag.knowledge_base (version-controlled text), not
    user-uploaded, so it is trusted content.
    """

    title = models.CharField(max_length=200)
    section = models.CharField(max_length=100, blank=True)
    content = models.TextField()
    keywords = models.JSONField(default=list, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["title"]
        verbose_name = "Knowledge Document"
        verbose_name_plural = "Knowledge Documents"

    def __str__(self) -> str:
        return self.title


class BrandTemplate(models.Model):
    """
    A saved client identity, reusable across that client's projects.

    Branding is entered per session, which is right the first time and
    wasteful every time after: a workshop building three systems for the
    same client would retype the same name, logo and phone number three
    times, and any typo produces a delivery that disagrees with the
    other two. Saving it once makes the client the unit rather than the
    project.

    The payload is stored already sanitised by
    ai_core.branding.presets.normalise, so applying a template is a copy
    rather than a second round of validation.
    """

    name = models.CharField(max_length=80, unique=True)
    branding = models.JSONField(default=dict)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["name"]
        verbose_name = "Brand Template"
        verbose_name_plural = "Brand Templates"

    def __str__(self) -> str:
        return self.name
