from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .project_map import ASTAnalyzer
from .validators import (
    ValidationContext, ValidationResult,
    SyntaxValidator, ImportValidator, DependencyValidator,
    CrossFileValidator, EmptyFileValidator, ModelReferenceValidator, FrameworkValidator, RuntimeValidator, PackagingValidator,
)


@dataclass
class EngineReport:
    results: dict[str, ValidationResult] = field(default_factory=dict)
    stopped_early_at: str | None = None

    @property
    def passed(self) -> bool:
        return all(r.passed for r in self.results.values())

    def all_issues(self):
        for result in self.results.values():
            yield from result.issues

    def all_warnings(self) -> list[str]:
        warnings = []
        for result in self.results.values():
            warnings.extend(result.warnings)
        return warnings


class ValidationEngine:
    """
    Runs the full validator chain in a fixed order: Syntax -> Import ->
    Dependency -> Cross File -> Framework -> Runtime -> Packaging.

    Static validators (syntax/import/cross_file/framework) run first
    since they're fast (pure AST analysis, no subprocess). If any of
    them find blocking issues, the engine stops before Runtime -
    actually executing pip install / manage.py against code we already
    know is broken wastes real time for no benefit. Once static checks
    are clean, Runtime and Packaging run too.
    """

    STATIC_STAGE = ("syntax", "imports", "dependencies", "cross_file", "empty_files", "model_references", "framework")

    def __init__(self):
        self.ast_analyzer = ASTAnalyzer()
        self.syntax_validator = SyntaxValidator()
        self.import_validator = ImportValidator()
        self.dependency_validator = DependencyValidator()
        self.cross_file_validator = CrossFileValidator()
        self.empty_file_validator = EmptyFileValidator()
        self.model_reference_validator = ModelReferenceValidator()
        self.framework_validator = FrameworkValidator()
        self.runtime_validator = RuntimeValidator()
        self.packaging_validator = PackagingValidator()

    def run(self, project_root: Path, backend_root: Path, frontend_root: Path, known_apps: set[str]) -> EngineReport:

        project_map = self.ast_analyzer.analyze(backend_root, known_apps)

        context = ValidationContext(
            project_root=project_root,
            backend_root=backend_root,
            frontend_root=frontend_root,
            known_apps=known_apps,
            project_map=project_map,
        )

        report = EngineReport()

        for validator in (
            self.syntax_validator,
            self.import_validator,
            self.dependency_validator,
            self.cross_file_validator,
            self.empty_file_validator,
            self.model_reference_validator,
            self.framework_validator,
        ):
            result = validator.validate(context)
            report.results[validator.name] = result

        static_passed = all(
            report.results[name].passed for name in self.STATIC_STAGE
        )

        if not static_passed:
            report.stopped_early_at = "runtime"
            return report

        report.results["runtime"] = self.runtime_validator.validate(context)

        if not report.results["runtime"].passed:
            report.stopped_early_at = "packaging"
            return report

        report.results["packaging"] = self.packaging_validator.validate(context)

        return report
