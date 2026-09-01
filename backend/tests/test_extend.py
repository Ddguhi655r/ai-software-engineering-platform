from unittest.mock import patch

from django.test import TestCase, override_settings

from ai_core.db import GenerationSession, SessionStatus


@override_settings(ALLOWED_HOSTS=["testserver", "*"])
class ExtendProjectTests(TestCase):
    """
    Clients ask for changes after the first delivery. Starting from a
    blank page loses every decision the previous run made.
    """

    def _delivered(self):
        return GenerationSession.objects.create(
            idea="Library system with books and members",
            status=SessionStatus.COMPLETED,
            verified=True,
            branding={"theme": "emerald", "brand_name": "Al-Noor"},
            architecture={
                "entities": [
                    {
                        "name": "book",
                        "module": "books",
                        "description": "",
                        "fields": [
                            {"name": "title", "type": "string", "required": True}
                        ],
                        "business_rules": [],
                    },
                    {
                        "name": "member",
                        "module": "members",
                        "description": "",
                        "fields": [
                            {"name": "full_name", "type": "string", "required": True}
                        ],
                        "business_rules": [],
                    },
                ],
                "relationships": [],
            },
        )

    def test_the_existing_entities_are_carried_into_the_new_plan(self):
        """
        The whole point: the second version must keep what the first one
        established, not reinvent it.
        """
        session = self._delivered()
        captured = {}

        def fake_planning(self, idea):
            captured["idea"] = idea
            return GenerationSession.objects.create(
                idea=idea, status=SessionStatus.AWAITING_APPROVAL
            )

        with patch(
            "ai_core.session_service.SessionService.start_planning", fake_planning
        ):
            response = self.client.post(
                f"/api/ai/sessions/{session.pk}/extend/",
                {"addition": "add a fines system for overdue books"},
                content_type="application/json",
            )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["carried_over"], 2)

        idea = captured["idea"]
        self.assertIn("fines system", idea)
        self.assertIn("book", idea)
        self.assertIn("member", idea)
        self.assertIn("MUST keep these exact entities", idea)
        print("\n  prompt sent to the agents:")
        for line in idea.split("\n")[:12]:
            print("   ", line)

    def test_branding_follows_the_client_to_the_new_version(self):
        session = self._delivered()

        def fake_planning(self, idea):
            return GenerationSession.objects.create(
                idea=idea, status=SessionStatus.AWAITING_APPROVAL
            )

        with patch(
            "ai_core.session_service.SessionService.start_planning", fake_planning
        ):
            body = self.client.post(
                f"/api/ai/sessions/{session.pk}/extend/",
                {"addition": "add fines"},
                content_type="application/json",
            ).json()

        self.assertEqual(body["session"]["branding"]["brand_name"], "Al-Noor")
        print("  branding carried over:", body["session"]["branding"]["brand_name"])

    def test_the_original_project_is_left_untouched(self):
        """
        Regenerating beside the old version means a client who changes
        their mind still has what was delivered.
        """
        session = self._delivered()

        def fake_planning(self, idea):
            return GenerationSession.objects.create(
                idea=idea, status=SessionStatus.AWAITING_APPROVAL
            )

        with patch(
            "ai_core.session_service.SessionService.start_planning", fake_planning
        ):
            self.client.post(
                f"/api/ai/sessions/{session.pk}/extend/",
                {"addition": "add fines"},
                content_type="application/json",
            )

        session.refresh_from_db()
        self.assertEqual(session.status, SessionStatus.COMPLETED)
        self.assertTrue(session.verified)
        self.assertEqual(len(session.architecture["entities"]), 2)
        print("  original still intact and verified")

    def test_an_empty_description_is_refused(self):
        session = self._delivered()
        response = self.client.post(
            f"/api/ai/sessions/{session.pk}/extend/",
            {"addition": "   "},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)

    def test_a_project_with_no_data_model_cannot_be_extended(self):
        session = GenerationSession.objects.create(
            idea="x", status=SessionStatus.FAILED, architecture={}
        )
        response = self.client.post(
            f"/api/ai/sessions/{session.pk}/extend/",
            {"addition": "add fines"},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 409)
        print("  no-model project refused with a clear reason")
