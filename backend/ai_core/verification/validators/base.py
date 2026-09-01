from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path

from ai_core.verification.project_map import ProjectMap


@dataclass
class ValidationIssue:
    kind: str            # e.g. "syntax_error", "missing_file", "missing_symbol"
    file: str
    message: str
    target_file: str | None = None
    symbol: str | None = None   # the specific name that was missing/unresolved
    severity: str = "error"   # "error" | "warning"


@dataclass
class ValidationResult:
    validator_name: str
    passed: bool
    score: float                      # 0-100
    issues: list[ValidationIssue] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)


@dataclass
class ValidationContext:
    """
    Shared, read-only context every validator receives. project_map is
    built exactly once by ASTAnalyzer and reused by all validators, so
    the project is never re-parsed per validator.
    """

    project_root: Path
    backend_root: Path
    frontend_root: Path
    known_apps: set[str]
    project_map: ProjectMap


class BaseValidator(ABC):
    """
    Single Responsibility Principle: each validator checks exactly one
    concern and returns a ValidationResult. Validators never fix
    anything themselves and never call the AI - that is AutoFixEngine's
    job, run only after the full validator chain has reported back.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        ...

    @abstractmethod
    def validate(self, context: ValidationContext) -> ValidationResult:
        ...
