from __future__ import annotations

import os

import requests

from .rate_limiter import TokenBudgetLimiter
from django.conf import settings

from .base_provider import BaseProvider


class GeminiProvider(BaseProvider):
    """
    Google Gemini chat completion provider.
    """

    API_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    MAX_TOKENS = 4096
    TOKENS_PER_MINUTE = 1_000_000

    _shared_limiter: TokenBudgetLimiter | None = None

    @classmethod
    def _limiter(cls) -> TokenBudgetLimiter:
        if cls._shared_limiter is None:
            cls._shared_limiter = TokenBudgetLimiter(cls.TOKENS_PER_MINUTE)
        return cls._shared_limiter

    def __init__(self, model: str | None = None):
        self.model = model or getattr(settings, "GEMINI_MODEL", "gemini-2.5-pro")
        self.api_key = os.environ.get("GEMINI_API_KEY", "")

    @property
    def name(self) -> str:
        return "Gemini"

    MAX_MODEL_ATTEMPTS = 3

    def _adopt_working_model(self) -> None:
        """
        Starts from whatever already answered in this run.

        Gemini has its own chat(), so the equivalent fix on the
        OpenAI-compatible providers never reached it: a real log shows
        the same "Trying gemini-3.1-flash-lite" line eighteen times in
        one run, each costing a failed request and a catalogue lookup.
        """
        from .model_discovery import working_model

        known = working_model(self.name)
        if known and known != self.model:
            self.model = known

    def _discover_model(self) -> str | None:
        from .model_discovery import discover, reject

        if self.model:
            reject(self.name, self.model)

        return discover(
            self.name,
            self.API_URL.split("/models/")[0] + "/models",
            headers={"x-goog-api-key": self.api_key},
        )

    def chat(
        self,
        system_prompt: str,
        user_prompt: str,
        max_tokens: int | None = None,
        _attempt: int = 0,
    ) -> dict:

        self._adopt_working_model()
        if not self.api_key:
            return {
                "success": False,
                "_unavailable": True,
                "error": "GEMINI_API_KEY environment variable is not set.",
            }

        budget = min(max_tokens or self.MAX_TOKENS, self.MAX_TOKENS)

        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"maxOutputTokens": budget},
        }

        # Every other provider requests strict JSON when the prompt asks
        # for it. Gemini was the exception, so it was free to wrap the
        # object in prose or a markdown fence and fail parsing for no
        # reason. Same trigger phrase as openai_compatible.py.
        combined = f"{system_prompt}\n{user_prompt}"
        if "valid JSON" in combined:
            payload["generationConfig"]["responseMimeType"] = "application/json"

        self._limiter().acquire(
            TokenBudgetLimiter.estimate_tokens(combined, budget), label=self.name
        )

        try:
            response = requests.post(
                self.API_URL.format(model=self.model),
                # The key goes in a header, not a query string. Google
                # began issuing "AQ." keys in 2026 alongside the older
                # "AIza" ones, and the documented header is the form that
                # is honoured consistently for both.
                headers={
                    "Content-Type": "application/json",
                    "x-goog-api-key": self.api_key,
                },
                json=payload,
                timeout=120,
            )
            response.raise_for_status()
            data = response.json()

            # Remember what answered, so the next instance does not
            # rediscover it.
            from .model_discovery import confirm

            confirm(self.name, self.model)

            return {
                "success": True,
                # Gemini omits "parts" entirely when a response is blocked
                # or empty, so this is read defensively rather than indexed
                # straight through.
                "data": (
                    (data.get("candidates") or [{}])[0]
                    .get("content", {})
                    .get("parts", [{}])[0]
                    .get("text")
                    or ""
                ),
            }

        except requests.HTTPError as ex:
            status = ex.response.status_code if ex.response is not None else None
            body = ex.response.text[:400] if ex.response is not None else ""

            # These states cannot be resolved by retrying inside this
            # request, so they are marked unavailable and a configured
            # fallback provider takes over.
            if status in (400, 401, 403) and (
                "api key" in body.lower() or "permission" in body.lower()
                or "unregistered" in body.lower()
            ):
                return {
                    "success": False,
                    "_unavailable": True,
                    "error": (
                        "Gemini rejected the API key. Check GEMINI_API_KEY in "
                        "backend/.env, or create a new key at "
                        "https://aistudio.google.com/apikey"
                    ),
                }

            if status == 429:
                return {
                    "success": False,
                    "_unavailable": True,
                    "error": (
                        "Gemini's free-tier quota is exhausted for now. "
                        f"Provider said: {body[:200]}"
                    ),
                }

            # Google blocks retired models for newly issued keys ahead of
            # the published shutdown date, so a 404 here often means the
            # name is stale rather than wrong. Ask for the live list.
            if status == 404 or "not found" in body.lower() or (
                status == 400 and "no longer available" in body.lower()
            ):
                replacement = self._discover_model()
                if replacement and _attempt < self.MAX_MODEL_ATTEMPTS:
                    self.model = replacement
                    return self.chat(
                        system_prompt,
                        user_prompt,
                        max_tokens=max_tokens,
                        _attempt=_attempt + 1,
                    )

                return {
                    "success": False,
                    "_unavailable": True,
                    "error": (
                        f"Gemini rejected the model '{self.model}'. Check the "
                        f"current list at https://ai.google.dev/gemini-api/docs/models "
                        f"and update GEMINI_MODEL in backend/.env."
                    ),
                }

            return {"success": False, "error": f"{ex} {body}"}

        except requests.RequestException as ex:
            return {"success": False, "error": str(ex)}
        except (KeyError, IndexError) as ex:
            return {"success": False, "error": f"Unexpected Gemini response format: {ex}"}
