from __future__ import annotations

import json

from .base import BaseValidator, ValidationContext, ValidationResult, ValidationIssue


class PackagingValidator(BaseValidator):
    """
    Checks that the files needed to actually package/ship the project
    exist and are structurally valid: requirements.txt, package.json
    (valid JSON), Dockerfile(s), docker-compose.yml, README.md.
    """

    REQUIRED_BACKEND_FILES = ["requirements.txt", "Dockerfile", ".env.example"]
    REQUIRED_FRONTEND_FILES = ["package.json", "Dockerfile"]
    REQUIRED_ROOT_FILES = ["docker-compose.yml", "README.md", ".gitignore"]

    @property
    def name(self) -> str:
        return "packaging"

    def validate(self, context: ValidationContext) -> ValidationResult:

        issues: list[ValidationIssue] = []
        checks_performed = 0

        for filename in self.REQUIRED_BACKEND_FILES:
            checks_performed += 1
            if not (context.backend_root / filename).exists():
                issues.append(ValidationIssue(
                    kind="missing_packaging_file",
                    file=f"backend/{filename}",
                    message=f"Required packaging file 'backend/{filename}' is missing.",
                ))

        for filename in self.REQUIRED_FRONTEND_FILES:
            checks_performed += 1
            if not (context.frontend_root / filename).exists():
                issues.append(ValidationIssue(
                    kind="missing_packaging_file",
                    file=f"frontend/{filename}",
                    message=f"Required packaging file 'frontend/{filename}' is missing.",
                ))

        for filename in self.REQUIRED_ROOT_FILES:
            checks_performed += 1
            if not (context.project_root / filename).exists():
                issues.append(ValidationIssue(
                    kind="missing_packaging_file",
                    file=filename,
                    message=f"Required packaging file '{filename}' is missing.",
                ))

        package_json = context.frontend_root / "package.json"
        if package_json.exists():
            checks_performed += 1
            try:
                json.loads(package_json.read_text(encoding="utf-8"))
            except json.JSONDecodeError as ex:
                issues.append(ValidationIssue(
                    kind="invalid_packaging_file",
                    file="frontend/package.json",
                    message=f"package.json is not valid JSON: {ex}",
                ))

        requirements = context.backend_root / "requirements.txt"
        if requirements.exists():
            checks_performed += 1
            if not requirements.read_text(encoding="utf-8").strip():
                issues.append(ValidationIssue(
                    kind="invalid_packaging_file",
                    file="backend/requirements.txt",
                    message="requirements.txt is empty.",
                ))

        total = checks_performed or 1
        score = 100.0 * (total - len(issues)) / total

        return ValidationResult(
            validator_name=self.name,
            passed=not issues,
            score=score,
            issues=issues,
        )
