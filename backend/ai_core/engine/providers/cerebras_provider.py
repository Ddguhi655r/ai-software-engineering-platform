from __future__ import annotations

import os
import time

import requests
from django.conf import settings

from .base_provider import BaseProvider


class CerebrasProvider(BaseProvider):
    """
    Cerebras chat completion provider (OpenAI-compatible API).

    Recommended free option for this platform. Compared with Groq's free
    tier it allows roughly 30,000 tokens per minute and 1,000,000 per day
    instead of ~8,000 TPM, which matters a great deal here: generating a
    project makes ~10 calls in quick succession, and the architecture and
    file-map prompts are large. It serves gpt-oss-120b, the same model
    this platform already targets on Groq.

    NOTE: Cerebras prunes its free model catalog periodically, so a
    previously working model name can start returning 404. That case is
    detected below and reported with a link to the current model list
    rather than surfacing a bare HTTP error.
    """

    API_URL = "https://api.cerebras.ai/v1/chat/completions"

    MAX_TOKENS = int(os.environ.get("CEREBRAS_MAX_TOKENS", "8000"))

    RATE_LIMIT_MAX_RETRIES = 4
    RATE_LIMIT_BASE_DELAY = 3.0
    RATE_LIMIT_MAX_DELAY = 30.0

    def __init__(self, model: str | None = None):
        self.model = model or getattr(settings, "CEREBRAS_MODEL", "gpt-oss-120b")
        self.api_key = os.environ.get("CEREBRAS_API_KEY", "")

    @property
    def name(self) -> str:
        return "Cerebras"

    # --------------------------------------------------

    def chat(self, system_prompt: str, user_prompt: str, max_tokens: int | None = None) -> dict:

        if not self.api_key:
            return {
                "success": False,
                "error": (
                    "CEREBRAS_API_KEY environment variable is not set. "
                    "Get a free key (no credit card) at https://cloud.cerebras.ai"
                ),
            }

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "max_tokens": min(max_tokens or self.MAX_TOKENS, self.MAX_TOKENS),
        }

        combined = f"{system_prompt}\n{user_prompt}"
        if "valid JSON" in combined or "Return ONLY valid JSON" in combined:
            payload["response_format"] = {"type": "json_object"}

        return self._post_with_rate_limit_retry(payload)

    # --------------------------------------------------

    def _post_with_rate_limit_retry(self, payload: dict) -> dict:

        delay = self.RATE_LIMIT_BASE_DELAY

        for attempt in range(1, self.RATE_LIMIT_MAX_RETRIES + 1):

            result = self._post_once(payload)

            if not result.pop("_rate_limited", False):
                result.pop("_retry_after", None)
                return result

            retry_after = result.pop("_retry_after", None)

            if attempt == self.RATE_LIMIT_MAX_RETRIES:
                return {
                    "success": False,
                    "_unavailable": True,
                    "error": (
                        f"Cerebras is still rate limiting after "
                        f"{self.RATE_LIMIT_MAX_RETRIES} automatic retries - the "
                        f"quota has most likely run out."
                    ),
                }

            wait = retry_after if retry_after is not None else delay
            print(
                f"[Cerebras] Rate limited - retrying in "
                f"{min(wait, self.RATE_LIMIT_MAX_DELAY):.0f}s "
                f"(attempt {attempt + 1}/{self.RATE_LIMIT_MAX_RETRIES})..."
            )
            time.sleep(min(wait, self.RATE_LIMIT_MAX_DELAY))
            delay *= 2

        return {"success": False, "error": "Cerebras rate limit retry loop exited unexpectedly."}

    def _post_once(self, payload: dict) -> dict:

        try:
            response = requests.post(
                self.API_URL,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                },
                json=payload,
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

        except requests.HTTPError as ex:
            status = ex.response.status_code if ex.response is not None else None
            body = ex.response.text[:400] if ex.response is not None else ""

            if status == 429:
                retry_after = None
                if ex.response is not None:
                    raw = ex.response.headers.get("retry-after")
                    if raw:
                        try:
                            retry_after = float(raw)
                        except ValueError:
                            retry_after = None
                return {"success": False, "_rate_limited": True, "_retry_after": retry_after}

            if status == 413 or (status == 400 and "too large" in body.lower()):
                return {
                    "success": False,
                    "error": (
                        "The request exceeded the Cerebras tokens-per-minute "
                        "allowance. Try a shorter project description, or lower "
                        f"CEREBRAS_MAX_TOKENS in backend/.env. Provider said: {body[:200]}"
                    ),
                }

            if status == 400 and "json" in body.lower() and "valid" in body.lower():
                partial = ""
                try:
                    import json as _json
                    error_obj = _json.loads(ex.response.text).get("error", {})
                    partial = error_obj.get("failed_generation", "")
                except Exception:
                    partial = ""
                if partial:
                    return {"success": True, "data": partial}

            if (status in (400, 404, 410) or "end of life" in body.lower()
                 or "no longer available" in body.lower()) and (
                "model" in body.lower() or "not found" in body.lower() or status == 404
            ):
                return {
                    "success": False,
                    "error": (
                        f"Cerebras rejected the model '{self.model}'. Cerebras prunes "
                        f"its free model catalog periodically, so this name may have "
                        f"been removed. Check the current list at "
                        f"https://inference-docs.cerebras.ai/models and update "
                        f"CEREBRAS_MODEL in backend/config/settings.py. "
                        f"(HTTP {status}: {body})"
                    ),
                }

            if status == 402:
                return {
                    "success": False,
                    "_unavailable": True,
                    "error": (
                        f"Cerebras requires a paid plan for the model "
                        f"'{self.model}' on this account (HTTP 402). Cerebras "
                        f"changes which models are free from time to time. Either "
                        f"pick a different CEREBRAS_MODEL from "
                        f"https://inference-docs.cerebras.ai/models, or set "
                        f"AI_PROVIDER to another provider in backend/.env."
                    ),
                }

            if status == 401:
                return {
                    "success": False,
                    "error": (
                        "Cerebras rejected the API key (HTTP 401). Check "
                        "CEREBRAS_API_KEY in backend/.env, or create a new key at "
                        "https://cloud.cerebras.ai"
                    ),
                    "_unavailable": True,
                }

            return {"success": False, "error": f"{ex} {body}"}

        except requests.RequestException as ex:
            return {"success": False, "error": str(ex)}
        except (KeyError, IndexError) as ex:
            return {"success": False, "error": f"Unexpected Cerebras response format: {ex}"}
