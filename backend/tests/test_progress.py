from django.test import TransactionTestCase, override_settings

from ai_core.db import GenerationSession, SessionStatus


@override_settings(ALLOWED_HOSTS=["testserver", "*"])
class ProgressVisibilityTests(TransactionTestCase):
    """
    Generation is one request that runs for minutes. Without progress
    written somewhere pollable the user watches a silent spinner,
    assumes it has hung, and closes the tab - losing the whole run.
    """

    def test_progress_is_readable_while_generation_is_still_running(self):
        """
        The point of the feature: the value has to be visible from a
        separate query *during* the run, not only after it.
        """
        from unittest.mock import patch

        session = GenerationSession.objects.create(
            idea="x",
            status=SessionStatus.AWAITING_APPROVAL,
            file_map=[{"path": "a", "generator": "django.model", "module": "m",
                       "language": "python", "description": "", "entity": "e"}],
            project={"project_name": "p", "description": ""},
        )

        observed = []

        def fake_generate(self, state):
            # Halfway through, report - then read it back the way the
            # browser would, from a fresh query.
            state.set_progress(45, "5/12 - backend/books/models.py")
            observed.append(
                GenerationSession.objects.filter(pk=session.pk)
                .values("progress", "progress_message")
                .first()
            )
            state.success = True
            return state

        with patch(
            "ai_core.orchestrator.AIOrchestrator.generate_from_state", fake_generate
        ):
            from ai_core.session_service import SessionService

            SessionService().approve_and_generate(session)

        self.assertEqual(observed[0]["progress"], 45)
        self.assertEqual(
            observed[0]["progress_message"], "5/12 - backend/books/models.py"
        )
        print("\n  mid-run poll saw:", observed[0])

    def test_the_endpoint_exposes_progress(self):
        session = GenerationSession.objects.create(
            idea="x", status=SessionStatus.GENERATING,
            progress=45, progress_message="5/12 - backend/books/models.py",
        )
        payload = self.client.get(f"/api/ai/sessions/{session.pk}/").json()["session"]

        self.assertEqual(payload["progress"], 45)
        self.assertIn("books/models.py", payload["progress_message"])
        print("  endpoint exposes:", payload["progress"], payload["progress_message"])

    def test_a_broken_reporter_never_breaks_generation(self):
        """A progress display failing must not take down the run."""
        from ai_core.models.workspace_state import WorkspaceState

        state = WorkspaceState(idea="x")
        state.progress_reporter = lambda *a: 1 / 0

        state.set_progress(50, "still fine")

        self.assertEqual(state.progress, 50)
        print("  reporter raised; generation continued")
