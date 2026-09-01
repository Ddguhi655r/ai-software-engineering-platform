from __future__ import annotations

from pathlib import Path

from .base import BaseParser, ParsedFile, ParseError


class YAMLParser(BaseParser):
    """
    Wraps PyYAML's real parser - never regex. Used for docker-compose.yml,
    GitHub Actions workflow files, etc.
    """

    language = "yaml"
    extensions = (".yml", ".yaml")

    def parse(self, path: Path, source: str) -> ParsedFile:

        result = ParsedFile(path=path, language=self.language, syntax_valid=True)

        try:
            import yaml
        except ImportError:
            result.syntax_valid = False
            result.errors.append(ParseError(
                line=None, column=None,
                message="PyYAML is not installed in this environment; cannot validate YAML.",
            ))
            return result

        try:
            data = yaml.safe_load(source)
            result.metadata["value"] = data
            if isinstance(data, dict):
                result.variables = set(data.keys())
        except yaml.YAMLError as ex:
            result.syntax_valid = False
            mark = getattr(ex, "problem_mark", None)
            result.errors.append(ParseError(
                line=(mark.line + 1) if mark else None,
                column=(mark.column + 1) if mark else None,
                message=str(ex.problem) if hasattr(ex, "problem") else str(ex),
            ))

        return result
