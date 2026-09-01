from ai_core.workflow.workflow import Workflow

from ai_core.agents.ceo_agent import CEOAgent
from ai_core.agents.planner_agent import PlannerAgent
from ai_core.agents.architecture_agent import ArchitectureAgent
from ai_core.agents.filemap_agent import FileMapAgent


class AgentStep:

    def __init__(self, agent):
        self.agent = agent

    @property
    def name(self):
        return self.agent.name

    def execute(self, state):
        return self.agent.run(state)


def build_pipeline():
    """
    NOTE: this is an alternative Workflow-based composition of the same
    4 agents used by ai_core.orchestrator.AIOrchestrator (which drives
    them directly through ExecutionEngine). This function is not
    currently called anywhere; it's kept for consistency in case a
    Workflow-based entry point is wired up later.
    """

    workflow = Workflow("software_engineering")

    workflow.add_step(AgentStep(CEOAgent()))
    workflow.add_step(AgentStep(PlannerAgent()))
    workflow.add_step(AgentStep(ArchitectureAgent()))
    workflow.add_step(AgentStep(FileMapAgent()))

    return workflow