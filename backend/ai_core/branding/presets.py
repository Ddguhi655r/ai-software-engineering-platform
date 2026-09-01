"""
Look and branding for generated projects.

Generated frontends came out with colours written inline - `#eee` on a
border here, `#ddd` on a button there - which is fine for proving the
code runs and useless for handing to a client. Anyone delivering the
same system to two customers needs each to carry its own name, colours
and contact details, and editing every generated file by hand to get
there defeats the point of generating it.

Presets are fixed data rather than model output. A palette has to meet
contrast requirements and stay coherent across every screen; that is a
constraint to satisfy, not a question to ask a language model, and a
generated palette would vary between runs of the same idea.
"""

from __future__ import annotations

import re

# Each preset carries a full set of tokens so the generated CSS never has
# to guess a value. Text colours are chosen against their own surface:
# "on_primary" sits on "primary", not on the page background.
THEME_PRESETS: dict[str, dict] = {
    "indigo": {
        "label": "Indigo",
        "description": "Calm and professional. A safe default for business systems.",
        "primary": "#4f46e5",
        "primary_dark": "#4338ca",
        "on_primary": "#ffffff",
        "accent": "#f59e0b",
        "background": "#f7f8fc",
        "surface": "#ffffff",
        "text": "#1a1c23",
        "muted": "#5b6070",
        "border": "#e2e5ee",
        "danger": "#dc2626",
        "success": "#16a34a",
        "radius": "10px",
        "font": "'Inter', 'Segoe UI', system-ui, sans-serif",
    },
    "emerald": {
        "label": "Emerald",
        "description": "Fresh and clinical. Suits health, education and public services.",
        "primary": "#047857",
        "primary_dark": "#065f46",
        "on_primary": "#ffffff",
        "accent": "#0891b2",
        "background": "#f4faf7",
        "surface": "#ffffff",
        "text": "#10241c",
        "muted": "#4a6159",
        "border": "#d7e8e0",
        "danger": "#b91c1c",
        "success": "#15803d",
        "radius": "8px",
        "font": "'Inter', 'Segoe UI', system-ui, sans-serif",
    },
    "slate": {
        "label": "Slate",
        "description": "Restrained and neutral. Lets data and tables lead.",
        "primary": "#334155",
        "primary_dark": "#1e293b",
        "on_primary": "#ffffff",
        "accent": "#0ea5e9",
        "background": "#f8fafc",
        "surface": "#ffffff",
        "text": "#0f172a",
        "muted": "#5a677d",
        "border": "#e2e8f0",
        "danger": "#dc2626",
        "success": "#16a34a",
        "radius": "6px",
        "font": "'Inter', 'Segoe UI', system-ui, sans-serif",
    },
    "amber": {
        "label": "Amber",
        "description": "Warm and approachable. Works for retail and hospitality.",
        "primary": "#b45309",
        "primary_dark": "#92400e",
        "on_primary": "#ffffff",
        "accent": "#0f766e",
        "background": "#fdf9f3",
        "surface": "#ffffff",
        "text": "#26200f",
        "muted": "#6b5b43",
        "border": "#eee0cc",
        "danger": "#c2410c",
        "success": "#15803d",
        "radius": "12px",
        "font": "'Inter', 'Segoe UI', system-ui, sans-serif",
    },
    "midnight": {
        "label": "Midnight",
        "description": "Dark interface. Easier on the eyes for long shifts.",
        "primary": "#6366f1",
        "primary_dark": "#4f46e5",
        "on_primary": "#ffffff",
        "accent": "#22d3ee",
        "background": "#0f1117",
        "surface": "#171a23",
        "text": "#e8eaf2",
        "muted": "#9aa1b4",
        "border": "#262b38",
        "danger": "#f87171",
        "success": "#4ade80",
        "radius": "10px",
        "font": "'Inter', 'Segoe UI', system-ui, sans-serif",
    },
    "rose": {
        "label": "Rose",
        "description": "Distinctive and modern. Suits studios and personal brands.",
        "primary": "#be123c",
        "primary_dark": "#9f1239",
        "on_primary": "#ffffff",
        "accent": "#7c3aed",
        "background": "#fdf6f8",
        "surface": "#ffffff",
        "text": "#26101a",
        "muted": "#6d505a",
        "border": "#f0dae1",
        "danger": "#b91c1c",
        "success": "#15803d",
        "radius": "14px",
        "font": "'Inter', 'Segoe UI', system-ui, sans-serif",
    },
}

DEFAULT_THEME = "indigo"

