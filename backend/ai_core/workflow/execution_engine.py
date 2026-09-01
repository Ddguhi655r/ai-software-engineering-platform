from __future__ import annotations

from ai_core.models.workspace_state import WorkspaceState


class ExecutionEngine:
    """
    Executes AI agents sequentially, stopping at the first failure.

    Each agent consumes the previous agent's output (Planner needs the
    CEO's project, Architecture needs the plan, and so on), so once one
    fails there is nothing useful for the rest to do - continuing would
    only burn API quota and bury the real error under repeated
    downstream failures.
    """

    def __init__(self, agents: list):
        self.agents = agents

    def run(self, state: WorkspaceState) -> WorkspaceState:

        for agent in self.agents:

            if state.cancelled:
                state.log("Cancelled by the user - stopping before "
                          f"'{agent.name}'.")
                state.success = False
                state.error = "Cancelled by the user."
                return state

            state = agent.run(state)

            if not state.success:
                state.log(
                    f"Stopped after '{agent.name}' failed - "
                    f"the remaining agents depend on its output."
                )
                return state

        state.set_progress(100)

        return state