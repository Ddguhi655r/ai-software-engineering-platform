"""
Shared models used by the Workspace module.

This file contains enums and data models that are shared across
WorkspaceState and other workspace components.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any


class WorkflowStatus(str, Enum):
    """Represents the current workflow execution status."""

    PENDING = "Pending"
    RUNNING = "Running"
    COMPLETED = "Completed"
    FAILED = "Failed"
    CANCELLED = "Cancelled"


class LogLevel(str, Enum):
    """Represents log severity."""

    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"


@dataclass(slots=True)
class LogEntry:
    """
    Represents a single execution log.
    """

    message: str
    level: LogLevel = LogLevel.INFO
    agent: str = ""
    timestamp: str = field(
        default_factory=lambda: datetime.utcnow().isoformat()
    )

    def to_dict(self) -> dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "level": self.level.value,
            "agent": self.agent,
            "message": self.message,
        }