from __future__ import annotations

from .base import BaseValidator, ValidationContext, ValidationResult, ValidationIssue


class CrossFileValidator(BaseValidator):
    """
    Verifies that every symbol referenced from one file actually exists
    in the file it's supposed to come from - the class of bug where
    urls.py does `router.register(..., views.CommandViewSet)` but
    views.py never defines `CommandViewSet`. Entirely static (AST-based
    lookups against ProjectMap), no code execution.
    """

    @property
    def name(self) -> str:
        return "cross_file"

    def validate(self, context: ValidationContext) -> ValidationResult:

        issues: list[ValidationIssue] = []
        checks_performed = 0

        for path, file_map in context.project_map.files.items():
            if file_map.syntax_error:
                continue

            rel_file = path.relative_to(context.project_root).as_posix()

            # 1) Directly-imported symbols must exist in their source file.
            for local_import in file_map.local_imports:
                if local_import.imported_name is None:
                    continue

                target = context.project_map.file_for(local_import.target_file)
                if target is None or target.syntax_error:
                    continue

                checks_performed += 1
                if local_import.imported_name not in target.defined_names:
                    issues.append(ValidationIssue(
                        kind="missing_symbol",
                        file=rel_file,
                        message=(
                            f"Imports '{local_import.imported_name}' from "
                            f"'{local_import.target_file.name}', but it is not defined there."
                        ),
                        target_file=local_import.target_file.relative_to(context.project_root).as_posix(),
                        symbol=local_import.imported_name,
                    ))

            # 2) Attribute access on whole-module imports, e.g.
            #    `from . import views` then `views.CommandViewSet`.
            module_aliases = {
                li.alias: li.target_file
                for li in file_map.local_imports
                if li.imported_name is None
            }

            for base_name, attr in file_map.attribute_accesses:
                target_path = module_aliases.get(base_name)
                if target_path is None:
                    continue

                target = context.project_map.file_for(target_path)
                if target is None or target.syntax_error:
                    continue

                checks_performed += 1
                if attr not in target.defined_names:
                    issues.append(ValidationIssue(
                        kind="missing_symbol",
                        file=rel_file,
                        message=(
                            f"References '{base_name}.{attr}', but '{attr}' is not "
                            f"defined in '{target_path.name}'."
                        ),
                        target_file=target_path.relative_to(context.project_root).as_posix(),
                        symbol=attr,
                    ))

            # 3) urls.py: router.register(prefix, <view>) / path(..., <view>)
            #    must reference a name that resolves to an existing ViewSet.
            if file_map.url_registrations:
                views_map = self._find_sibling(context, path, "views.py")

                # Names this file imported from third-party packages (e.g.
                # TokenObtainPairView from simplejwt) are legitimately not
                # in views.py, so they must not be reported as missing.
                imported_names = {
                    alias
                    for _, _, alias, *_ in [
                        (li.target_file, li.imported_name, li.alias)
                        for li in file_map.local_imports
                    ]
                }
                imported_names |= self._external_import_names(path)

                for reg in file_map.url_registrations:
                    if reg.is_include:
                        continue
                    view_name = self._view_class_name(reg.view_expr)
                    if views_map is None or views_map.syntax_error:
                        continue
                    if view_name in imported_names:
                        continue
                    checks_performed += 1
                    if view_name and view_name not in views_map.defined_names:
                        issues.append(ValidationIssue(
                            kind="missing_symbol",
                            file=rel_file,
                            message=(
                                f"URL registration references '{reg.view_expr}', "
                                f"but '{view_name}' is not defined in views.py."
                            ),
                            target_file=views_map.path.relative_to(context.project_root).as_posix(),
                            symbol=view_name,
                        ))

            # 4) admin.py: admin.site.register(ModelName) must reference an
            #    existing Model.
            if file_map.admin_registrations:
                models_map = self._find_sibling(context, path, "models.py")
                for reg in file_map.admin_registrations:
                    model_name = reg.model_expr.split(".")[-1]
                    if models_map is None or models_map.syntax_error:
                        continue
                    checks_performed += 1
                    if model_name not in models_map.defined_names:
                        issues.append(ValidationIssue(
                            kind="missing_symbol",
                            file=rel_file,
                            message=(
                                f"admin.site.register references '{model_name}', "
                                f"but it is not defined in models.py."
                            ),
                            target_file=models_map.path.relative_to(context.project_root).as_posix(),
                            symbol=model_name,
                        ))

        total = checks_performed or 1
        score = 100.0 * (total - len(issues)) / total

        return ValidationResult(
            validator_name=self.name,
            passed=not issues,
            score=score,
            issues=issues,
        )

    @staticmethod
    def _external_import_names(path) -> set:
        """
        Names imported from non-local packages in this file.

        ProjectMap records external imports as package names only, so the
        specific symbols (e.g. TokenObtainPairView) are re-read here via
        AST. Without this, any URL pointing at a library-provided view is
        wrongly reported as missing from views.py.
        """
        import ast as _ast

        try:
            tree = _ast.parse(path.read_text(encoding="utf-8"))
        except Exception:
            return set()

        names = set()
        for node in _ast.walk(tree):
            if isinstance(node, _ast.ImportFrom) and node.level == 0:
                for alias in node.names:
                    names.add(alias.asname or alias.name)
            elif isinstance(node, _ast.Import):
                for alias in node.names:
                    names.add((alias.asname or alias.name).split(".")[0])
        return names

    @staticmethod
    def _view_class_name(view_expr: str) -> str:
        """
        Extracts the view CLASS from a URL registration expression.

        Handles the three shapes Django/DRF use:
            MeView                  -> MeView
            views.MeView            -> MeView
            MeView.as_view()        -> MeView   (not "as_view"!)
            views.MeView.as_view()  -> MeView

        Naively taking the last dotted segment returns "as_view()" for
        every class-based view, which produced a false "not defined in
        views.py" error for each one.
        """

        expr = (view_expr or "").strip().removesuffix("()")

        if expr.endswith(".as_view"):
            expr = expr[: -len(".as_view")]

        return expr.split(".")[-1]

    @staticmethod
    def _find_sibling(context: ValidationContext, path, filename: str):
        sibling_path = path.parent / filename
        return context.project_map.file_for(sibling_path)
