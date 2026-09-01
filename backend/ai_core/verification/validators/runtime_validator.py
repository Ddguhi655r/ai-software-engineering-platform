from __future__ import annotations

from ai_core.verification.runtime_verifier import RuntimeVerifier
from ai_core.verification.fastapi_verifier import FastAPIVerifier
from .base import BaseValidator, ValidationContext, ValidationResult, ValidationIssue


class RuntimeValidator(BaseValidator):
    """
    Wraps RuntimeVerifier (which does the actual subprocess execution)
    so runtime verification participates in the same validator interface
    as the static checks, keeping ValidationEngine uniform. The heavy
    lifting stays in RuntimeVerifier - this class only adapts its report
    into a ValidationResult.
    """

    def __init__(self):
        self.verifier = RuntimeVerifier()
        self.fastapi_verifier = FastAPIVerifier()

    @property
    def name(self) -> str:
        return "runtime"

    def validate(self, context: ValidationContext) -> ValidationResult:

        # A FastAPI project has no manage.py, so it needs its own runtime
        # checks. Detected from the generated tree rather than passed in,
        # so the validator stays usable standalone.
        is_fastapi = (context.backend_root / "app" / "main.py").exists()
        verifier = self.fastapi_verifier if is_fastapi else self.verifier

        report = verifier.verify(context.backend_root)
        self.last_report = report  # consumed by the pipeline for detailed step logging

        total = len(report.steps) or 1
        failed = [s for s in report.steps if not s.success and not s.skipped]
        score = 100.0 * (total - len(failed)) / total

        issues = [
            ValidationIssue(
                kind="runtime_failure",
                file="backend/",
                message=f"'{step.name}' failed:\n{step.output[-800:]}",
            )
            for step in failed
        ]

        return ValidationResult(
            validator_name=self.name,
            passed=report.passed,
            score=score,
            issues=issues,
        )
