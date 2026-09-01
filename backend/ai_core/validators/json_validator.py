import json

from .base_validator import BaseValidator


class JSONValidator(BaseValidator):
    """
    Validates JSON responses from the AI.
    """

    def validate(self, data):

        if isinstance(data, dict):
            return {
                "success": True,
                "data": data
            }

        if isinstance(data, str):
            try:
                return {
                    "success": True,
                    "data": json.loads(data)
                }
            except Exception as e:
                return {
                    "success": False,
                    "error": str(e)
                }

        return {
            "success": False,
            "error": "Unsupported JSON format."
        }