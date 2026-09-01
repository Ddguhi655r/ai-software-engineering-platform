from ai_core.codegen.base_codegen import BaseCodeGenerator
from ai_core.codegen.registry import GeneratorRegistry

from ai_core.prompts.backend_prompt import BackendPrompt


@GeneratorRegistry.register("django.tests")
class DjangoTestsGenerator(BaseCodeGenerator):
    """
    Generates tests.py for an app, using the already-generated model,
    serializer and view as context so the tests exercise what actually
    exists rather than an imagined API.
    """

    @property
    def name(self) -> str:
        return "Django Tests Generator"

    def build_prompt(self, state, file_info):

        self._contract = state.file_contracts.get(file_info.path)

        model_source = serializer_source = view_source = ""

        if self._contract:
            for dep_path in self._contract.depends_on_paths:
                if dep_path.endswith("models.py"):
                    model_source = self.get_generated_source(state, dep_path)
                elif dep_path.endswith("serializers.py"):
                    serializer_source = self.get_generated_source(state, dep_path)
                elif dep_path.endswith("views.py"):
                    view_source = self.get_generated_source(state, dep_path)

        return BackendPrompt().build_tests_prompt(
            project=state.project,
            architecture=state.architecture,
            file_info=file_info,
            contract=self._contract,
            model_source=model_source,
            serializer_source=serializer_source,
            view_source=view_source,
            correction_hint=state.fix_hints.get(file_info.path, ""),
        )

    def validate(self, code: str, file=None):

        if "class " not in code or "TestCase" not in code:
            raise ValueError(
                "Generated tests do not define a TestCase class."
            )

        if "def test_" not in code:
            raise ValueError(
                "Generated tests contain no test methods."
            )

        # Guard against the classic worthless test the prompt forbids.
        meaningful = [
            line for line in code.splitlines()
            if "assert" in line and "assertTrue(True)" not in line.replace(" ", "")
        ]
        if not meaningful:
            raise ValueError(
                "Generated tests contain no meaningful assertions."
            )

        return code

    def format(self, code: str):
        return code.strip() + "\n"
