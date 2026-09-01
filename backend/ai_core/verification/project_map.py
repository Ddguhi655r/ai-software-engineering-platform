from __future__ import annotations

import ast
from dataclasses import dataclass, field
from pathlib import Path


# --------------------------------------------------
# Data model: a full static map of the generated project,
# built once via Python's `ast` module (never regex/text search).
# --------------------------------------------------

@dataclass
class ClassInfo:
    name: str
    bases: list[str] = field(default_factory=list)
    decorators: list[str] = field(default_factory=list)
    methods: list[str] = field(default_factory=list)
    class_attributes: list[str] = field(default_factory=list)
    is_model: bool = False
    is_viewset: bool = False
    is_serializer: bool = False
    is_apiview: bool = False


@dataclass
class LocalImport:
    target_file: Path
    imported_name: str | None   # None => whole-module import (from . import views)
    alias: str


@dataclass
class UrlRegistration:
    kind: str            # "router.register" | "path" | "re_path"
    prefix: str
    view_expr: str        # e.g. "views.CommandViewSet" or "CommandViewSet"
    is_include: bool = False   # True for include(...) - mounts another urlconf/router,
                                # not a direct view reference to validate against views.py


@dataclass
class AdminRegistration:
    model_expr: str


@dataclass
class FileMap:
    path: Path
    syntax_error: str | None = None
    classes: dict[str, ClassInfo] = field(default_factory=dict)
    functions: set[str] = field(default_factory=set)
    module_level_names: set[str] = field(default_factory=set)
    external_imports: set[str] = field(default_factory=set)
    local_imports: list[LocalImport] = field(default_factory=list)
    attribute_accesses: list[tuple[str, str]] = field(default_factory=list)  # (base, attr)
    url_registrations: list[UrlRegistration] = field(default_factory=list)
    admin_registrations: list[AdminRegistration] = field(default_factory=list)

    @property
    def defined_names(self) -> set[str]:
        """
        Every name importable from this module.

        Includes names the module imported, because in Python
        `from .product import Product` really does make `Product`
        available as `<module>.Product`. That is precisely how a package
        __init__ re-exports models that were split one-per-file, so
        omitting them made every such import look unresolved.
        """

        re_exported = {
            local_import.alias
            for local_import in self.local_imports
            if local_import.alias
        }

        return (
            set(self.classes.keys())
            | self.functions
            | self.module_level_names
            | re_exported
        )


@dataclass
class ProjectMap:
    backend_root: Path
    files: dict[Path, FileMap] = field(default_factory=dict)

    def file_for(self, path: Path) -> FileMap | None:
        return self.files.get(path)


VIEWSET_BASE_MARKERS = ("ViewSet", "APIView", "GenericAPIView")
MODEL_BASE_MARKERS = ("Model",)
SERIALIZER_BASE_MARKERS = ("Serializer",)

STDLIB_MODULES = {
    "os", "sys", "re", "json", "datetime", "typing", "pathlib", "uuid",
    "decimal", "collections", "itertools", "functools", "abc", "io",
    "math", "random", "time", "logging", "unittest", "dataclasses",
    "enum", "base64", "hashlib", "secrets", "string", "copy", "csv",
    "operator", "textwrap", "traceback", "warnings", "contextlib",
}


