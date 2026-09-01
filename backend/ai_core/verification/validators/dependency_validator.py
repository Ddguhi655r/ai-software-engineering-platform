from __future__ import annotations

from ai_core.verification.dependency_resolver import DependencyResolver
from .base import BaseValidator, ValidationContext, ValidationResult, ValidationIssue


class DependencyValidator(BaseValidator):
    """
    Resolves every external import actually found by ASTAnalyzer to a
    real pip package name via DependencyResolver (a fixed internal
    mapping table - never the AI). Never fails the pipeline by itself
    (an unrecognized import is not a bug in the generated code), but
    reports unknown packages as warnings so they are visible in the
    final report. The resolved package set is exposed on the result for
    RequirementsBuilder to consume.
    """

    def __init__(self):
        self.resolver = DependencyResolver()

    @property
    def name(self) -> str:
        return "dependencies"

    def validate(self, context: ValidationContext) -> ValidationResult:

        external_imports: set[str] = set()
        for file_map in context.project_map.files.values():
            external_imports |= file_map.external_imports

        resolution = self.resolver.resolve(external_imports)
        self.last_resolution = resolution  # consumed by the pipeline to build requirements.txt

        warnings = [
            f"Unrecognized import '{name}' - assumed pip package name "
            f"'{name}', please verify."
            for name in sorted(resolution.unknown_imports)
        ]

        total = len(external_imports) or 1
        score = 100.0 * (total - len(resolution.unknown_imports)) / total

        return ValidationResult(
            validator_name=self.name,
            passed=True,
            score=score,
            issues=[],
            warnings=warnings,
        )
