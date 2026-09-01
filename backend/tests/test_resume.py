from unittest.mock import patch

from django.test import TestCase, override_settings

from ai_core.db import GenerationSession, SessionStatus


@override_settings(ALLOWED_HOSTS=["testserver", "*"])
class ResumeTests(TestCase):
    """
    A quota that expired on the fiftieth file used to discard the other
    forty-nine and pay for them again on the next attempt.
    """

    def test_only_an_interrupted_run_can_be_resumed(self):
        session = GenerationSession.objects.create(
            idea="x", status=SessionStatus.COMPLETED, file_map=[{"path": "a"}]
        )
        response = self.client.post(f"/api/ai/sessions/{session.pk}/resume/")

        self.assertEqual(response.status_code, 409)
        self.assertIn("interrupted", response.json()["message"])

    def test_a_session_with_no_plan_is_refused(self):
        session = GenerationSession.objects.create(
            idea="x", status=SessionStatus.FAILED, file_map=[]
        )
        response = self.client.post(f"/api/ai/sessions/{session.pk}/resume/")

        self.assertEqual(response.status_code, 409)
        self.assertIn("no plan", response.json()["message"])

    def test_resuming_reports_and_reuses_the_saved_files(self):
        saved = [
            {
                "path": "backend/authors/models.py",
                "generator": "django.model",
                "module": "authors",
                "language": "python",
                "description": "",
                "entity": "author",
                "content": "from django.db import models\n",
            }
        ]
        session = GenerationSession.objects.create(
            idea="x",
            status=SessionStatus.FAILED,
            file_map=[{"path": "backend/authors/models.py",
                       "generator": "django.model", "module": "authors",
                       "language": "python", "description": "", "entity": "author"}],
            generated_files=saved,
        )

        captured = {}

        def fake_generate(self, state):
            captured["restored"] = [f.path for f in (state.generated_files or [])]
            state.success = True
            return state

        with patch(
            "ai_core.orchestrator.AIOrchestrator.generate_from_state", fake_generate
        ):
            response = self.client.post(f"/api/ai/sessions/{session.pk}/resume/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["reused_files"], 1)
        self.assertEqual(captured["restored"], ["backend/authors/models.py"])
        print("\n  restored into the run:", captured["restored"])

    def test_progress_is_visible_before_deciding_to_resume(self):
        session = GenerationSession.objects.create(
            idea="x",
            status=SessionStatus.FAILED,
            generated_files=[{"path": "a", "generator": "g", "module": "m",
                              "language": "python", "description": "",
                              "entity": "", "content": "x"}],
        )
        payload = self.client.get(f"/api/ai/sessions/{session.pk}/").json()["session"]

        self.assertEqual(payload["generated_count"], 1)
        print("  generated_count exposed:", payload["generated_count"])


class PartitionSkipsCompletedFilesTests(TestCase):
    def test_a_completed_file_is_not_generated_again(self):
        """
        Generation is not deterministic, so regenerating a finished file
        could also return a different implementation than the one other
        files were already written against.
        """
        from ai_core.codegen.code_generator import CodeGenerator
        from ai_core.models.file_model import FileModel
        from ai_core.models.workspace_state import WorkspaceState

        done = FileModel(
            path="backend/a/models.py", generator="django.model", module="a",
            language="python", description="", content="already here",
        )
        pending = FileModel(
            path="backend/b/models.py", generator="django.model", module="b",
            language="python", description="",
        )

        state = WorkspaceState(idea="x")
        state.file_map = [done, pending]
        state.generated_files = [done]

        generatable, skipped = CodeGenerator._partition(state)

        self.assertEqual([f.path for f in generatable], ["backend/b/models.py"])
        self.assertIn("backend/a/models.py", [f.path for f in skipped])
        print("  regenerated:", [f.path for f in generatable])
