from __future__ import annotations

import os
import socket
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class RunningProject:
    """
    A generated project currently running as live server processes.
    """

    workspace_id: str
    backend_port: int
    frontend_port: int
    backend_process: subprocess.Popen | None = None
    frontend_process: subprocess.Popen | None = None
    logs: list[str] = field(default_factory=list)
    started_at: float = field(default_factory=time.time)

    @property
    def backend_url(self) -> str:
        return f"http://127.0.0.1:{self.backend_port}"

    @property
    def frontend_url(self) -> str:
        return f"http://127.0.0.1:{self.frontend_port}"

    @property
    def backend_alive(self) -> bool:
        return self.backend_process is not None and self.backend_process.poll() is None

    @property
    def frontend_alive(self) -> bool:
        return self.frontend_process is not None and self.frontend_process.poll() is None

    def is_alive(self) -> bool:
        """
        The project counts as running only while its BACKEND is up.

        Previously this returned True if *either* process lived, so a
        crashed backend with a surviving Vite process still showed as
        "Running" - the UI looked healthy while every API call failed.
        """
        return self.backend_alive


class ProjectRunner:
    """
    Starts and stops a generated project's dev servers so the user can
    click a button instead of opening a terminal.

    SECURITY NOTE: this launches real, long-lived processes (Django and
    Vite dev servers) for AI-generated code. That is acceptable for the
    local, single-user tool this platform is - it is exactly what the
    user would otherwise type by hand - but it must NOT be exposed to
    untrusted users over a network. Enforced by:
      - refusing to run unless settings.DEBUG is on
      - binding the generated servers to 127.0.0.1 only
      - only ever running projects inside AI_Workspaces that have
        passed verification

    Reuses the .venv that RuntimeVerifier already created during
    verification, so dependencies are isolated per generated project and
    startup is fast.
    """

    _running: dict[str, RunningProject] = {}
    _lock = threading.Lock()

    BACKEND_PORT_RANGE = range(8100, 8200)
    FRONTEND_PORT_RANGE = range(5200, 5300)
    STARTUP_GRACE_SECONDS = 6

    # --------------------------------------------------

    def start(self, workspace_path: Path, workspace_id: str) -> dict:

        with self._lock:
            existing = self._running.get(workspace_id)
            if existing and existing.is_alive():
                return {
                    "success": True,
                    "already_running": True,
                    "backend_url": existing.backend_url,
                    "frontend_url": existing.frontend_url,
                    "logs": existing.logs[-40:],
                }

            backend_root = workspace_path / "backend"
            frontend_root = workspace_path / "frontend"

            if not backend_root.is_dir():
                return self._failure("This project has no backend/ directory.")

            taken = {
                port
                for other in self._running.values()
                for port in (other.backend_port, other.frontend_port)
            }

            running = RunningProject(
                workspace_id=workspace_id,
                backend_port=self._free_port(self.BACKEND_PORT_RANGE, taken),
                frontend_port=self._free_port(self.FRONTEND_PORT_RANGE, taken),
            )

            # Claim the slot before the (slow) startup so a second click
            # can't start a duplicate copy of the same project.
            self._running[workspace_id] = running

            try:
                backend_error = self._start_backend(backend_root, running)
            except Exception as ex:
                import traceback
                running.logs.append(traceback.format_exc()[-2000:])
                backend_error = f"{type(ex).__name__}: {ex}"

            if backend_error:
                self._reap(workspace_id)
                return self._failure(backend_error, running.logs)

            if frontend_root.is_dir():
                try:
                    self._start_frontend(frontend_root, running)
                except Exception as ex:
                    # A frontend failure must not prevent the backend from
                    # being usable - report it in the logs and continue.
                    running.logs.append(f"[frontend] could not start: {ex}")

        # The startup wait deliberately happens OUTSIDE the lock so
        # status polling stays responsive while the server boots.
        time.sleep(self.STARTUP_GRACE_SECONDS)

        if not running.backend_alive:
            self._reap(workspace_id)
            return self._failure(
                "The backend server exited immediately after starting. "
                "See the log below.",
                running.logs,
            )

        return {
            "success": True,
            "already_running": False,
            "backend_url": running.backend_url,
            "frontend_url": running.frontend_url if running.frontend_process else "",
            "logs": running.logs[-40:],
        }

    @staticmethod
    def _failure(reason: str, logs: list[str] | None = None) -> dict:
        """
        Uniform failure shape. Both "error" and "message" are populated
        because different clients look for different keys, and a failure
        the user cannot read is as bad as no message at all.
        """
        return {
            "success": False,
            "error": reason,
            "message": reason,
            "logs": (logs or [])[-40:],
        }

    def stop(self, workspace_id: str) -> dict:

        with self._lock:
            running = self._running.pop(workspace_id, None)

        if running is None:
            return {"success": True, "message": "That project was not running."}

        for process in (running.frontend_process, running.backend_process):
            if process and process.poll() is None:
                try:
                    process.terminate()
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                except Exception:
                    pass

        return {"success": True, "message": "Project stopped."}

    def status(self, workspace_id: str) -> dict:

        running = self._running.get(workspace_id)

        if running is not None and not running.is_alive():
            # Reap the dead entry so a later start() isn't confused by it
            # and any surviving sibling process doesn't linger forever.
            self._reap(workspace_id)
            last_logs = running.logs[-40:]
            return {
                "running": False,
                "crashed": True,
                "logs": last_logs,
                "message": (
                    "The project stopped unexpectedly. The last output is below."
                ),
            }

        if running is None:
            return {"running": False}

        return {
            "running": True,
            "backend_url": running.backend_url,
            "frontend_url": running.frontend_url if running.frontend_process else "",
            "logs": running.logs[-40:],
            "uptime_seconds": int(time.time() - running.started_at),
        }

    # --------------------------------------------------

    def _start_backend(self, backend_root: Path, running: RunningProject) -> str | None:

        python_bin = self._venv_python(backend_root)

        # Create the virtual environment if it isn't there. Verification
        # normally makes one, but the workspace may have been moved,
        # cleaned, or zipped/unzipped without it.
        if not python_bin.exists():
            try:
                create = subprocess.run(
                    [sys.executable, "-m", "venv", str(backend_root / ".venv")],
                    cwd=backend_root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300,
                )
            except subprocess.TimeoutExpired:
                return "Creating the project's virtual environment timed out."
            if create.returncode != 0:
                return f"Could not create a virtual environment: {create.stderr[-400:]}"

            python_bin = self._venv_python(backend_root)

        if not python_bin.exists():
            return (
                f"The Python environment for this project could not be created "
                f"({python_bin}). Delete the .venv folder in the project's "
                f"backend/ directory and press Run again."
            )

        # An existing .venv is NOT proof that dependencies are installed -
        # it can be present but empty (a cancelled install, a copied
        # workspace, or an interrupted verification run). Check that
        # Django itself is importable and install only when it isn't,
        # instead of assuming.
        if not self._dependencies_installed(python_bin, backend_root):
            running.logs.append("[backend] Installing Python dependencies...")
            try:
                install = subprocess.run(
                    [str(python_bin), "-m", "pip", "install",
                     "-r", "requirements.txt", "--disable-pip-version-check"],
                    cwd=backend_root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900,
                )
            except subprocess.TimeoutExpired:
                return "Installing the project's Python dependencies timed out."
            except FileNotFoundError as ex:
                return f"Could not run pip in the project's environment: {ex}"

            running.logs.append((install.stdout or "")[-1500:])

            if install.returncode != 0:
                return (
                    "Could not install the project's Python dependencies: "
                    f"{(install.stderr or install.stdout or '')[-600:]}"
                )

            if not self._dependencies_installed(python_bin, backend_root):
                return (
                    "The project's dependencies were installed but Django still "
                    "isn't importable in its virtual environment. Delete the "
                    ".venv folder in the project's backend/ directory and press "
                    "Run again."
                )

        env = os.environ.copy()
        env["DJANGO_SECRET_KEY"] = env.get("DJANGO_SECRET_KEY", "generated-project-dev-key")
        env["PYTHONUNBUFFERED"] = "1"

        # Apply migrations first so the project is actually usable.
        try:
            migrate = subprocess.run(
                [str(python_bin), "manage.py", "migrate", "--noinput"],
                cwd=backend_root, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=300,
            )
        except subprocess.TimeoutExpired:
            return "Applying database migrations timed out after 5 minutes."
        except FileNotFoundError as ex:
            return f"Could not run the project's Python interpreter: {ex}"
        running.logs.append(f"$ manage.py migrate\n{(migrate.stdout or '')[-1500:]}")
        if migrate.returncode != 0:
            return f"Database migration failed: {(migrate.stderr or '')[-500:]}"

        try:
            running.backend_process = subprocess.Popen(
                [str(python_bin), "manage.py", "runserver",
                 f"127.0.0.1:{running.backend_port}", "--noreload"],
                cwd=backend_root, env=env,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
            )
        except Exception as ex:
            return f"Could not start the Django server: {type(ex).__name__}: {ex}"
        self._pump_logs(running.backend_process, running, "backend")
        return None

    def _start_frontend(self, frontend_root: Path, running: RunningProject) -> None:

        import shutil

        if shutil.which("npm") is None:
            running.logs.append("[frontend] npm is not available - frontend not started.")
            return

        if not (frontend_root / "node_modules").is_dir():
            running.logs.append("[frontend] Installing dependencies (npm install)...")
            install = subprocess.run(
                ["npm", "install", "--no-audit", "--no-fund"],
                cwd=frontend_root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=900,
            )
            running.logs.append((install.stdout or install.stderr or "")[-800:])
            if install.returncode != 0:
                running.logs.append("[frontend] npm install failed - frontend not started.")
                return

        env = os.environ.copy()
        env["VITE_API_BASE_URL"] = running.backend_url

        running.frontend_process = subprocess.Popen(
            ["npm", "run", "dev", "--", "--port", str(running.frontend_port), "--host", "127.0.0.1"],
            cwd=frontend_root, env=env,
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace",
        )
        self._pump_logs(running.frontend_process, running, "frontend")

    @staticmethod
    def _pump_logs(process: subprocess.Popen, running: RunningProject, label: str) -> None:
        """
        Continuously drains the process's output into the log buffer.
        Without this the OS pipe fills up and the server freezes.
        """

        def pump():
            try:
                for line in process.stdout:
                    running.logs.append(f"[{label}] {line.rstrip()}")
                    if len(running.logs) > 400:
                        del running.logs[:200]
            except Exception:
                pass

        threading.Thread(target=pump, daemon=True).start()

    @staticmethod
    def _dependencies_installed(python_bin: Path, backend_root: Path) -> bool:
        """
        Confirms Django is actually importable inside the project's own
        virtual environment. Checking for the venv directory alone is not
        enough - it exists as soon as it's created, before (or without)
        any packages being installed.
        """
        try:
            probe = subprocess.run(
                [str(python_bin), "-c", "import django"],
                cwd=backend_root, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60,
            )
            return probe.returncode == 0
        except Exception:
            return False

    @staticmethod
    def _venv_python(backend_root: Path) -> Path:
        windows = backend_root / ".venv" / "Scripts" / "python.exe"
        if windows.exists():
            return windows
        posix = backend_root / ".venv" / "bin" / "python"
        if posix.exists():
            return posix
        # Neither exists yet - return the platform-appropriate target path.
        return windows if os.name == "nt" else posix

    @staticmethod
    def _free_port(candidates, taken: set[int] | None = None) -> int:
        """
        First port that is neither in use on the machine nor already
        claimed by another project in this process. Checking the socket
        alone was not enough: two ports allocated back-to-back before
        either server had bound returned the same number.
        """
        if taken is None:
            taken = set()
        for port in candidates:
            if port in taken:
                continue
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
                if sock.connect_ex(("127.0.0.1", port)) != 0:
                    taken.add(port)
                    return port
        raise RuntimeError("No free port available for the generated project.")

    @classmethod
    def _reap(cls, workspace_id: str) -> None:
        """
        Removes a finished/failed project and terminates any of its
        processes that are still alive, so nothing is orphaned.
        """
        running = cls._running.pop(workspace_id, None)
        if running is None:
            return
        for process in (running.frontend_process, running.backend_process):
            if process and process.poll() is None:
                try:
                    process.terminate()
                    # terminate() only signals - wait so the caller can rely
                    # on the process actually being gone afterwards.
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    try:
                        process.kill()
                    except Exception:
                        pass
                except Exception:
                    pass
