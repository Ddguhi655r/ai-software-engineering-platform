from __future__ import annotations

from .base import BaseValidator, ValidationContext, ValidationResult, ValidationIssue


class FrameworkValidator(BaseValidator):
    """
    Django/DRF-specific structural sanity checks that don't require
    running the project: every ViewSet should declare a serializer and
    a queryset source, and every app's urls.py should actually be wired
    into the root config/urls.py (catches the scaffolder itself
    forgetting an app, not just AI-generated bugs).
    """

    REQUIRED_VIEWSET_ATTRS = {"serializer_class"}
    QUERYSET_SOURCES = {"queryset", "get_queryset"}

    @property
    def name(self) -> str:
        return "framework"

    def validate(self, context: ValidationContext) -> ValidationResult:

        issues: list[ValidationIssue] = []
        checks_performed = 0

        for path, file_map in context.project_map.files.items():
            if file_map.syntax_error or path.name != "views.py":
                continue

            rel_file = path.relative_to(context.project_root).as_posix()

            for class_info in file_map.classes.values():
                if not class_info.is_viewset:
                    continue

                checks_performed += 1
                declared = set(class_info.methods) | set(class_info.class_attributes)

                if not (self.REQUIRED_VIEWSET_ATTRS & declared):
                    issues.append(ValidationIssue(
                        kind="missing_attribute",
                        file=rel_file,
                        message=f"ViewSet '{class_info.name}' has no serializer_class.",
                        severity="warning",
                    ))

                if not (self.QUERYSET_SOURCES & declared):
                    issues.append(ValidationIssue(
                        kind="missing_attribute",
                        file=rel_file,
                        message=(
                            f"ViewSet '{class_info.name}' has no queryset "
                            f"or get_queryset()."
                        ),
                        severity="warning",
                    ))

        # Every app that actually has its own urls.py must be included in
        # the root urls.py - derived from the project map itself (not
        # context.known_apps, which also includes non-routable shared
        # packages like 'common' that have no urls.py at all).
        root_urls = context.project_map.file_for(context.backend_root / "config" / "urls.py")
        if root_urls and not root_urls.syntax_error:
            checks_performed += 1

            apps_with_urls = {
                path.parent.name
                for path in context.project_map.files
                if path.name == "urls.py" and path.parent.name != "config"
            }

            missing_apps = [
                app for app in sorted(apps_with_urls)
                if not self._app_included(root_urls, app)
            ]
            for app in missing_apps:
                issues.append(ValidationIssue(
                    kind="missing_url_include",
                    file="backend/config/urls.py",
                    message=f"App '{app}' is not included in the root URL configuration.",
                ))

        # Only "missing_attribute" warnings shouldn't fail the pipeline;
        # only real structural issues (missing_url_include) do.
        blocking = [i for i in issues if i.severity == "error"]

        total = checks_performed or 1
        score = 100.0 * (total - len(blocking)) / total

        return ValidationResult(
            validator_name=self.name,
            passed=not blocking,
            score=score,
            issues=blocking,
            warnings=[i.message for i in issues if i.severity == "warning"],
        )

    @staticmethod
    def _app_included(root_urls, app: str) -> bool:
        return any(app in reg.view_expr for reg in root_urls.url_registrations)
