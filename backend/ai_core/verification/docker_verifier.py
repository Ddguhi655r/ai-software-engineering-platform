from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from .runtime_verifier import RuntimeReport, StepResult


class DockerVerifier:
    """
    Single responsibility: verify the generated Docker setup actually
    works, running the full lifecycle: config -> build -> up -d -> ps ->
    down. If Docker is not installed in this environment, every step is
    marked skipped (not failed) and clearly reported - this never blocks
    the overall pipeline on Docker's absence.
    """

    TIMEOUT = 300

    def verify(self, project_root: Path) -> RuntimeReport:

        report = RuntimeReport()

        if shutil.which("docker") is None:
            report.steps.append(StepResult(
                name="docker compose config",
                success=True,
                skipped=True,
                output="Docker is not installed in this environment; the "
                       "generated Docker setup has not been verified.",
            ))
            return report

        steps = [
            ("docker compose config", ["docker", "compose", "config"]),
            ("docker compose build", ["docker", "compose", "build"]),
            ("docker compose up -d", ["docker", "compose", "up", "-d"]),
            ("docker compose ps", ["docker", "compose", "ps"]),
        ]

        failed = False
        for name, args in steps:
            result = self._run(name, args, project_root)
            report.steps.append(result)
            if not result.success:
                failed = True
                break

        # Always attempt to tear down anything that was brought up,
        # regardless of whether an earlier step failed, to avoid leaking
        # running containers.
        report.steps.append(self._run(
            "docker compose down", ["docker", "compose", "down"], project_root,
        ))

        return report

    def _run(self, name: str, args: list[str], cwd: Path) -> StepResult:
        try:
            process = subprocess.run(
                args, cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=self.TIMEOUT,
            )
            output = (process.stdout or "") + (process.stderr or "")
            return StepResult(name=name, success=process.returncode == 0, output=output[-4000:])
        except subprocess.TimeoutExpired:
            return StepResult(name=name, success=False, output=f"Timed out after {self.TIMEOUT}s.")
        except FileNotFoundError as ex:
            return StepResult(name=name, success=False, skipped=True, output=str(ex))
