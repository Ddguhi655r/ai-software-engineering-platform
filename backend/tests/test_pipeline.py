"""
End-to-end tests for the generation pipeline.

These exercise the real orchestrator, generators, scaffolder and
validators with a stubbed AI provider, so they verify the wiring
between components rather than any single unit. The AI is the only
thing mocked - everything else runs for real.
"""

import json
from unittest.mock import patch

from django.test import TestCase
from rest_framework.test import APIRequestFactory

from ai_core.engine.ai_engine import AIEngine
from ai_core.db import GenerationSession, SessionStatus
from ai_core.views import plan_project, session_detail, approve_session

CEO = {
    "project_name": "TestApp", "description": "A test app",
    "project_type": "web application", "backend": "Django",
    "frontend": "React", "database": "SQLite", "modules": ["items"],
}
PLAN = {
    "modules": [{"name": "Items", "description": "Item management"}],
    "milestones": [{"title": "MVP", "tasks": [{"title": "Setup", "priority": "High"}]}],
    "tasks": [],
}
ARCH = {
    "layers": [], "components": [{"name": "items", "type": "backend"}],
    "apis": [{"name": "list", "path": "/api/items/", "method": "GET"}],
    "entities": [{
        "name": "Item", "module": "items",
        "fields": [{"name": "title", "type": "string", "max_length": 200, "required": True}],
    }],
}
FILE_MAP = [
    {"path": f"backend/items/{name}", "generator": generator, "module": "items",
     "entity": "Item", "language": "python", "description": "d"}
    for name, generator in [
        ("models.py", "django.model"), ("serializers.py", "django.serializer"),
        ("views.py", "django.view"), ("urls.py", "django.urls"),
    ]
]

MODEL = '''from django.db import models


class Item(models.Model):
    title = models.CharField(max_length=200, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.title

    class Meta:
        ordering = ["-created_at"]
        verbose_name = "Item"
        verbose_name_plural = "Items"
'''
SERIALIZER = '''from rest_framework import serializers

from .models import Item


class ItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = Item
        fields = ["id", "title"]
        read_only_fields = ["id"]
'''
VIEW = '''from rest_framework.viewsets import ModelViewSet

from .models import Item
from .serializers import ItemSerializer


class ItemViewSet(ModelViewSet):
    queryset = Item.objects.all()
    serializer_class = ItemSerializer
'''
URLS = '''from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .views import ItemViewSet

router = DefaultRouter()
router.register("items", ItemViewSet)

urlpatterns = [path("", include(router.urls))]
'''


def stub_ai(self, system_prompt, user_prompt, max_tokens=None):
    """A well-behaved AI: valid JSON, contract-compliant code."""
    combined = system_prompt + user_prompt

    if "CEO of a software company" in combined:
        return {"success": True, "data": json.dumps(CEO)}
    if "Software Project Manager" in combined:
        return {"success": True, "data": json.dumps(PLAN)}
    if "Senior Software Architect" in combined:
        return {"success": True, "data": json.dumps(ARCH)}
    if "expert Software Architect" in combined:
        return {"success": True, "data": json.dumps(FILE_MAP)}
    if "code reviewer performing a final quality pass" in combined:
        # Return the file unchanged - the reviewer must accept that.
        body = user_prompt.split("Current content of ")[1]
        return {"success": True, "data": body.split(":\n", 1)[1].split("\n\nReview it")[0]}
    if "Django Software Engineer" in combined:
        return {"success": True, "data": MODEL}
    if "REST Framework Engineer" in combined:
        return {"success": True, "data": SERIALIZER}
    if "REST Engineer" in combined:
        return {"success": True, "data": VIEW}
    if "Django Expert" in combined:
        return {"success": True, "data": URLS}
    return {"success": True, "data": "# noop\n"}


class PlanningPhaseTests(TestCase):
    """Planning must stop for review without generating any code."""

    def setUp(self):
        self.factory = APIRequestFactory()

    def test_planning_pauses_for_review(self):
        with patch.object(AIEngine, "chat", stub_ai):
            response = plan_project(self.factory.post(
                "/api/ai/plan/", {"idea": "test app"}, format="json"
            ))

        self.assertEqual(response.status_code, 200)
        session = response.data["session"]
        self.assertEqual(session["status"], SessionStatus.AWAITING_APPROVAL)
        self.assertEqual(
            session["workspace_id"], "",
            "Nothing should be generated during the planning phase.",
        )

    def test_empty_idea_is_rejected(self):
        response = plan_project(self.factory.post(
            "/api/ai/plan/", {"idea": "   "}, format="json"
        ))
        self.assertEqual(response.status_code, 400)

    def test_user_edits_are_persisted(self):
        with patch.object(AIEngine, "chat", stub_ai):
            planned = plan_project(self.factory.post(
                "/api/ai/plan/", {"idea": "test app"}, format="json"
            ))

        session_id = planned.data["session"]["id"]
        edited = planned.data["session"]["file_map"]
        for entry in edited:
            entry["entity"] = "Renamed"

        response = session_detail(
            self.factory.patch(
                f"/api/ai/sessions/{session_id}/", {"file_map": edited}, format="json"
            ),
            session_id,
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["session"]["file_map"][0]["entity"], "Renamed")

    def test_completed_session_cannot_be_edited(self):
        session = GenerationSession.objects.create(
            idea="x", status=SessionStatus.COMPLETED
        )
        response = session_detail(
            self.factory.patch(
                f"/api/ai/sessions/{session.pk}/", {"project": {}}, format="json"
            ),
            session.pk,
        )
        self.assertEqual(response.status_code, 409)


class ApprovalGuardTests(TestCase):
    """Approval is only valid from the awaiting-approval state."""

    def test_cannot_approve_a_session_that_is_not_awaiting_approval(self):
        session = GenerationSession.objects.create(
            idea="x", status=SessionStatus.COMPLETED
        )
        response = approve_session(
            APIRequestFactory().post(f"/api/ai/sessions/{session.pk}/approve/"),
            session.pk,
        )
        self.assertEqual(response.status_code, 409)
