from ai_core.codegen.base_codegen import BaseCodeGenerator
from ai_core.codegen.registry import GeneratorRegistry
from ai_core.prompts.fastapi_prompt import FastAPIPrompt


@GeneratorRegistry.register("fastapi.schema")
class FastAPISchemaGenerator(BaseCodeGenerator):
    """Pydantic v2 schemas for a FastAPI backend."""

    @property
    def name(self) -> str:
        return "FastAPI Schema Generator"

    def build_prompt(self, state, file_info):
        self._contract = state.file_contracts.get(file_info.path)

        model_source = ""
        if self._contract and self._contract.depends_on_paths:
            model_source = self.get_generated_source(
                state, self._contract.depends_on_paths[0]
            )

        return FastAPIPrompt().build_schema_prompt(
            project=state.project,
            architecture=state.architecture,
            file_info=file_info,
            contract=self._contract,
            model_source=model_source,
            correction_hint=state.fix_hints.get(file_info.path, ""),
        )

    def validate(self, code: str, file=None):
        if "BaseModel" not in code:
            raise ValueError("Generated schemas do not use Pydantic BaseModel.")

        # Pydantic v1 syntax in a v2 project fails at import time, which is
        # a confusing error to debug - reject it here instead.
        if "from pydantic import validator" in code or "@validator" in code:
            raise ValueError(
                "Generated schemas use the Pydantic v1 @validator; this "
                "project uses Pydantic v2 (@field_validator)."
            )

        if self._contract and self._contract.provides:
            required = self._contract.provides[0]
            if f"class {required}" not in code:
                raise ValueError(
                    f"Generated schemas do not define the required class "
                    f"'{required}' (per the File Map contract)."
                )
        return code
