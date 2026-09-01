from __future__ import annotations

from .base import BaseValidator, ValidationContext, ValidationResult, ValidationIssue


class SyntaxValidator(BaseValidator):
    """
    Checks every backend .py file parsed without a syntax error, using
    the syntax_error field ASTAnalyzer already recorded per file (a
    single ast.parse() per file, not repeated here).
    """

    @property
    def name(self) -> str:
        return "syntax"

    def validate(self, context: ValidationContext) -> ValidationResult:

        files = context.project_map.files
        issues = []

        for path, file_map in files.items():
            if file_map.syntax_error:
                issues.append(ValidationIssue(
                    kind="syntax_error",
                    file=path.relative_to(context.project_root).as_posix(),
                    message=f"Syntax error: {file_map.syntax_error}",
                ))

        total = len(files) or 1
        score = 100.0 * (total - len(issues)) / total

        return ValidationResult(
            validator_name=self.name,
            passed=not issues,
            score=score,
            issues=issues,
        )
