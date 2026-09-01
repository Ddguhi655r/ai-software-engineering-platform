from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path

from ai_core.engine.ai_engine import AIEngine
from ai_core.codegen.registry import GeneratorRegistry

from .root_cause_analyzer import RootCauseAnalyzer



# Files produced deterministically by ProjectScaffolder. They are correct
# by construction and are NOT in the File Map, so AutoFixEngine must never
# regenerate them. Letting the AI rewrite manage.py in particular is
# catastrophic: a no-op manage.py exits 0 for every command, which makes
# runtime verification "pass" and ships a broken project as verified.
PROTECTED_PATH_PARTS = {"config", "common", ".venv", "node_modules", "migrations"}
PROTECTED_FILENAMES = {
    "manage.py", "settings.py", "wsgi.py", "asgi.py", "apps.py",
    "Dockerfile", "docker-compose.yml", "requirements.txt", "package.json",
    "vite.config.js", "main.jsx", "App.jsx", "index.html",
}


def _is_protected(path) -> bool:
    from pathlib import Path
    p = Path(str(path))
    if p.name in PROTECTED_FILENAMES:
        return True
    return bool(PROTECTED_PATH_PARTS & set(p.parts))


@dataclass
class FixSummary:
    """
    A complete, transparent account of what AutoFixEngine did (or could
    not do) for one pass. `unresolved` entries are the replacement for
    a silent "made no changes" - every unresolved issue is required to
    carry the responsible component and the real technical reason.
    """

    changed_files: list[str] = field(default_factory=list)
    unresolved: list[dict] = field(default_factory=list)  # {"component": str, "reason": str}

    @property
    def has_changes(self) -> bool:
        return bool(self.changed_files)


