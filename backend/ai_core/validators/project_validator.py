from .base_validator import BaseValidator


class ProjectValidator(BaseValidator):
    """
    Validates the CEO Agent's project definition, repairing recoverable
    omissions rather than discarding an otherwise good response.

    Only a project with no usable name AND no description is rejected -
    at that point there is genuinely nothing to build from.
    """

    LIST_FIELDS = ["modules", "technologies", "features", "requirements"]
    STACK_FIELDS = {
        "backend": "framework",
        "frontend": "framework",
        "database": "system",
    }

    def validate(self, project):

        if not isinstance(project, dict):
            return {"success": False, "error": "Project must be a JSON object."}

        repaired = dict(project)
        notes = []

        name = (repaired.get("project_name") or "").strip()
        description = (repaired.get("description") or "").strip()

        if not name and not description:
            return {
                "success": False,
                "error": (
                    "The project definition has neither a name nor a description. "
                    "The AI response was most likely truncated - try again."
                ),
            }

        if not name:
            repaired["project_name"] = "Generated Project"
            notes.append("'project_name' was missing; used a placeholder.")

        if not description:
            repaired["description"] = repaired["project_name"]
            notes.append("'description' was missing; reused the project name.")

        if not (repaired.get("project_type") or "").strip():
            repaired["project_type"] = "web application"
            notes.append("'project_type' was missing; defaulted to 'web application'.")

        # backend/frontend/database may arrive as a plain string
        # ("Django") instead of the documented object - accept both.
        for field, key in self.STACK_FIELDS.items():
            value = repaired.get(field)
            if isinstance(value, str) and value.strip():
                repaired[field] = {key: value.strip()}
                notes.append(f"'{field}' was a string; wrapped it as {{{key}: ...}}.")
            elif not isinstance(value, dict):
                repaired[field] = {}
                notes.append(f"'{field}' was missing; defaulted to empty.")

        for field in self.LIST_FIELDS:
            if not isinstance(repaired.get(field), list):
                repaired[field] = []
                if field == "modules":
                    notes.append("'modules' was missing; defaulted to an empty list.")

        return {"success": True, "data": repaired, "notes": notes}
