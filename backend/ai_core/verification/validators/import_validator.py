from __future__ import annotations

from .base import BaseValidator, ValidationContext, ValidationResult, ValidationIssue


class ImportValidator(BaseValidator):
    """
    Verifies every local import (from .X import Y / from app.X import Y)
    actually resolves to a file that exists on disk. Purely structural -
    does not check whether the imported *symbol* exists (that is
    CrossFileValidator's job), only whether the target *file* exists.
    """

    @property
    def name(self) -> str:
        return "imports"

    def validate(self, context: ValidationContext) -> ValidationResult:

        issues = []
        total_imports = 0

        for path, file_map in context.project_map.files.items():
            if file_map.syntax_error:
                continue

            rel_file = path.relative_to(context.project_root).as_posix()

            for local_import in file_map.local_imports:
                total_imports += 1

                if not local_import.target_file.exists():
                    issues.append(ValidationIssue(
                        kind="missing_file",
                        file=rel_file,
                        message=(
                            f"Imports '{local_import.target_file.name}' "
                            f"(as '{local_import.imported_name or local_import.alias}') "
                            f"which does not exist."
                        ),
                        target_file=local_import.target_file.relative_to(context.project_root).as_posix(),
                        symbol=local_import.imported_name or local_import.alias,
                    ))

        total = total_imports or 1
        score = 100.0 * (total - len(issues)) / total

        return ValidationResult(
            validator_name=self.name,
            passed=not issues,
            score=score,
            issues=issues,
        )
