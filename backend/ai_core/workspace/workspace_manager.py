"""
Backwards-compatible import path.

The canonical implementation lives in ai_core.managers.workspace_manager;
this module re-exports it so both import paths keep working without
maintaining two copies of the same class.
"""

from ai_core.managers.workspace_manager import WorkspaceManager

__all__ = ["WorkspaceManager"]
