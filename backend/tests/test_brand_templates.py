from django.test import TestCase, override_settings

from ai_core.db.models import BrandTemplate


@override_settings(ALLOWED_HOSTS=["testserver", "*"])
class BrandTemplateEndpointTests(TestCase):
    """
    Branding was entered per session, so a workshop building three
    systems for one client retyped the same details three times - and
    any typo produced a delivery disagreeing with the other two.
    """

    def test_save_list_apply_and_delete(self):
        saved = self.client.post(
            "/api/ai/brand-templates/",
            {
                "name": "Al-Noor Institute",
                "branding": {
                    "theme": "emerald",
                    "brand_name": "Al-Noor Institute",
                    "phone": "+60 12-345 6789",
                },
            },
            content_type="application/json",
        )
        print("\n  POST  ->", saved.status_code)
        self.assertEqual(saved.status_code, 200)

        listed = self.client.get("/api/ai/brand-templates/")
        templates = listed.json()["templates"]
        print("  GET   ->", listed.status_code, "| saved:", [t["name"] for t in templates])
        self.assertEqual(len(templates), 1)
        self.assertEqual(templates[0]["branding"]["theme"], "emerald")

        removed = self.client.delete(
            f"/api/ai/brand-templates/{templates[0]['id']}/delete/"
        )
        print("  DELETE->", removed.status_code, "| remaining:", BrandTemplate.objects.count())
        self.assertEqual(BrandTemplate.objects.count(), 0)

    def test_resaving_the_same_name_updates_instead_of_failing(self):
        for phone in ("+60 11-111 1111", "+60 22-222 2222"):
            self.client.post(
                "/api/ai/brand-templates/",
                {"name": "Acme", "branding": {"phone": phone}},
                content_type="application/json",
            )

        self.assertEqual(BrandTemplate.objects.count(), 1)
        self.assertEqual(
            BrandTemplate.objects.get(name="Acme").branding["phone"],
            "+60 22-222 2222",
        )
        print("  re-save updates in place, no duplicate")

    def test_a_template_is_sanitised_when_saved(self):
        self.client.post(
            "/api/ai/brand-templates/",
            {
                "name": "Evil",
                "branding": {
                    "brand_name": "X<script>alert(1)</script>",
                    "logo_url": "javascript:alert(1)",
                },
            },
            content_type="application/json",
        )
        stored = BrandTemplate.objects.get(name="Evil").branding

        self.assertNotIn("<", stored["brand_name"])
        self.assertEqual(stored["logo_url"], "")
        print("  stored sanitised:", stored["brand_name"], "| logo:", repr(stored["logo_url"]))

    def test_a_nameless_template_is_refused(self):
        response = self.client.post(
            "/api/ai/brand-templates/",
            {"name": "   ", "branding": {}},
            content_type="application/json",
        )
        self.assertEqual(response.status_code, 400)
        print("  nameless template ->", response.status_code)


@override_settings(ALLOWED_HOSTS=["testserver", "*"])
class BrandTemplateRoundTripTests(TestCase):
    def test_a_saved_client_can_be_applied_to_a_new_session(self):
        """The whole point: save once, reuse on the next project."""
        from ai_core.db.models import GenerationSession

        self.client.post(
            "/api/ai/brand-templates/",
            {
                "name": "Al-Noor",
                "branding": {"theme": "rose", "brand_name": "Al-Noor", "phone": "+60 1"},
            },
            content_type="application/json",
        )
        stored = BrandTemplate.objects.get(name="Al-Noor").branding

        session = GenerationSession.objects.create(
            idea="Second project for the same client", status="awaiting_approval"
        )
        applied = self.client.patch(
            f"/api/ai/sessions/{session.pk}/",
            {"branding": stored},
            content_type="application/json",
        )

        self.assertEqual(applied.status_code, 200)
        session.refresh_from_db()
        self.assertEqual(session.branding["brand_name"], "Al-Noor")
        self.assertEqual(session.branding["theme"], "rose")
        print("  saved client applied to a new session:", session.branding["brand_name"])
