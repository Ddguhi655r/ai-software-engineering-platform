from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

GENERATOR_VERSION = "2.0.0"


class VerificationReporter:
    """
    Single responsibility: turn the pipeline's findings into the final,
    persisted verification_report.json - a real report driven entirely
    by actual validation/build results, not a placeholder file. This is
    also the single source of truth the download endpoint checks to
    decide whether a project may be exported.
    """

    def build(
        self,
        *,
        verified: bool,
        quality_report,
        errors: list[str],
        warnings: list[str],
    ) -> dict:

        scores = quality_report.category_scores
        applicable = quality_report.category_applicable

        def category_bool(name: str) -> bool | None:
            if not applicable.get(name, True):
                return None
            return scores.get(name, 0.0) >= 100.0

        return {
            "verified": verified,
            "score": quality_report.overall_score,
            "syntax": category_bool("syntax"),
            "imports": category_bool("imports"),
            "dependencies": category_bool("dependencies"),
            "cross_file": category_bool("cross_file"),
            "runtime": category_bool("runtime"),
            "frontend": category_bool("frontend"),
            "docker": category_bool("docker"),
            "tests": category_bool("tests"),
            "category_scores": scores,
            "warnings": warnings,
            "errors": errors,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "generator_version": GENERATOR_VERSION,
        }

    def write(self, workspace_path: Path, report: dict) -> None:
        report_path = workspace_path / "verification_report.json"
        report_path.write_text(json.dumps(report, indent=2), encoding="utf-8")

    @staticmethod
    def read(workspace_path: Path) -> dict | None:
        report_path = workspace_path / "verification_report.json"
        if not report_path.exists():
            return None
        try:
            return json.loads(report_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return None
