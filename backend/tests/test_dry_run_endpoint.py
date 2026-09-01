from django.test import TestCase, override_settings


@override_settings(ALLOWED_HOSTS=["testserver", "*"])
class DryRunEndpointTests(TestCase):
    """
    The check existed but had no button, so only someone willing to
    craft an HTTP request could use it - which is not the person it was
    built for.
    """

    def test_the_button_gets_a_usable_answer(self):
        response = self.client.post("/api/ai/dry-run/")

        self.assertEqual(response.status_code, 200)
        body = response.json()

        # Exactly the fields the panel renders.
        for field in ("success", "checks", "failed", "score", "message"):
            self.assertIn(field, body)

        for name in ("syntax", "imports", "dependencies", "cross_file", "runtime"):
            self.assertIn(name, body["checks"])

        print("\n  success:", body["success"])
        for name, score in body["checks"].items():
            print(f"    {name:14} {round(score)}%")
        print("  message:", body["message"][:90])

    def test_it_needs_no_api_key(self):
        """
        The whole point: usable when every provider is exhausted or
        misconfigured, which is exactly when someone needs to know
        whether their own machine is at fault.
        """
        import os
        from unittest.mock import patch

        cleared = {
            key: "" for key in os.environ
            if key.endswith("_API_KEY")
        }

        with patch.dict(os.environ, cleared):
            response = self.client.post("/api/ai/dry-run/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("checks", response.json())
        print("  ran with every API key blank")
