import json
import re

from ai_core.engine.utils.json_utils import JSONUtils

# Conservative, meaning-preserving repairs for the mistakes LLMs make
# most often. Anything more aggressive risks silently changing the data,
# so genuine structural errors are left to fail and be retried with the
# error fed back to the model (see AIEngine.generate_json).
TRAILING_COMMA = re.compile(r",(\s*[}\]])")
SMART_QUOTES = {
    "\u201c": '"', "\u201d": '"',   # curly double quotes
    "\u2018": "'", "\u2019": "'",   # curly single quotes
}


class ResponseParser:

    @staticmethod
    def parse_json(text):

        # A provider can legitimately return a null message body (some
        # models reply with only a reasoning field, or an empty tool
        # call). Guarding here keeps that from surfacing as a confusing
        # AttributeError deep inside the repair logic.
        if not text or not isinstance(text, str):
            return {
                "success": False,
                "error": (
                    "The AI returned an empty response (no content). This "
                    "usually means the model produced nothing usable - "
                    "retrying, or switching provider, normally resolves it."
                ),
            }

        candidate = ""

        try:
            candidate = JSONUtils.extract(text)
            return {"success": True, "data": json.loads(candidate)}

        except Exception as first_error:

            repaired = ResponseParser._repair_json(candidate or text)

            if repaired != candidate:
                try:
                    return {"success": True, "data": json.loads(repaired)}
                except Exception:
                    pass

            return {"success": False, "error": str(first_error)}

    @staticmethod
    def _repair_json(text: str) -> str:

        if not text or not isinstance(text, str):
            return ""

        for bad, good in SMART_QUOTES.items():
            text = text.replace(bad, good)

        text = TRAILING_COMMA.sub(r"\1", text)
        text = ResponseParser._close_truncated_json(text)

        return text

    @staticmethod
    def _close_truncated_json(text: str) -> str:
        """
        Salvage a response that was cut off mid-structure by closing any
        brackets still open.

        Truncation is the most common failure on long architecture and
        file-map responses, and the partial content is usually complete
        enough to be useful - discarding it entirely wastes a full API
        call. Anything genuinely unrecoverable still fails to parse and
        is retried with the error fed back to the model.
        """

        stack = []
        in_string = False
        escape = False
        last_safe = 0   # index just after the last completed element

        for index, char in enumerate(text):
            if in_string:
                if escape:
                    escape = False
                elif char == "\\":
                    escape = True
                elif char == '"':
                    in_string = False
                continue

            if char == '"':
                in_string = True
            elif char in "{[":
                stack.append("}" if char == "{" else "]")
            elif char in "}]":
                if stack:
                    stack.pop()
                last_safe = index + 1
            elif char == "," and not stack[1:]:
                last_safe = index

        if not stack:
            return text

        # Cut back to the last completed element, drop a dangling comma,
        # then close everything still open.
        candidate = text[:last_safe].rstrip().rstrip(",") if last_safe else text.rstrip()

        # Recompute what remains open after trimming.
        stack = []
        in_string = False
        escape = False
        for char in candidate:
            if in_string:
                if escape:
                    escape = False
                elif char == "\\":
                    escape = True
                elif char == '"':
                    in_string = False
                continue
            if char == '"':
                in_string = True
            elif char in "{[":
                stack.append("}" if char == "{" else "]")
            elif char in "}]" and stack:
                stack.pop()

        return candidate + "".join(reversed(stack))

    @staticmethod
    def parse_code(text):

        if not text or not isinstance(text, str):
            return {"success": False, "error": "The AI returned an empty response."}

        text = re.sub(r"```[a-zA-Z0-9_+-]*", "", text)
        text = text.replace("```", "")

        return {
            "success": True,
            "data": text.strip(),
        }

    @staticmethod
    def parse_markdown(text):

        return {
            "success": True,
            "data": text.strip(),
        }
