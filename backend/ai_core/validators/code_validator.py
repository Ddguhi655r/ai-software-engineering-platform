from .base_validator import BaseValidator


class CodeValidator(BaseValidator):

    def validate(self, code):

        if not code:
            return {
                "success": False,
                "error": "Empty code."
            }

        return {
            "success": True,
            "data": code
        }