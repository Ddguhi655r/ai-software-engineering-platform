from __future__ import annotations

from pathlib import Path

from ai_core.workflow.execution_engine import ExecutionEngine

from ai_core.agents.ceo_agent import CEOAgent
from ai_core.agents.planner_agent import PlannerAgent
from ai_core.agents.architecture_agent import ArchitectureAgent
from ai_core.agents.filemap_agent import FileMapAgent
from ai_core.agents.reviewer_agent import ReviewerAgent

from ai_core.codegen.code_generator import CodeGenerator
from ai_core.managers.workspace_manager import WorkspaceManager
from ai_core.managers.file_manager import FileManager
from ai_core.managers.project_scaffolder import ProjectScaffolder
from ai_core.managers.fastapi_scaffolder import FastAPIScaffolder
from ai_core.framework import detect, FASTAPI
from ai_core.verification.pipeline import VerificationPipeline

from ai_core.models.workspace_state import WorkspaceState


class AIOrchestrator:
    """
    Main entry point of the AI Platform.

    Pipeline: Idea -> CEO -> Planner -> Architecture -> File Map ->
    Code Generators -> Project Scaffolder -> Project Validation ->
    Auto Fix -> Build Verification -> (ZIP export is handled by the
    download endpoint, gated on state.verified).
    """

    def __init__(self):

        self.execution = ExecutionEngine([
            CEOAgent(),
            PlannerAgent(),
            ArchitectureAgent(),
            FileMapAgent(),
        ])

        self.generator = CodeGenerator()
        self.reviewer = ReviewerAgent()
        self.scaffolder = ProjectScaffolder()
        self.fastapi_scaffolder = FastAPIScaffolder()
        self.workspace_manager = WorkspaceManager()
        self.verification_pipeline = VerificationPipeline()

    def generate(self, idea: str):

        state = WorkspaceState(idea=idea)

        state = self.execution.run(state)

        if not state.success:
            return state

        return self.generate_from_state(state)

    def plan_only(self, idea: str, state: WorkspaceState | None = None) -> WorkspaceState:
        """
        Runs ONLY the planning agents (CEO -> Planner -> Architecture ->
        File Map) and stops, without generating a single line of code.

        This is the first half of the human-in-the-loop flow: the result
        is persisted to a GenerationSession and shown to the user, who
        may edit or reject it. Code generation happens later, in a
        separate request, via generate_from_state().
        """

        state = state if state is not None else WorkspaceState(idea=idea)
        state.idea = idea
        return self.execution.run(state)

    def generate_from_state(self, state: WorkspaceState):
        """
        Runs Code Generators -> Project Scaffolder -> Verification for a
        WorkspaceState whose project/plan/architecture/file_map are
        already populated - shared by both the single-shot `generate()`
        above and ai_projects.orchestrator.InteractiveOrchestrator, which
        builds this same state incrementally across several requests
        with a review/accept step after each planning agent.
        """

        state = self.generator.generate(state)

        if not state.success:
            return state

        # Quality pass BEFORE verification: the reviewer sees each file
        # alongside the rest of its module and the intended data design,
        # so it catches cross-file problems no single generator could.
        # Running it here (rather than after verification) means anything
        # it breaks is still caught by the validators.
        state = self.reviewer.run(state)

        if not state.success:
            return state

        # Quality pass BEFORE verification: the reviewer sees each file
        # alongside the rest of its module and the intended data design,
        # so it catches cross-file problems no single generator could.
        # Running it here (rather than after verification) means anything
        # it breaks is still caught by the validators.
        project_name = (
            state.project.project_name if state.project else "Untitled_Project"
        )

        workspace = self.workspace_manager.create_workspace(project_name)
        state.workspace_id = Path(workspace["path"]).name
        workspace_path = Path(workspace["path"]).resolve()

        file_manager = FileManager(workspace["path"])

        # AI-generated source files.
        file_manager.write_files(state.generated_files)

        # Deterministic project boilerplate (manage.py, config/, Django
        # app skeletons, package.json, App.jsx routing, Docker, CI,
        # README...).
        scaffold_files = self._scaffold_for_framework(state)
        file_manager.write_files(scaffold_files)

        state.log(f"Project written to workspace: {workspace['path']}")
        state.set_progress(90)

        # Project Validation -> Auto Fix -> Build Verification. This is
        # what actually guarantees the exported project runs - nothing
        # is considered "done" until this passes. The pipeline writes
        # verification_report.json into the workspace itself (for both
        # outcomes), which is the single source of truth the download
        # endpoint checks.
        result = self.verification_pipeline.run(state, workspace_path)

        state.verification_log = result.log
        state.verified = result.passed
        state.quality_score = result.quality_score
        state.verification_report = result.report

        if not result.passed:
            state.log(
                "Verification failed - download is disabled until this is resolved."
            )
        else:
            state.log(
                f"Project verified: all checks passed "
                f"(quality score {result.quality_score}/100)."
            )

        state.set_progress(100)

        return state

    def _scaffold_for_framework(self, state):
        """
        Deterministic infrastructure for the project's backend framework.

        Django and FastAPI need entirely different scaffolding (settings
        and manage.py versus database/auth/main), so the choice is made
        once here from the project definition rather than being guessed
        per file.
        """

        framework = detect(state.project)

        if framework != FASTAPI:
            return self.scaffolder.scaffold(state)

        modules, entities = [], {}
        for file in state.file_map:
            if not file.generator.startswith("fastapi.") or not file.module:
                continue
            if file.module not in modules:
                modules.append(file.module)
            if file.generator == "fastapi.model" and file.entity:
                entities[file.module] = file.entity

        files = self.fastapi_scaffolder.scaffold(state.project, modules, entities)

        # The frontend is framework-independent, so its scaffolding is
        # reused rather than duplicated.
        page_modules = self.scaffolder._collect_page_modules(state.file_map)
        files += self.scaffolder._frontend_scaffold(state.project, page_modules)

        return files
