from __future__ import annotations

import os

import requests
from django.conf import settings

from .base_provider import BaseProvider


class ClaudeProvider(BaseProvider):
    """
    Anthropic Claude chat completion provider.
    """

    API_URL = "https://api.anthropic.com/v1/messages"
    ANTHROPIC_VERSION = "2023-06-01"

    def __init__(self, model: str | None = None):
        self.model = model or getattr(settings, "CLAUDE_MODEL", "claude-sonnet-4-6")
        self.api_key = os.environ.get("ANTHROPIC_API_KEY", "")

    @property
    def name(self) -> str:
        return "Claude"

    def chat(self, system_prompt: str, user_prompt: str) -> dict:
        if not self.api_key:
            return {
                "success": False,
                "error": "ANTHROPIC_API_KEY environment variable is not set.",
            }

        try:
            response = requests.post(
                self.API_URL,
                headers={
                    "x-api-key": self.api_key,
                    "anthropic-version": self.ANTHROPIC_VERSION,
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "max_tokens": 8192,
                    "system": system_prompt,
                    "messages": [
                        {"role": "user", "content": user_prompt},
                    ],
                },
                timeout=120,
            )
            response.raise_for_status()
            data = response.json()

            return {
                "success": True,
                "data": data["content"][0]["text"],
            }

        except requests.RequestException as ex:
            return {"success": False, "error": str(ex)}
        except (KeyError, IndexError) as ex:
            return {"success": False, "error": f"Unexpected Claude response format: {ex}"}
