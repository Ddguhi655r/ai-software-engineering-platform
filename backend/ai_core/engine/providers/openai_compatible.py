from __future__ import annotations

import os
import time

import requests

from .base_provider import BaseProvider
from .rate_limiter import TokenBudgetLimiter


class OpenAICompatibleProvider(BaseProvider):
    """
    Shared implementation for every provider that exposes an
    OpenAI-style /chat/completions endpoint.

    Groq, Cerebras, OpenRouter and NVIDIA NIM all speak the same
    protocol and fail in the same ways, so the retry/pacing/error
    classification logic lives here once instead of being copied per
    provider. Subclasses only declare their endpoint, key and defaults.

    Errors that cannot be resolved by waiting (bad key, unavailable
    model, exhausted daily quota) are flagged with "_unavailable" so
    FallbackProvider moves to the next provider instead of failing the
    whole generation.
    """

    API_URL = ""
    ENV_KEY = ""
    SIGNUP_URL = ""
    DEFAULT_MODEL = ""
    MAX_TOKENS = 4000
    TOKENS_PER_MINUTE = 8000

    EXTRA_HEADERS: dict = {}

    RATE_LIMIT_MAX_RETRIES = 3
    RATE_LIMIT_BASE_DELAY = 3.0
    RATE_LIMIT_MAX_DELAY = 30.0

    _limiters: dict = {}

    def __init__(self, model: str | None = None):
        self.model = model or self.DEFAULT_MODEL
        self.api_key = os.environ.get(self.ENV_KEY, "")

    @property
    def name(self) -> str:
        return self.__class__.__name__.replace("Provider", "")

    # --------------------------------------------------


    # Conditions that no retry can clear, so the chain should move on
    # rather than spend its attempts here.
    _TERMINAL_ERROR_HINTS = (
        "insufficient",
        "credit",
        "quota",
        "billing",
        "payment",
        "not enough",
        "exceeded",
        "rate limit",
        "per day",
        "daily",
    )

    def _error_from_body(self, data: dict) -> dict | None:
        """
        Turns a 200-with-an-error-object into a proper provider failure.

        Providers do not agree on this shape: some nest a dict under
        "error", some put a bare string there, some use "message" or
        "detail". All of them are more informative than a KeyError on
        "choices", which is what the caller saw before.
        """

        raw = data.get("error") or data.get("message") or data.get("detail")
        if raw is None:
            return None

        if isinstance(raw, dict):
            message = str(raw.get("message") or raw.get("detail") or raw)
        else:
            message = str(raw)

        lowered = message.lower()
        terminal = any(hint in lowered for hint in self._TERMINAL_ERROR_HINTS)

        return {
            "success": False,
            # Unavailable only when retrying cannot help - out of credit,
            # daily cap reached - so a transient hiccup does not
            # blacklist a provider for the rest of the run.
            "_unavailable": terminal,
            # Either way the fault is this provider's, not the request's,
            # so another provider is worth trying before giving up.
            "_try_next": not terminal,
            "error": f"{self.name}: {message[:300]}",
        }

    def _adopt_working_model(self) -> None:
        """
        Starts from whatever already answered in this run.

        Provider objects are rebuilt for every agent and every generated
        file, so without this each one begins at the configured model,
        fails, and rediscovers the same replacement - doubling the
        requests and the wait.
        """
        from .model_discovery import working_model

        known = working_model(self.name)
        if known and known != self.model:
            self.model = known

    def _models_url(self) -> str:
        """The catalogue endpoint, derived from the chat endpoint."""
        return self.API_URL.rsplit("/chat/completions", 1)[0] + "/models"

    # How many catalogue candidates to try before giving up on the
    # provider. Each one costs a request, so this stays small.
    MAX_MODEL_ATTEMPTS = 3

    def _discover_model(self) -> str | None:
        from .model_discovery import discover, reject

        # The model in hand just failed, so take it out of the running.
        if self.model:
            reject(self.name, self.model)

        return discover(
            self.name,
            self._models_url(),
            headers={"Authorization": f"Bearer {self.api_key}"},
            # OpenRouter mixes paid and free listings; the others do not.
            free_only=self.name == "OpenRouter",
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
                "error": (
                    f"{self.ENV_KEY} is not set. Get a free key at {self.SIGNUP_URL}"
                ),
            }

        budget = min(max_tokens or self.MAX_TOKENS, self.MAX_TOKENS)

        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "max_tokens": budget,
        }

        combined = f"{system_prompt}\n{user_prompt}"
        if "valid JSON" in combined or "Return ONLY valid JSON" in combined:
            payload["response_format"] = {"type": "json_object"}

        self._limiter().acquire(
            TokenBudgetLimiter.estimate_tokens(combined, budget), label=self.name
        )

        result = self._post_with_retry(payload)

        if result.get("success"):
            from .model_discovery import confirm

            confirm(self.name, self.model)

        # The configured model was retired and a live replacement was
        # found. Rebuild the request around it, once.
        # A listed model can still be refused for billing or policy
        # reasons, so walk down the candidate list rather than treating
        # the first refusal as the end of the provider.
        if result.pop("_model_replaced", False) and _attempt < self.MAX_MODEL_ATTEMPTS:
            return self.chat(
                system_prompt,
                user_prompt,
                max_tokens=max_tokens,
                _attempt=_attempt + 1,
            )

        if result.pop("_model_replaced", False):
            # Already retried once and the discovered model failed too.
            # Report it properly rather than returning a bare failure the
            # fallback chain cannot interpret.
            return {
                "success": False,
                "_unavailable": True,
                "error": (
                    f"{self.name} rejected both the configured model and "
                    f"'{self.model}' from its own catalogue. Check "
                    f"{self.SIGNUP_URL}."
                ),
            }

        return result

    # --------------------------------------------------

    @classmethod
    def _limiter(cls) -> TokenBudgetLimiter:
        if cls.__name__ not in cls._limiters:
            cls._limiters[cls.__name__] = TokenBudgetLimiter(cls.TOKENS_PER_MINUTE)
        return cls._limiters[cls.__name__]

    def _post_with_retry(self, payload: dict) -> dict:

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
                        f"{self.name} is still rate limiting after "
                        f"{self.RATE_LIMIT_MAX_RETRIES} retries - its quota has "
                        f"most likely run out."
                    ),
                }

            wait = min(retry_after if retry_after is not None else delay,
                       self.RATE_LIMIT_MAX_DELAY)
            print(f"[{self.name}] Rate limited - retrying in {wait:.0f}s...")
            time.sleep(wait)
            delay *= 2

        return {"success": False, "_unavailable": True, "error": "retry loop ended"}

    def _post_once(self, payload: dict) -> dict:

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            **self.EXTRA_HEADERS,
        }

        data = None

        try:
            response = requests.post(self.API_URL, headers=headers, json=payload, timeout=120)
            response.raise_for_status()
            data = response.json()

            # OpenRouter answers some failures with HTTP 200 and an error
            # object instead of choices - insufficient credits and the
            # free-tier daily cap both arrive this way. Reading only
            # "choices" turned that into a bare KeyError, which reported
            # nothing useful and, worse, stopped the run instead of
            # letting the next provider take over.
            if "choices" not in data:
                failure = self._error_from_body(data)
                if failure:
                    return failure

            content = data["choices"][0]["message"].get("content")

            # Some models return a null body (reasoning-only replies, or an
            # empty tool call). That is a failed generation, not a success -
            # reporting it as success sends None downstream.
            if not content:
                # Marked unavailable so a fallback chain moves on. An empty
                # body means the routed model cannot handle this request
                # (long structured output is the usual trigger), and asking
                # the same provider again just repeats the failure.
                return {
                    "success": False,
                    "_unavailable": True,
                    "error": (
                        f"{self.name} returned an empty message - the model it "
                        f"routed to produced no content for this request."
                    ),
                }

            return {"success": True, "data": content}

        except requests.HTTPError as ex:
            status = ex.response.status_code if ex.response is not None else None
            body = ex.response.text[:400] if ex.response is not None else ""
            lower = body.lower()

            if status == 429:
                if "per day" in lower or "daily" in lower or "quota" in lower:
                    return {
                        "success": False,
                        "_unavailable": True,
                        "error": f"{self.name}'s free quota is exhausted for today.",
                    }
                retry_after = None
                if ex.response is not None:
                    raw = ex.response.headers.get("retry-after")
                    if raw:
                        try:
                            retry_after = float(raw)
                        except ValueError:
                            retry_after = None
                return {"success": False, "_rate_limited": True, "_retry_after": retry_after}

            if status in (401, 403):
                return {
                    "success": False,
                    "_unavailable": True,
                    "error": (
                        f"{self.name} rejected the API key. Check {self.ENV_KEY} in "
                        f"backend/.env, or create a new key at {self.SIGNUP_URL}"
                    ),
                }

            if status == 402:
                return {
                    "success": False,
                    "_unavailable": True,
                    "error": f"{self.name} requires a paid plan for '{self.model}'.",
                }

            # 410 Gone is what a provider returns when a model has been
            # retired outright (NVIDIA does this on a published end-of-life
            # date). Like 404, it can never be resolved by retrying, so the
            # provider is marked unavailable and the chain moves on.
            if (
                status in (404, 410)
                or (status == 400 and "model" in lower)
                or "end of life" in lower
                or "no longer available" in lower
                or "decommission" in lower
            ):
                # Before giving up, ask the provider what this account can
                # actually use. Catalogues change often enough that a
                # hard-coded replacement only defers the same failure.
                replacement = self._discover_model()
                if replacement and replacement != self.model:
                    # Signal upward - chat() owns the retry, because the
                    # payload has to be rebuilt with the new model name.
                    self.model = replacement
                    return {"success": False, "_model_replaced": True}

                return {
                    "success": False,
                    "_unavailable": True,
                    "error": (
                        f"{self.name} rejected the model '{self.model}'. Free model "
                        f"catalogs change often - check {self.SIGNUP_URL} for the "
                        f"current list."
                    ),
                }

            if status == 413:
                return {
                    "success": False,
                    "error": (
                        f"The request exceeded {self.name}'s size limit. Try a "
                        f"shorter project description."
                    ),
                }

            if status == 400 and "json_validate_failed" in lower:
                try:
                    import json as _json
                    partial = (
                        _json.loads(ex.response.text).get("error", {}).get("failed_generation", "")
                    )
                    if partial:
                        return {"success": True, "data": partial}
                except Exception:
                    pass

            return {"success": False, "error": f"{ex} {body}"}

        except requests.RequestException as ex:
            return {"success": False, "_unavailable": True, "error": str(ex)}
        except (KeyError, IndexError) as ex:
            # The body was neither a completion nor a recognised error.
            # Treat it as this provider being unusable rather than
            # ending the run, and include the body so the cause is
            # visible instead of just the missing key name.
            return {
                "success": False,
                "_unavailable": True,
                "error": (
                    f"{self.name} returned an unexpected response ({ex}). "
                    f"Body: {str(data)[:200]}"
                ),
            }
