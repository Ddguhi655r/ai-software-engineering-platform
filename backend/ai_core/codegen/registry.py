from __future__ import annotations

from typing import Type

from .base_codegen import BaseCodeGenerator


class GeneratorRegistry:
    """
    Registry Pattern implementation for code generators.

    Generators register themselves with a decorator:

        @GeneratorRegistry.register("django.model")
        class DjangoModelGenerator(BaseCodeGenerator):
            ...
    """

    _generators: dict[str, Type[BaseCodeGenerator]] = {}

    @classmethod
    def register(cls, name: str):
        """
        Returns a class decorator that registers the decorated
        generator class under the given name and returns it unchanged.
        """

        def decorator(generator_cls: Type[BaseCodeGenerator]) -> Type[BaseCodeGenerator]:
            cls._generators[name.lower()] = generator_cls
            return generator_cls

        return decorator

    @classmethod
    def get(cls, name: str) -> BaseCodeGenerator:

        generator = cls._generators.get(name.lower())

        if generator is None:
            raise ValueError(
                f"Generator '{name}' is not registered."
            )

        return generator()

    @classmethod
    def exists(cls, name: str) -> bool:
        return name.lower() in cls._generators

    @classmethod
    def all(cls) -> list[str]:
        return sorted(cls._generators.keys())
