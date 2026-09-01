from __future__ import annotations

from dataclasses import dataclass


@dataclass(slots=True)
class GenerationJob:
    """
    Represents a single unit of work in the code generation queue.
    """

    order: int
    path: str
    generator: str
    dependencies: list[str]
    priority: int = 1
    completed: bool = False
