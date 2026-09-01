from ai_core.codegen.base_codegen import BaseCodeGenerator
from ai_core.codegen.registry import GeneratorRegistry

from ai_core.prompts.backend_prompt import BackendPrompt


@GeneratorRegistry.register("django.urls")
class DjangoUrlsGenerator(BaseCodeGenerator):
    """
    Django URLs Generator.

    Responsible for generating urls.py files.
    """

    @property
    def name(self) -> str:
        return "Django URLs Generator"

    # --------------------------------------------------
    # Build Prompt
    # --------------------------------------------------

    def build_prompt(self, state, file_info):

        self._contract = state.file_contracts.get(file_info.path)

        view_source = ""
        if self._contract and self._contract.depends_on_paths:
            view_source = self.get_generated_source(state, self._contract.depends_on_paths[0])

        return BackendPrompt().build_url_prompt(
            project=state.project,
            architecture=state.architecture,
            file_info=file_info,
            contract=self._contract,
            view_source=view_source,
            correction_hint=state.fix_hints.get(file_info.path, ""),
        )

    # --------------------------------------------------
    # Validate
    # --------------------------------------------------

    def validate(self, code: str, file=None):

        if "urlpatterns" not in code:
            raise ValueError(
                "Generated code does not define urlpatterns."
            )

        if self._contract and self._contract.allowed_local_imports:
            # Every ViewSet the module defines must be routed - an
            # unregistered one is silently unreachable.
            missing = [
                symbol for _, symbol in self._contract.allowed_local_imports
                if symbol not in code
            ]
            if missing:
                raise ValueError(
                    f"Generated urls.py does not register the required "
                    f"view(s) {missing} (per the File Map contract)."
                )

        return code

    # --------------------------------------------------
    # Format
    # --------------------------------------------------

    def format(self, code: str):

        return code.strip() + "\n"
