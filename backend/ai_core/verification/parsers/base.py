from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


@dataclass
class ParseError:
    line: int | None
    column: int | None
    message: str


@dataclass
class ParsedFile:
    """
    Normalized representation every parser returns, regardless of
    language - this is what every validator/consumer reads from, so
    they never need to know which concrete parser produced it.
    """

    path: Path
    language: str
    syntax_valid: bool
    errors: list[ParseError] = field(default_factory=list)

    imports: list[str] = field(default_factory=list)          # external/third-party
    local_imports: list[tuple[str, str | None, str, int]] = field(default_factory=list)
    # (module_or_relative_path, imported_name_or_None, alias, lineno)

    classes: dict[str, dict] = field(default_factory=dict)    # name -> {bases, decorators, methods, attrs, lineno}
    functions: dict[str, int] = field(default_factory=dict)   # name -> lineno
    variables: set[str] = field(default_factory=set)
    exports: set[str] = field(default_factory=set)            # JS: default/named exports
    calls: list[dict] = field(default_factory=list)           # [{"callee": str, "args": [...], "lineno": int}]
    metadata: dict = field(default_factory=dict)


class BaseParser:
    """
    Single responsibility per parser: turn raw source text into a
    ParsedFile using a REAL parser for that language - never regex.
    """

    language: str = "unknown"
    extensions: tuple[str, ...] = ()

    def parse(self, path: Path, source: str) -> ParsedFile:
        raise NotImplementedError
