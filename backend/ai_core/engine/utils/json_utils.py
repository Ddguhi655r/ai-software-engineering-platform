from __future__ import annotations

import re


class JSONUtils:
    """
    Utilities for extracting and cleaning JSON
    returned by LLMs.
    """

    @staticmethod
    def clean(text: str) -> str:
        """
        Removes markdown code blocks and extra spaces.
        """

        if not text:
            return ""

        text = text.strip()

        # Remove markdown fences
        text = re.sub(r"```json", "", text, flags=re.IGNORECASE)
        text = re.sub(r"```", "", text)

        return text.strip()

    @staticmethod
    def extract(text: str) -> str:
        """
        Extract the first complete top-level JSON object or array from a
        model response, using bracket-depth matching (not a greedy regex).

        A naive `\\{.*\\}` / `\\[.*\\]` regex breaks the moment the JSON
        object contains a nested array (or vice-versa): it matches from
        the first opening bracket of one type to the LAST closing bracket
        of that type anywhere in the text, which is wrong whenever there
        is more than one bracket pair of that type in the response.
        """

        text = JSONUtils.clean(text)

        start = None
        for index, char in enumerate(text):
            if char in "{[":
                start = index
                break

        if start is None:
            return text

        opening = text[start]
        closing = "}" if opening == "{" else "]"

        depth = 0
        in_string = False
        escape = False

        for index in range(start, len(text)):
            char = text[index]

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
            elif char == opening:
                depth += 1
            elif char == closing:
                depth -= 1
                if depth == 0:
                    return text[start:index + 1]

        # Unbalanced brackets (truncated response): return what we have
        # and let json.loads raise a clear error rather than silently
        # returning something misleading.
        return text[start:]