from __future__ import annotations

import os

from django.conf import settings

from .openai_compatible import OpenAICompatibleProvider


class OpenRouterProvider(OpenAICompatibleProvider):
    """
    OpenRouter free tier (no credit card).

    Valuable specifically as a fallback: OpenRouter routes to many
    underlying providers, so it is unlikely to be exhausted at the same
    moment as Groq or Gemini. Free models are capped at roughly 20
    requests/minute and 50/day on a $0 balance, which is modest but
    enough to finish a generation that would otherwise fail outright.

    The default pins a model with native structured-output support
    (gpt-oss-120b). The auto-router was tried first and rejected: it can
    route to a model that does not support structured outputs, and such a
    model answers a JSON-mode request with an empty body rather than an
    error - which is far harder to diagnose than a plain model-not-found.
    """

    API_URL = "https://openrouter.ai/api/v1/chat/completions"
    ENV_KEY = "OPENROUTER_API_KEY"
    SIGNUP_URL = "https://openrouter.ai/keys"
    MAX_TOKENS = int(os.environ.get("OPENROUTER_MAX_TOKENS", "4000"))
    TOKENS_PER_MINUTE = int(os.environ.get("OPENROUTER_TPM", "20000"))

    EXTRA_HEADERS = {
        "HTTP-Referer": "http://localhost:5173",
        "X-Title": "AI Software Engineer",
    }

    @property
    def name(self) -> str:
        return "OpenRouter"

    def __init__(self, model: str | None = None):
        super().__init__(
            model or getattr(settings, "OPENROUTER_MODEL", "openai/gpt-oss-120b:free")
        )
