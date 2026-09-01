from ai_core.codegen.base_codegen import BaseCodeGenerator
from ai_core.codegen.registry import GeneratorRegistry

from ai_core.prompts.backend_prompt import BackendPrompt


@GeneratorRegistry.register("django.model")
class DjangoModelGenerator(BaseCodeGenerator):
    """
    Django Model Generator.

    Responsible for generating Django models.py files.
    """

    @property
    def name(self) -> str:
        return "Django Model Generator"

    # --------------------------------------------------
    # Build Prompt
    # --------------------------------------------------

    def build_prompt(self, state, file_info):

        self._contract = state.file_contracts.get(file_info.path)

        return BackendPrompt().build_model_prompt(
            project=state.project,
            architecture=state.architecture,
            file_info=file_info,
            contract=self._contract,
            correction_hint=state.fix_hints.get(file_info.path, ""),
        )

    # --------------------------------------------------
    # Validate
    # --------------------------------------------------

    def validate(self, code: str, file=None):

        if "class " not in code:
            raise ValueError(
                "Generated model does not contain any class."
            )

        if "models.Model" not in code:
            raise ValueError(
                "Generated code is not a Django model."
            )

        if self._contract and self._contract.provides:
            missing = [
                name for name in self._contract.provides
                if f"class {name}" not in code
            ]
            if missing:
                raise ValueError(
                    f"Generated model does not define the required "
                    f"class(es) {missing} (per the File Map contract)."
                )

        return code

    # --------------------------------------------------
    # Format
    # --------------------------------------------------

    def format(self, code: str):

        return code.strip() + "\n"
