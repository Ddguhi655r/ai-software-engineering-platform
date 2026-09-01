from __future__ import annotations

from dataclasses import dataclass, field

from ai_core.workspace.models import LogEntry, LogLevel

from .architecture import Architecture
from .file_model import FileModel
from .plan import Plan
from .project import Project
from .report import Report


@dataclass(slots=True)
class WorkspaceState:
    """
    Shared state between all AI agents.
    """

    idea: str = ""
    project: Project | None = None
    plan: Plan | None = None
    architecture: Architecture | None = None
    file_map: list[FileModel] = field(default_factory=list)
    file_contracts: dict = field(default_factory=dict)
    # Theme preset and the client's own name, logo and contact details,
    # carried from the reviewed session into the scaffolder.
    branding: dict = field(default_factory=dict)

    # What the user is shown while waiting, and the hook that persists
    # it. Set by the session service; nothing here touches the database.
    progress_message: str = ""
    progress_reporter: object = None
    fix_hints: dict = field(default_factory=dict)
    generated_files: list[FileModel] = field(default_factory=list)
    reports: list[Report] = field(default_factory=list)
    logs: list[str] = field(default_factory=list)
    log_entries: list[LogEntry] = field(default_factory=list)
    current_agent: str = ""
    # Set from another thread (the cancel endpoint) to ask a running
    # generation to stop at the next safe point. Checked between agents
    # and between generation waves rather than mid-call, so a cancelled
    # run always leaves consistent state.
    cancelled: bool = False
    workspace_id: str = ""
    verified: bool = False
    verification_log: list[str] = field(default_factory=list)
    quality_score: float = 0.0
    verification_report: dict = field(default_factory=dict)
    progress: int = 0
    success: bool = True
    error: str | None = None

    def set_current_agent(self, agent_name: str) -> None:
        self.current_agent = agent_name

    def add_log(
        self,
        message: str,
        level: LogLevel = LogLevel.INFO,
        agent: str | None = None,
    ) -> None:
        entry = LogEntry(
            message=message,
            level=level,
            agent=agent if agent is not None else self.current_agent,
        )
        self.log_entries.append(entry)
        self.logs.append(message)

    def log(self, message: str) -> None:
        self.add_log(message)

    def set_progress(self, value: int, message: str = "") -> None:
        """
        Records progress, and tells anyone watching.

        Generation runs inside one long request, so the only way a
        browser can see how far it has got is if something writes it
        somewhere pollable. The state does not know about databases, so
        it calls a hook the caller installs instead.
        """

        self.progress = max(0, min(100, value))

        if message:
            self.progress_message = message

        if self.progress_reporter:
            try:
                self.progress_reporter(self.progress, self.progress_message)
            except Exception:
                # A progress display failing must never take down the
                # generation it is describing.
                pass

    def add_file(self, file: FileModel) -> None:
        self.file_map.append(file)

    def add_generated_file(self, file: FileModel) -> None:
        self.generated_files.append(file)

    def add_report(self, report: Report) -> None:
        self.reports.append(report)

    def fail(self, message: str) -> None:
        self.success = False
        self.error = message
        self.log(message)

    def reset(self) -> None:
        self.project = None
        self.plan = None
        self.architecture = None
        self.file_map.clear()
        self.file_contracts.clear()
        self.fix_hints.clear()
        self.generated_files.clear()
        self.reports.clear()
        self.logs.clear()
        self.log_entries.clear()
        self.current_agent = ""
        self.cancelled = False
        self.workspace_id = ""
        self.verified = False
        self.verification_log.clear()
        self.quality_score = 0.0
        self.verification_report = {}
        self.progress = 0
        self.success = True
        self.error = None
