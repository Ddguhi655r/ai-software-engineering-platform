from ai_core.codegen.base_codegen import BaseCodeGenerator
from ai_core.codegen.registry import GeneratorRegistry

from ai_core.prompts.frontend_prompt import FrontendPrompt


@GeneratorRegistry.register("react.service")
class ReactServiceGenerator(BaseCodeGenerator):
    """
    React API Service Generator.
    """

    @property
    def name(self) -> str:
        return "React Service Generator"

    def build_prompt(self, state, file_info):

        return FrontendPrompt().build_service_prompt(
            project=state.project,
            architecture=state.architecture,
            file_info=file_info,
        )

    def validate(self, code: str, file=None):

        # Services must go through the shared authenticated client, which
        # attaches the JWT and refreshes it. A service importing axios
        # directly bypasses that and fails with 401 on every request.
        if "api/client" not in code:
            raise ValueError(
                "Generated service does not import the shared API client "
                "(expected: import client from \"../api/client\")."
            )

        if "import axios" in code:
            raise ValueError(
                "Generated service imports axios directly instead of using "
                "the shared client, so it would not send the auth token."
            )

        if "export" not in code:
            raise ValueError(
                "Generated service does not export any function."
            )

        return code

    def format(self, code: str):

        return code.strip() + "\n"
