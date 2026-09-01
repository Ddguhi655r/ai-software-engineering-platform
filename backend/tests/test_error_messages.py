from django.test import SimpleTestCase


class ErrorExplanationTests(SimpleTestCase):
    """
    The platform diagnosed failures correctly and then showed the raw
    provider string. A real user saw "Unexpected OpenRouter response:
    'choices'" - a missing JSON key - when the actual cause was an empty
    account. Correct diagnosis, useless presentation.
    """

    def test_the_error_a_user_actually_saw_is_explained(self):
        from ai_core.errors.explain import explain

        result = explain("Unexpected OpenRouter response: 'choices'")

        self.assertEqual(result["cause"], "bad_response")
        self.assertNotIn("choices", result["title"])
        self.assertTrue(result["steps"])
        print("\n  ->", result["title"])

    def test_each_real_failure_maps_to_the_right_cause(self):
        from ai_core.errors.explain import classify

        cases = {
            "OpenRouter: Insufficient credits": "no_credit",
            "Cerebras requires a paid plan (HTTP 402)": "paid_only",
            "Groq's daily free quota is exhausted": "daily_quota",
            "410 Gone: model has reached its end of life": "model_gone",
            "OpenRouter rejected the API key": "bad_key",
            "Every configured AI provider is unavailable": "all_providers_down",
            "Connection error: Max retries exceeded": "offline",
            "Read timeout": "timeout",
        }

        for raw, expected in cases.items():
            self.assertEqual(classify(raw), expected, raw)

    def test_paid_plan_is_not_mistaken_for_an_empty_account(self):
        """
        "requires a paid plan" arrives carrying HTTP 402, which the
        out-of-credit rule also matches. The more specific cause has to
        win, or the advice sends someone to top up an account that has
        no balance problem.
        """
        from ai_core.errors.explain import classify

        self.assertEqual(
            classify("Cerebras requires a paid plan for 'gpt-oss-120b' (HTTP 402)"),
            "paid_only",
        )

    def test_an_unknown_error_is_never_guessed_at(self):
        """
        A confident wrong explanation sends someone to fix a thing that
        was never broken. Showing the technical truth is better.
        """
        from ai_core.errors.explain import explain

        raw = "Some completely novel failure nobody has seen before"
        result = explain(raw)

        self.assertIsNone(result["cause"])
        self.assertEqual(result["title"], raw)
        self.assertEqual(result["steps"], [])

    def test_the_original_text_is_never_lost(self):
        from ai_core.errors.explain import explain

        raw = "OpenRouter: Insufficient credits. Add more at openrouter.ai"
        self.assertEqual(explain(raw)["technical"], raw)

    def test_explanations_exist_in_arabic(self):
        from ai_core.errors.explain import GUIDANCE, explain

        for cause in GUIDANCE:
            entry = GUIDANCE[cause]
            self.assertTrue(entry["ar"], f"{cause} has no Arabic title")
            self.assertTrue(entry["steps_ar"], f"{cause} has no Arabic steps")

        arabic = explain("Insufficient credits", "ar")
        self.assertNotEqual(arabic["title"], explain("Insufficient credits", "en")["title"])

    def test_cheapest_advice_comes_first(self):
        """
        Someone out of daily quota should be told to wait or switch
        before being told to spend money.
        """
        from ai_core.errors.explain import explain

        steps = explain("daily limit reached")["steps"]
        self.assertIn("Wait", steps[0])
