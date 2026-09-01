import json
import re


def extract_json(text: str):
    """
    Extract JSON object from AI response.
    """

    try:
        return json.loads(text)

    except Exception:
        pass

    match = re.search(r"\{.*\}", text, re.DOTALL)

    if match:
        try:
            return json.loads(match.group())
        except Exception:
            pass

    return {
        "success": True,
        "raw_response": text
    }