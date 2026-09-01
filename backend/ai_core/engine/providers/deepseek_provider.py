from __future__ import annotations

import os

import requests
from django.conf import settings

from .base_provider import BaseProvider


class DeepSeekProvider(BaseProvider):
    """
    DeepSeek chat completion provider (OpenAI-compatible API).
    """

    API_URL = "https://api.deepseek.com/chat/completions"

    def __init__(self, model: str | None = None):
        self.model = model or getattr(settings, "DEEPSEEK_MODEL", "deepseek-chat")
        self.api_key = os.environ.get("DEEPSEEK_API_KEY", "")

    @property
    def name(self) -> str:
        return "DeepSeek"

    def chat(self, system_prompt: str, user_prompt: str) -> dict:
        if not self.api_key:
            return {
                "success": False,
                "error": "DEEPSEEK_API_KEY environment variable is not set.",
            }

        try:
            response = requests.post(
                self.API_URL,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": self.model,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": user_prompt},
                    ],
                },
                timeout=120,
            )
            response.raise_for_status()
            data = response.json()

            return {
                "success": True,
                # .get(): a null body means the model produced nothing,
                # which parse_json/parse_code treat as a failed generation
                # rather than crashing on None downstream.
                "data": data["choices"][0]["message"].get("content") or "",
            }

        except requests.RequestException as ex:
            return {"success": False, "error": str(ex)}
        except (KeyError, IndexError) as ex:
            return {"success": False, "error": f"Unexpected DeepSeek response format: {ex}"}
