from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

from .engine import ValidationEngine
from .auto_fix_engine import AutoFixEngine
from .requirements_builder import RequirementsBuilder
from .frontend_verifier import FrontendVerifier
from .docker_verifier import DockerVerifier
from .quality_scorer import QualityScorer
from .verification_reporter import VerificationReporter

MAX_RETRIES = 3


@dataclass
class PipelineResult:
    passed: bool
    log: list[str] = field(default_factory=list)
    quality_score: float = 0.0
    report: dict = field(default_factory=dict)


class VerificationPipeline:
    """
    Orchestrates: ValidationEngine (Syntax -> Import -> Dependency ->
    CrossFile -> Framework -> Runtime -> Packaging) -> if problems ->
    AutoFixEngine (Root Cause Analyzer -> regenerate only the
    responsible file(s) -> rebuild Project Graph if needed) ->
    re-validate, bounded by a single global MAX_RETRIES. The AI is never
    invoked until ValidationEngine has produced a precise diagnostic
    report - AutoFixEngine only ever acts on that report, never on a
    guess, and every unresolved issue carries a concrete technical
    reason instead of a silent "no changes".

    Frontend verification runs after the backend passes. Docker
    verification is always attempted once, best-effort, and never blocks
    or consumes retry budget (Docker may legitimately not be installed
    in the hosting environment).
    """

    def __init__(self):
        self.engine = ValidationEngine()
        self.auto_fix = AutoFixEngine()
        self.requirements_builder = RequirementsBuilder()
        self.frontend_verifier = FrontendVerifier()
        self.docker_verifier = DockerVerifier()
        self.quality_scorer = QualityScorer()
        self.reporter = VerificationReporter()

    def run(self, state, workspace_path: Path) -> PipelineResult:

        backend_root = workspace_path / "backend"
        frontend_root = workspace_path / "frontend"
        known_apps = {
            f.module for f in state.file_map
            if f.generator.startswith("django.") and f.module
        }
        # 'common' is always scaffolded (see ProjectScaffolder) but is not
        # a Django app from the File Map - it must still be treated as a
        # local package, or ASTAnalyzer would misclassify
        # `from common.pagination import ...` as an external dependency.
        known_apps.add("common")

        log: list[str] = []
        errors: list[str] = []
        engine_report = None

        # ---------- Backend: Validation Engine + Auto Fix loop ----------
        for attempt in range(1, MAX_RETRIES + 1):
            log.append(f"=== Attempt {attempt}/{MAX_RETRIES}: backend validation ===")

            # The File Map may have been extended by AutoFixEngine on a
            # previous attempt (a File Map gap) - known_apps must reflect
            # that before re-analyzing.
            known_apps = {
                f.module for f in state.file_map
                if f.generator.startswith("django.") and f.module
            }
            known_apps.add("common")

            # Requirements must be correct BEFORE the runtime stage runs
            # pip install, otherwise the first attempt installs a stale
            # list and every import check fails for a fixable reason.
            self._rebuild_requirements(backend_root)

            engine_report = self.engine.run(workspace_path, backend_root, frontend_root, known_apps)

            self._rebuild_requirements(backend_root)

            for name, result in engine_report.results.items():
                status = "PASS" if result.passed else "FAIL"
                log.append(f"  [{name}] {status} (score {result.score:.0f}%)")
                for issue in result.issues:
                    log.append(f"      - {issue.message}")

            if engine_report.passed:
                log.append("Backend validation passed.")
                break

            if attempt == MAX_RETRIES:
                log.append("Maximum retry count reached for backend validation - stopping.")
                errors.append("Backend validation still failing after maximum retries.")
                break

            log.append("Diagnostic report ready - handing off to AutoFixEngine (Root Cause Analyzer)...")
            summary = self._apply_backend_fix(engine_report, state, workspace_path, backend_root)

            for path in summary.changed_files:
                log.append(f"  regenerated: {path}")

            for item in summary.unresolved:
                log.append(f"  UNRESOLVED [{item['component']}]: {item['reason']}")
                errors.append(f"{item['component']}: {item['reason']}")

            if not summary.has_changes:
                log.append(
                    "AutoFixEngine could not change anything this attempt - "
                    "see the UNRESOLVED reasons above for exactly why."
                )
                break

        backend_passed = bool(engine_report and engine_report.passed)

        # ---------- Frontend verification (only if backend passed) ----------
        frontend_passed = False
        if backend_passed:
            frontend_passed = self._run_frontend_stage(frontend_root, log, errors)
        else:
            log.append("Skipping frontend verification - backend did not pass.")

        # ---------- Docker verification: best-effort, never blocking ----------
        docker_report = self.docker_verifier.verify(workspace_path)
        for step in docker_report.steps:
            status = "skipped" if step.skipped else ("OK" if step.success else "FAILED")
            log.append(f"[docker] {step.name}: {status}")

        docker_applicable = not (len(docker_report.steps) == 1 and docker_report.steps[0].skipped)
        docker_score = 100.0 if docker_report.passed else 0.0

        # ---------- Quality score ----------
        category_scores, category_applicable = self._build_category_scores(
            engine_report, frontend_passed, backend_passed, docker_score, docker_applicable,
        )
        quality_report = self.quality_scorer.compute(category_scores, category_applicable)

        verified = backend_passed and frontend_passed
        warnings = list(engine_report.all_warnings()) if engine_report else []

        report_dict = self.reporter.build(
            verified=verified, quality_report=quality_report, errors=errors, warnings=warnings,
        )

        # The report is written for BOTH outcomes so a failed run leaves
        # a real, inspectable artifact too - just with verified: false,
        # which the download endpoint checks.
        self.reporter.write(workspace_path, report_dict)

        log.append(f"Overall quality score: {quality_report.overall_score}/100")
        log.append("VERIFIED" if verified else "NOT VERIFIED - download is disabled")

        return PipelineResult(
            passed=verified, log=log, quality_score=quality_report.overall_score, report=report_dict,
        )

    # --------------------------------------------------

    def _rebuild_requirements(self, backend_root: Path) -> None:
        resolution = getattr(self.engine.dependency_validator, "last_resolution", None)
        if resolution is None:
            return
        content = self.requirements_builder.build(resolution.resolved_packages)
        (backend_root / "requirements.txt").write_text(content, encoding="utf-8")

    def _apply_backend_fix(self, engine_report, state, workspace_path: Path, backend_root: Path):

        from .auto_fix_engine import FixSummary

        if engine_report.stopped_early_at == "runtime":
            # Static analysis (syntax/import/cross_file/framework) found
            # the problem - AutoFixEngine has a precise diagnostic report
            # and runs the full Root Cause Analyzer strategy on it.
            return self.auto_fix.fix(engine_report, state, workspace_path)

        # Static analysis was clean; the actual `manage.py`/pip command
        # failed. This isn't expressible as a structured ValidationIssue
        # (it's raw process output), so use the generic runtime-failure
        # fallback, which still reports a precise reason either way.
        summary = FixSummary()
        runtime_result = engine_report.results.get("runtime")

        if not runtime_result or not runtime_result.issues:
            summary.unresolved.append({
                "component": "RuntimeValidator",
                "reason": "Runtime stage failed but produced no captured output to diagnose.",
            })
            return summary

        failure_text = "\n".join(i.message for i in runtime_result.issues)
        fixed, detail = self.auto_fix.fix_runtime_failure(backend_root, failure_text, "runtime verification")

        if fixed:
            summary.changed_files.append(detail)
        else:
            summary.unresolved.append({"component": "RuntimeVerifier", "reason": detail})

        return summary

    def _run_frontend_stage(self, frontend_root: Path, log: list[str], errors: list[str]) -> bool:

        for attempt in range(1, MAX_RETRIES + 1):
            log.append(f"=== Attempt {attempt}/{MAX_RETRIES}: frontend verification ===")

            report = self.frontend_verifier.verify(frontend_root)
            for step in report.steps:
                status = "skipped" if step.skipped else ("OK" if step.success else "FAILED")
                log.append(f"  [{step.name}] {status}")

            if report.passed:
                return True

            failure = report.first_failure
            if failure is None:
                return True

            if attempt == MAX_RETRIES:
                errors.append("Frontend build still failing after maximum retries.")
                return False

            fixed, detail = self.auto_fix.fix_runtime_failure(
                frontend_root, failure.output, failure.name, extensions=(".jsx", ".js"),
            )
            log.append(f"  {detail}")

            if not fixed:
                errors.append(f"AutoFixEngine could not resolve the frontend build failure: {detail}")
                return False

            log.append("  retrying...")

        return False

    def _build_category_scores(
        self, engine_report, frontend_passed, backend_passed, docker_score, docker_applicable,
    ):
        category_scores = {}
        category_applicable = {}

        for name in ("syntax", "imports", "dependencies", "cross_file", "runtime"):
            result = engine_report.results.get(name) if engine_report else None
            category_scores[name] = result.score if result else 0.0
            category_applicable[name] = True

        runtime_validator = self.engine.runtime_validator
        tests_step = None
        if hasattr(runtime_validator, "last_report"):
            for step in runtime_validator.last_report.steps:
                if step.name == "manage.py test":
                    tests_step = step
                    break

        category_scores["tests"] = 100.0 if (tests_step and tests_step.success) else 0.0
        category_applicable["tests"] = tests_step is not None

        category_scores["frontend"] = 100.0 if frontend_passed else 0.0
        category_applicable["frontend"] = backend_passed

        category_scores["docker"] = docker_score
        category_applicable["docker"] = docker_applicable

        return category_scores, category_applicable
