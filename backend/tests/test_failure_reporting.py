from unittest.mock import patch

from django.test import TestCase, override_settings

from ai_core.db import GenerationSession, SessionStatus


@override_settings(ALLOWED_HOSTS=["testserver", "*"])
class GenerationFailureReportingTests(TestCase):
    """
    Approve answers 200 whether generation worked or not, so a failure
    has to travel in the body. It did not, and a real run showed the
    user "Generation failed." and nothing else - while the platform had
    already worked out that a provider quota had run out.
    """

    def _session(self):
        return GenerationSession.objects.create(
            idea="University system",
            status=SessionStatus.AWAITING_APPROVAL,
            file_map=[{"path": "a", "generator": "django.model", "module": "m",
                       "language": "python", "description": "", "entity": "e"}],
            project={"project_name": "p", "description": ""},
        )

    def test_a_failed_run_returns_the_reason_and_an_explanation(self):
        session = self._session()

        def failing_generate(self, state):
            state.success = False
            state.error = (
                "Every configured AI provider is unavailable: "
                "- Groq: daily free quota is exhausted"
            )
            return state

        with patch(
            "ai_core.orchestrator.AIOrchestrator.generate_from_state", failing_generate
        ):
            response = self.client.post(f"/api/ai/sessions/{session.pk}/approve/")

        body = response.json()
        self.assertEqual(response.status_code, 200)
        self.assertFalse(body["success"])

        # The reason, not just "Generation failed."
        self.assertIn("quota", body["message"])

        # And something the user can act on.
        self.assertIsNotNone(body["explanation"])
        self.assertTrue(body["explanation"]["steps"])
        print("\n  title:", body["explanation"]["title"])
        for step in body["explanation"]["steps"]:
            print("    -", step)

    def test_a_successful_run_carries_no_error(self):
        session = self._session()

        def ok_generate(self, state):
            state.success = True
            return state

        with patch(
            "ai_core.orchestrator.AIOrchestrator.generate_from_state", ok_generate
        ):
            body = self.client.post(
                f"/api/ai/sessions/{session.pk}/approve/"
            ).json()

        self.assertTrue(body["success"])
        self.assertEqual(body["message"], "")
        self.assertIsNone(body["explanation"])
        print("  success path stays clean")
