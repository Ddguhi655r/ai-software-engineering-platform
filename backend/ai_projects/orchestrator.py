from __future__ import annotations

from django.utils import timezone

from ai_core.agents.ceo_agent import CEOAgent
from ai_core.agents.planner_agent import PlannerAgent
from ai_core.agents.architecture_agent import ArchitectureAgent
from ai_core.agents.filemap_agent import FileMapAgent

from ai_core.models import Project, Plan, Architecture, FileModel
from ai_core.models.workspace_state import WorkspaceState

from .models import ProjectRecord, AgentRun, AGENT_SEQUENCE


class InteractiveOrchestrator:
    """
    Runs CEO -> Planner -> Architecture -> File Map one stage at a time,
    persisting every attempt (AgentRun) and pausing after each one for
    the user to Continue/Edit/Regenerate/Accept, instead of the single
    synchronous ai_core.orchestrator.AIOrchestrator.generate() call that
    runs the whole pipeline in one shot with no checkpoints. Code
    generation + verification are triggered separately once the File Map
    is accepted (see generate_project below) - they remain a single
    batch step for now.
    """

    AGENT_CLASSES = {
        "ceo": CEOAgent,
        "planner": PlannerAgent,
        "architecture": ArchitectureAgent,
        "filemap": FileMapAgent,
    }

    # --------------------------------------------------
    # Starting and advancing the interactive pipeline
    # --------------------------------------------------

    def start_project(self, idea: str) -> ProjectRecord:
        project = ProjectRecord.objects.create(idea=idea, status="ceo_pending")
        self.run_agent(project, "ceo")
        return project

    def run_agent(self, project: ProjectRecord, agent_name: str) -> AgentRun:

        state = self._build_state_from_project(project)
        agent_cls = self.AGENT_CLASSES[agent_name]

        run = AgentRun.objects.create(project=project, agent_name=agent_name, status="running")

        try:
            result_state = agent_cls().run(state)
        except Exception as ex:
            # BaseAgent.run() already catches exceptions from execute()
            # internally and returns a failed state - this is a further
            # safety net for anything unexpected in the surrounding code.
            run.status = "failed"
            run.error_message = str(ex)
            run.completed_at = timezone.now()
            run.save()
            project.status = f"{agent_name}_failed"
            project.save()
            return run

        if not result_state.success:
            run.status = "failed"
            run.error_message = result_state.error or "Unknown error"
            run.completed_at = timezone.now()
            run.save()
            project.status = f"{agent_name}_failed"
            project.save()
            return run

        run.output_data = self._extract_agent_output(agent_name, result_state)
        run.status = "completed"
        run.completed_at = timezone.now()
        run.save()

        project.status = f"{agent_name}_review"
        project.save()

        return run

    def regenerate_agent(self, project: ProjectRecord, agent_name: str) -> AgentRun:
        """
        Re-runs the SAME agent fresh, with the SAME accepted upstream
        inputs (a new AgentRun row - the previous attempt is kept for
        history, not overwritten).
        """
        return self.run_agent(project, agent_name)

    def edit_agent_output(self, project: ProjectRecord, agent_name: str, edited_data) -> AgentRun:
        run = self._latest_run(project, agent_name)
        if run is None:
            raise ValueError(f"No run exists yet for agent '{agent_name}'.")

        run.output_data = edited_data
        run.is_edited = True
        run.save()
        return run

    def accept_agent(self, project: ProjectRecord, agent_name: str) -> ProjectRecord:
        run = self._latest_run(project, agent_name)
        if run is None or run.status != "completed":
            raise ValueError(f"Agent '{agent_name}' has no completed run to accept.")

        run.is_accepted = True
        run.save()

        self._persist_accepted_output(project, agent_name, run.output_data)

        next_agent = self._next_agent(agent_name)
        if next_agent:
            project.status = f"{next_agent}_pending"
            project.save()
            self.run_agent(project, next_agent)
        else:
            project.status = "ready_to_generate"
            project.save()

        return project

    # --------------------------------------------------
    # Editing an earlier, already-accepted stage: everything after it
    # must be invalidated and re-run, per the request's requirement #3.
    # --------------------------------------------------

    def edit_and_rerun_from(self, project: ProjectRecord, agent_name: str, edited_data) -> ProjectRecord:

        run = self.edit_agent_output(project, agent_name, edited_data)
        run.is_accepted = True
        run.save()

        self._persist_accepted_output(project, agent_name, edited_data)
        self._invalidate_downstream(project, agent_name)

        next_agent = self._next_agent(agent_name)
        if next_agent:
            project.status = f"{next_agent}_pending"
            project.save()
            self.run_agent(project, next_agent)
        else:
            project.status = "ready_to_generate"
            project.save()

        return project

    def _invalidate_downstream(self, project: ProjectRecord, agent_name: str) -> None:
        """
        Clears the accepted output of every stage AFTER agent_name, so
        the UI correctly shows them as not-yet-run again. The agent
        itself that was edited is NOT re-run (its output was just
        supplied directly by the user).
        """

        idx = AGENT_SEQUENCE.index(agent_name)
        for downstream in AGENT_SEQUENCE[idx + 1:]:
            self._persist_accepted_output(project, downstream, None)

    def generate_project(self, project: ProjectRecord) -> ProjectRecord:
        """
        Runs Code Generation -> Scaffolding -> Verification once the
        File Map has been accepted, reusing
        ai_core.orchestrator.AIOrchestrator.generate_from_state so this
        logic exists in exactly one place.
        """

        from ai_core.orchestrator import AIOrchestrator

        project.status = "generating"
        project.save()

        state = self._build_state_from_project(project)

        result_state = AIOrchestrator().generate_from_state(state)

        project.workspace_id = result_state.workspace_id
        project.verified = result_state.verified
        project.quality_score = result_state.quality_score
        project.verification_report = result_state.verification_report
        project.verification_log = result_state.verification_log
        project.verification_log = result_state.verification_log
        project.generated_files_data = [f.to_dict() for f in result_state.generated_files]
        project.status = "completed" if result_state.success else "generation_failed"
        project.save()

        return project

    # --------------------------------------------------
    # Internals
    # --------------------------------------------------

    def _build_state_from_project(self, project: ProjectRecord) -> WorkspaceState:

        from ai_core.codegen.project_graph import ProjectGraphBuilder

        state = WorkspaceState(idea=project.idea)

        if project.project_data:
            state.project = Project.from_dict(project.project_data)
        if project.plan_data:
            state.plan = Plan.from_dict(project.plan_data)
        if project.architecture_data:
            state.architecture = Architecture.from_dict(project.architecture_data)
        if project.file_map_data:
            state.file_map = [FileModel.from_dict(item) for item in project.file_map_data]
            # file_contracts is derived from file_map, not itself persisted -
            # it must be rebuilt every time state is reconstructed across
            # requests, or every generator prompt silently loses its
            # deterministic naming/import contract.
            state.file_contracts = ProjectGraphBuilder().build(state.file_map)

        return state

    @staticmethod
    def _extract_agent_output(agent_name: str, state: WorkspaceState):
        if agent_name == "ceo":
            return state.project.to_dict() if state.project else None
        if agent_name == "planner":
            return state.plan.to_dict() if state.plan else None
        if agent_name == "architecture":
            return state.architecture.to_dict() if state.architecture else None
        if agent_name == "filemap":
            return [f.to_dict() for f in state.file_map]
        return None

    @staticmethod
    def _persist_accepted_output(project: ProjectRecord, agent_name: str, output_data) -> None:
        if agent_name == "ceo":
            project.project_data = output_data
        elif agent_name == "planner":
            project.plan_data = output_data
        elif agent_name == "architecture":
            project.architecture_data = output_data
        elif agent_name == "filemap":
            project.file_map_data = output_data
        project.save()

    @staticmethod
    def _next_agent(agent_name: str) -> str | None:
        idx = AGENT_SEQUENCE.index(agent_name)
        if idx + 1 < len(AGENT_SEQUENCE):
            return AGENT_SEQUENCE[idx + 1]
        return None

    @staticmethod
    def _latest_run(project: ProjectRecord, agent_name: str) -> AgentRun | None:
        return project.agent_runs.filter(agent_name=agent_name).order_by("-started_at").first()