class AutoFixEngine:
    """
    Executes exactly one strategy:

        Diagnostic Report -> RootCauseAnalyzer -> Determine Responsible
        Generator -> Regenerate Only Required Files -> Rebuild Project
        Graph (if the File Map itself changed) -> (caller re-runs
        ValidationEngine)

    AutoFixEngine never decides on its own which file is "probably" at
    fault - that decision belongs entirely to RootCauseAnalyzer, which
    reasons from the File Map and the deterministic contracts, not from
    guessing based on error text. When something genuinely cannot be
    fixed, the real technical reason is always recorded - this class
    must never report "no changes" while treating the issue as resolved.
    """

    GENERIC_FIX_SYSTEM_RULES = (
        "You are a Senior Software Engineer fixing a real, precisely "
        "diagnosed bug in an existing project. Return ONLY the complete, "
        "corrected content of the single file requested. No markdown "
        "fences. No explanation. Preserve everything in the file that is "
        "already correct - only change what is necessary to fix the "
        "described problem."
    )

    def __init__(self, engine: AIEngine | None = None):
        from ai_core.dryrun.context import active as dry_run_active

        # Auto-fix is an AI repair step. During a dry run it stands down
        # entirely rather than running against the offline engine:
        # rehearsing the pipeline is only useful if a defect shows up as
        # a failure instead of being quietly patched over.
        self.disabled = dry_run_active()
        self.engine = engine or (None if self.disabled else AIEngine())
        self.root_cause_analyzer = RootCauseAnalyzer()

    # --------------------------------------------------
    # Primary path: static diagnostic report -> root cause -> regenerate
    # --------------------------------------------------

    def fix(self, engine_report, state, workspace_path: Path) -> FixSummary:

        summary = FixSummary()

        # In a dry run the point is to see what the pipeline produces
        # unaided, so nothing is repaired here.
        if self.disabled:
            return summary

        for issue in [i for i in engine_report.all_issues() if i.kind == "syntax_error"]:
            self._handle_syntax_error(issue, state, workspace_path, summary)

        by_target: dict[str, list] = defaultdict(list)
        for issue in engine_report.all_issues():
            if issue.kind in ("missing_file", "missing_symbol") and issue.target_file:
                by_target[issue.target_file].append(issue)

        for target_file, issues in by_target.items():
            action = self.root_cause_analyzer.analyze(target_file, issues, state)
            self._apply_action(action, state, workspace_path, summary)

        return summary

    def _apply_action(self, action, state, workspace_path: Path, summary: FixSummary) -> None:

        if action.category == "no_generator_available":
            summary.unresolved.append({
                "component": action.responsible_component,
                "reason": action.explanation,
            })
            return

        if action.category == "extend_file_map":
            self._extend_file_map(action, state, workspace_path, summary)
            return

        # regenerate_target / regenerate_referencing
        if action.forbidden_symbol_hint:
            for path in action.target_files:
                state.fix_hints[path] = action.forbidden_symbol_hint

        self._regenerate_files(
            action.target_files, action.responsible_component, action.explanation,
            state, workspace_path, summary,
        )

    def _extend_file_map(self, action, state, workspace_path: Path, summary: FixSummary) -> None:

        from ai_core.models import FileModel
        from ai_core.codegen.project_graph import ProjectGraphBuilder
        from ai_core.managers.file_manager import FileManager
        from ai_core.managers.project_scaffolder import ProjectScaffolder

        target_file = action.target_files[0]

        module_already_scaffolded = any(
            f.module == action.inferred_module and f.generator.startswith("django.")
            for f in state.file_map
        )

        new_file = FileModel(
            path=target_file,
            generator=action.inferred_generator,
            module=action.inferred_module,
            entity=action.inferred_entity or "",
            language="python",
            description="Auto-added by AutoFixEngine (Root Cause Analyzer: File Map gap).",
        )
        state.file_map.append(new_file)
        state.file_contracts = ProjectGraphBuilder().build(state.file_map, state.architecture)
        state.log(f"[AutoFixEngine] Extended File Map with '{target_file}' ({action.explanation})")

        file_manager = FileManager(workspace_path)

        if not module_already_scaffolded:
            # A genuinely new Django app - it needs its own boilerplate
            # (apps.py/__init__.py/admin.py/migrations) and to be wired
            # into INSTALLED_APPS/config/urls.py. ProjectScaffolder.scaffold()
            # is deterministic and idempotent, so re-running it against the
            # updated File Map safely rewrites every scaffold file (it
            # never touches AI-generated files).
            file_manager.write_files(ProjectScaffolder().scaffold(state))
            state.log(f"[AutoFixEngine] Re-ran ProjectScaffolder for new app '{action.inferred_module}'")

        self._regenerate_files(
            [target_file], action.responsible_component, action.explanation,
            state, workspace_path, summary,
        )

    def _handle_syntax_error(self, issue, state, workspace_path: Path, summary: FixSummary) -> None:

        file = next((f for f in state.file_map if f.path == issue.file), None)

        if file is None:
            summary.unresolved.append({
                "component": "unknown",
                "reason": (
                    f"'{issue.file}' has a syntax error but is not part of "
                    f"the File Map, so no generator is registered to "
                    f"regenerate it."
                ),
            })
            return

        self._regenerate_files(
            [issue.file],
            f"{file.generator} generator for '{issue.file}'",
            f"Syntax error: {issue.message}",
            state, workspace_path, summary,
        )

    def _regenerate_files(
        self, paths: list[str], component: str, reason_if_it_fails: str,
        state, workspace_path: Path, summary: FixSummary,
    ) -> None:

        from ai_core.managers.file_manager import FileManager

        file_manager = FileManager(workspace_path)

        for path in paths:
            file = next((f for f in state.file_map if f.path == path), None)

            if file is None:
                summary.unresolved.append({
                    "component": component,
                    "reason": f"'{path}' should be regenerated but is no longer in the File Map.",
                })
                continue

            if _is_protected(path):
                summary.unresolved.append({
                    "component": component,
                    "reason": (
                        f"'{path}' is a deterministic scaffolder file and is "
                        f"never AI-regenerated."
                    ),
                })
                continue

            if not GeneratorRegistry.exists(file.generator):
                summary.unresolved.append({
                    "component": component,
                    "reason": (
                        f"No generator is registered for '{file.generator}' "
                        f"(needed to regenerate '{path}'). This file type has "
                        f"no implementation yet - not something AutoFixEngine "
                        f"can resolve without a new generator being built."
                    ),
                })
                continue

            try:
                generator = GeneratorRegistry.get(file.generator)
                regenerated = generator.generate(state=state, file=file)

                state.generated_files = [f for f in state.generated_files if f.path != path]
                state.add_generated_file(regenerated)

                file_manager.write_file(regenerated)

                summary.changed_files.append(path)
                state.log(f"[AutoFixEngine] Regenerated '{path}' ({component})")

            except Exception as ex:
                summary.unresolved.append({
                    "component": component,
                    "reason": (
                        f"Regenerating '{path}' failed: {ex}. "
                        f"Root cause context: {reason_if_it_fails}"
                    ),
                })

    # --------------------------------------------------
    # Fallback path: a real command's output (manage.py / npm), used when
    # the failure isn't expressible as a structured ValidationIssue (e.g.
    # a Django ImproperlyConfigured error, or a JS bundler error).
    # --------------------------------------------------

    def fix_runtime_failure(
        self, root: Path, error_text: str, command: str,
        extensions: tuple[str, ...] = (".py",),
    ) -> tuple[bool, str]:
        """
        Returns (fixed, detail). detail always explains what happened,
        including when nothing could be done.
        """

        candidate = self._extract_file_from_error(root, error_text, extensions)

        if candidate is not None and _is_protected(candidate):
            return False, (
                f"The failure points at '{candidate.name}', which is generated "
                f"deterministically by ProjectScaffolder and must not be rewritten "
                f"by the AI. The real fault is almost certainly in an "
                f"AI-generated app file (models.py / serializers.py / views.py / "
                f"urls.py). Raw output:\n{error_text[-1200:]}"
            )

        if candidate is None:
            return False, (
                f"Could not identify which file '{command}' failed on from "
                f"its output alone (no known project file name appears in "
                f"the error text). Raw output:\n{error_text[-1000:]}"
            )

        current_content = candidate.read_text(encoding="utf-8")

        prompt = (
            f"File: {candidate.name}\n\n"
            f"Current content:\n{current_content}\n\n"
            f"Problem:\n`{command}` failed with:\n{error_text[-2000:]}\n\n"
            f"Return the complete corrected content of this file."
        )

        result = self.engine.generate_code(
            system_prompt=self.GENERIC_FIX_SYSTEM_RULES, user_prompt=prompt,
        )

        if not result["success"]:
            return False, (
                f"Identified '{candidate.relative_to(root)}' as the likely "
                f"cause, but the AI provider call to fix it failed: "
                f"{result['error']}"
            )

        # A fix must never introduce markdown fences, prose, or
        # truncated/invalid code - normalize and parser-validate before
        # touching the file on disk.
        from .response_normalizer import ResponseNormalizer

        normalized = ResponseNormalizer().normalize(result["data"], candidate)

        if not normalized.success:
            return False, (
                f"Identified '{candidate.relative_to(root)}' as the likely "
                f"cause, but the AI's replacement was rejected: {normalized.error}"
            )

        candidate.write_text(normalized.code, encoding="utf-8")
        return True, f"Regenerated '{candidate.relative_to(root)}' based on the runtime failure output."

    @staticmethod
    def _extract_file_from_error(root: Path, error_text: str, extensions: tuple[str, ...]) -> Path | None:

        candidates = [
            f for f in root.rglob("*")
            if f.is_file() and f.suffix in extensions
            and "node_modules" not in f.parts and ".venv" not in f.parts
        ]

        matches = [f for f in candidates if f.name in error_text]
        if not matches:
            return None

        for f in matches:
            if str(f.relative_to(root)) in error_text:
                return f

        return matches[0]
