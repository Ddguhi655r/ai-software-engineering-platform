from __future__ import annotations

from pathlib import Path

from .base import BaseParser, ParsedFile
from .python_parser import PythonParser
from .json_parser import JSONParser
from .yaml_parser import YAMLParser
from .javascript_parser import JavaScriptParser


class ParserRegistry:
    """
    Single responsibility: know which parser to use for a given file,
    by extension. Every parser here uses a real parser for its language
    (ast / json / PyYAML / Babel) - never regex.
    """

    _parsers: list[BaseParser] = [
        PythonParser(),
        JSONParser(),
        YAMLParser(),
        JavaScriptParser(),
    ]

    _by_extension: dict[str, BaseParser] = {
        ext: parser for parser in _parsers for ext in parser.extensions
    }

    @classmethod
    def for_path(cls, path: Path) -> BaseParser | None:
        return cls._by_extension.get(path.suffix.lower())

    @classmethod
    def supports(cls, path: Path) -> bool:
        return path.suffix.lower() in cls._by_extension

    @classmethod
    def parse(cls, path: Path, source: str) -> ParsedFile | None:
        parser = cls.for_path(path)
        if parser is None:
            return None
        return parser.parse(path, source)
