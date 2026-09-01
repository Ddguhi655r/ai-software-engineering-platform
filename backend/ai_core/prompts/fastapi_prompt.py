from ai_core.prompts.base_prompt import BasePrompt
from ai_core.prompts.backend_prompt import (
    _entity_spec,
    _api_spec,
    _format_allowed_imports,
    _format_correction,
)


class FastAPIPrompt(BasePrompt):
    """
    Prompt builder for FastAPI backends.

    Mirrors BackendPrompt's contract-driven approach: every builder is
    given the exact symbol name the file must define and a closed list
    of permitted local imports, both computed in Python rather than left
    to the AI. That is what keeps names consistent across models,
    schemas and routers - the same guarantee the Django path relies on.
    """

    def build(self, *args, **kwargs) -> str:
        raise NotImplementedError(
            "FastAPIPrompt has no single build(). Call build_model_prompt, "
            "build_schema_prompt or build_router_prompt."
        )

    # ==================================================

    def build_model_prompt(self, project, architecture, file_info, contract, correction_hint: str = ""):

        model_name = contract.provides[0] if contract.provides else file_info.entity

        return f"""
{self.system()}
{_format_correction(correction_hint)}
You are a Senior Python Engineer building a FastAPI backend.

Generate a SQLAlchemy model module.

Project: {project.project_name} - {project.description}
Module: {file_info.module}

DATA DESIGN - implement exactly this:

{_entity_spec(architecture, model_name)}

Requirements:

- The class MUST be named exactly `{model_name}`.
- Use SQLAlchemy 2.0 declarative style with `Mapped` and `mapped_column`.
- Import the shared Base: `from app.database import Base`
- __tablename__ = "{file_info.module}"
- Implement EVERY field from the data design, mapping types as:
    string   -> Mapped[str] = mapped_column(String(<max_length>))
    text     -> Mapped[str] = mapped_column(Text)
    integer  -> Mapped[int]
    decimal  -> Mapped[Decimal] = mapped_column(Numeric(12, 2))
    boolean  -> Mapped[bool] = mapped_column(default=False)
    date     -> Mapped[date]
    datetime -> Mapped[datetime]
    email/url-> Mapped[str] = mapped_column(String(255))
    choice   -> Mapped[str] = mapped_column(String(50))
    foreignkey -> Mapped[int] = mapped_column(ForeignKey("<table>.id"))
- Optional fields use Mapped[X | None] and nullable=True.
- Always include:
    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    created_at / updated_at with server defaults
- Add index=True on fields that will be filtered or searched.
- Add __repr__.

Return ONLY Python code. No markdown. No explanation.
"""

    # ==================================================

    def build_schema_prompt(self, project, architecture, file_info, contract,
                            model_source: str = "", correction_hint: str = ""):

        base_name = contract.provides[0] if contract.provides else f"{file_info.entity}Schema"
        entity = file_info.entity

        return f"""
{self.system()}
{_format_correction(correction_hint)}
You are a Senior Python Engineer building a FastAPI backend.

Generate Pydantic v2 schemas.

Module: {file_info.module}

DATA DESIGN (including business rules to enforce):

{_entity_spec(architecture, entity)}

Requirements:

- Define exactly these classes, with these exact names:
    {entity}Base    - shared fields
    {entity}Create  - inherits Base, used for POST
    {entity}Update  - all fields optional, used for PATCH
    {base_name}     - the read schema, inherits Base, adds id/created_at/
                      updated_at and `model_config = ConfigDict(from_attributes=True)`
- Pydantic v2 only: use `field_validator` / `model_validator`, never the
  v1 `validator`.
- Enforce the business rules above as real validators with clear messages.
- Use EmailStr for email fields and constrained types where the design
  specifies limits.
- You may ONLY use these local imports:
{_format_allowed_imports(contract.allowed_local_imports)}

The already-generated model:

{model_source}

Return ONLY Python code. No markdown. No explanation.
"""

    # ==================================================

    def build_router_prompt(self, project, architecture, file_info, contract,
                            model_source: str = "", schema_source: str = "",
                            correction_hint: str = ""):

        router_name = contract.provides[0] if contract.provides else "router"
        entity = file_info.entity

        return f"""
{self.system()}
{_format_correction(correction_hint)}
You are a Senior Python Engineer building a FastAPI backend.

Generate an APIRouter module with full CRUD.

Module: {file_info.module}

API ENDPOINTS DESIGNED FOR THIS MODULE:

{_api_spec(architecture, file_info.module)}

Requirements:

- Define the router as a module-level variable named exactly `{router_name}`:
      {router_name} = APIRouter(prefix="/{file_info.module}", tags=["{file_info.module}"])
- Implement: list (with skip/limit pagination), get by id, create, update
  (PATCH), delete.
- Use the shared session dependency: `from app.database import get_db`
  and `db: Session = Depends(get_db)`.
- Protect every endpoint with the shared auth dependency:
  `from app.auth import get_current_user` and
  `current_user = Depends(get_current_user)`.
- Raise HTTPException(404) when a record is not found - never return None.
- Use `response_model=` on every endpoint so responses are validated.
- Return 201 on create and 204 on delete.
- You may ONLY use these local imports:
{_format_allowed_imports(contract.allowed_local_imports)}

The already-generated model:

{model_source}

The already-generated schemas:

{schema_source}

Return ONLY Python code. No markdown. No explanation.
"""
