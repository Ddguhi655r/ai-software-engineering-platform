from __future__ import annotations

import ast
from pathlib import Path

from .base import BaseParser, ParsedFile, ParseError


class PythonParser(BaseParser):
    """
    Wraps Python's own `ast` module - never regex. This is the
    general-purpose entry point for anything that needs a normalized
    ParsedFile for a .py file (AI-response validation, generic
    diagnostics). The existing Django-aware ai_core.verification.
    project_map.ASTAnalyzer remains the specialized engine the
    validator pipeline uses (it extracts Django/DRF-specific concepts -
    ViewSets, router registrations, admin registrations - that don't
    belong in a language-generic ParsedFile). Both share the same
    underlying `ast.parse()` call semantics; this class is not a
    competing implementation, it serves different, simpler consumers.
    """

    language = "python"
    extensions = (".py",)

    def parse(self, path: Path, source: str) -> ParsedFile:

        result = ParsedFile(path=path, language=self.language, syntax_valid=True)

        try:
            tree = ast.parse(source)
        except SyntaxError as ex:
            result.syntax_valid = False
            result.errors.append(ParseError(
                line=ex.lineno, column=ex.offset, message=ex.msg or "syntax error",
            ))
            return result

        for node in ast.walk(tree):

            if isinstance(node, ast.ClassDef):
                result.classes[node.name] = {
                    "bases": [self._expr_to_str(b) for b in node.bases],
                    "decorators": [self._expr_to_str(d) for d in node.decorator_list],
                    "methods": [
                        n.name for n in node.body
                        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                    ],
                    "attributes": [
                        t.id for n in node.body if isinstance(n, ast.Assign)
                        for t in n.targets if isinstance(t, ast.Name)
                    ],
                    "lineno": node.lineno,
                }

            elif isinstance(node, ast.FunctionDef) and node.col_offset == 0:
                result.functions[node.name] = node.lineno

            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        result.variables.add(target.id)

            elif isinstance(node, ast.Import):
                for alias in node.names:
                    result.imports.append(alias.name.split(".")[0])

            elif isinstance(node, ast.ImportFrom):
                module = node.module or ("." * node.level)
                if node.level > 0:
                    for alias in node.names:
                        result.local_imports.append(
                            (module, alias.name, alias.asname or alias.name, node.lineno)
                        )
                else:
                    result.imports.append(module.split(".")[0])
                    for alias in node.names:
                        result.local_imports.append(
                            (module, alias.name, alias.asname or alias.name, node.lineno)
                        )

            elif isinstance(node, ast.Call):
                result.calls.append({
                    "callee": self._expr_to_str(node.func),
                    "args": [self._expr_to_str(a) for a in node.args],
                    "lineno": node.lineno,
                })

        return result

    def _expr_to_str(self, node: ast.expr) -> str:
        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Attribute):
            return f"{self._expr_to_str(node.value)}.{node.attr}"
        if isinstance(node, ast.Call):
            return f"{self._expr_to_str(node.func)}()"
        if isinstance(node, ast.Constant):
            return repr(node.value)
        return node.__class__.__name__
