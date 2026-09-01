"""
Sanity-checks API key formats before any network call.

A wrong-format key fails identically to an exhausted quota or a retired
model - the provider just reports "unavailable" - so a mistyped or
wrong-service key can hide for an entire run. Every provider here uses a
stable, published key prefix, which makes the mistake cheap to catch up
front and impossible to confuse with a genuine outage.

This only warns. It never blocks a call, because prefixes can change and
a false warning must not stop a working key from being used.
"""

from __future__ import annotations

import os

# provider -> (env var, accepted prefixes, where to get a real key)
#
# Gemini accepts two prefixes. Google began issuing "AQ." keys in 2026 to
# replace the long-standing "AIza" format, and both are valid against the
# native generativelanguage endpoint this project uses. An earlier version
# of this file warned that "AQ." was the wrong format - it is not, and the
# warning sent a user chasing a perfectly good key.
KEY_FORMATS: dict[str, tuple[str, tuple[str, ...], str]] = {
    "Gemini": (
        "GEMINI_API_KEY",
        ("AIza", "AQ."),
        "https://aistudio.google.com/apikey",
    ),
    "OpenRouter": (
        "OPENROUTER_API_KEY",
        ("sk-or-",),
        "https://openrouter.ai/keys",
    ),
    "Groq": (
        "GROQ_API_KEY",
        ("gsk_",),
        "https://console.groq.com/keys",
    ),
    "NVIDIA": (
        "NVIDIA_API_KEY",
        ("nvapi-",),
        "https://build.nvidia.com",
    ),
    "Cerebras": (
        "CEREBRAS_API_KEY",
        ("csk-",),
        "https://cloud.cerebras.ai",
    ),
}


def check_key(provider_name: str) -> str | None:
    """Returns a human-readable warning, or None when the key looks right."""

    entry = KEY_FORMATS.get(provider_name)
    if not entry:
        return None

    env_var, prefixes, source = entry
    key = (os.environ.get(env_var) or "").strip()

    if not key or any(key.startswith(p) for p in prefixes):
        return None

    expected = " or ".join(f"'{p}'" for p in prefixes)
    return (
        f"{provider_name}: {env_var} starts with '{key[:6]}...' but "
        f"{provider_name} keys start with {expected}. This may be a key for "
        f"a different service. If it works, ignore this. Otherwise get one "
        f"at {source}"
    )


def report_all() -> list[str]:
    """Warnings for every configured key that looks wrong."""
    warnings = []
    for provider_name in KEY_FORMATS:
        warning = check_key(provider_name)
        if warning:
            warnings.append(warning)
    return warnings
