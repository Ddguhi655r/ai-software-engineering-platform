from __future__ import annotations

import os
import time

import requests
from django.conf import settings

from .base_provider import BaseProvider
from .rate_limiter import TokenBudgetLimiter


class GroqProvider(BaseProvider):
    """
    Groq chat completion provider (OpenAI-compatible API).

    Recommended free option for this platform: the free tier requires no
    credit card, Groq does not train on submitted data, and it serves
    large open-weight models that follow strict-JSON instructions far
    more reliably than small "flash-lite" class models. It also supports
    native JSON mode, which this provider enables automatically when the
    prompt asks for JSON.

    Rate limiting (HTTP 429) is handled here rather than surfaced to the
    user: on a free tier it is an expected, temporary condition, so the
    correct behaviour is to wait and retry - honouring the server's own
    Retry-After header when it sends one - instead of failing a
    generation the user has already waited on.
    """

    API_URL = "https://api.groq.com/openai/v1/chat/completions"

    # Groq's free tier caps tokens-per-minute (8000 TPM on the default
    # on-demand tier), and that budget covers the prompt AND the
    # completion. Asking for a completion larger than the whole budget is
    # rejected outright with HTTP 413 before the model even runs, so this
    # must stay comfortably under the limit. Override with GROQ_MAX_TOKENS
    # if you upgrade your Groq tier.
    MAX_TOKENS = int(os.environ.get("GROQ_MAX_TOKENS", "4000"))

    # Groq's free tier is ~8,000 tokens/minute (prompt + completion).
    # Pacing against this proactively avoids the 429-and-backoff storm
    # that otherwise dominates a full generation run.
    TOKENS_PER_MINUTE = int(os.environ.get("GROQ_TPM", "8000"))

    # Shared across every GroqProvider instance, since the limit applies
    # per account, not per object.
    _limiter: TokenBudgetLimiter | None = None

    RATE_LIMIT_MAX_RETRIES = 4
    RATE_LIMIT_BASE_DELAY = 3.0    # seconds; doubles each attempt
    RATE_LIMIT_MAX_DELAY = 30.0

    def __init__(self, model: str | None = None):
        self.model = model or getattr(settings, "GROQ_MODEL", "openai/gpt-oss-120b")
        self.api_key = os.environ.get("GROQ_API_KEY", "")

    @property
    def name(self) -> str:
        return "Groq"

    # --------------------------------------------------

    def chat(self, system_prompt: str, user_prompt: str, max_tokens: int | None = None) -> dict:

        if not self.api_key:
            return {
                "success": False,
                "error": (
                    "GROQ_API_KEY environment variable is not set. "
                    "Get a free key (no credit card) at https://console.groq.com/keys"
                ),
            }

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            # The architecture and file-map responses are long. Without an
            # explicit limit the provider's small default truncates them
            # mid-object, which JSON mode then rejects outright with
            # json_validate_failed instead of returning the partial text.
            "max_tokens": min(max_tokens or self.MAX_TOKENS, self.MAX_TOKENS),
        }

        # Groq supports OpenAI-style JSON mode. Enabling it when JSON is
        # requested makes malformed-JSON responses essentially impossible,
        # which is the main failure mode of weaker free models.
        combined = f"{system_prompt}\n{user_prompt}"
        if "valid JSON" in combined or "Return ONLY valid JSON" in combined:
            payload["response_format"] = {"type": "json_object"}

        limiter = self._get_limiter()
        estimated = TokenBudgetLimiter.estimate_tokens(
            combined, min(max_tokens or self.MAX_TOKENS, self.MAX_TOKENS)
        )
        limiter.acquire(estimated, label="Groq")

        return self._post_with_rate_limit_retry(payload)

    # --------------------------------------------------

    @classmethod
    def _get_limiter(cls) -> TokenBudgetLimiter:
        if cls._limiter is None or cls._limiter.limit != int(cls.TOKENS_PER_MINUTE * TokenBudgetLimiter.SAFETY_MARGIN):
            cls._limiter = TokenBudgetLimiter(cls.TOKENS_PER_MINUTE)
        return cls._limiter

    def _post_with_rate_limit_retry(self, payload: dict) -> dict:

        delay = self.RATE_LIMIT_BASE_DELAY

        for attempt in range(1, self.RATE_LIMIT_MAX_RETRIES + 1):

            result = self._post_once(payload)

            if not result.pop("_rate_limited", False):
                result.pop("_retry_after", None)
                return result

            retry_after = result.pop("_retry_after", None)
            self._get_limiter().record_actual(self.MAX_TOKENS // 2)

            if attempt == self.RATE_LIMIT_MAX_RETRIES:
                return {
                    "success": False,
                    # Treated as unavailable so a fallback chain switches
                    # providers. Persistent 429s usually mean the DAILY
                    # quota is gone, and no amount of waiting inside this
                    # request will fix that.
                    "_unavailable": True,
                    "error": (
                        f"Groq is still rate limiting after "
                        f"{self.RATE_LIMIT_MAX_RETRIES} automatic retries - the "
                        f"daily free quota (~1,000 requests) has most likely run "
                        f"out."
                    ),
                }

            wait = retry_after if retry_after is not None else delay
            print(
                f"[Groq] Rate limited - retrying in {min(wait, self.RATE_LIMIT_MAX_DELAY):.0f}s "
                f"(attempt {attempt + 1}/{self.RATE_LIMIT_MAX_RETRIES})..."
            )
            time.sleep(min(wait, self.RATE_LIMIT_MAX_DELAY))
            delay *= 2

        return {"success": False, "error": "Groq rate limit retry loop exited unexpectedly."}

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

            if status == 429 and (
                "per day" in body.lower() or "daily" in body.lower()
            ):
                return {
                    "success": False,
                    "_unavailable": True,
                    "error": (
                        "Groq's daily free quota is exhausted. It resets every "
                        "24 hours. Switching to another provider if one is "
                        f"configured. Provider said: {body[:200]}"
                    ),
                }

            if status == 429:
                retry_after = None
                if ex.response is not None:
                    raw = ex.response.headers.get("retry-after")
                    if raw:
                        try:
                            retry_after = float(raw)
                        except ValueError:
                            retry_after = None
                return {
                    "success": False,
                    "_rate_limited": True,
                    "_retry_after": retry_after,
                }

            if status == 413:
                return {
                    "success": False,
                    "error": (
                        "The request was larger than your Groq tokens-per-minute "
                        "allowance (HTTP 413). Try a shorter project description, "
                        "wait a minute for the allowance to reset, or lower "
                        "GROQ_MAX_TOKENS in backend/.env. "
                        f"Provider said: {body[:200]}"
                    ),
                }

            if status == 400 and "json_validate_failed" in body:
                # JSON mode rejected the model's own output because it was
                # truncated. Groq returns the partial text in
                # "failed_generation" - hand that back so the JSON repair
                # and retry logic in AIEngine/ResponseParser can work with
                # it, rather than losing the whole response.
                partial = ""
                try:
                    import json as _json
                    partial = (
                        _json.loads(ex.response.text)
                        .get("error", {})
                        .get("failed_generation", "")
                    )
                except Exception:
                    partial = ""

                if partial:
                    return {"success": True, "data": partial}

                return {
                    "success": False,
                    "error": (
                        "The model could not produce valid JSON for this request "
                        "(the response was most likely truncated). Try a shorter "
                        "project description, or switch AI_PROVIDER in "
                        "backend/.env to a model with a larger output limit."
                    ),
                }

            if (status in (400, 404, 410) or "end of life" in body.lower()
                 or "no longer available" in body.lower()) and (
                "model" in body.lower() or "decommission" in body.lower() or status == 404
            ):
                return {
                    "success": False,
                    "error": (
                        f"Groq rejected the model '{self.model}'. Groq retires models "
                        f"on a rolling basis, so this name has most likely been "
                        f"deprecated. Check the current list at "
                        f"https://console.groq.com/docs/deprecations and update "
                        f"GROQ_MODEL in backend/config/settings.py. "
                        f"(HTTP {status}: {body})"
                    ),
                    "_unavailable": True,
                }

            if status == 401:
                return {
                    "success": False,
                    "error": (
                        "Groq rejected the API key (HTTP 401). Check GROQ_API_KEY in "
                        "backend/.env, or create a new key at "
                        "https://console.groq.com/keys"
                    ),
                    "_unavailable": True,
                }

            return {"success": False, "error": f"{ex} {body}"}

        except requests.RequestException as ex:
            return {"success": False, "error": str(ex)}
        except (KeyError, IndexError) as ex:
            return {"success": False, "error": f"Unexpected Groq response format: {ex}"}
