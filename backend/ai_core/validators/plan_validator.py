from .base_validator import BaseValidator


class PlanValidator(BaseValidator):
    """
    Validates the Planner Agent's JSON.

    The plan is descriptive - it guides the user's review but nothing is
    generated directly from it - so a missing section is defaulted to an
    empty list rather than failing a run that has already cost several
    slow AI calls.
    """

    LIST_FIELDS = ["modules", "milestones", "tasks"]

    def validate(self, data):

        if not isinstance(data, dict):
            return {"success": False, "error": "Plan must be a JSON object."}

        repaired = dict(data)
        notes = []

        for field in self.LIST_FIELDS:
            if not isinstance(repaired.get(field), list):
                repaired[field] = []
                notes.append(f"'{field}' was missing; defaulted to an empty list.")

        if not any(repaired[field] for field in self.LIST_FIELDS):
            return {
                "success": False,
                "error": (
                    "The plan is completely empty (no modules, milestones or "
                    "tasks). The AI response was most likely truncated - try again."
                ),
            }

        return {"success": True, "data": repaired, "notes": notes}
