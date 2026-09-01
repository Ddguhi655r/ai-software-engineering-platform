from ai_core.codegen.base_codegen import BaseCodeGenerator
from ai_core.codegen.registry import GeneratorRegistry
from ai_core.prompts.fastapi_prompt import FastAPIPrompt


@GeneratorRegistry.register("fastapi.router")
class FastAPIRouterGenerator(BaseCodeGenerator):
    """APIRouter with CRUD endpoints for a FastAPI backend."""

    @property
    def name(self) -> str:
        return "FastAPI Router Generator"

    def build_prompt(self, state, file_info):
        self._contract = state.file_contracts.get(file_info.path)

        model_source = schema_source = ""
        if self._contract:
            for dep in self._contract.depends_on_paths:
                if dep.endswith("models.py"):
                    model_source = self.get_generated_source(state, dep)
                elif dep.endswith("schemas.py"):
                    schema_source = self.get_generated_source(state, dep)

        return FastAPIPrompt().build_router_prompt(
            project=state.project,
            architecture=state.architecture,
            file_info=file_info,
            contract=self._contract,
            model_source=model_source,
            schema_source=schema_source,
            correction_hint=state.fix_hints.get(file_info.path, ""),
        )

    def validate(self, code: str, file=None):
        if "APIRouter" not in code:
            raise ValueError("Generated router does not create an APIRouter.")

        if "router" not in code:
            raise ValueError("Generated router does not define a router variable.")

        # main.py includes routers by this exact name; a differently named
        # variable would leave the endpoints unreachable.
        if "router = APIRouter" not in code:
            raise ValueError(
                "The APIRouter must be assigned to a module-level variable "
                "named exactly 'router' so main.py can include it."
            )
        return code
