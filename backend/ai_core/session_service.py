from __future__ import annotations

from ai_core.db import GenerationSession, SessionStatus
from ai_core.models import Project, Plan, Architecture, FileModel
from ai_core.models.workspace_state import WorkspaceState
from ai_core.codegen.project_graph import ProjectGraphBuilder
from ai_core.orchestrator import AIOrchestrator
from ai_core.cancellation import CancellationRegistry


class SessionService:
    """
    Bridges the persisted GenerationSession (database) and the in-memory
    WorkspaceState (what the agents/generators actually operate on).

    This is what makes the human-in-the-loop pause possible: planning
    output is serialized into the session, the user may edit it, and
    code generation later rebuilds a WorkspaceState from whatever the
    user approved - not from what the AI originally proposed.
    """

    def __init__(self):
        self.orchestrator = AIOrchestrator()

    # --------------------------------------------------
    # Phase 1: plan, then stop for review
    # --------------------------------------------------

    def start_planning(self, idea: str) -> GenerationSession:

        session = GenerationSession.objects.create(
            idea=idea, status=SessionStatus.PLANNING,
        )

        # The pipeline checks state.cancelled at safe points; a watcher
        # mirrors the cross-thread cancel signal into it.
        state = self._run_cancellable(
            session, lambda st: self.orchestrator.plan_only(idea, state=st)
        )

        if not state.success:
            session.status = SessionStatus.FAILED
            session.error = state.error or "Planning failed."
            session.logs = state.logs
            session.save()
            return session

        session.project = state.project.to_dict() if state.project else None
        session.plan = state.plan.to_dict() if state.plan else None
        session.architecture = state.architecture.to_dict() if state.architecture else None
        session.file_map = [f.to_dict() for f in state.file_map]
        session.logs = state.logs
        session.status = SessionStatus.AWAITING_APPROVAL
        session.save()

        return session

    # --------------------------------------------------
    # Phase 2: user approved (possibly with edits) -> generate
    # --------------------------------------------------

    def approve_and_generate(self, session: GenerationSession) -> GenerationSession:

        state = self._state_from_session(session)

        session.status = SessionStatus.GENERATING
        session.progress = 0
        session.progress_message = ""
        session.save(
            update_fields=["status", "progress", "progress_message", "updated_at"]
        )

        # Written straight to the row so a poll from the browser sees it
        # while this request is still running. Only these two columns
        # are touched, so it cannot clobber anything the run will save
        # at the end.
        def report(value: int, message: str) -> None:
            GenerationSession.objects.filter(pk=session.pk).update(
                progress=value, progress_message=message[:200]
            )

        state.progress_reporter = report

        state = self._run_cancellable(
            session, self.orchestrator.generate_from_state, state
        )

        # Saved whatever the outcome. A cancelled or quota-exhausted run
        # is exactly the case worth keeping: without this the next
        # attempt regenerates - and pays for - every file again.
        session.generated_files = [
            file.to_dict() for file in (state.generated_files or [])
        ]

        session.progress = 100 if state.success else state.progress
        session.progress_message = ""

        session.workspace_id = state.workspace_id
        session.verified = state.verified
        session.quality_score = state.quality_score
        session.verification_report = state.verification_report
        session.logs = state.logs + state.verification_log
        session.status = SessionStatus.COMPLETED if state.success else SessionStatus.FAILED
        session.error = state.error or ""
        session.save()

        return session

    # --------------------------------------------------

    @staticmethod
    def _run_cancellable(session, runner, state=None):
        """
        Runs a pipeline stage while a background watcher mirrors the
        cancel signal into the shared state, so the stage can stop at its
        next safe point.
        """

        import threading
        import time

        from ai_core.models.workspace_state import WorkspaceState

        state = state if state is not None else WorkspaceState(idea=session.idea)
        stop_watching = threading.Event()

        def watch():
            while not stop_watching.wait(0.5):
                if CancellationRegistry.is_cancelled(session.pk):
                    state.cancelled = True
                    return

        watcher = threading.Thread(target=watch, daemon=True)
        watcher.start()

        try:
            return runner(state)
        finally:
            stop_watching.set()
            CancellationRegistry.clear(session.pk)

    @staticmethod
    def _state_from_session(session: GenerationSession) -> WorkspaceState:
        """
        Rebuilds a WorkspaceState from the session's (possibly
        user-edited) planning data. The Project Graph contracts are
        recomputed here rather than restored, so that any edit the user
        made to the file map or entity names produces a fresh, internally
        consistent set of contracts.
        """

        state = WorkspaceState(idea=session.idea)
        state.branding = session.branding or {}

        # Restore anything a previous attempt already produced, so the
        # generator can skip it rather than repeat it.
        # FileModel is imported at module level; importing it again
        # inside this function made the name local to the whole function
        # and broke the file_map line further down.
        if session.generated_files:
            state.generated_files = [
                FileModel.from_dict(item) for item in session.generated_files
            ]

        if session.project:
            state.project = Project.from_dict(session.project)
        if session.plan:
            state.plan = Plan.from_dict(session.plan)
        if session.architecture:
            state.architecture = Architecture.from_dict(session.architecture)

        file_map = [FileModel.from_dict(item) for item in (session.file_map or [])]

        graph_builder = ProjectGraphBuilder()
        state.file_map = graph_builder.topological_order(file_map)
        state.file_contracts = graph_builder.build(state.file_map, state.architecture)

        state.set_progress(80)

        return state
