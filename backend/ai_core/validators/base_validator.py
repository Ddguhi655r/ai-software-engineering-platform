from abc import ABC, abstractmethod


class BaseValidator(ABC):
    """
    Base class for all validators.
    """

    @abstractmethod
    def validate(self, data):
        pass