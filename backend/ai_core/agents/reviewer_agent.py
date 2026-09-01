from __future__ import annotations

from pathlib import Path

from ai_core.agents.base_agent import BaseAgent
from ai_core.prompts import ReviewPrompt
from ai_core.prompts.backend_prompt import _entity_spec
from ai_core.verification.response_normalizer import ResponseNormalizer
from ai_core.engine import task_budgets


class ReviewerAgent(BaseAgent):
    """
    Final quality pass over generated backend code.

    Each file was written by a generator that could only see its own
    contract and its direct dependencies. This agent re-reads a file
    together with the rest of its module and the intended data design,
    which is what makes it able to catch problems no single generator
    could: fields that don't exist on the model, N+1 queries, missing
    indexes, validation from the design that was never implemented.

    Deliberately conservative:
      - only reviews models/serializers/views (where quality issues
        actually live - urls.py is mechanical)
      - a rejected or unparseable review is DISCARDED, keeping the
        original file, so a bad review can never make a working project
        worse
      - runs after generation, before verification, so anything it
        breaks is still caught by the validators
    """

    REVIEWABLE = {"django.model", "django.serializer", "django.view"}

    @property
    def name(self) -> str:
        return "Code Reviewer Agent"

    def execute(self, state):

        reviewable = [
            f for f in state.generated_files
            if f.generator in self.REVIEWABLE and f.content
        ]

        if not reviewable:
            state.log("[Reviewer] No backend files to review.")
            return state

        prompt = ReviewPrompt()
        normalizer = ResponseNormalizer()
        improved = 0

        for file in reviewable:
            context = self._module_context(state, file)
            entity_spec = _entity_spec(state.architecture, file.entity)

            result = self.engine.generate_code(
                system_prompt="",
                user_prompt=prompt.build(file, file.content, context, entity_spec),
                max_tokens=task_budgets.reviewer(),
            )

            if not result["success"]:
                state.log(f"[Reviewer] Skipped {file.path}: {result['error'][:120]}")
                continue

            normalized = normalizer.normalize(result["data"], Path(file.path))

            if not normalized.success:
                # Keep the original rather than risk replacing working
                # code with something that doesn't parse.
                state.log(f"[Reviewer] Discarded review of {file.path}: {normalized.error[:120]}")
                continue

            if normalized.code.strip() == file.content.strip():
                continue

            file.content = normalized.code
            improved += 1
            state.log(f"[Reviewer] Improved {file.path}")

        state.log(f"[Reviewer] Reviewed {len(reviewable)} file(s), improved {improved}.")
        state.set_progress(88)

        return state

    @staticmethod
    def _module_context(state, file) -> dict:
        """
        The other generated files in the same module, so the reviewer can
        check consistency across models/serializers/views together.
        """
        return {
            Path(other.path).name: other.content
            for other in state.generated_files
            if other.module == file.module
            and other.path != file.path
            and other.content
        }
