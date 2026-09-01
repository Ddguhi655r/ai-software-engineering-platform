"""
Regression tests for bugs that actually occurred in this platform.

Every test here corresponds to a real failure that shipped broken
projects to users. They exist so the same class of bug cannot return
silently - which is exactly how each of them was found the first time
(manually, from a user-reported symptom).
"""

import os
from pathlib import Path
from unittest.mock import patch

from django.test import SimpleTestCase, TestCase

from ai_core.engine.response_parser import ResponseParser
from ai_core.verification.response_normalizer import ResponseNormalizer
from ai_core.verification.validators.cross_file_validator import CrossFileValidator
from ai_core.verification.runtime_verifier import RuntimeVerifier
from ai_core.validators import ArchitectureValidator, ProjectValidator, PlanValidator


class WindowsPathRegressionTests(SimpleTestCase):
    """
    On Windows, _venv_python() was called before the venv existed and
    returned the POSIX path, so every runtime command raised
    FileNotFoundError - which was then treated as "skipped", and skipped
    counted as a pass. Result: verification silently passed without
    running anything, and broken projects shipped as "verified 100%".
    """

    def test_venv_path_is_chosen_by_platform_not_by_existence(self):
        venv = Path("/nonexistent/.venv")

        with patch("os.name", "nt"):
            self.assertEqual(
                RuntimeVerifier._venv_python(venv),
                venv / "Scripts" / "python.exe",
            )

        with patch("os.name", "posix"):
            self.assertEqual(
                RuntimeVerifier._venv_python(venv), venv / "bin" / "python"
            )

    def test_missing_command_is_a_failure_not_a_skip(self):
        result = RuntimeVerifier()._run(
            "probe", ["/definitely/not/here/python", "--version"], cwd=Path("/tmp")
        )
        self.assertFalse(result.success)
        self.assertFalse(
            result.skipped,
            "A missing command must not count as skipped - skipped is "
            "treated as passing, which is how unverified projects were "
            "reported as verified.",
        )


class ViewNameExtractionTests(SimpleTestCase):
    """
    'MeView.as_view()' was parsed by taking the last dotted segment,
    yielding 'as_view' - so every class-based view was reported as
    missing from views.py, and AutoFixEngine then tried to invent it.
    """

    def test_extracts_the_class_not_the_method(self):
        cases = {
            "MeView": "MeView",
            "views.MeView": "MeView",
            "MeView.as_view()": "MeView",
            "views.MeView.as_view()": "MeView",
        }
        for expression, expected in cases.items():
            with self.subTest(expression=expression):
                self.assertEqual(
                    CrossFileValidator._view_class_name(expression), expected
                )


class JsonRecoveryTests(SimpleTestCase):
    """
    Free-tier models frequently return slightly invalid or truncated
    JSON. Failing the whole generation for a mechanical error wasted a
    slow, otherwise successful run.
    """

    def test_repairs_trailing_commas(self):
        self.assertTrue(ResponseParser.parse_json('{"a": 1, "b": 2,}')["success"])

    def test_repairs_smart_quotes(self):
        self.assertTrue(ResponseParser.parse_json('{\u201ca\u201d: 1}')["success"])

    def test_recovers_truncated_json(self):
        truncated = '{\n "layers": [\n {\n "name": "Presentation",\n "order": 1\n'
        result = ResponseParser.parse_json(truncated)
        self.assertTrue(result["success"])
        self.assertIn("layers", result["data"])

    def test_genuinely_broken_json_still_fails(self):
        self.assertFalse(ResponseParser.parse_json('{"a": 1 "b": 2}')["success"])


class ResponseNormalizerTests(SimpleTestCase):
    """
    AIEngine.generate_code used to strip fence markers but leave the
    surrounding prose, writing invalid Python to disk. The normalizer is
    now the single authority and validates with a real parser.
    """

    CLEAN = "from django.db import models\n\n\nclass Order(models.Model):\n    pass\n"

    def setUp(self):
        self.normalizer = ResponseNormalizer()
        self.path = Path("models.py")

    def test_strips_fences_and_prose(self):
        raw = f"Here is the corrected code:\n\n```python\n{self.CLEAN}```\n\nLet me know!"
        result = self.normalizer.normalize(raw, self.path)
        self.assertTrue(result.success)
        self.assertNotIn("Here is", result.code)
        self.assertIn("class Order", result.code)

    def test_handles_doubled_opening_fence(self):
        raw = f"```python\n```python\n{self.CLEAN}```"
        result = self.normalizer.normalize(raw, self.path)
        self.assertTrue(result.success)
        self.assertIn("class Order", result.code)

    def test_rejects_truncated_code(self):
        result = self.normalizer.normalize(
            "from django.db import models\n\nclass Order(models.Mod", self.path
        )
        self.assertFalse(result.success)

    def test_rejects_prose_with_no_code(self):
        result = self.normalizer.normalize(
            "I cannot generate this without more information.", self.path
        )
        self.assertFalse(result.success)


class ValidatorRepairTests(SimpleTestCase):
    """
    Validators used to reject an entire planning run over one missing
    field, discarding several slow successful AI calls. They now repair
    what is recoverable and reject only what is genuinely unusable.
    """

    def test_missing_database_is_inferred_not_rejected(self):
        result = ArchitectureValidator().validate({
            "components": [{"name": "patients"}],
            "entities": [{"name": "Patient", "module": "patients", "fields": []}],
        })
        self.assertTrue(result["success"])
        self.assertEqual(result["data"]["database"]["tables"], ["patients"])

    def test_broken_foreign_key_is_dropped_with_an_explanation(self):
        result = ArchitectureValidator().validate({
            "components": [{"name": "a"}],
            "entities": [
                {"name": "Book", "module": "books", "fields": []},
                {"name": "Loan", "module": "loans", "fields": [
                    {"name": "member", "type": "foreignkey", "related_entity": "Member"},
                ]},
            ],
        })
        self.assertTrue(result["success"])
        self.assertEqual(result["data"]["entities"][1]["fields"], [])
        self.assertTrue(any("Member" in note for note in result["notes"]))

    def test_unusable_architecture_is_still_rejected(self):
        result = ArchitectureValidator().validate(
            {"layers": [], "components": [], "apis": []}
        )
        self.assertFalse(result["success"])

    def test_stack_given_as_string_is_accepted(self):
        result = ProjectValidator().validate({
            "project_name": "X", "description": "d", "backend": "Django",
        })
        self.assertTrue(result["success"])
        self.assertEqual(result["data"]["backend"], {"framework": "Django"})

    def test_empty_plan_is_rejected(self):
        self.assertFalse(PlanValidator().validate({})["success"])


class EmptyResponseTests(SimpleTestCase):
    """
    A provider can return a null message body - OpenRouter's auto-router
    does this when the chosen model replies with reasoning only. That
    None reached the JSON repair logic and surfaced as
    "'NoneType' object has no attribute 'replace'", which told the user
    nothing about what actually went wrong.
    """

    def test_parse_json_rejects_none_without_crashing(self):
        result = ResponseParser.parse_json(None)
        self.assertFalse(result["success"])
        self.assertIn("empty response", result["error"].lower())

    def test_parse_json_rejects_empty_string(self):
        self.assertFalse(ResponseParser.parse_json("")["success"])

    def test_parse_json_rejects_non_string(self):
        self.assertFalse(ResponseParser.parse_json(123)["success"])

    def test_repair_handles_none(self):
        self.assertEqual(ResponseParser._repair_json(None), "")

    def test_generate_json_retries_after_an_empty_body(self):
        """An empty body is transient - it must be retried, not fatal."""
        from ai_core.engine.ai_engine import AIEngine

        attempts = {"count": 0}

        def flaky(self, system_prompt, user_prompt, max_tokens=None):
            attempts["count"] += 1
            if attempts["count"] == 1:
                return {"success": True, "data": None}
            return {"success": True, "data": '{"components": [{"name": "x"}]}'}

        with patch.object(AIEngine, "chat", flaky):
            result = AIEngine().generate_json("Return ONLY valid JSON.", "design")

        self.assertTrue(result["success"])
        self.assertEqual(attempts["count"], 2)


