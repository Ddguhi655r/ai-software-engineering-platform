from ai_core.codegen.base_codegen import BaseCodeGenerator
from ai_core.codegen.registry import GeneratorRegistry

from ai_core.prompts.frontend_prompt import FrontendPrompt


@GeneratorRegistry.register("react.page")
class ReactPageGenerator(BaseCodeGenerator):
    """
    React Page Generator.
    """

    @property
    def name(self) -> str:
        return "React Page Generator"

    def build_prompt(self, state, file_info):

        return FrontendPrompt().build_page_prompt(
            project=state.project,
            architecture=state.architecture,
            file_info=file_info,
        )

    def validate(self, code: str, file=None):

        if "export default" not in code:
            raise ValueError(
                "Generated page does not export a default component."
            )

        return code

    def format(self, code: str):

        return code.strip() + "\n"
