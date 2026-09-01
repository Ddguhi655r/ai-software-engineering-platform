from ai_core.prompts.base_prompt import BasePrompt


def _entity_spec(architecture, entity_name: str) -> str:
    """
    The real field design for this entity, so generated React pages
    render and edit the ACTUAL fields instead of placeholder markup.
    """
    if architecture is None:
        return "(no architecture available)"
    entity = architecture.get_entity(entity_name)
    if entity is None:
        return f"(no entity design found for '{entity_name}')"
    header = f"Entity: {entity.name}"
    if entity.description:
        header += f" - {entity.description}"
    return f"{header}\n{entity.describe_for_prompt()}"


class FrontendPrompt(BasePrompt):
    """
    Frontend Prompt Builder.

    Generates prompts for the React code generators (page, component,
    service). project and file_info are the actual Project/FileModel
    dataclass instances (not dicts), so attribute access is used
    throughout - not .get(...).
    """

    # --------------------------------------------------
    # Template Method Pattern requires a concrete build().
    # --------------------------------------------------

    def build(self, *args, **kwargs) -> str:
        raise NotImplementedError(
            "FrontendPrompt has no single build() method. "
            "Call build_page_prompt, build_component_prompt or "
            "build_service_prompt instead."
        )

    # --------------------------------------------------
    # React Page
    # --------------------------------------------------

    def build_page_prompt(self, project, architecture, file_info):

        project_name = project.project_name
        api_base_url = "import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000'"

        return f"""
{self.system()}

You are a Senior React Engineer.

Generate a production-ready React page component that is genuinely usable -
not a placeholder.

Project: {project_name}
File path: {file_info.path}
Module: {file_info.module}

DATA DESIGN - render and edit exactly these fields:

{_entity_spec(architecture, file_info.entity)}

Requirements:

- Functional component using React Hooks (useState, useEffect).
- Import the service module from "../services/{file_info.module}Service"
  and use its exported functions - do not call axios directly here.
- Implement a real working screen:
    * a table/list showing the entity's meaningful fields as columns
    * a form to create a new record with an input per field, using the
      correct input type (text, number, date, checkbox, select for choice
      fields, select for foreign keys)
    * edit and delete actions per row
    * client-side validation matching the required/optional and max_length
      rules in the data design above
- Handle all four states explicitly: loading, error, empty, and populated.
- Show server validation errors returned by the API (HTTP 400 response body)
  next to the relevant field.
- Keep all state in React state - no browser storage APIs.
- Export the component as the default export.
- Plain JSX + inline styles or simple CSS classes only - do not import any
  UI library that isn't already a dependency.

Return ONLY the requested output. No markdown fences. No explanation.
"""

    # --------------------------------------------------
    # React Component
    # --------------------------------------------------

    def build_component_prompt(self, project, architecture, file_info):

        return f"""
{self.system()}

You are a Senior React Engineer.

Generate a small, reusable, production-ready React component.

File path: {file_info.path}
Description: {file_info.description}

Requirements:

- Functional component using React Hooks where needed.
- Accept relevant data via props (with sensible prop defaults).
- No hardcoded sample data.
- Export the component as the default export.

Return ONLY the requested output.
"""

    # --------------------------------------------------
    # React API Service
    # --------------------------------------------------

    def build_service_prompt(self, project, architecture, file_info):

        entity_name = file_info.entity or file_info.module.capitalize()
        entity_plural = entity_name + ("es" if entity_name.endswith(("s", "x", "z")) else "s")

        return f"""
{self.system()}

You are a Senior Frontend Engineer.

Generate a production-ready API service module using axios.

File path: {file_info.path}
Module: {file_info.module}
Description: {file_info.description}

DATA DESIGN for this resource:

{_entity_spec(architecture, file_info.entity)}

Requirements:

- Import the shared client: `import client from "../api/client";`
  Do NOT import axios directly and do NOT build a base URL - the shared
  client already handles the base URL, the JWT Authorization header and
  token refresh. A service that uses raw axios will fail with 401 on
  every request.
- Export one async function per REST operation for the
  "{file_info.module}" resource, matching a DRF ViewSet mounted at
  /api/{file_info.module}/{file_info.module}/:
      list{entity_plural}(params)   -> GET    (accepts query params)
      get{entity_name}(id)          -> GET    detail
      create{entity_name}(payload)  -> POST
      update{entity_name}(id, payload) -> PATCH
      delete{entity_name}(id)       -> DELETE
- list must return the array of results, handling BOTH a paginated
  response ({{count, results}}) and a plain array, because pagination
  can be enabled or disabled per project.
- Each function returns response.data and lets errors propagate (no
  silent catch) so the UI can show the real server message.
- Add a JSDoc line above each function.

Return ONLY the requested output. No markdown fences. No explanation.
"""