class RetiredModelTests(SimpleTestCase):
    """
    Providers retire hosted models on published end-of-life dates -
    NVIDIA returned HTTP 410 for meta/llama-3.3-70b-instruct on
    2026-08-26. That is unrecoverable by retrying, so it must mark the
    provider unavailable and let the chain move on; instead it failed
    the whole run.
    """

    END_OF_LIFE_BODY = (
        '{"status":410,"detail":"The model \'x\' has reached its end of '
        'life on 2026-08-26T09:00:00Z and is no longer available."}'
    )

    def _provider_response(self, status, body):
        import requests

        from ai_core.engine.providers.openrouter_provider import OpenRouterProvider

        class Response:
            headers = {}

            def __init__(self):
                self.status_code = status
                self.text = body

            def raise_for_status(self):
                error = requests.HTTPError(str(status))
                error.response = self
                raise error

            def json(self):
                return {}

        os.environ["OPENROUTER_API_KEY"] = "test"
        provider = OpenRouterProvider()

        with patch("requests.post", lambda *a, **k: Response()), patch(
            "requests.get", lambda *a, **k: Response()
        ):
            return provider.chat("Return ONLY valid JSON.", "design")

    def test_http_410_marks_the_provider_unavailable(self):
        result = self._provider_response(410, self.END_OF_LIFE_BODY)
        self.assertFalse(result["success"])
        self.assertTrue(
            result.get("_unavailable"),
            "A retired model must let the fallback chain move on.",
        )

    def test_http_404_still_marks_unavailable(self):
        result = self._provider_response(404, '{"error":"model not found"}')
        self.assertFalse(result["success"])
        self.assertTrue(result.get("_unavailable"))


class DeadProviderMemoryTests(SimpleTestCase):
    """
    A fresh AIEngine - and so a fresh provider chain - is built for every
    agent and every generated file, so a dead provider was re-tried on
    every single call. A real run showed two doomed HTTP requests, plus
    their rate-limit pacing, before each useful one.
    """

    def setUp(self):
        from ai_core.engine.providers.fallback_provider import FallbackProvider

        FallbackProvider.reset_memory()
        self.addCleanup(FallbackProvider.reset_memory)

    def _run(self, call_count):
        import requests

        from ai_core.engine.providers.fallback_provider import FallbackProvider

        attempts = {"dead": 0, "live": 0}

        class Response:
            headers = {}

            def __init__(self, status, text="", payload=None):
                self.status_code = status
                self.text = text
                self._payload = payload

            def raise_for_status(self):
                if self.status_code >= 400:
                    error = requests.HTTPError(str(self.status_code))
                    error.response = self
                    raise error

            def json(self):
                return self._payload or {}

        def fake_post(url, **kwargs):
            if "openrouter" in url:
                attempts["dead"] += 1
                return Response(404, '{"error":"model not found"}')
            attempts["live"] += 1
            return Response(
                200,
                payload={"choices": [{"message": {"content": '{"ok":1}'}}]},
            )

        os.environ["OPENROUTER_API_KEY"] = "sk-or-test"
        os.environ["GROQ_API_KEY"] = "gsk_test"
        os.environ["AI_PROVIDER_CHAIN"] = "openrouter,groq"

        from ai_core.engine.providers import rate_limiter

        with patch("requests.post", fake_post), patch(
            "requests.get", lambda *a, **k: Response(404, '{"error":"no catalogue"}')
        ), patch.object(
            rate_limiter.TokenBudgetLimiter, "acquire", lambda *a, **k: 0.0
        ):
            for _ in range(call_count):
                FallbackProvider().chat("Return ONLY JSON.", "design")

        return attempts

    def test_dead_provider_is_tried_once_not_per_call(self):
        attempts = self._run(call_count=10)
        self.assertEqual(
            attempts["dead"],
            1,
            "A provider proven dead must be skipped for the rest of the run.",
        )
        self.assertEqual(attempts["live"], 10)


class ApiKeyFormatTests(SimpleTestCase):
    """
    A wrong-service key fails identically to an outage. A real run used a
    Gemini key beginning 'AQ.' - a Google token, not a Gemini API key -
    and the only symptom was a silent 'Gemini unavailable' on every call.
    """

    def test_new_google_aq_prefix_is_accepted(self):
        """
        Google began issuing "AQ." Gemini keys in 2026 to replace "AIza".
        Both are valid against the native endpoint this project calls, so
        warning about "AQ." sent a user chasing a working key.
        """
        from ai_core.engine.providers.key_check import check_key

        with patch.dict(os.environ, {"GEMINI_API_KEY": "AQ.Ab8RNsomething"}):
            self.assertIsNone(check_key("Gemini"))

    def test_key_for_a_different_service_is_reported(self):
        from ai_core.engine.providers.key_check import check_key

        with patch.dict(os.environ, {"GEMINI_API_KEY": "sk-or-v1-wrong"}):
            self.assertIsNotNone(check_key("Gemini"))

    def test_correct_prefix_is_silent(self):
        from ai_core.engine.providers.key_check import check_key

        with patch.dict(os.environ, {"GEMINI_API_KEY": "AIzaSyRealLookingKey"}):
            self.assertIsNone(check_key("Gemini"))

    def test_missing_key_is_not_a_format_error(self):
        from ai_core.engine.providers.key_check import check_key

        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            self.assertIsNone(check_key("Gemini"))


class GeminiRequestTests(SimpleTestCase):
    """
    Gemini was the only provider sending neither a JSON-mode flag nor a
    token budget, so it could answer a strict-JSON prompt with prose and
    fail parsing for no reason. It also passed the key as a query
    parameter rather than the documented header.
    """

    def _capture(self, system_prompt, **kwargs):
        from ai_core.engine.providers.gemini_provider import GeminiProvider

        captured = {}

        class Response:
            status_code = 200
            headers = {}

            def raise_for_status(self):
                return None

            def json(self):
                return {
                    "candidates": [
                        {"content": {"parts": [{"text": '{"ok":1}'}]}}
                    ]
                }

        def fake_post(url, headers=None, json=None, timeout=None, params=None):
            captured["headers"] = headers or {}
            captured["params"] = params
            captured["json"] = json
            return Response()

        os.environ["GEMINI_API_KEY"] = "AQ.Ab8RNtest"
        with patch("requests.post", fake_post):
            GeminiProvider().chat(system_prompt, "design", **kwargs)
        return captured

    def test_key_is_sent_as_a_header_not_a_query_parameter(self):
        captured = self._capture("Return ONLY valid JSON.")
        self.assertIn("x-goog-api-key", captured["headers"])
        self.assertFalse(captured["params"])

    def test_json_mode_is_requested_when_the_prompt_demands_json(self):
        captured = self._capture("Return ONLY valid JSON.")
        self.assertEqual(
            captured["json"]["generationConfig"].get("responseMimeType"),
            "application/json",
        )

    def test_json_mode_is_absent_for_prose_prompts(self):
        captured = self._capture("Explain this project in plain English.")
        self.assertNotIn(
            "responseMimeType", captured["json"]["generationConfig"]
        )

    def test_token_budget_is_honoured(self):
        captured = self._capture("Return ONLY valid JSON.", max_tokens=1500)
        self.assertEqual(
            captured["json"]["generationConfig"]["maxOutputTokens"], 1500
        )


