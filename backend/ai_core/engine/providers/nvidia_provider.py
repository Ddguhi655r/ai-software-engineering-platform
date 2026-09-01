from __future__ import annotations

import os

from django.conf import settings

from .openai_compatible import OpenAICompatibleProvider


class NvidiaProvider(OpenAICompatibleProvider):
    """
    NVIDIA NIM free tier (build.nvidia.com) - no credit card required.

    Another independent fallback: its quota is separate from Google's
    and Groq's, so all three running out simultaneously is unlikely.
    """

    API_URL = "https://integrate.api.nvidia.com/v1/chat/completions"
    ENV_KEY = "NVIDIA_API_KEY"
    SIGNUP_URL = "https://build.nvidia.com"
    MAX_TOKENS = int(os.environ.get("NVIDIA_MAX_TOKENS", "4000"))
    TOKENS_PER_MINUTE = int(os.environ.get("NVIDIA_TPM", "20000"))

    @property
    def name(self) -> str:
        return "NVIDIA"

    def __init__(self, model: str | None = None):
        super().__init__(
            model or getattr(settings, "NVIDIA_MODEL", "nvidia/llama-3.3-nemotron-super-49b-v1.5")
        )
