from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .parsers import ParserRegistry

FENCE_PATTERN = re.compile(r"```[a-zA-Z0-9_+-]*\n(.*?)```", re.DOTALL)
DUPLICATE_OPENING_FENCE = re.compile(r"(```[a-zA-Z0-9_+-]*\n){2,}")


@dataclass
class NormalizationResult:
    success: bool
    code: str = ""
    error: str = ""


class ResponseNormalizer:
    """
    Single responsibility: turn a raw AI response into source code that
    is actually valid for its target language, or refuse. This runs
    BEFORE BaseCodeGenerator.validate() (the contract-name check) - it
    only answers "is this parseable code at all", not "does it satisfy
    the File Map contract".

    Strategy: if the response contains a fenced code block, use ONLY
    its content (this naturally discards prose like "Here is the
    corrected code:" before the fence and any explanation after it,
    without guessing line-by-line). If there is no fence, the entire
    response is treated as the candidate code. Either way, the result
    is only accepted if it actually parses with a REAL parser for the
    target language (ai_core.verification.parsers) - never assumed.
    """

    def normalize(self, raw: str, path: Path) -> NormalizationResult:

        if not raw or not raw.strip():
            return NormalizationResult(success=False, error="The AI response was empty.")

        candidate = self._extract_candidate(raw)

        if not ParserRegistry.supports(path):
            # No parser for this extension (e.g. .md, .txt, .env) -
            # nothing to validate against; accept the extracted text as-is.
            return NormalizationResult(success=True, code=candidate.strip() + "\n")

        parsed = ParserRegistry.parse(path, candidate)

        if parsed is None or parsed.syntax_valid:
            return NormalizationResult(success=True, code=candidate.strip() + "\n")

        first_error = parsed.errors[0] if parsed.errors else None
        location = (
            f" at line {first_error.line}, column {first_error.column}"
            if first_error and first_error.line else ""
        )
        message = first_error.message if first_error else "unknown parse error"

        return NormalizationResult(
            success=False,
            error=(
                f"The AI response for '{path.name}' is not valid {parsed.language} "
                f"code after removing markdown fences/explanation{location}: {message}"
            ),
        )

    @staticmethod
    def _extract_candidate(raw: str) -> str:

        # LLMs sometimes emit a doubled opening fence (```python\n```python\n).
        # A non-greedy regex would treat the second opener as the first
        # fence's closer and extract an empty string, so collapse runs of
        # consecutive opening fences into one first.
        raw = DUPLICATE_OPENING_FENCE.sub(lambda m: m.group(1), raw)

        fences = FENCE_PATTERN.findall(raw)

        if not fences:
            return raw

        # If multiple fenced blocks exist, the largest one is almost
        # always the actual file content (short fences are usually
        # inline examples mentioned in stray commentary).
        return max(fences, key=len)
