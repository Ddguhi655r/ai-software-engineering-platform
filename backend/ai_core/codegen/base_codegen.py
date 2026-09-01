from __future__ import annotations

from abc import ABC, abstractmethod

from ai_core.engine.ai_engine import AIEngine
from ai_core.engine import task_budgets


class BaseCodeGenerator(ABC):
    """
    Base class for all code generators.

    Template Method Pattern: `generate()` defines the fixed algorithm
    skeleton (build prompt -> call the AI engine -> validate -> format).
    Subclasses only need to implement `build_prompt`, and may optionally
    override `validate`/`format` to customize those steps.
    """

    def __init__(self):
        from ai_core.dryrun.context import engine_for_current_mode

        self.engine = engine_for_current_mode()

    @property
    @abstractmethod
    def name(self) -> str:
        ...

    @abstractmethod
    def build_prompt(self, state, file):
        ...

    def validate(self, code: str, file=None) -> str:
        """
        Hook for subclasses to validate generated code. `file` (the
        FileModel being generated) is provided so subclasses can check
        against the deterministic contract (e.g. the exact class name
        required) rather than only generic patterns.
        Default implementation performs no validation.
        """
        return code

    def format(self, code: str) -> str:
        """
        Hook for subclasses to format generated code.
        Default implementation just ensures a trailing newline.
        """
        return code.strip() + "\n"

    def generate(self, state, file):

        from pathlib import Path

        from ai_core.verification.response_normalizer import ResponseNormalizer

        prompt = self.build_prompt(state, file)

        result = self.engine.generate_code(
            system_prompt="",
            user_prompt=prompt,
            # One source file. Reserving a large budget per call is what
            # pushed a full generation over the provider's per-minute
            # allowance and caused constant rate limiting.
            max_tokens=task_budgets.codegen(),
        )

        if not result["success"]:
            raise RuntimeError(result["error"])

        # Step 1: strip markdown fences / prose and confirm the response
        # actually parses as valid source for this file's language,
        # using a real parser (ai_core.verification.parsers). A response
        # that is truncated, or is prose instead of code, is rejected
        # here - it never reaches disk.
        normalized = ResponseNormalizer().normalize(result["data"], Path(file.path))

        if not normalized.success:
            raise RuntimeError(normalized.error)

        # Step 2: contract-level checks (exact required class name etc.),
        # implemented per generator.
        code = self.validate(normalized.code, file)
        code = self.format(code)

        file.content = code

        return file

    @staticmethod
    def get_generated_source(state, path: str) -> str:
        """
        Looks up the real, already-generated content of a dependency
        file (e.g. models.py while generating serializers.py), by path,
        from state.generated_files. Returns "" if not found (generation
        order should normally prevent this, but callers must not crash
        if it happens).
        """
        for generated in state.generated_files:
            if generated.path == path:
                return generated.content or ""
        return ""