from __future__ import annotations

from abc import ABC, abstractmethod

from ai_core.engine.ai_engine import AIEngine
from ai_core.models.workspace_state import WorkspaceState
from ai_core.workspace.models import LogLevel


class BaseAgent(ABC):

    def __init__(
        self,
        engine: AIEngine | None = None,
    ):
        from ai_core.dryrun.context import engine_for_current_mode

        self.engine = engine or engine_for_current_mode()

    @property
    @abstractmethod
    def name(self) -> str:
        ...

    @property
    def description(self) -> str:
        return ""

    def run(
        self,
        state: WorkspaceState,
    ) -> WorkspaceState:

        state.set_current_agent(self.name)

        self.before_execute(state)

        try:

            state = self.execute(state)

            self.after_execute(state)

            return state

        except Exception as ex:

            state.fail(str(ex))

            state.add_log(
                message=str(ex),
                level=LogLevel.ERROR,
                agent=self.name,
            )

            return state

    @abstractmethod
    def execute(
        self,
        state: WorkspaceState,
    ) -> WorkspaceState:
        ...

    def before_execute(
        self,
        state: WorkspaceState,
    ):
        ...

    def after_execute(
        self,
        state: WorkspaceState,
    ):
        ...