class ModelDiscoveryTests(SimpleTestCase):
    """
    Free model catalogues change constantly: NVIDIA retired a model on a
    published date, Cerebras moved one behind a paid plan, Google blocked
    an existing model for newly issued keys, and an OpenRouter free
    listing vanished. Hard-coding a replacement only defers the next
    outage, so a rejected model is now looked up live.
    """

    def setUp(self):
        from ai_core.engine.providers import model_discovery

        model_discovery.reset_cache()
        self.addCleanup(model_discovery.reset_cache)

    def test_unsuitable_models_are_never_chosen(self):
        from ai_core.engine.providers.model_discovery import choose

        chosen = choose(
            [
                "provider/text-embedding-3",
                "provider/whisper-large",
                "provider/rerank-v2",
                "provider/llama-3.3-70b-instruct",
            ]
        )
        self.assertEqual(chosen, "provider/llama-3.3-70b-instruct")

    def test_free_listings_are_preferred_when_requested(self):
        from ai_core.engine.providers.model_discovery import choose

        chosen = choose(
            ["openai/gpt-4o", "meta/llama-3.3-70b-instruct:free"],
            free_only=True,
        )
        self.assertTrue(chosen.endswith(":free"))

    def test_free_only_falls_back_when_nothing_is_free(self):
        from ai_core.engine.providers.model_discovery import choose

        self.assertEqual(
            choose(["openai/gpt-4o"], free_only=True), "openai/gpt-4o"
        )

    def test_gemini_listing_skips_models_that_cannot_generate(self):
        from ai_core.engine.providers.model_discovery import _extract_ids

        ids = _extract_ids(
            {
                "models": [
                    {
                        "name": "models/embedding-001",
                        "supportedGenerationMethods": ["embedContent"],
                    },
                    {
                        "name": "models/gemini-3.6-flash",
                        "supportedGenerationMethods": ["generateContent"],
                    },
                ]
            }
        )
        self.assertEqual(ids, ["gemini-3.6-flash"])

    def test_a_rejected_model_is_replaced_and_the_call_retried(self):
        import requests

        from ai_core.engine.providers.openrouter_provider import OpenRouterProvider
        from ai_core.engine.providers.rate_limiter import TokenBudgetLimiter

        calls = {"post": 0}

        class Response:
            headers = {}

            def __init__(self, status, text="", payload=None):
                self.status_code = status
                self.text = text
                self._payload = payload

            def raise_for_status(self):
                if self.status_code >= 400:
                    error = requests.HTTPError(str(self.status_code))
                    error.response = self
                    raise error

            def json(self):
                return self._payload or {}

        def fake_post(url, **kwargs):
            calls["post"] += 1
            if calls["post"] == 1:
                return Response(404, '{"error":"model not found"}')
            return Response(
                200,
                payload={"choices": [{"message": {"content": '{"ok":1}'}}]},
            )

        def fake_get(url, **kwargs):
            return Response(
                200,
                payload={"data": [{"id": "meta/llama-3.3-70b-instruct:free"}]},
            )

        os.environ["OPENROUTER_API_KEY"] = "sk-or-v1-test"

        with patch("requests.post", fake_post), patch(
            "requests.get", fake_get
        ), patch.object(
            TokenBudgetLimiter, "acquire", lambda *a, **k: 0.0
        ):
            provider = OpenRouterProvider()
            result = provider.chat("Return ONLY valid JSON.", "design")

        self.assertTrue(result["success"])
        self.assertEqual(provider.model, "meta/llama-3.3-70b-instruct:free")

    def test_an_unreadable_catalogue_never_invents_a_model(self):
        import requests

        from ai_core.engine.providers.openrouter_provider import OpenRouterProvider
        from ai_core.engine.providers.rate_limiter import TokenBudgetLimiter

        class Response:
            headers = {}
            status_code = 404
            text = '{"error":"model not found"}'

            def raise_for_status(self):
                error = requests.HTTPError("404")
                error.response = self
                raise error

            def json(self):
                return {}

        def dead_get(*args, **kwargs):
            raise requests.ConnectionError("no network")

        os.environ["OPENROUTER_API_KEY"] = "sk-or-v1-test"

        with patch("requests.post", lambda *a, **k: Response()), patch(
            "requests.get", dead_get
        ), patch.object(
            TokenBudgetLimiter, "acquire", lambda *a, **k: 0.0
        ):
            result = OpenRouterProvider().chat("Return ONLY valid JSON.", "design")

        self.assertFalse(result["success"])
        self.assertTrue(result.get("_unavailable"))


class CustomProviderTests(SimpleTestCase):
    """
    Adding a provider used to require a new module even though most
    services speak the same dialect, putting a code change between the
    user and a service that would have worked immediately.
    """

    def setUp(self):
        for var in (
            "CUSTOM_API_URL",
            "CUSTOM_MODEL",
            "CUSTOM_API_KEY",
            "CUSTOM_NAME",
        ):
            os.environ.pop(var, None)

    def test_missing_configuration_names_the_variable(self):
        from ai_core.engine.providers.custom_provider import CustomProvider

        os.environ["CUSTOM_API_KEY"] = "k"
        result = CustomProvider().chat("Return ONLY valid JSON.", "design")

        self.assertTrue(result.get("_unavailable"))
        self.assertIn("CUSTOM_API_URL", result["error"])
        self.assertIn("CUSTOM_MODEL", result["error"])

    def test_base_url_gets_the_endpoint_appended_once(self):
        from ai_core.engine.providers.custom_provider import CustomProvider

        os.environ["CUSTOM_API_KEY"] = "k"
        os.environ["CUSTOM_MODEL"] = "m"

        for configured in (
            "https://api.example.com/v1",
            "https://api.example.com/v1/",
            "https://api.example.com/v1/chat/completions",
        ):
            os.environ["CUSTOM_API_URL"] = configured
            self.assertEqual(
                CustomProvider().API_URL,
                "https://api.example.com/v1/chat/completions",
            )

    def test_it_joins_the_fallback_chain_by_name(self):
        from ai_core.engine.providers.fallback_provider import FallbackProvider

        os.environ["CUSTOM_API_URL"] = "https://api.example.com/v1"
        os.environ["CUSTOM_API_KEY"] = "k"
        os.environ["CUSTOM_MODEL"] = "m"
        os.environ["CUSTOM_NAME"] = "Example"
        os.environ["AI_PROVIDER_CHAIN"] = "custom,ollama"

        FallbackProvider.reset_memory()
        self.addCleanup(FallbackProvider.reset_memory)

        names = [p.name for p in FallbackProvider().chain]
        self.assertIn("Example", names)


class TaskBudgetTests(SimpleTestCase):
    """
    Output budgets were hardcoded in each agent, tuned for free tiers.
    That silently capped project size, and paying for a provider did not
    lift it because the numbers lived in the code.
    """

    def setUp(self):
        for var in ("AI_BUDGET_FILEMAP", "AI_BUDGET_CODEGEN"):
            os.environ.pop(var, None)

    def test_defaults_stay_free_tier_safe(self):
        from ai_core.engine import task_budgets

        self.assertEqual(task_budgets.filemap(), 2500)
        self.assertEqual(task_budgets.codegen(), 2200)

    def test_budgets_can_be_raised_from_the_environment(self):
        from ai_core.engine import task_budgets

        os.environ["AI_BUDGET_FILEMAP"] = "6000"
        self.assertEqual(task_budgets.filemap(), 6000)

    def test_invalid_values_fall_back_instead_of_crashing(self):
        from ai_core.engine import task_budgets

        for bad in ("abc", "-5", "0", ""):
            os.environ["AI_BUDGET_CODEGEN"] = bad
            self.assertEqual(task_budgets.codegen(), 2200)