class ASTAnalyzer:
    """
    Builds a ProjectMap for every backend .py file, using Python's `ast`
    module exclusively - no regex, no text search. This map is the single
    source of truth every downstream validator reads from, so the
    project is only ever parsed once.
    """

    def analyze(self, backend_root: Path, known_apps: set[str]) -> ProjectMap:

        project_map = ProjectMap(backend_root=backend_root)

        py_files = sorted(backend_root.rglob("*.py"))
        py_files = [
            f for f in py_files
            if "migrations" not in f.parts and ".venv" not in f.parts
        ]

        for file_path in py_files:
            project_map.files[file_path] = self._analyze_file(
                file_path, backend_root, known_apps
            )

        return project_map

    # --------------------------------------------------

    def _analyze_file(self, file_path: Path, backend_root: Path, known_apps: set[str]) -> FileMap:

        file_map = FileMap(path=file_path)
        source = file_path.read_text(encoding="utf-8")

        try:
            tree = ast.parse(source)
        except SyntaxError as ex:
            file_map.syntax_error = f"{ex.msg} (line {ex.lineno})"
            return file_map

        for node in ast.walk(tree):

            if isinstance(node, ast.ClassDef):
                file_map.classes[node.name] = self._class_info(node)

            elif isinstance(node, ast.FunctionDef) and node.col_offset == 0:
                file_map.functions.add(node.name)

            elif isinstance(node, ast.Assign):
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        file_map.module_level_names.add(target.id)

            elif isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    if top not in STDLIB_MODULES and top not in known_apps:
                        file_map.external_imports.add(top)

            elif isinstance(node, ast.ImportFrom):
                self._handle_import_from(node, file_path, backend_root, known_apps, file_map)

            elif isinstance(node, ast.Attribute):
                if isinstance(node.value, ast.Name):
                    file_map.attribute_accesses.append((node.value.id, node.attr))

            elif isinstance(node, ast.Call):
                self._handle_call(node, file_map)

        return file_map

    def _class_info(self, node: ast.ClassDef) -> ClassInfo:

        bases = [self._expr_to_str(base) for base in node.bases]
        decorators = [self._expr_to_str(dec) for dec in node.decorator_list]
        methods = [
            n.name for n in node.body
            if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
        ]

        class_attributes: list[str] = []
        for n in node.body:
            if isinstance(n, ast.Assign):
                for target in n.targets:
                    if isinstance(target, ast.Name):
                        class_attributes.append(target.id)
            elif isinstance(n, ast.AnnAssign) and isinstance(n.target, ast.Name):
                class_attributes.append(n.target.id)

        base_text = " ".join(bases)

        return ClassInfo(
            name=node.name,
            bases=bases,
            decorators=decorators,
            methods=methods,
            class_attributes=class_attributes,
            is_model=any(marker in base_text for marker in MODEL_BASE_MARKERS),
            is_viewset=any(marker in base_text for marker in VIEWSET_BASE_MARKERS),
            is_serializer=any(marker in base_text for marker in SERIALIZER_BASE_MARKERS),
            is_apiview="APIView" in base_text,
        )

    def _handle_import_from(self, node, file_path, backend_root, known_apps, file_map):

        module = node.module
        level = node.level

        is_local = level > 0 or (module and module.split(".")[0] in known_apps)

        if not is_local:
            if module:
                top = module.split(".")[0]
                if top not in STDLIB_MODULES:
                    file_map.external_imports.add(top)
            return

        if module is None and level > 0:
            base_dir = file_path.parent
            for _ in range(level - 1):
                base_dir = base_dir.parent
            for alias in node.names:
                sibling = base_dir / f"{alias.name}.py"
                file_map.local_imports.append(
                    LocalImport(sibling, None, alias.asname or alias.name)
                )
            return

        target = self._resolve_module_path(file_path, backend_root, module, level)
        if target is None:
            return

        for alias in node.names:
            file_map.local_imports.append(
                LocalImport(target, alias.name, alias.asname or alias.name)
            )

    @staticmethod
    def _resolve_module_path(file_path: Path, backend_root: Path, module: str, level: int) -> Path | None:
        """
        Maps an import to the file that defines it.

        A module can be either `<name>.py` or a package `<name>/__init__.py`
        - the latter is what a module whose models were split one-per-file
        looks like. Checking only for the flat file made every
        `from .models import X` in such a project appear to reference a
        missing file.
        """

        if level > 0:
            base_dir = file_path.parent
            for _ in range(level - 1):
                base_dir = base_dir.parent
            if not module:
                return None
            root = base_dir
        else:
            root = backend_root

        relative = module.replace(".", "/")

        package_init = root / relative / "__init__.py"
        if package_init.exists():
            return package_init

        return root / f"{relative}.py"

    def _handle_call(self, node: ast.Call, file_map: FileMap):

        callee = self._expr_to_str(node.func)

        # router.register("prefix", ViewClassOrExpr, ...)
        if callee.endswith(".register") and "router" in callee.split(".")[0].lower():
            if len(node.args) >= 2:
                prefix = self._literal_or_repr(node.args[0])
                view_expr = self._expr_to_str(node.args[1])
                file_map.url_registrations.append(
                    UrlRegistration("router.register", prefix, view_expr)
                )

        # admin.site.register(ModelName, ...)
        elif callee == "admin.site.register":
            if node.args:
                file_map.admin_registrations.append(
                    AdminRegistration(self._expr_to_str(node.args[0]))
                )

        # path("route/", views.SomeView.as_view(), ...) / re_path(...)
        # / path("prefix/", include(...))
        elif callee in ("path", "re_path") and len(node.args) >= 2:
            second_arg = node.args[1]
            is_include = self._is_urls_include(second_arg)

            prefix = self._literal_or_repr(node.args[0])
            view_expr = self._expr_to_str(second_arg)
            file_map.url_registrations.append(
                UrlRegistration(callee, prefix, view_expr, is_include=is_include)
            )

    def _is_urls_include(self, node: ast.expr) -> bool:
        if not (isinstance(node, ast.Call) and self._expr_to_str(node.func) == "include"):
            return False
        if not node.args:
            return False
        arg = node.args[0]
        # include(router.urls) / include(some_module.urls)
        if isinstance(arg, ast.Attribute) and arg.attr == "urls":
            return True
        # include('app.urls') / include('app.urls', namespace=...)
        if isinstance(arg, ast.Constant):
            return True
        return False

    def _literal_or_repr(self, node: ast.expr) -> str:
        if isinstance(node, ast.Constant):
            return str(node.value)
        if isinstance(node, (ast.Name, ast.Attribute)):
            return self._expr_to_str(node)
        return ast.dump(node)

    def _expr_to_str(self, node: ast.expr) -> str:
        """
        Best-effort textual form of an expression, e.g. `views.CommandViewSet`,
        `serializers.ModelSerializer`, `SomeView.as_view()`.
        """

        if isinstance(node, ast.Name):
            return node.id
        if isinstance(node, ast.Attribute):
            return f"{self._expr_to_str(node.value)}.{node.attr}"
        if isinstance(node, ast.Call):
            func_name = self._expr_to_str(node.func)
            if func_name == "include" and node.args:
                return f"include({self._literal_or_repr(node.args[0])})"
            return f"{func_name}()"
        if isinstance(node, ast.Constant):
            return str(node.value)
        return ast.dump(node)
