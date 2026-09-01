from __future__ import annotations

import json
from pathlib import Path

from .base import BaseParser, ParsedFile, ParseError


class JSONParser(BaseParser):
    """
    Wraps Python's own `json` module - a real parser, never regex.
    """

    language = "json"
    extensions = (".json",)

    def parse(self, path: Path, source: str) -> ParsedFile:

        result = ParsedFile(path=path, language=self.language, syntax_valid=True)

        try:
            data = json.loads(source)
            result.metadata["value"] = data
            if isinstance(data, dict):
                result.variables = set(data.keys())
        except json.JSONDecodeError as ex:
            result.syntax_valid = False
            result.errors.append(ParseError(
                line=ex.lineno, column=ex.colno, message=ex.msg,
            ))

        return result