class ModelCandidateWalkTests(SimpleTestCase):
    """
    Discovery originally offered one replacement and gave up if that was
    also refused. A real run hit exactly that: both OpenRouter and Gemini
    found a replacement, had it refused, and dropped out of the chain.
    A catalogue lists what exists, not what an account may call.
    """

    def setUp(self):
        from ai_core.engine.providers import model_discovery

        model_discovery.reset_cache()
        self.addCleanup(model_discovery.reset_cache)

    def test_domain_specialised_models_are_excluded(self):
        from ai_core.engine.providers.model_discovery import rank_candidates

        # The real catalogue pick: a finance tune that matched "flash".
        ranked = rank_candidates(["inclusionai/ling-3.0-flash-fin:free"])
        self.assertEqual(ranked, [])

    def test_the_next_candidate_is_tried_when_one_is_refused(self):
        import requests

        from ai_core.engine.providers.openrouter_provider import OpenRouterProvider
        from ai_core.engine.providers.rate_limiter import TokenBudgetLimiter

        working = "meta/llama-3.3-70b-instruct:free"
        tried = []

        class Response:
            headers = {}

            def __init__(self, status, text="", payload=None):
                self.status_code = status
                self.text = text
                self._payload = payload

            def raise_for_status(self):
                if self.status_code >= 400:
                    error = requests.HTTPError(str(self.status_code))
                    error.response = self
                    raise error

            def json(self):
                return self._payload or {}

        def fake_post(url, headers=None, json=None, timeout=None, params=None):
            tried.append(json.get("model"))
            if json.get("model") == working:
                return Response(
                    200,
                    payload={"choices": [{"message": {"content": '{"ok":1}'}}]},
                )
            return Response(404, '{"error":"model not found"}')

        def fake_get(url, **kwargs):
            return Response(
                200,
                payload={"data": [{"id": "bad/one:free"}, {"id": working}]},
            )

        os.environ["OPENROUTER_API_KEY"] = "sk-or-v1-test"

        with patch("requests.post", fake_post), patch(
            "requests.get", fake_get
        ), patch.object(TokenBudgetLimiter, "acquire", lambda *a, **k: 0.0):
            provider = OpenRouterProvider()
            result = provider.chat("Return ONLY valid JSON.", "design")

        self.assertTrue(result["success"])
        self.assertEqual(provider.model, working)
        self.assertGreater(len(tried), 1, "It must try more than one model.")

    def test_attempts_are_bounded_when_every_candidate_fails(self):
        import requests

        from ai_core.engine.providers.openrouter_provider import OpenRouterProvider
        from ai_core.engine.providers.rate_limiter import TokenBudgetLimiter

        calls = {"n": 0}

        class Response:
            headers = {}
            status_code = 404
            text = '{"error":"model not found"}'

            def raise_for_status(self):
                error = requests.HTTPError("404")
                error.response = self
                raise error

            def json(self):
                return {"data": [{"id": f"m{i}/x:free"} for i in range(20)]}

        def fake_post(*args, **kwargs):
            calls["n"] += 1
            return Response()

        os.environ["OPENROUTER_API_KEY"] = "sk-or-v1-test"

        with patch("requests.post", fake_post), patch(
            "requests.get", lambda *a, **k: Response()
        ), patch.object(TokenBudgetLimiter, "acquire", lambda *a, **k: 0.0):
            result = OpenRouterProvider().chat("Return ONLY valid JSON.", "design")

        self.assertTrue(result.get("_unavailable"))
        self.assertLessEqual(
            calls["n"], 5, "A dead provider must not walk its whole catalogue."
        )


class BrandingTests(SimpleTestCase):
    """
    Generated frontends had colours written inline and no identity, so
    delivering the same system to two clients meant editing generated
    files by hand. Branding text is written straight into generated
    source, which makes sanitising it a correctness requirement rather
    than a precaution.
    """

    def test_theme_choice_reaches_the_generated_css(self):
        from ai_core.branding.presets import css_variables

        css = css_variables({"theme": "emerald"})
        self.assertIn("#047857", css)

    def test_unknown_theme_falls_back_to_the_default(self):
        from ai_core.branding.presets import normalise

        self.assertEqual(normalise({"theme": "../../etc/passwd"})["theme"], "indigo")

    def test_markup_cannot_be_injected_through_branding(self):
        from ai_core.branding.presets import normalise

        cleaned = normalise({"brand_name": "Acme</script><script>alert(1)</script>"})
        for character in "<>{}":
            self.assertNotIn(character, cleaned["brand_name"])

    def test_non_http_logo_urls_are_rejected(self):
        from ai_core.branding.presets import normalise

        for bad in ("javascript:alert(1)", "data:text/html;base64,PHN2Zz4="):
            self.assertEqual(normalise({"logo_url": bad})["logo_url"], "")

    def test_https_logo_is_kept(self):
        from ai_core.branding.presets import normalise

        url = "https://example.com/logo.png"
        self.assertEqual(normalise({"logo_url": url})["logo_url"], url)

    def test_unknown_fields_are_dropped(self):
        from ai_core.branding.presets import normalise

        self.assertNotIn("evil", normalise({"evil": "payload"}))

    def _scaffold(self, branding):
        from types import SimpleNamespace

        from ai_core.managers.project_scaffolder import ProjectScaffolder
        from ai_core.models.file_model import FileModel

        file_map = [
            FileModel(
                path="backend/students/models.py",
                generator="django.model",
                module="students",
                language="python",
                description="",
            ),
            FileModel(
                path="frontend/src/pages/StudentsPage.jsx",
                generator="react.page",
                module="students",
                language="javascript",
                description="",
            ),
        ]
        state = SimpleNamespace(
            project=SimpleNamespace(
                project_name="portal", description="", framework="django"
            ),
            file_map=file_map,
            architecture=SimpleNamespace(entities=[], relationships=[]),
            branding=branding,
        )
        return {f.path: f.content for f in ProjectScaffolder().scaffold(state)}

    def test_generated_project_gets_a_theme_stylesheet(self):
        files = self._scaffold({"theme": "rose"})

        self.assertIn("frontend/src/theme.css", files)
        self.assertIn("#be123c", files["frontend/src/theme.css"])
        self.assertIn('import "./theme.css"', files["frontend/src/main.jsx"])

    def test_contact_details_appear_in_the_generated_footer(self):
        files = self._scaffold(
            {"brand_name": "Al-Noor", "phone": "+60 12-345 6789"}
        )
        app = files["frontend/src/App.jsx"]

        self.assertIn("Al-Noor", app)
        self.assertIn("tel:+60 12-345 6789", app)

    def test_blank_contact_details_produce_no_empty_links(self):
        app = self._scaffold({})["frontend/src/App.jsx"]

        self.assertNotIn('href="tel:"', app)
        self.assertNotIn('href="mailto:"', app)

    def test_brand_falls_back_to_the_project_name(self):
        app = self._scaffold({})["frontend/src/App.jsx"]
        self.assertIn("portal", app)


