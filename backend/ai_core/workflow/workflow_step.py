from abc import ABC, abstractmethod


class WorkflowStep(ABC):
    """
    Base workflow step.
    """

    @property
    @abstractmethod
    def name(self) -> str:
        pass

    @abstractmethod
    def execute(self, state):
        """
        Execute this workflow step.
        """
        pass