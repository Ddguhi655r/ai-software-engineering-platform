from ai_core.prompts.base_prompt import BasePrompt


def _format_allowed_imports(allowed_local_imports) -> str:
    if not allowed_local_imports:
        return "(none - this file must not import from any other local project file)"
    return "\n".join(
        f"- from {module_path} import {symbol}"
        for module_path, symbol in allowed_local_imports
    )


def _app_labels(architecture, current_module: str) -> str:
    """
    The EXACT Django app labels in this project, with the model each one
    contains. Cross-app ForeignKeys must use these strings verbatim -
    guessing a plural ("patients.Patient" when the app is "patient")
    produces fields.E300/E307 and breaks the whole project.
    """
    if architecture is None or not architecture.entities:
        return "(unknown)"
    lines = []
    for entity in architecture.entities:
        if not entity.module:
            continue
        marker = "  <- this file's app" if entity.module == current_module else ""
        lines.append(f'- "{entity.module}.{entity.name}"{marker}')
    return "\n".join(lines) or "(unknown)"


def _all_entity_specs(architecture, contract, fallback_name: str) -> str:
    """Field design for every entity this file is responsible for."""
    names = list(contract.provides) if contract and contract.provides else [fallback_name]
    return "\n\n".join(_entity_spec(architecture, name) for name in names)


def _entity_spec(architecture, entity_name: str) -> str:
    """
    The real field design for this entity, produced by the Architecture
    Agent. Without this the AI is only told a class NAME and invents
    generic placeholder fields - the single biggest cause of useless
    generated projects.
    """
    if architecture is None:
        return "(no architecture available)"
    entity = architecture.get_entity(entity_name)
    if entity is None:
        return (
            f"(no entity design found for '{entity_name}' - infer sensible, "
            f"domain-specific fields from the project description)"
        )
    header = f"Entity: {entity.name}"
    if entity.description:
        header += f" - {entity.description}"
    return f"{header}\n{entity.describe_for_prompt()}"


def _api_spec(architecture, module: str) -> str:
    """The API endpoints actually designed for this module."""
    if architecture is None:
        return "(none specified)"
    apis = architecture.apis_for_module(module)
    if not apis:
        return "(none specified - provide standard CRUD)"
    return "\n".join(
        f"- {a.method} {a.path}"
        + (f" : {a.description}" if a.description else "")
        + (" [authenticated]" if a.authentication else "")
        for a in apis
    )


def _required_classes(contract, suffix: str = "") -> str:
    """
    Every class this file must define, named exactly.

    A module can legitimately own several entities (Order and OrderItem),
    so the contract lists them all - generating only the first would
    leave later files importing names that were never written.
    """
    names = list(contract.provides) if contract and contract.provides else []
    if not names:
        return "(none specified)"
    if len(names) == 1:
        return f"`{names[0]}`"
    return ", ".join(f"`{name}`" for name in names)


def _format_correction(correction_hint: str) -> str:
    if not correction_hint:
        return ""
    return f"""
!!! CORRECTION - READ THIS FIRST !!!
A previous attempt at this exact file incorrectly referenced: {correction_hint}
That name does not exist anywhere in this app. Do NOT use it, in any form,
for any reason. Only use the exact names explicitly listed as allowed
below.
!!! END CORRECTION !!!
"""