class GeneratedDocsTests(SimpleTestCase):
    """
    A generated project shipped as code with nothing explaining it, so
    the first questions anyone asks - how do I run this, what does it
    store, how do I call it - all came back to whoever generated it.

    Documentation that disagrees with the code is worse than none, so
    the paths it publishes are asserted against the routes the
    scaffolder actually registers.
    """

    def _scaffold(self, entities=(), relationships=(), framework="django"):
        from types import SimpleNamespace

        from ai_core.managers.project_scaffolder import ProjectScaffolder
        from ai_core.models.architecture import Architecture
        from ai_core.models.file_model import FileModel

        file_map = [
            FileModel(
                path="backend/students/models.py",
                generator="django.model",
                module="students",
                language="python",
                description="",
            ),
            FileModel(
                path="frontend/src/pages/StudentsPage.jsx",
                generator="react.page",
                module="students",
                language="javascript",
                description="",
            ),
        ]
        state = SimpleNamespace(
            project=SimpleNamespace(
                project_name="University Portal",
                description="Manages students.",
                # detect() reads backend.framework, so a FastAPI project
                # has to actually say so here.
                backend={"framework": framework},
                framework=framework,
            ),
            file_map=file_map,
            architecture=Architecture(
                entities=list(entities), relationships=list(relationships)
            ),
            branding={},
        )
        return {f.path: f.content for f in ProjectScaffolder().scaffold(state)}

    def _student(self):
        from ai_core.models.entity import Entity, EntityField

        return Entity(
            name="student",
            module="students",
            description="A person enrolled at the university.",
            fields=[
                EntityField(name="full_name", type="string", required=True),
                EntityField(
                    name="national_id", type="string", required=True, unique=True
                ),
                EntityField(
                    name="status", type="choice", choices=["active", "graduated"]
                ),
            ],
            business_rules=["A national ID may only appear once."],
        )

    def test_every_document_is_written(self):
        files = self._scaffold(entities=[self._student()])

        for path in ("README.md", "docs/DATA_MODEL.md", "docs/ERD.md", "docs/API.md"):
            self.assertIn(path, files)

    def test_documented_routes_match_the_generated_routes(self):
        files = self._scaffold(entities=[self._student()])
        api_doc = files["docs/API.md"]
        root_urls = files["backend/config/urls.py"]
        account_urls = files["backend/accounts/urls.py"]

        # The module route the documentation publishes must be registered.
        self.assertIn('path("api/students/"', root_urls)
        self.assertIn("`/api/students/`", api_doc)

        # And each documented auth path must exist too.
        for suffix in ("register", "login", "refresh", "logout", "me"):
            self.assertIn(f'path("{suffix}/"', account_urls)
            self.assertIn(f"`/api/auth/{suffix}/`", api_doc)

    def test_field_types_are_described_in_plain_language(self):
        doc = self._scaffold(entities=[self._student()])["docs/DATA_MODEL.md"]

        self.assertIn("| Full name | Text |", doc)
        self.assertIn("One of: active, graduated", doc)
        # The ORM spelling should not leak into a document for a reader.
        self.assertNotIn("CharField", doc)

    def test_business_rules_are_carried_into_the_data_model(self):
        doc = self._scaffold(entities=[self._student()])["docs/DATA_MODEL.md"]
        self.assertIn("A national ID may only appear once.", doc)

    def test_erd_is_valid_mermaid_with_a_relationship(self):
        from ai_core.models.relationship import Relationship

        doc = self._scaffold(
            entities=[self._student()],
            relationships=[
                Relationship(
                    source="department", target="student", type="OneToMany"
                )
            ],
        )["docs/ERD.md"]

        self.assertIn("```mermaid", doc)
        self.assertIn("erDiagram", doc)
        self.assertIn("DEPARTMENT ||--o{ STUDENT", doc)

    def test_a_project_with_no_entities_omits_the_data_documents(self):
        """An empty table of contents is worse than no file."""
        files = self._scaffold(entities=[])

        self.assertIn("README.md", files)
        self.assertNotIn("docs/DATA_MODEL.md", files)
        self.assertNotIn("docs/ERD.md", files)

    def test_readme_uses_the_right_commands_per_framework(self):
        django_readme = self._scaffold(entities=[self._student()])["README.md"]
        self.assertIn("python manage.py migrate", django_readme)

        fastapi_readme = self._scaffold(
            entities=[self._student()], framework="fastapi"
        )["README.md"]
        self.assertIn("uvicorn", fastapi_readme)
        self.assertNotIn("manage.py migrate", fastapi_readme)


class ErrorInASuccessBodyTests(SimpleTestCase):
    """
    OpenRouter answers some failures with HTTP 200 and an error object
    instead of choices - insufficient credit and the free-tier daily cap
    both arrive this way. Reading only "choices" produced a bare
    KeyError that named no cause and stopped the whole run at the first
    agent, when another provider was configured and working.
    """

    def setUp(self):
        from ai_core.engine.providers import model_discovery
        from ai_core.engine.providers.fallback_provider import FallbackProvider

        model_discovery.reset_cache()
        FallbackProvider.reset_memory()
        self.addCleanup(model_discovery.reset_cache)
        self.addCleanup(FallbackProvider.reset_memory)

        os.environ["OPENROUTER_API_KEY"] = "sk-or-v1-test"
        os.environ["GROQ_API_KEY"] = "gsk_test"
        os.environ["AI_PROVIDER_CHAIN"] = "openrouter,groq"

    def _run(self, body):
        import requests

        from ai_core.engine.providers.fallback_provider import FallbackProvider
        from ai_core.engine.providers.rate_limiter import TokenBudgetLimiter

        class Response:
            headers = {}

            def __init__(self, status, payload=None, text=""):
                self.status_code = status
                self._payload = payload
                self.text = text

            def raise_for_status(self):
                if self.status_code >= 400:
                    error = requests.HTTPError(str(self.status_code))
                    error.response = self
                    raise error

            def json(self):
                return self._payload or {}

        def fake_post(url, **kwargs):
            if "openrouter" in url:
                return Response(200, body)
            return Response(
                200, {"choices": [{"message": {"content": '{"ok":1}'}}]}
            )

        with patch("requests.post", fake_post), patch(
            "requests.get", lambda *a, **k: Response(200, {"data": []})
        ), patch.object(TokenBudgetLimiter, "acquire", lambda *a, **k: 0.0):
            return FallbackProvider().chat("Return ONLY valid JSON.", "design")

    def test_insufficient_credit_falls_through_to_the_next_provider(self):
        result = self._run({"error": {"message": "Insufficient credits", "code": 402}})
        self.assertTrue(result["success"])

    def test_a_daily_cap_reported_as_200_falls_through(self):
        result = self._run(
            {"error": {"message": "Rate limit exceeded: free-models-per-day"}}
        )
        self.assertTrue(result["success"])

    def test_a_bare_string_error_falls_through(self):
        result = self._run({"error": "Upstream returned no completion"})
        self.assertTrue(result["success"])

    def test_an_unrecognised_body_falls_through_and_reports_it(self):
        result = self._run({"weird": "payload"})
        self.assertTrue(result["success"])

    def test_a_request_side_failure_still_stops(self):
        """
        A prompt too large fails identically on every provider, so the
        chain must report it rather than spend every configured key
        proving the same thing.
        """
        import requests

        from ai_core.engine.providers.fallback_provider import FallbackProvider
        from ai_core.engine.providers.rate_limiter import TokenBudgetLimiter

        calls = {"n": 0}

        class Response:
            headers = {}
            status_code = 413
            text = '{"error":"payload too large"}'

            def raise_for_status(self):
                error = requests.HTTPError("413")
                error.response = self
                raise error

            def json(self):
                return {}

        def fake_post(*args, **kwargs):
            calls["n"] += 1
            return Response()

        with patch("requests.post", fake_post), patch(
            "requests.get", lambda *a, **k: Response()
        ), patch.object(TokenBudgetLimiter, "acquire", lambda *a, **k: 0.0):
            FallbackProvider().chat("Return ONLY valid JSON.", "design")

        self.assertEqual(calls["n"], 1)


class FileMapShapeTests(SimpleTestCase):
    """
    A real run died with "File map must be a list" after four agents had
    already succeeded. The model had wrapped the array in {"files": ...},
    which is the natural shape for a JSON object, and every later agent
    depends on the file map - so one formatting preference threw away
    the whole planning run.
    """

    def _entry(self):
        return {
            "path": "backend/a/models.py",
            "generator": "django.model",
            "module": "a",
        }

    def test_a_bare_list_is_accepted(self):
        from ai_core.validators import FileMapValidator

        self.assertTrue(FileMapValidator().validate([self._entry()])["success"])

    def test_a_wrapped_list_is_accepted(self):
        from ai_core.validators import FileMapValidator

        for key in ("files", "file_map", "filemap", "items", "data"):
            result = FileMapValidator().validate({key: [self._entry()]})
            self.assertTrue(result["success"], f"{key} should be unwrapped")

    def test_something_genuinely_wrong_is_still_rejected(self):
        from ai_core.validators import FileMapValidator

        result = FileMapValidator().validate({"nonsense": 1})
        self.assertFalse(result["success"])
        # The error names the keys that were actually received, which is
        # what makes the next failure diagnosable.
        self.assertIn("nonsense", result["error"])


