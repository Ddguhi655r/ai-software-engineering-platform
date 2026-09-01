"""
Backwards-compatible import path.

The canonical implementation lives in ai_core.engine.utils.json_utils;
this module simply re-exports it so both import paths keep working
without maintaining two copies of the same logic.
"""

from ai_core.engine.utils.json_utils import JSONUtils

__all__ = ["JSONUtils"]
