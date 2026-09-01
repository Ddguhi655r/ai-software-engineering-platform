"""
Any OpenAI-compatible API, configured entirely from .env.

Adding a provider previously meant writing a new module, even though
most services speak the same OpenAI chat-completions dialect and the
subclass differed only in a URL, an environment variable and a default
model. That put a code change between the user and a service that would
have worked immediately - a poor trade when free tiers appear, change
and disappear as often as they do.

This closes that gap. Point it at a base URL, give it a key and a model,
and it joins the fallback chain like any other provider, inheriting the
retry handling, token pacing and model discovery already built there.

Configure in backend/.env:

    CUSTOM_API_URL=https://api.example.com/v1
    CUSTOM_API_KEY=your-key
    CUSTOM_MODEL=some-model-id
    CUSTOM_TPM=20000            # optional, tokens per minute
    CUSTOM_MAX_TOKENS=4000      # optional
    CUSTOM_NAME=Example         # optional, for log messages

Then add it to the chain:

    AI_PROVIDER_CHAIN=custom,groq,ollama

The base URL should be the API root - the part ending in /v1. The
/chat/completions suffix is appended automatically, and appending it
yourself is tolerated rather than punished with a confusing 404.
"""

from __future__ import annotations

import os

from .openai_compatible import OpenAICompatibleProvider


def _base_url() -> str:
    """Normalises whatever form of the URL the user pasted."""

    url = (os.environ.get("CUSTOM_API_URL") or "").strip().rstrip("/")
    if not url:
        return ""
    if url.endswith("/chat/completions"):
        return url
    return f"{url}/chat/completions"


class CustomProvider(OpenAICompatibleProvider):
    """An OpenAI-compatible endpoint supplied by the user."""

    ENV_KEY = "CUSTOM_API_KEY"
    SIGNUP_URL = "the provider's own dashboard"
    MAX_TOKENS = int(os.environ.get("CUSTOM_MAX_TOKENS", "4000"))
    TOKENS_PER_MINUTE = int(os.environ.get("CUSTOM_TPM", "20000"))

    @property
    def name(self) -> str:
        return os.environ.get("CUSTOM_NAME", "Custom")

    def __init__(self, model: str | None = None):
        # Read at construction, not import, so a .env edit takes effect
        # on the next run without touching this file.
        self.API_URL = _base_url()
        super().__init__(model or os.environ.get("CUSTOM_MODEL", ""))

    def chat(self, system_prompt: str, user_prompt: str, **kwargs) -> dict:
        # A half-configured custom provider should say exactly what is
        # missing, rather than failing later as an opaque connection error.
        missing = []
        if not self.API_URL:
            missing.append("CUSTOM_API_URL")
        if not self.model:
            missing.append("CUSTOM_MODEL")

        if missing:
            return {
                "success": False,
                "_unavailable": True,
                "error": (
                    f"The custom provider is missing {' and '.join(missing)} "
                    f"in backend/.env. See ai_core/engine/providers/"
                    f"custom_provider.py for the full example."
                ),
            }

        return super().chat(system_prompt, user_prompt, **kwargs)
