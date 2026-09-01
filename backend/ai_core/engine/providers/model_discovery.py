"""
Finds a working model when the configured one has been retired.

Free model catalogues change constantly. Over the course of this
project NVIDIA retired a model on a published end-of-life date, Cerebras
moved one behind a paid plan, Google blocked an existing model for newly
issued keys, and an OpenRouter free listing disappeared. Every one of
those failures looked identical from the outside: HTTP 404, "model not
found", and a dead provider.

Hard-coding a replacement only resets the clock until the next removal.
Every provider here exposes a models endpoint, so instead of guessing,
ask: list what the account can actually use today, pick a sensible one,
and retry. The discovered name is cached for the process so the lookup
happens at most once per provider per run.

This never invents a model name. If the listing cannot be read, it
returns None and the caller falls through to the next provider exactly
as before.
"""

from __future__ import annotations

import threading

import requests

# Substrings that disqualify a model for writing source code. These are
# real catalogue entries that would otherwise be picked by name length
# or list order alone.
_UNSUITABLE = (
    "embed",
    "rerank",
    "vision",
    "image",
    "audio",
    "tts",
    "whisper",
    "speech",
    "moderation",
    "guard",
    "safety",
    "video",
    "veo",
    "imagen",
)

# Domain-specialised models. A finance or medical tune answers a coding
# prompt badly, and a real catalogue returned "ling-3.0-flash-fin" as the
# best match purely because its name contains "flash".
_SPECIALISED = (
    "-fin",
    "-med",
    "-law",
    "-legal",
    "-math",
    "-bio",
    "-chem",
    "-sql",
    "-translate",
)

# Preference order, by how reliably a model follows a strict output
# format - which is what this platform asks of it on every call.
#
# Parameter counts used to be in this list, and a real run chose a
# 120B model on that basis which then returned the file map in a
# different shape on three consecutive attempts. Size is not
# instruction-following, and ranking on it picked the wrong model with
# confidence. Named families that are known to hold a schema come
# first; everything else is left unranked rather than guessed at from
# its size.
_PREFERRED = (
    "gpt-oss-120b",
    "llama-3.3-70b",
    "llama-3.1-70b",
    "qwen-3-coder",
    "qwen3-coder",
    "qwen-2.5-coder",
    "deepseek-v3",
    "deepseek-chat",
    "mistral-large",
    "gemini-2.5-flash",
    "flash-lite",
)

_cache: dict[str, list[str]] = {}
_rejected: dict[str, set[str]] = {}

# The model that actually answered. Without this, every new provider
# instance starts from the configured (dead) model again, so each call
# spent one doomed request rediscovering the same replacement - visible
# in a real run as the identical "Trying X" line before every agent.
_working: dict[str, str] = {}
_lock = threading.Lock()


def _is_suitable(model_id: str) -> bool:
    lowered = model_id.lower()
    if any(bad in lowered for bad in _UNSUITABLE):
        return False
    # Strip a trailing ":free" so "...-fin:free" is still caught.
    base = lowered.split(":")[0]
    return not any(base.endswith(tag) or f"{tag}-" in base for tag in _SPECIALISED)


def _rank(model_id: str) -> int:
    """Lower is better. Unmatched models sort after every preference."""
    lowered = model_id.lower()
    for index, wanted in enumerate(_PREFERRED):
        if wanted in lowered:
            return index
    return len(_PREFERRED)


def rank_candidates(model_ids: list[str], free_only: bool = False) -> list[str]:
    """
    All usable models, best first.

    A catalogue lists what exists, not what this account may call: a
    listed model can still be refused for billing, region or policy
    reasons. Returning an ordered list lets the caller try the next one
    instead of treating the first refusal as the end of the provider.
    """

    candidates = [m for m in model_ids if m and _is_suitable(m)]

    if free_only:
        free = [m for m in candidates if m.endswith(":free")]
        # Only narrow to free listings when some exist, so a paid
        # account is not left with nothing.
        if free:
            candidates = free

    return sorted(candidates, key=lambda m: (_rank(m), len(m)))


def choose(model_ids: list[str], free_only: bool = False) -> str | None:
    """The single best model id, or None."""
    ranked = rank_candidates(model_ids, free_only=free_only)
    return ranked[0] if ranked else None


def _extract_ids(payload: dict) -> list[str]:
    """Reads model ids from either the OpenAI or the Gemini list shape."""

    ids: list[str] = []

    # OpenAI-compatible: {"data": [{"id": "..."}]}
    for entry in payload.get("data") or []:
        if isinstance(entry, dict) and entry.get("id"):
            ids.append(str(entry["id"]))

    # Gemini: {"models": [{"name": "models/...", "supportedGenerationMethods": [...]}]}
    for entry in payload.get("models") or []:
        if not isinstance(entry, dict):
            continue
        name = entry.get("name") or ""
        methods = entry.get("supportedGenerationMethods")
        # A model that cannot generate content is useless here even if
        # its name looks right.
        if methods is not None and "generateContent" not in methods:
            continue
        ids.append(str(name).removeprefix("models/"))

    return ids


def confirm(provider_name: str, model_id: str) -> None:
    """Records the model that answered, so later calls start with it."""
    with _lock:
        _working[provider_name] = model_id


def working_model(provider_name: str) -> str | None:
    """The model known to work for this provider in this run, if any."""
    with _lock:
        return _working.get(provider_name)


def reject(provider_name: str, model_id: str) -> None:
    """Records that a discovered model was refused, so it is not offered again."""
    with _lock:
        _rejected.setdefault(provider_name, set()).add(model_id)


def discover(
    provider_name: str,
    list_url: str,
    headers: dict | None = None,
    free_only: bool = False,
    timeout: int = 20,
) -> str | None:
    """
    Returns the best usable model id not already refused, or None.

    The catalogue is fetched at most once per provider per run. Being
    listed does not mean the account may call it - billing, region and
    policy all refuse listed models - so each refusal is remembered and
    the next candidate is offered instead of giving up on the provider.
    """

    with _lock:
        cached = _cache.get(provider_name)

    if cached is None:
        try:
            response = requests.get(list_url, headers=headers or {}, timeout=timeout)
            response.raise_for_status()
            model_ids = _extract_ids(response.json())
            cached = rank_candidates(model_ids, free_only=free_only)
        except (requests.RequestException, ValueError):
            # A failed lookup must not mask the original error - the
            # caller reports that and moves to the next provider.
            cached = []

        with _lock:
            _cache[provider_name] = cached

    with _lock:
        refused = _rejected.get(provider_name, set())

    remaining = [m for m in cached if m not in refused]
    if not remaining:
        return None

    chosen = remaining[0]
    print(
        f"[AI] {provider_name}: model rejected. Trying '{chosen}' from the "
        f"live catalogue ({len(remaining)} candidate(s) left).\n"
        f"      Set the working one in backend/.env to skip this lookup."
    )
    return chosen


def reset_cache() -> None:
    """Used by tests."""
    with _lock:
        _cache.clear()
        _rejected.clear()
        _working.clear()