# Branding text is written straight into generated source, so anything
# that could close a string or open a tag is rejected rather than
# escaped - there is no legitimate brand name containing a script tag.
_FORBIDDEN = re.compile(r"[<>{}`\\\x00-\x1f]")

_MAX_LENGTHS = {
    "brand_name": 60,
    "tagline": 120,
    "phone": 32,
    "email": 120,
    "address": 160,
    "website": 200,
    "logo_url": 500,
}


def theme(name: str | None) -> dict:
    """The preset by name, falling back to the default."""
    return THEME_PRESETS.get((name or "").lower(), THEME_PRESETS[DEFAULT_THEME])


def _clean(value, limit: int) -> str:
    if not isinstance(value, str):
        return ""
    return _FORBIDDEN.sub("", value).strip()[:limit]


def normalise(branding: dict | None) -> dict:
    """
    Returns branding that is safe to write into generated files.

    Unknown keys are dropped rather than passed through, so a stored
    session cannot smuggle extra fields into a template.
    """

    branding = branding if isinstance(branding, dict) else {}

    cleaned = {
        field: _clean(branding.get(field), limit)
        for field, limit in _MAX_LENGTHS.items()
    }

    requested = str(branding.get("theme", "") or "").lower()
    cleaned["theme"] = requested if requested in THEME_PRESETS else DEFAULT_THEME

    # Only http(s) images. A "javascript:" or "data:" logo would execute
    # or embed arbitrary content in every generated page.
    logo = cleaned.get("logo_url", "")
    if logo and not logo.lower().startswith(("http://", "https://")):
        cleaned["logo_url"] = ""

    return cleaned


def css_variables(branding: dict | None) -> str:
    """The generated project's theme.css."""

    settings = normalise(branding)
    tokens = theme(settings["theme"])

    return f""":root {{
  --color-primary: {tokens["primary"]};
  --color-primary-dark: {tokens["primary_dark"]};
  --color-on-primary: {tokens["on_primary"]};
  --color-accent: {tokens["accent"]};
  --color-background: {tokens["background"]};
  --color-surface: {tokens["surface"]};
  --color-text: {tokens["text"]};
  --color-muted: {tokens["muted"]};
  --color-border: {tokens["border"]};
  --color-danger: {tokens["danger"]};
  --color-success: {tokens["success"]};
  --radius: {tokens["radius"]};
  --font-family: {tokens["font"]};
}}

* {{ box-sizing: border-box; }}

body {{
  margin: 0;
  font-family: var(--font-family);
  background: var(--color-background);
  color: var(--color-text);
}}

.app-header {{
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 14px 20px;
  background: var(--color-surface);
  border-bottom: 1px solid var(--color-border);
  flex-wrap: wrap;
}}

.app-header img {{ height: 34px; width: auto; }}

.app-brand {{ font-weight: 700; font-size: 1.05rem; }}
.app-tagline {{ color: var(--color-muted); font-size: .85rem; }}

.app-nav {{ display: flex; gap: 6px; flex-wrap: wrap; }}

.app-nav a {{
  padding: 7px 12px;
  border-radius: var(--radius);
  color: var(--color-muted);
  text-decoration: none;
  font-size: .92rem;
}}

.app-nav a:hover {{ background: var(--color-background); color: var(--color-text); }}

.btn {{
  padding: 8px 14px;
  border-radius: var(--radius);
  border: 1px solid var(--color-border);
  background: var(--color-surface);
  color: var(--color-text);
  cursor: pointer;
  font: inherit;
}}

.btn-primary {{
  background: var(--color-primary);
  border-color: var(--color-primary);
  color: var(--color-on-primary);
}}

.btn-primary:hover {{ background: var(--color-primary-dark); }}

.page {{ padding: 24px 20px; max-width: 1100px; margin: 0 auto; }}

table {{ width: 100%; border-collapse: collapse; background: var(--color-surface); }}
th, td {{ padding: 10px 12px; border-bottom: 1px solid var(--color-border); text-align: start; }}
th {{ font-size: .85rem; color: var(--color-muted); }}

.app-footer {{
  padding: 18px 20px;
  border-top: 1px solid var(--color-border);
  color: var(--color-muted);
  font-size: .88rem;
  display: flex;
  gap: 18px;
  flex-wrap: wrap;
}}

.app-footer a {{ color: var(--color-muted); }}

@media (prefers-reduced-motion: reduce) {{
  * {{ transition: none !important; animation: none !important; }}
}}
"""
