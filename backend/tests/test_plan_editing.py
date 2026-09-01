from django.test import TestCase, override_settings

from ai_core.db import GenerationSession, SessionStatus


@override_settings(ALLOWED_HOSTS=["testserver", "*"])
class PlanEditingTests(TestCase):
    """
    The review step exists so a person can catch a wrong assumption
    while it is still free to fix. Reading the plan was made plain
    earlier; changing it still meant editing a raw JSON array, so the
    person most likely to spot the mistake could not correct it.
    """

    def _session(self):
        return GenerationSession.objects.create(
            idea="University system",
            status=SessionStatus.AWAITING_APPROVAL,
            architecture={
                "entities": [
                    {
                        "name": "student",
                        "module": "students",
                        "description": "",
                        "fields": [
                            {"name": "full_name", "type": "string", "required": True}
                        ],
                        "business_rules": [],
                    }
                ],
                "relationships": [],
            },
        )

    def test_a_field_added_in_the_form_is_saved(self):
        session = self._session()

        edited = session.architecture
        edited["entities"][0]["fields"].append(
            {"name": "national_id", "type": "string", "required": True, "unique": False}
        )

        response = self.client.patch(
            f"/api/ai/sessions/{session.pk}/",
            {"architecture": edited},
            content_type="application/json",
        )

        self.assertEqual(response.status_code, 200)
        session.refresh_from_db()
        names = [f["name"] for f in session.architecture["entities"][0]["fields"]]
        self.assertIn("national_id", names)
        print("\n  saved fields:", names)

    def test_the_edit_reaches_the_generator(self):
        """
        Saving is only half of it - the change has to be what the code
        is generated from, or the form is decoration.
        """
        from ai_core.session_service import SessionService

        session = self._session()
        edited = session.architecture
        edited["entities"][0]["fields"].append(
            {"name": "national_id", "type": "string", "required": True}
        )
        self.client.patch(
            f"/api/ai/sessions/{session.pk}/",
            {"architecture": edited},
            content_type="application/json",
        )
        session.refresh_from_db()

        state = SessionService()._state_from_session(session)
        field_names = [f.name for f in state.architecture.entities[0].fields]

        self.assertIn("national_id", field_names)
        print("  reached the generator:", field_names)

    def test_removing_a_field_is_saved_too(self):
        session = self._session()
        edited = session.architecture
        edited["entities"][0]["fields"] = []

        self.client.patch(
            f"/api/ai/sessions/{session.pk}/",
            {"architecture": edited},
            content_type="application/json",
        )

        session.refresh_from_db()
        self.assertEqual(session.architecture["entities"][0]["fields"], [])
        print("  removal persisted")
