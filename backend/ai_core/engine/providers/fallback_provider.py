from __future__ import annotations

import os
import threading

from django.conf import settings

from .base_provider import BaseProvider


class FallbackProvider(BaseProvider):
    """
    Tries several providers in order and uses the first one that actually
    works.

    Free AI tiers change constantly - models get retired, free quotas
    move behind billing, keys hit daily caps. When that happens the
    failure is not something the user can fix mid-generation, and losing
    the whole run to it is needless. This provider walks an ordered
    chain and moves to the next provider when the current one reports an
    unrecoverable condition (bad/absent key, model unavailable, payment
    required).

    Only unrecoverable states trigger a fallback. Transient conditions
    (rate limits) are still retried inside each provider, and genuine
    model output problems (malformed JSON) are still handled by
    AIEngine, so a working provider is never abandoned for a fixable
    hiccup.
    """

    # A new AIEngine - and therefore a new chain - is built for every
    # agent and every generated file, so instance state is lost on each
    # call. Without shared memory the chain re-tries providers already
    # known to be dead on every single request, which in a real run meant
    # two doomed HTTP calls (and their rate-limit pacing) before each
    # useful one. Both are process-wide and guarded by a lock because
    # code generation runs in parallel threads.
    _dead: dict[str, str] = {}
    _preferred: str | None = None
    _warned_about_keys = False
    _memory_lock = threading.Lock()

    @classmethod
    def reset_memory(cls) -> None:
        """Forget dead providers - used by tests and at the start of a run."""
        with cls._memory_lock:
            cls._dead.clear()
            cls._preferred = None
            cls._warned_about_keys = False

    def __init__(self, chain: list[str] | None = None):
        from .provider_factory import ProviderFactory

        raw_chain = chain or os.environ.get("AI_PROVIDER_CHAIN") or getattr(
            settings, "AI_PROVIDER_CHAIN", "cerebras,groq,gemini"
        )

        if isinstance(raw_chain, str):
            raw_chain = [name.strip() for name in raw_chain.split(",") if name.strip()]

        self.chain: list[BaseProvider] = []
        self.unavailable: list[str] = []

        for provider_name in raw_chain:
            try:
                self.chain.append(ProviderFactory.create_named(provider_name))
            except Exception as ex:
                self.unavailable.append(f"{provider_name} ({ex})")

        self.active: BaseProvider | None = None

        # A wrong-format key fails exactly like an outage, so surface it
        # once at startup rather than letting it hide behind "unavailable".
        with FallbackProvider._memory_lock:
            already_warned = FallbackProvider._warned_about_keys
            FallbackProvider._warned_about_keys = True
        if not already_warned:
            from .key_check import report_all

            for warning in report_all():
                print(f"[AI] Key problem - {warning}")

    @property
    def name(self) -> str:
        if self.active:
            return f"Fallback -> {self.active.name}"
        return "Fallback"

    @property
    def model(self) -> str:
        return getattr(self.active, "model", "") if self.active else ""

    def chat(self, system_prompt: str, user_prompt: str, max_tokens: int | None = None) -> dict:

        if not self.chain:
            return {
                "success": False,
                "error": (
                    "No AI providers could be initialised. Check AI_PROVIDER_CHAIN "
                    "and your API keys in backend/.env. "
                    + ("Details: " + "; ".join(self.unavailable) if self.unavailable else "")
                ),
            }

        with self._memory_lock:
            dead = dict(self._dead)
            preferred = self._preferred

        # Skip providers already proven dead in this process, and try
        # whichever one last worked first.
        live = [p for p in self.chain if p.name not in dead]
        if not live:
            live = self.chain  # everything died - retry rather than give up
            with self._memory_lock:
                self._dead.clear()

        ordered = live
        if preferred:
            ordered = (
                [p for p in live if p.name == preferred]
                + [p for p in live if p.name != preferred]
            )

        problems = [f"{name}: {reason}" for name, reason in dead.items()]

        for provider in ordered:

            if not getattr(provider, "api_key", "1"):
                problems.append(f"{provider.name}: no API key configured")
                continue

            try:
                result = provider.chat(system_prompt, user_prompt, max_tokens=max_tokens)
            except TypeError:
                # Providers without a per-call budget still work.
                result = provider.chat(system_prompt, user_prompt)

            if result.get("success"):
                with self._memory_lock:
                    first_use = FallbackProvider._preferred != provider.name
                    FallbackProvider._preferred = provider.name
                if first_use:
                    print(f"[AI] Using provider: {provider.name}")
                self.active = provider
                return result

            if result.pop("_unavailable", False):
                reason = result.get("error", "unavailable")
                problems.append(f"{provider.name}: {reason}")
                with self._memory_lock:
                    newly_dead = provider.name not in FallbackProvider._dead
                    FallbackProvider._dead[provider.name] = reason
                if newly_dead:
                    # Print the reason once - "unavailable" with no
                    # explanation makes a broken key impossible to spot.
                    print(
                        f"[AI] {provider.name} is unavailable and will be "
                        f"skipped for the rest of this run.\n"
                        f"      Reason: {str(reason)[:200]}"
                    )
                continue

            # A fault in the provider rather than the request - a
            # malformed body, an unrecognised error object. The same
            # prompt may well succeed elsewhere, so try the next one
            # without recording this provider as dead.
            if result.pop("_try_next", False):
                problems.append(f"{provider.name}: {result.get('error', 'failed')}")
                continue

            # A normal failure that would repeat on any provider (a
            # prompt too long, rate limited after its retries). Report it
            # rather than silently burning through every remaining key.
            self.active = provider
            return result

        return {
            "success": False,
            "error": (
                "Every configured AI provider is unavailable:\n- "
                + "\n- ".join(problems)
                + "\n\nAdd a working key in backend/.env, or set AI_PROVIDER to a "
                "single provider you know works."
            ),
        }