class WorkingModelIsRememberedTests(SimpleTestCase):
    """
    Provider objects are rebuilt for every agent and every generated
    file. Without remembering which model answered, each one restarted
    from the configured (dead) model, so a real log showed the identical
    "Trying X" line before every single agent - one wasted request and
    one wasted catalogue lookup each time.
    """

    def setUp(self):
        from ai_core.engine.providers import model_discovery

        model_discovery.reset_cache()
        self.addCleanup(model_discovery.reset_cache)

    def test_a_working_model_is_reused_by_later_instances(self):
        import requests

        from ai_core.engine.providers.openrouter_provider import OpenRouterProvider
        from ai_core.engine.providers.rate_limiter import TokenBudgetLimiter

        working = "meta/llama-3.3-70b-instruct:free"
        tried = []

        class Response:
            headers = {}

            def __init__(self, status, payload=None, text=""):
                self.status_code = status
                self._payload = payload
                self.text = text

            def raise_for_status(self):
                if self.status_code >= 400:
                    error = requests.HTTPError(str(self.status_code))
                    error.response = self
                    raise error

            def json(self):
                return self._payload or {}

        def fake_post(url, headers=None, json=None, timeout=None, params=None):
            model = json.get("model")
            tried.append(model)
            if model == working:
                return Response(
                    200, {"choices": [{"message": {"content": '{"ok":1}'}}]}
                )
            return Response(404, text='{"error":"model not found"}')

        os.environ["OPENROUTER_API_KEY"] = "sk-or-v1-test"

        # The provider reads Django settings, which are loaded once at
        # import - setting the environment variable here would have no
        # effect, so the configured model is passed in directly.
        with patch("requests.post", fake_post), patch(
            "requests.get",
            lambda *a, **k: Response(200, {"data": [{"id": working}]}),
        ), patch.object(TokenBudgetLimiter, "acquire", lambda *a, **k: 0.0):
            for _ in range(5):
                OpenRouterProvider("dead/model:free").chat(
                    "Return ONLY valid JSON.", "design"
                )

        self.assertEqual(
            tried.count("dead/model:free"),
            1,
            "The dead model should be attempted once, not once per call.",
        )


class WrappedAgentOutputTests(SimpleTestCase):
    """
    Two real runs died because a model wrapped its answer in an object.
    The content was correct; only the packaging differed, and both the
    file map and the architecture were thrown away for it.

    Guessing wrapper key names was tried first and missed on the very
    next run, so both validators now search by content instead. That
    does not depend on predicting what a model decides to call things.
    """

    ENTRY = {
        "path": "backend/a/models.py",
        "generator": "django.model",
        "module": "a",
    }

    ARCHITECTURE = {
        "entities": [
            {
                "name": "student",
                "module": "students",
                "fields": [{"name": "full_name", "type": "string"}],
            }
        ],
        "relationships": [],
    }

    def test_a_file_map_is_found_under_any_key_name(self):
        from ai_core.validators import FileMapValidator

        for wrapper in (
            [self.ENTRY],
            {"files": [self.ENTRY]},
            {"file_map": [self.ENTRY]},
            {"project_files": [self.ENTRY]},
            {"generated_file_list": [self.ENTRY]},
            {"file_map": {"files": [self.ENTRY]}},
        ):
            result = FileMapValidator().validate(wrapper)
            self.assertTrue(result["success"], f"failed for {wrapper}")

    def test_a_file_map_that_is_genuinely_wrong_is_still_rejected(self):
        from ai_core.validators import FileMapValidator

        result = FileMapValidator().validate({"entities": [{"name": "x"}]})

        self.assertFalse(result["success"])
        # The keys are named so the next failure is diagnosable rather
        # than leaving "dict" as the only clue.
        self.assertIn("entities", result["error"])

    def test_an_architecture_is_found_under_any_key_name(self):
        from ai_core.validators import ArchitectureValidator

        for wrapper in (
            self.ARCHITECTURE,
            {"architecture": self.ARCHITECTURE},
            {"system_design": self.ARCHITECTURE},
        ):
            result = ArchitectureValidator().validate(wrapper)
            self.assertTrue(result["success"], f"failed for {wrapper}")
            self.assertEqual(len(result["data"]["entities"]), 1)

    def test_a_non_object_architecture_is_still_rejected(self):
        from ai_core.validators import ArchitectureValidator

        result = ArchitectureValidator().validate(["not", "an", "object"])
        self.assertFalse(result["success"])
        self.assertIn("list", result["error"])


class KeyedAgentOutputTests(SimpleTestCase):
    """
    A model returned the file map keyed by path -
    {"backend/course/models.py": {...}, ...} - rather than as a list.
    That is a reasonable JSON shape carrying the same information, and
    it killed the run.

    It was found because the previous fix made the error name the keys
    it received instead of just saying "dict". Two rounds of guessing
    wrapper names had missed it entirely.
    """

    def test_a_file_map_keyed_by_path_is_converted(self):
        from ai_core.validators import FileMapValidator

        result = FileMapValidator().validate({
            "backend/course/models.py": {
                "generator": "django.model", "module": "course",
            },
            "backend/course/views.py": {
                "generator": "django.view", "module": "course",
            },
        })

        self.assertTrue(result["success"])
        paths = sorted(f["path"] for f in result["data"])
        self.assertEqual(
            paths, ["backend/course/models.py", "backend/course/views.py"]
        )

    def test_an_architecture_sent_as_a_bare_entity_list_is_accepted(self):
        from ai_core.validators import ArchitectureValidator

        entities = [
            {"name": "student", "module": "students",
             "fields": [{"name": "full_name", "type": "string"}]},
        ]
        result = ArchitectureValidator().validate(entities)

        self.assertTrue(result["success"])
        self.assertEqual(len(result["data"]["entities"]), 1)

    def test_an_architecture_keyed_by_entity_name_is_accepted(self):
        from ai_core.validators import ArchitectureValidator

        result = ArchitectureValidator().validate({
            "student": {"module": "students",
                        "fields": [{"name": "full_name", "type": "string"}]},
            "course": {"module": "courses",
                       "fields": [{"name": "title", "type": "string"}]},
        })

        self.assertTrue(result["success"])
        names = sorted(e["name"] for e in result["data"]["entities"])
        self.assertEqual(names, ["course", "student"])

    def test_genuinely_unusable_output_is_still_rejected(self):
        from ai_core.validators import ArchitectureValidator, FileMapValidator

        self.assertFalse(ArchitectureValidator().validate("a string")["success"])
        self.assertFalse(FileMapValidator().validate({"nonsense": 1})["success"])


class SingleEntryOutputTests(SimpleTestCase):
    """
    A model returned one file object instead of a list of one. Each
    fix for a wrong shape was followed by the same model producing a
    different wrong shape, which is what eventually pointed at the
    model choice rather than the parsing.
    """

    def test_a_single_file_entry_is_wrapped(self):
        from ai_core.validators import FileMapValidator

        result = FileMapValidator().validate({
            "path": "backend/course/models.py",
            "generator": "django.model",
            "module": "course",
            "entity": "course",
            "description": "",
        })

        self.assertTrue(result["success"])
        self.assertEqual(len(result["data"]), 1)

    def test_a_single_entity_is_wrapped(self):
        from ai_core.validators import ArchitectureValidator

        result = ArchitectureValidator().validate({
            "name": "student",
            "module": "students",
            "fields": [{"name": "full_name", "type": "string"}],
        })

        self.assertTrue(result["success"])
        self.assertEqual(len(result["data"]["entities"]), 1)


class ModelRankingTests(SimpleTestCase):
    """
    Discovery ranked partly on parameter count, so a 120B model won on
    "120b" alone and then returned the file map in a different shape on
    three consecutive runs. Size is not instruction-following, and this
    platform asks for a strict format on every call.
    """

    def test_size_alone_no_longer_wins(self):
        from ai_core.engine.providers.model_discovery import choose

        chosen = choose(
            [
                "nvidia/nemotron-3-super-120b-a12b:free",
                "meta-llama/llama-3.3-70b-instruct:free",
            ],
            free_only=True,
        )
        self.assertEqual(chosen, "meta-llama/llama-3.3-70b-instruct:free")

    def test_an_unknown_family_is_not_promoted_by_its_size(self):
        from ai_core.engine.providers.model_discovery import _rank, _PREFERRED

        self.assertEqual(_rank("some/random-405b:free"), len(_PREFERRED))


