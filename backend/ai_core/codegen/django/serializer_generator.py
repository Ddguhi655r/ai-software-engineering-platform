from ai_core.codegen.base_codegen import BaseCodeGenerator
from ai_core.codegen.registry import GeneratorRegistry

from ai_core.prompts.backend_prompt import BackendPrompt


@GeneratorRegistry.register("django.serializer")
class DjangoSerializerGenerator(BaseCodeGenerator):
    """
    Django Serializer Generator.

    Responsible for generating Django REST Framework serializers.py files.
    """

    @property
    def name(self) -> str:
        return "Django Serializer Generator"

    # --------------------------------------------------
    # Build Prompt
    # --------------------------------------------------

    def build_prompt(self, state, file_info):

        self._contract = state.file_contracts.get(file_info.path)

        model_source = ""
        if self._contract and self._contract.depends_on_paths:
            model_source = self.get_generated_source(state, self._contract.depends_on_paths[0])

        return BackendPrompt().build_serializer_prompt(
            project=state.project,
            architecture=state.architecture,
            file_info=file_info,
            contract=self._contract,
            model_source=model_source,
            correction_hint=state.fix_hints.get(file_info.path, ""),
        )

    # --------------------------------------------------
    # Validate
    # --------------------------------------------------

    def validate(self, code: str, file=None):

        if "class " not in code:
            raise ValueError(
                "Generated serializer does not contain any class."
            )

        if "Serializer" not in code:
            raise ValueError(
                "Generated code is not a DRF serializer."
            )

        if self._contract and self._contract.provides:
            missing = [
                name for name in self._contract.provides
                if f"class {name}" not in code
            ]
            if missing:
                raise ValueError(
                    f"Generated serializer does not define the required "
                    f"class(es) {missing} (per the File Map contract)."
                )

        return code

    # --------------------------------------------------
    # Format
    # --------------------------------------------------

    def format(self, code: str):

        return code.strip() + "\n"
