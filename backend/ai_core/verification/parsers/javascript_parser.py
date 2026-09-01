from __future__ import annotations

import json
import subprocess
from pathlib import Path

from .base import BaseParser, ParsedFile, ParseError

HELPER_SCRIPT = Path(__file__).parent / "js_ast_helper" / "parse.js"


class JavaScriptParser(BaseParser):
    """
    Wraps a real Babel AST parser (js_ast_helper/parse.js, using
    @babel/parser) - never regex. Handles both .js and .jsx (and is
    reused for .ts/.tsx via the typescript plugin already enabled in
    the helper script).
    """

    language = "javascript"
    extensions = (".js", ".jsx", ".ts", ".tsx")

    TIMEOUT = 30

    def parse(self, path: Path, source: str) -> ParsedFile:

        result = ParsedFile(path=path, language=self.language, syntax_valid=True)

        try:
            process = subprocess.run(
                ["node", str(HELPER_SCRIPT)],
                input=source,
                capture_output=True,
                text=True, encoding="utf-8", errors="replace",
                timeout=self.TIMEOUT,
            )
        except FileNotFoundError:
            result.syntax_valid = False
            result.errors.append(ParseError(
                line=None, column=None,
                message="Node.js is not available in this environment; cannot parse JS/JSX.",
            ))
            return result
        except subprocess.TimeoutExpired:
            result.syntax_valid = False
            result.errors.append(ParseError(
                line=None, column=None, message=f"JS parser timed out after {self.TIMEOUT}s.",
            ))
            return result

        if process.returncode != 0 or not process.stdout.strip():
            result.syntax_valid = False
            result.errors.append(ParseError(
                line=None, column=None,
                message=f"JS parser helper failed: {process.stderr[-500:] or 'no output'}",
            ))
            return result

        try:
            data = json.loads(process.stdout)
        except json.JSONDecodeError as ex:
            result.syntax_valid = False
            result.errors.append(ParseError(line=None, column=None, message=f"Could not parse helper output: {ex}"))
            return result

        result.syntax_valid = data["syntax_valid"]
        result.errors = [
            ParseError(line=e.get("line"), column=e.get("column"), message=e.get("message", ""))
            for e in data.get("errors", [])
        ]
        result.imports = data.get("imports", [])
        result.local_imports = [
            (li["source"], li["imported"], li["local"], li.get("line"))
            for li in data.get("local_imports", [])
        ]
        result.exports = set(data.get("exports", []))
        result.functions = {f["name"]: f["line"] for f in data.get("functions", [])}
        result.classes = {
            c["name"]: {"bases": [c["superClass"]] if c.get("superClass") else [], "lineno": c["line"]}
            for c in data.get("classes", [])
        }
        result.calls = data.get("calls", [])

        return result