class WindowsEncodingTests(SimpleTestCase):
    """
    subprocess with text=True and no encoding uses the console's ANSI
    code page, which on Windows is cp1252. Generated code legitimately
    contains characters it cannot represent, and a real run lost two
    frontend files to a single "less than or equal" sign.
    """

    def test_every_subprocess_call_forces_utf8(self):
        import pathlib
        import re

        offenders = []
        root = pathlib.Path(__file__).resolve().parent.parent / "ai_core"

        for path in root.rglob("*.py"):
            source = path.read_text(encoding="utf-8")
            for match in re.finditer(r"text=True(?!,\s*encoding)", source):
                line = source[: match.start()].count("\n") + 1
                offenders.append(f"{path.name}:{line}")

        self.assertEqual(
            offenders, [], f"These would fail on Windows: {offenders}"
        )


class GeminiRemembersItsModelTests(SimpleTestCase):
    """
    Gemini has its own chat(), so the working-model fix applied to the
    OpenAI-compatible providers never reached it. A real log shows the
    same discovery line eighteen times in one run.
    """

    def setUp(self):
        from ai_core.engine.providers import model_discovery

        model_discovery.reset_cache()
        self.addCleanup(model_discovery.reset_cache)

    def test_the_working_model_is_reused(self):
        import requests

        from ai_core.engine.providers.gemini_provider import GeminiProvider
        from ai_core.engine.providers.rate_limiter import TokenBudgetLimiter

        working = "gemini-2.5-flash-lite"
        tried = []

        class Response:
            headers = {}

            def __init__(self, status, payload=None, text=""):
                self.status_code = status
                self._payload = payload
                self.text = text

            def raise_for_status(self):
                if self.status_code >= 400:
                    error = requests.HTTPError(str(self.status_code))
                    error.response = self
                    raise error

            def json(self):
                return self._payload or {}

        def fake_post(url, **kwargs):
            model = url.split("/models/")[1].split(":")[0]
            tried.append(model)
            if model == working:
                return Response(
                    200,
                    {"candidates": [{"content": {"parts": [{"text": '{"ok":1}'}]}}]},
                )
            return Response(404, text='{"error":"not found"}')

        catalogue = {
            "models": [
                {
                    "name": f"models/{working}",
                    "supportedGenerationMethods": ["generateContent"],
                }
            ]
        }

        os.environ["GEMINI_API_KEY"] = "AQ.test"

        with patch("requests.post", fake_post), patch(
            "requests.get", lambda *a, **k: Response(200, catalogue)
        ), patch.object(TokenBudgetLimiter, "acquire", lambda *a, **k: 0.0):
            for _ in range(6):
                GeminiProvider("dead-model").chat("Return ONLY valid JSON.", "design")

        self.assertEqual(
            tried.count("dead-model"),
            1,
            "The dead model should be tried once, not once per call.",
        )


class ShadowedModuleTests(SimpleTestCase):
    """
    The scaffolder writes app/auth.py; a real run planned
    app/auth/routers.py alongside it. With both present Python imports
    the package, so "from app.auth import router" found an empty
    __init__.py and the project would not start.

    The auto-fix engine then regenerated main.py three times - repairing
    the importer while the shadowing package sat untouched - until it
    ran out of attempts.
    """

    def test_files_that_would_shadow_a_scaffolded_module_are_dropped(self):
        from ai_core.validators import FileMapValidator

        result = FileMapValidator().validate([
            {"path": "backend/app/auth/routers.py",
             "generator": "fastapi.router", "module": "auth"},
            {"path": "backend/app/models/student.py",
             "generator": "fastapi.model", "module": "students"},
        ])

        self.assertTrue(result["success"])
        paths = [f["path"] for f in result["data"]]
        self.assertEqual(paths, ["backend/app/models/student.py"])

    def test_windows_style_separators_are_caught_too(self):
        from ai_core.validators import FileMapValidator

        result = FileMapValidator().validate([
            {"path": "backend\\app\\auth\\routers.py",
             "generator": "fastapi.router", "module": "auth"},
            {"path": "backend/app/models/student.py",
             "generator": "fastapi.model", "module": "students"},
        ])

        self.assertEqual(len(result["data"]), 1)

    def test_unrelated_paths_are_untouched(self):
        from ai_core.validators import FileMapValidator

        result = FileMapValidator().validate([
            {"path": "backend/app/routers/student.py",
             "generator": "fastapi.router", "module": "students"},
        ])
        self.assertEqual(len(result["data"]), 1)


class DependencyResolutionTests(SimpleTestCase):
    """
    A generated FastAPI project scored 29% here because the table was
    Django-only. Everything unrecognised falls through to "assume the
    pip name matches the import name" - which is wrong for exactly the
    packages FastAPI projects use, and the wrong name lands in
    requirements.txt and breaks the install.
    """

    def _score(self, imports):
        from ai_core.verification.dependency_resolver import DependencyResolver

        resolution = DependencyResolver().resolve(imports)
        total = len(imports) or 1
        return 100.0 * (total - len(resolution.unknown_imports)) / total, resolution

    def test_a_fastapi_project_resolves_completely(self):
        score, _ = self._score({
            "fastapi", "pydantic", "sqlalchemy", "jose",
            "passlib", "multipart", "uvicorn", "psycopg2",
        })
        self.assertEqual(score, 100.0)

    def test_the_tricky_names_map_correctly(self):
        _, resolution = self._score({"jose", "passlib", "multipart", "psycopg2"})

        self.assertIn("python-jose[cryptography]", resolution.resolved_packages)
        self.assertIn("python-multipart", resolution.resolved_packages)
        self.assertIn("psycopg2-binary", resolution.resolved_packages)

    def test_a_genuinely_unknown_package_is_still_flagged(self):
        score, resolution = self._score({"some_obscure_lib"})

        self.assertEqual(score, 0.0)
        self.assertIn("some_obscure_lib", resolution.unknown_imports)


class OllamaConfigurationTests(SimpleTestCase):
    """
    Ollama is the fallback that has no quota and needs no key, which
    makes it the answer when every free tier is exhausted - the exact
    situation a real run reached with three providers spent in one
    session. It has to be configurable and its failure has to be
    actionable.
    """

    def test_the_model_is_read_from_the_environment(self):
        """
        Every other model setting reads the environment; this one was
        hardcoded, so setting OLLAMA_MODEL in .env silently did nothing.
        """
        import pathlib
        import re

        settings_file = (
            pathlib.Path(__file__).resolve().parent.parent / "config" / "settings.py"
        )
        source = settings_file.read_text(encoding="utf-8")

        match = re.search(r"^OLLAMA_MODEL = (.+)$", source, re.M)
        self.assertIsNotNone(match)
        self.assertIn("os.environ.get", match.group(1))

    def test_the_unreachable_message_names_the_configured_model(self):
        """
        It previously told the user to pull llama3.1:8b whatever they
        had configured - the wrong model, confidently.
        """
        import inspect

        from ai_core.engine.providers.ollama_provider import OllamaProvider

        source = inspect.getsource(OllamaProvider)
        self.assertIn("ollama pull {self.model}", source)

    def test_a_stopped_ollama_is_explained_not_just_reported(self):
        from ai_core.errors.explain import explain

        result = explain(
            "Local Ollama is not reachable (Failed to connect to Ollama. "
            "Please check that Ollama is downloaded, running and accessible.)"
        )

        self.assertEqual(result["cause"], "ollama_not_running")
        self.assertTrue(any("ollama pull" in step for step in result["steps"]))

    def test_a_plain_network_failure_is_still_its_own_cause(self):
        from ai_core.errors.explain import classify

        self.assertEqual(
            classify("Connection error: Max retries exceeded"), "offline"
        )


