from ai_core.codegen.base_codegen import BaseCodeGenerator
from ai_core.codegen.registry import GeneratorRegistry
from ai_core.prompts.fastapi_prompt import FastAPIPrompt


@GeneratorRegistry.register("fastapi.model")
class FastAPIModelGenerator(BaseCodeGenerator):
    """SQLAlchemy model for a FastAPI backend."""

    @property
    def name(self) -> str:
        return "FastAPI Model Generator"

    def build_prompt(self, state, file_info):
        self._contract = state.file_contracts.get(file_info.path)
        return FastAPIPrompt().build_model_prompt(
            project=state.project,
            architecture=state.architecture,
            file_info=file_info,
            contract=self._contract,
            correction_hint=state.fix_hints.get(file_info.path, ""),
        )

    def validate(self, code: str, file=None):
        if "mapped_column" not in code and "Column" not in code:
            raise ValueError("Generated model is not a SQLAlchemy model.")

        if "__tablename__" not in code:
            raise ValueError("Generated model does not define __tablename__.")

        if self._contract and self._contract.provides:
            required = self._contract.provides[0]
            if f"class {required}" not in code:
                raise ValueError(
                    f"Generated model does not define the required class "
                    f"'{required}' (per the File Map contract)."
                )
        return code