class BackendPrompt(BasePrompt):
    """
    Backend Prompt Builder.

    Every builder below is given a precomputed FileContract
    (ai_core.codegen.project_graph.FileContract) - the exact symbol name
    this file must define, and the exact, closed set of local imports it
    is allowed to use. Both are decided deterministically in Python
    (ProjectGraphBuilder), never by the AI, which is what guarantees a
    ViewSet name in views.py always matches what urls.py registers,
    without needing to discover a mismatch after the fact.

    Where a dependency file has already been generated (e.g. models.py
    before serializers.py), its real source is embedded directly in the
    prompt, so the AI sees actual field/class names instead of a
    freeform text description.

    correction_hint is set only when AutoFixEngine is regenerating this
    exact file because a previous attempt deviated from its contract -
    it is surfaced at the very top of the prompt for maximum emphasis.
    """

    def build(self, *args, **kwargs) -> str:
        raise NotImplementedError(
            "BackendPrompt has no single build() method. "
            "Call one of build_model_prompt, build_serializer_prompt, "
            "build_view_prompt or build_url_prompt instead."
        )

    # ==================================================
    # Django Model
    # ==================================================

    def build_model_prompt(self, project, architecture, file_info, contract, correction_hint: str = ""):

        model_name = contract.provides[0] if contract.provides else file_info.entity
        required = _required_classes(contract)
        multiple = bool(contract and len(contract.provides) > 1)

        return f"""
{self.system()}
{_format_correction(correction_hint)}
You are a Senior Django Software Engineer.

Generate a production-ready Django models.py file.

Project: {project.project_name} - {project.description}
Module: {file_info.module}

DATA DESIGN - implement exactly this:

{_all_entity_specs(architecture, contract, model_name)}

Requirements:

- This file MUST define these model classes, named exactly: {required}
  {"Define ALL of them in this one file - later files import each by name." if multiple else "Not a synonym, not a variation."}
- Implement EVERY field listed in the data design above, using the correct
  Django field type:
    string     -> models.CharField(max_length=...)
    text       -> models.TextField()
    integer    -> models.IntegerField() / PositiveIntegerField where sensible
    decimal    -> models.DecimalField(max_digits=..., decimal_places=2)
    boolean    -> models.BooleanField(default=...)
    date       -> models.DateField()
    datetime   -> models.DateTimeField()
    email      -> models.EmailField()
    url        -> models.URLField()
    choice     -> models.CharField(max_length=..., choices=...) with a
                  TextChoices class defined above the model
    foreignkey -> models.ForeignKey("<app_label>.<Model>", on_delete=models.CASCADE,
                  related_name="...") - use a STRING reference so ordering
                  and cross-app imports never break. The app label MUST be
                  copied EXACTLY from the list below - never pluralise or
                  alter it, or Django raises fields.E300 and the project
                  will not start.

VALID MODEL REFERENCES (copy these strings exactly for any ForeignKey):

{_app_labels(architecture, file_info.module)}

- Optional fields use null=True, blank=True. Unique fields use unique=True.
- Add created_at (auto_now_add) and updated_at (auto_now).
- Add __str__() returning the most human-meaningful field, not the id.
- Add a Meta class with ordering, verbose_name and verbose_name_plural.
- Enforce the business rules from the data design where a model can do so
  (validators, constraints, or a clean() method).
- Add db_index=True on fields that will obviously be filtered or looked up.
- Django 5+, Python 3.12+, PEP8, production ready.
- This file must not import from any other local project file.

Return ONLY Python code. No Markdown. No explanation.
"""

    # ==================================================
    # Django Serializer
    # ==================================================

    def build_serializer_prompt(
        self, project, architecture, file_info, contract,
        model_source: str = "", correction_hint: str = "",
    ):

        serializer_name = contract.provides[0] if contract.provides else f"{file_info.entity}Serializer"
        required = _required_classes(contract)

        return f"""
{self.system()}
{_format_correction(correction_hint)}
You are a Senior Django REST Framework Engineer.

Generate serializers.py.

Project: {project.project_name}
Module: {file_info.module}

DATA DESIGN (including the business rules to enforce):

{_entity_spec(architecture, file_info.entity or serializer_name.replace("Serializer", ""))}

Requirements:

- This file MUST define these serializer classes, named exactly: {required}
  One ModelSerializer per model in the module.
- Must be a ModelSerializer.
- You may ONLY use these local imports - do not import anything else local:
{_format_allowed_imports(contract.allowed_local_imports)}
- Set `Meta.model` to the exact model class shown below. List `Meta.fields`
  EXPLICITLY (never "__all__") so the API contract is stable, and mark
  id/created_at/updated_at as read_only_fields.
- Implement the business rules above as real validation:
    * per-field checks -> validate_<field_name>(self, value)
    * cross-field checks -> validate(self, attrs)
  Raise serializers.ValidationError with a clear, user-facing message.
- For ForeignKey fields, also expose a readable representation (e.g. a
  StringRelatedField or a nested read-only serializer) alongside the
  writable id field.
- Do not invent fields that don't exist on the model below.
- Production ready.

The real content of models.py (already generated) is:

{model_source}

Return ONLY Python code. No Markdown. No explanation.
"""

    # ==================================================
    # Django View
    # ==================================================

    def build_view_prompt(
        self, project, architecture, file_info, contract,
        model_source: str = "", serializer_source: str = "", correction_hint: str = "",
    ):

        viewset_name = contract.provides[0] if contract.provides else f"{file_info.entity}ViewSet"
        required = _required_classes(contract)

        return f"""
{self.system()}
{_format_correction(correction_hint)}
You are a Senior Django REST Engineer.

Generate views.py.

Project: {project.project_name}
Module: {file_info.module}

API ENDPOINTS DESIGNED FOR THIS MODULE:

{_api_spec(architecture, file_info.module)}

DATA DESIGN (including business rules):

{_entity_spec(architecture, file_info.entity or viewset_name.replace("ViewSet", ""))}

Requirements:

- This file MUST define these ViewSet classes, named exactly: {required}
  One ModelViewSet per model in the module.
- Must be a ModelViewSet, providing full CRUD.
- You may ONLY use these local imports - do not import anything else local,
  and do not invent additional local files (no pagination.py, permissions.py,
  filters.py or similar per-module files - they do not exist in this project):
{_format_allowed_imports(contract.allowed_local_imports)}
- Only set `pagination_class` if you actually import it from the list above.
- Only set `permission_classes` if you actually import it from the list above.
- queryset and serializer_class must reference the exact classes shown below.
- Make the API genuinely usable:
    * search_fields  -> the text fields worth searching
    * ordering_fields / ordering -> sensible defaults
    * filterset_fields -> only if django_filters is imported; otherwise
      override get_queryset() and filter from query params manually
- Override get_queryset() to apply select_related()/prefetch_related() for
  any ForeignKey on the model, so list endpoints don't cause N+1 queries.
- If an endpoint above is not covered by standard CRUD, implement it as a
  @action(detail=..., methods=[...]) method with a matching url_path.
- Do NOT reference fields that don't exist on the model below.
- Production ready.

The real content of models.py (already generated) is:

{model_source}

The real content of serializers.py (already generated) is:

{serializer_source}

Return ONLY Python code. No Markdown. No explanation.
"""


    # ==================================================
    # Django Tests
    # ==================================================

    def build_tests_prompt(
        self, project, architecture, file_info, contract,
        model_source: str = "", serializer_source: str = "",
        view_source: str = "", correction_hint: str = "",
    ):

        entity = file_info.entity or "Model"

        return f"""
{self.system()}
{_format_correction(correction_hint)}
You are a Senior Django QA Engineer.

Generate tests.py with real, meaningful tests.

Project: {project.project_name}
Module: {file_info.module}

DATA DESIGN (including the business rules that must be tested):

{_entity_spec(architecture, entity)}

Requirements:

- Use django.test.TestCase and rest_framework.test.APITestCase.
- You may ONLY use these local imports:
{_format_allowed_imports(contract.allowed_local_imports)}
- Write tests that actually exercise behaviour. Cover:
    * creating a {entity} with valid data and asserting the saved values
    * __str__() returning something meaningful
    * each business rule above - assert the invalid case is REJECTED
      (assertRaises(ValidationError) or an HTTP 400 from the API)
    * the list endpoint returns 200 and includes a created object
    * the create endpoint accepts valid data (201) and rejects invalid (400)
    * retrieve/update/delete round-trips where the ViewSet supports them
- Build objects with realistic field values that satisfy every required
  field on the model below. Never invent fields that don't exist.
- Use reverse() with the router's generated names where practical; if
  unsure of the URL name, use a hardcoded path matching the module.
- NEVER write a test that only asserts True, or that asserts nothing.
- Each test method needs a docstring saying what it proves.

models.py (already generated):

{model_source}

serializers.py (already generated):

{serializer_source}

views.py (already generated):

{view_source}

Return ONLY Python code. No Markdown. No explanation.
"""

    # ==================================================
    # Django URLs
    # ==================================================

    def build_url_prompt(
        self, project, architecture, file_info, contract,
        view_source: str = "", correction_hint: str = "",
    ):

        allowed = contract.allowed_local_imports
        viewset_import = allowed[0] if allowed else None
        viewset_name = viewset_import[1] if viewset_import else None

        return f"""
{self.system()}
{_format_correction(correction_hint)}
You are a Django Expert.

Generate urls.py.

Module:
{file_info.module}

Requirements:

- Use a DRF DefaultRouter.
- You MUST register EVERY view listed below, each on its own
  router.register() line with a distinct prefix. These are exactly the
  ViewSets that exist in this module's views.py:
{_format_allowed_imports(allowed)}
- Do not reference, import, or register any other view name.
- router.register(...) must use `{viewset_name}` as written above (either
  via `from .views import {viewset_name}` and referencing it directly, or
  via `from . import views` and referencing `views.{viewset_name}`).
- Production Ready.

The real content of views.py (already generated) is:

{view_source}

Return ONLY Python code. No Markdown. No explanation.
"""