class GeneratedLauncherTests(SimpleTestCase):
    """
    A delivered project needed four commands in two terminals - the same
    sequence this platform's own users mistyped. A client receiving it
    would read the resulting error as a broken delivery.
    """

    def _files(self, framework):
        from types import SimpleNamespace

        from ai_core.managers.project_scaffolder import ProjectScaffolder
        from ai_core.models.architecture import Architecture
        from ai_core.models.file_model import FileModel

        state = SimpleNamespace(
            project=SimpleNamespace(
                project_name="P", description="",
                backend={"framework": framework}, framework=framework,
            ),
            file_map=[
                FileModel(path="backend/a/models.py", generator="django.model",
                          module="a", language="python", description="")
            ],
            architecture=Architecture(),
            branding={},
        )
        return {f.path: f.content for f in ProjectScaffolder().scaffold(state)}

    def test_both_launchers_are_shipped(self):
        files = self._files("django")

        self.assertIn("START.bat", files)
        self.assertIn("start.sh", files)

    def test_a_django_project_migrates_before_starting(self):
        """Skipping it produces "no such table", which reads as broken."""
        files = self._files("django")

        self.assertIn("migrate", files["START.bat"])
        self.assertIn("runserver", files["START.bat"])

    def test_a_fastapi_project_starts_uvicorn_and_does_not_migrate(self):
        files = self._files("fastapi")

        self.assertIn("uvicorn", files["START.bat"])
        self.assertNotIn("manage.py migrate", files["START.bat"])

    def test_the_shell_launcher_is_valid_bash(self):
        import pathlib
        import subprocess
        import tempfile

        script = pathlib.Path(tempfile.mkdtemp()) / "start.sh"
        script.write_text(self._files("django")["start.sh"], encoding="utf-8")

        result = subprocess.run(
            ["bash", "-n", str(script)],
            capture_output=True, text=True, encoding="utf-8", errors="replace",
        )
        self.assertEqual(result.returncode, 0, result.stderr)


class ReservedAppLabelTests(SimpleTestCase):
    """
    Django registers its own apps under fixed labels. A real run asked
    for a task manager "with tasks and users", the planner produced an
    app called auth, and the generated project refused to start:
    "Application labels aren't unique, duplicates: auth".
    """

    def test_a_reserved_module_is_renamed_not_dropped(self):
        """
        The module holds entities the user asked for, so dropping it
        would quietly deliver less than they described.
        """
        from ai_core.validators import FileMapValidator

        # A non-user entity, because a planned User is dropped outright
        # - the scaffolder's accounts app already provides it.
        result = FileMapValidator().validate([
            {"path": "backend/auth/models.py", "generator": "django.model",
             "module": "auth", "entity": "permission"},
        ])

        entry = result["data"][0]
        self.assertEqual(entry["module"], "authentication")
        self.assertEqual(entry["path"], "backend/authentication/models.py")

    def test_the_scaffolders_own_apps_are_reserved_too(self):
        from ai_core.validators import FileMapValidator

        for clashing in ("accounts", "common"):
            result = FileMapValidator().validate([
                {"path": f"backend/{clashing}/models.py",
                 "generator": "django.model", "module": clashing, "entity": "x"},
            ])
            self.assertNotEqual(result["data"][0]["module"], clashing)

    def test_ordinary_modules_are_untouched(self):
        from ai_core.validators import FileMapValidator

        result = FileMapValidator().validate([
            {"path": "backend/tasks/models.py", "generator": "django.model",
             "module": "tasks", "entity": "task"},
        ])
        self.assertEqual(result["data"][0]["module"], "tasks")

    def test_the_generated_settings_have_no_duplicate_labels(self):
        import ast
        import re
        from types import SimpleNamespace

        from ai_core.managers.project_scaffolder import ProjectScaffolder
        from ai_core.models.architecture import Architecture
        from ai_core.models.file_model import FileModel
        from ai_core.validators import FileMapValidator

        cleaned = FileMapValidator().validate([
            {"path": "backend/auth/models.py", "generator": "django.model",
             "module": "auth", "entity": "user", "language": "python",
             "description": ""},
        ])["data"]

        state = SimpleNamespace(
            project=SimpleNamespace(
                project_name="P", description="",
                backend={"framework": "django"}, framework="django",
            ),
            file_map=[FileModel.from_dict(f) for f in cleaned],
            architecture=Architecture(),
            branding={},
        )
        files = {f.path: f.content for f in ProjectScaffolder().scaffold(state)}

        block = re.search(
            r"INSTALLED_APPS = (\[.*?\])",
            files["backend/config/settings.py"],
            re.S,
        ).group(1)
        labels = [app.split(".")[-1] for app in ast.literal_eval(block)]

        self.assertEqual(len(labels), len(set(labels)), f"duplicates in {labels}")


class DuplicateUserEntityTests(SimpleTestCase):
    """
    The scaffolder writes a full accounts app with JWT auth over
    Django's built-in user. A planned User entity therefore has nothing
    left to define, and a real run failed with "Generated code is not a
    Django model" - then every file importing User failed after it.
    """

    def test_a_planned_user_entity_is_dropped(self):
        from ai_core.validators import FileMapValidator

        result = FileMapValidator().validate([
            {"path": "backend/auth/models.py", "generator": "django.model",
             "module": "auth", "entity": "User"},
            {"path": "backend/tasks/models.py", "generator": "django.model",
             "module": "tasks", "entity": "task"},
        ])

        entities = [f["entity"] for f in result["data"]]
        self.assertEqual(entities, ["task"])

    def test_other_entities_survive(self):
        from ai_core.validators import FileMapValidator

        result = FileMapValidator().validate([
            {"path": "backend/members/models.py", "generator": "django.model",
             "module": "members", "entity": "member"},
        ])
        self.assertEqual(len(result["data"]), 1)


class DjangoBuiltinAppReferenceTests(SimpleTestCase):
    """
    Pointing a ForeignKey at "auth.User" is the normal way to reference
    Django's built-in user, and every generated project installs
    django.contrib.auth. The validator checked only the project's own
    apps and reported it as a broken reference, blocking a project that
    would have run.
    """

    def test_django_builtin_labels_are_treated_as_installed(self):
        import inspect

        from ai_core.verification.validators.model_reference_validator import (
            ModelReferenceValidator,
        )

        source = inspect.getsource(ModelReferenceValidator)

        self.assertIn("DJANGO_BUILTIN_APPS", source)
        for label in ("auth", "contenttypes", "sessions"):
            self.assertIn(f'"{label}"', source)


class DependenciesAreDeclaredTests(SimpleTestCase):
    """
    requirements.txt was once completely empty, and PyYAML stayed
    undeclared long after. A missing dependency works fine on a machine
    that already has it and fails on every clean install - which is
    exactly what CI is.
    """

    def test_every_external_import_is_declared(self):
        import ast
        import pathlib
        import sys

        backend = pathlib.Path(__file__).resolve().parent.parent
        declared = {
            line.split(">=")[0].split("==")[0].strip().lower()
            for line in (backend / "requirements.txt").read_text(encoding="utf-8").splitlines()
            if line.strip() and not line.startswith("#")
        }
        # Import name to pip name, where they differ.
        aliases = {
            "rest_framework": "djangorestframework",
            "corsheaders": "django-cors-headers",
            "dotenv": "python-dotenv",
            "yaml": "pyyaml",
        }
        local = {
            "ai_core", "config", "accounts", "common", "projects",
            "ai_agents", "ai_projects", "tests", "manage",
        }

        found = set()
        for path in backend.rglob("*.py"):
            # A virtual environment lives inside backend/ on a
            # developer machine and in CI, and it contains thousands of
            # third-party files. Scanning those reports every installed
            # package as an undeclared import.
            parts = set(path.parts)
            if parts & {"node_modules", "AI_Workspaces", "site-packages"}:
                continue
            if any(p.startswith(".") or p in {"venv", "env"} for p in path.parts):
                continue
            try:
                tree = ast.parse(path.read_text(encoding="utf-8", errors="replace"))
            except SyntaxError:
                continue
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    found |= {a.name.split(".")[0] for a in node.names}
                elif isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
                    found.add(node.module.split(".")[0])

        missing = [
            name for name in found
            if name not in sys.stdlib_module_names
            and name not in local
            and aliases.get(name, name).lower() not in declared
        ]

        self.assertEqual(missing, [], f"Not in requirements.txt: {missing}")
