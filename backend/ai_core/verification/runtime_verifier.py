from __future__ import annotations

import os
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class StepResult:
    name: str
    success: bool
    skipped: bool = False
    output: str = ""


@dataclass
class RuntimeReport:
    steps: list[StepResult] = field(default_factory=list)

    @property
    def passed(self) -> bool:
        return all(step.success or step.skipped for step in self.steps)

    @property
    def first_failure(self) -> StepResult | None:
        for step in self.steps:
            if not step.success and not step.skipped:
                return step
        return None


class RuntimeVerifier:
    """
    Single responsibility: actually execute the generated Django
    project's own management commands, in an isolated virtual
    environment (never the host's shared Python environment - that
    would both hit PEP 668 "externally managed environment" protection
    on Debian/Ubuntu and risk dependency conflicts between different
    generated projects).

    SECURITY NOTE: this runs real subprocesses, including `pip install`
    for whatever third-party packages the generated code imports. There
    is no way to prove a project actually runs without running it. If
    this platform is ever exposed to untrusted end users, this step
    should run inside an isolated, resource-limited container rather
    than the main host process.
    """

    TIMEOUT = 180

    def verify(self, backend_root: Path) -> RuntimeReport:

        report = RuntimeReport()

        venv_dir = backend_root / ".venv"
        python_bin = self._venv_python(venv_dir)

        if not python_bin.exists():
            create_result = self._run(
                "create virtualenv",
                [sys.executable, "-m", "venv", str(venv_dir)],
                cwd=backend_root,
            )
            report.steps.append(create_result)
            if not create_result.success:
                return report

        report.steps.append(self._run(
            "pip install -r requirements.txt",
            [str(python_bin), "-m", "pip", "install", "-r", "requirements.txt", "--quiet"],
            cwd=backend_root,
        ))
        if not report.steps[-1].success:
            return report

        env_secret = {"DJANGO_SECRET_KEY": "build-verification-key"}

        # Guard against a hollowed-out manage.py: a file that does nothing
        # exits 0 for every command, which would make every check below
        # "pass" and ship a broken project as verified.
        sanity = self._run(
            "manage.py sanity",
            [str(python_bin), "manage.py", "--help"],
            cwd=backend_root,
            extra_env={"DJANGO_SECRET_KEY": "build-verification-key"},
        )
        if "runserver" not in sanity.output:
            report.steps.append(StepResult(
                name="manage.py sanity",
                success=False,
                output=(
                    "manage.py does not behave like a Django management script "
                    "(its --help output does not list Django commands). It is "
                    "missing or has been corrupted - every subsequent check "
                    "would falsely pass.\n" + sanity.output[-500:]
                ),
            ))
            return report

        for label, args in [
            ("manage.py check", ["manage.py", "check"]),
            ("manage.py makemigrations", ["manage.py", "makemigrations", "--noinput"]),
            ("manage.py migrate", ["manage.py", "migrate", "--noinput"]),
            ("manage.py test", ["manage.py", "test"]),
            ("manage.py collectstatic", ["manage.py", "collectstatic", "--noinput"]),
        ]:
            result = self._run(
                label, [str(python_bin), *args], cwd=backend_root, extra_env=env_secret,
            )

            # `check` must positively confirm success, not merely exit 0 -
            # defence in depth against a management script that silently
            # does nothing.
            if label == "manage.py check" and result.success:
                if "no issues" not in result.output.lower():
                    result = StepResult(
                        name=label,
                        success=False,
                        output=(
                            "manage.py check exited successfully but did not report "
                            "'System check identified no issues', so its result "
                            "cannot be trusted.\n" + result.output[-500:]
                        ),
                    )

            report.steps.append(result)
            if not result.success:
                return report

        # Final sweep: every .py file (including any the AI wrote outside
        # the app dirs we already know about) must at least compile.
        report.steps.append(self._run(
            "python -m compileall .",
            [str(python_bin), "-m", "compileall", "-q", "."],
            cwd=backend_root,
        ))

        return report

    @staticmethod
    def _venv_python(venv_dir: Path) -> Path:
        """
        Path to the interpreter inside a virtual environment.

        This is called BEFORE the environment exists, so it must not
        decide based on which file is present - on Windows that returned
        the POSIX path, every subsequent command then raised
        FileNotFoundError, and (because a missing command was treated as
        "skipped", and skipped counts as passing) the entire runtime
        verification silently passed without running anything. Decide by
        platform instead.
        """
        import os as _os

        if _os.name == "nt":
            return venv_dir / "Scripts" / "python.exe"
        return venv_dir / "bin" / "python"

    def _run(self, name: str, args: list[str], cwd: Path, extra_env: dict | None = None) -> StepResult:

        env = os.environ.copy()
        if extra_env:
            env.update(extra_env)

        try:
            process = subprocess.run(
                args, cwd=cwd, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=self.TIMEOUT,
            )
            output = (process.stdout or "") + (process.stderr or "")
            return StepResult(name=name, success=process.returncode == 0, output=output[-4000:])

        except subprocess.TimeoutExpired:
            return StepResult(name=name, success=False, output=f"Timed out after {self.TIMEOUT}s.")
        except FileNotFoundError as ex:
            # NOT skipped: a command we expected to exist being missing is a
            # real failure. Marking it "skipped" would let it count as a
            # pass and allow an unverified project to be reported as
            # verified.
            return StepResult(
                name=name,
                success=False,
                output=(
                    f"Command not available: {ex}. This usually means the "
                    f"project's virtual environment was not created correctly."
                ),
            )
