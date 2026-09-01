from ai_core.codegen.base_codegen import BaseCodeGenerator
from ai_core.codegen.registry import GeneratorRegistry

from ai_core.prompts.backend_prompt import BackendPrompt


@GeneratorRegistry.register("django.view")
class DjangoViewGenerator(BaseCodeGenerator):
    """
    Django View Generator.

    Responsible for generating Django REST Framework views.py files.
    """

    @property
    def name(self) -> str:
        return "Django View Generator"

    # --------------------------------------------------
    # Build Prompt
    # --------------------------------------------------

    def build_prompt(self, state, file_info):

        self._contract = state.file_contracts.get(file_info.path)

        model_source = ""
        serializer_source = ""

        if self._contract:
            for dep_path in self._contract.depends_on_paths:
                if dep_path.endswith("models.py"):
                    model_source = self.get_generated_source(state, dep_path)
                elif dep_path.endswith("serializers.py"):
                    serializer_source = self.get_generated_source(state, dep_path)

        return BackendPrompt().build_view_prompt(
            project=state.project,
            architecture=state.architecture,
            file_info=file_info,
            contract=self._contract,
            model_source=model_source,
            serializer_source=serializer_source,
            correction_hint=state.fix_hints.get(file_info.path, ""),
        )

    # --------------------------------------------------
    # Validate
    # --------------------------------------------------

    def validate(self, code: str, file=None):

        if "class " not in code:
            raise ValueError(
                "Generated view does not contain any class."
            )

        if "ViewSet" not in code and "View" not in code:
            raise ValueError(
                "Generated code is not a Django/DRF view."
            )

        if self._contract and self._contract.provides:
            missing = [
                name for name in self._contract.provides
                if f"class {name}" not in code
            ]
            if missing:
                raise ValueError(
                    f"Generated view does not define the required "
                    f"class(es) {missing} (per the File Map contract)."
                )

        return code

    # --------------------------------------------------
    # Format
    # --------------------------------------------------

    def format(self, code: str):

        return code.strip() + "\n"
