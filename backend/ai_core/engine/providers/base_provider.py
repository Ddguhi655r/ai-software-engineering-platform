from abc import ABC, abstractmethod


class BaseProvider(ABC):
    """
    Base AI Provider
    """

    @property
    @abstractmethod
    def name(self) -> str:
        ...

    @abstractmethod
    def chat(
        self,
        system_prompt: str,
        user_prompt: str,
    ) -> dict:
        ...