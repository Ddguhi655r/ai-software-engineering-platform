from __future__ import annotations

import json
import shutil
from pathlib import Path

from .runtime_verifier import RuntimeReport, StepResult


class FrontendVerifier:
    """
    Single responsibility: verify the generated React project actually
    installs and builds. Runs `npm run lint` first when the project
    declares a lint script (package.json), then `npm run build`.
    """

    def verify(self, frontend_root: Path) -> RuntimeReport:

        report = RuntimeReport()

        if shutil.which("npm") is None:
            report.steps.append(StepResult(
                name="npm install",
                success=False,
                skipped=True,
                output="npm is not available in this environment; skipped.",
            ))
            return report

        report.steps.append(self._run(
            "npm install", ["npm", "install", "--no-audit", "--no-fund"], frontend_root,
        ))
        if not report.steps[-1].success:
            return report

        if self._has_lint_script(frontend_root):
            report.steps.append(self._run("npm run lint", ["npm", "run", "lint"], frontend_root))
            if not report.steps[-1].success:
                return report

        report.steps.append(self._run("npm run build", ["npm", "run", "build"], frontend_root))

        return report

    @staticmethod
    def _has_lint_script(frontend_root: Path) -> bool:
        package_json = frontend_root / "package.json"
        if not package_json.exists():
            return False
        try:
            data = json.loads(package_json.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            return False
        return "lint" in data.get("scripts", {})

    @staticmethod
    def _run(name: str, args: list[str], cwd: Path) -> StepResult:
        import subprocess

        try:
            process = subprocess.run(
                args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180,
            )
            output = (process.stdout or "") + (process.stderr or "")
            return StepResult(name=name, success=process.returncode == 0, output=output[-4000:])
        except subprocess.TimeoutExpired:
            return StepResult(name=name, success=False, output="Timed out after 180s.")
        except FileNotFoundError as ex:
            return StepResult(name=name, success=False, skipped=True, output=str(ex))
