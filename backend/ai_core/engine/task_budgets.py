"""
Per-task output token budgets.

These were tuned for free provider tiers, where a generous reservation
is spent whether or not the model uses it and a whole run can stall on
one oversized request. That trade is right on a free key and wrong on a
paid one: the same numbers silently cap how large a project can be, and
no amount of credit lifts them while they sit hardcoded in the agents.

Every budget is therefore read from the environment with the
free-tier-safe value as the default, so raising the ceiling is a .env
edit rather than a code change.

    AI_BUDGET_FILEMAP=6000      # more files per project
    AI_BUDGET_CODEGEN=4000      # longer individual files
    AI_BUDGET_PLANNER=4000      # more modules
    AI_BUDGET_ARCHITECTURE=5000
    AI_BUDGET_CEO=1200
    AI_BUDGET_REVIEWER=2500

Raising these costs proportionally more per run and makes each request
slower, so they are worth increasing deliberately rather than by
default. The rough conversion is four characters per token: a 2,500
token file map holds roughly 50 file entries, and a 2,200 token code
budget holds roughly 200 lines.
"""

from __future__ import annotations

import os


def _budget(name: str, default: int) -> int:
    """Reads a budget, ignoring anything that is not a positive number."""
    try:
        value = int(os.environ.get(f"AI_BUDGET_{name}", default))
    except (TypeError, ValueError):
        return default
    return value if value > 0 else default


def ceo() -> int:
    return _budget("CEO", 1200)


def planner() -> int:
    return _budget("PLANNER", 2000)


def architecture() -> int:
    return _budget("ARCHITECTURE", 3000)


def filemap() -> int:
    return _budget("FILEMAP", 2500)


def codegen() -> int:
    return _budget("CODEGEN", 2200)


def reviewer() -> int:
    return _budget("REVIEWER", 2500)
