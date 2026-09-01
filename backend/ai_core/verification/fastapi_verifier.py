from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from .runtime_verifier import RuntimeReport, StepResult


class FastAPIVerifier:
    """
    Runtime verification for a generated FastAPI backend.

    The Django verifier drives manage.py, which FastAPI projects do not
    have. The guarantee is the same though - install the real
    dependencies in an isolated environment and prove the app actually
    imports, its tables build and its routes respond - so this mirrors
    RuntimeVerifier's contract rather than inventing a different one.
    """

    PIP_TIMEOUT = 900
    STEP_TIMEOUT = 300

    def verify(self, backend_root: Path) -> RuntimeReport:
        report = RuntimeReport()

        venv_dir = backend_root / ".venv"
        python_bin = self._venv_python(venv_dir)

        if not python_bin.exists():
            result = self._run(
                "create virtualenv",
                [sys.executable, "-m", "venv", str(venv_dir)],
                cwd=backend_root,
                timeout=self.STEP_TIMEOUT,
            )
            report.steps.append(result)
            if not result.success:
                return report
            python_bin = self._venv_python(venv_dir)

        result = self._run(
            "pip install -r requirements.txt",
            [str(python_bin), "-m", "pip", "install", "-r", "requirements.txt",
             "--disable-pip-version-check"],
            cwd=backend_root,
            timeout=self.PIP_TIMEOUT,
        )
        report.steps.append(result)
        if not result.success:
            return report

        # Importing the app is the FastAPI equivalent of `manage.py check`:
        # it executes every model, schema and router module, so a bad
        # import, a broken relationship or an invalid Pydantic model all
        # surface here rather than at request time.
        result = self._run(
            "import app",
            [str(python_bin), "-c",
             "from app.main import app; assert app.routes, 'no routes registered'"],
            cwd=backend_root,
            timeout=self.STEP_TIMEOUT,
        )
        report.steps.append(result)
        if not result.success:
            return report

        result = self._run(
            "create tables",
            [str(python_bin), "-c",
             "from app.main import app; from app.database import Base, engine; "
             "Base.metadata.create_all(bind=engine); "
             "assert Base.metadata.tables, 'no tables defined'"],
            cwd=backend_root,
            timeout=self.STEP_TIMEOUT,
        )
        report.steps.append(result)
        if not result.success:
            return report

        # A live request through TestClient proves the routes are actually
        # wired and dependencies resolve, not merely that modules import.
        smoke = (
            "from fastapi.testclient import TestClient\n"
            "from app.main import app\n"
            "client = TestClient(app)\n"
            "response = client.get('/health')\n"
            "assert response.status_code == 200, response.text\n"
            "schema = client.get('/openapi.json')\n"
            "assert schema.status_code == 200, schema.text\n"
        )
        result = self._run(
            "smoke test",
            [str(python_bin), "-c", smoke],
            cwd=backend_root,
            timeout=self.STEP_TIMEOUT,
        )
        report.steps.append(result)
        if not result.success:
            return report

        result = self._run(
            "compileall",
            [str(python_bin), "-m", "compileall", "-q", "app"],
            cwd=backend_root,
            timeout=self.STEP_TIMEOUT,
        )
        report.steps.append(result)

        return report

    # ------------------------------------------------------------------

    @staticmethod
    def _venv_python(venv_dir: Path) -> Path:
        # Chosen by platform, not by which file happens to exist - see the
        # Windows regression this rule exists to prevent.
        if os.name == "nt":
            return venv_dir / "Scripts" / "python.exe"
        return venv_dir / "bin" / "python"

    def _run(self, name: str, args: list[str], cwd: Path, timeout: int) -> StepResult:
        env = os.environ.copy()
        env.setdefault("SECRET_KEY", "build-verification-key")
        env.setdefault("PYTHONPATH", str(cwd))

        try:
            process = subprocess.run(
                args, cwd=cwd, env=env, capture_output=True,
                text=True, encoding="utf-8", errors="replace", timeout=timeout,
            )
        except subprocess.TimeoutExpired:
            return StepResult(name=name, success=False,
                              output=f"Timed out after {timeout}s.")
        except FileNotFoundError as ex:
            # Not "skipped": a missing interpreter is a real failure, and
            # treating it as skipped is how unverified projects were once
            # reported as verified.
            return StepResult(name=name, success=False,
                              output=f"Command not available: {ex}")

        output = (process.stdout or "") + (process.stderr or "")
        return StepResult(
            name=name, success=process.returncode == 0, output=output[-4000:],
        )
