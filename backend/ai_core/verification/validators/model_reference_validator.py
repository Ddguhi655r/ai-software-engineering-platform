from __future__ import annotations

import ast
import re

from .base import BaseValidator, ValidationContext, ValidationResult, ValidationIssue

# "app_label.ModelName" - Django's lazy model reference form.
LAZY_REF = re.compile(r"^([a-z_][a-z0-9_]*)\.([A-Z][A-Za-z0-9_]*)$")

RELATION_FIELDS = {"ForeignKey", "OneToOneField", "ManyToManyField"}


class ModelReferenceValidator(BaseValidator):
    """
    Validates every lazy model reference in a ForeignKey/OneToOneField/
    ManyToManyField, e.g. models.ForeignKey("patients.Patient", ...).

    This catches the single most damaging mistake an AI makes in a
    multi-app Django project: guessing the app label (writing
    "patients.Patient" when the installed app is "patient"). Django only
    surfaces it at runtime as fields.E300/E307, and it breaks the entire
    project - so catching it statically, with the exact file and the
    exact wrong string, lets AutoFixEngine repair precisely the right
    file.
    """

    @property
    def name(self) -> str:
        return "model_references"

    def validate(self, context: ValidationContext) -> ValidationResult:

        # Django's own apps are installed in every generated project, so
        # "auth.User" is a correct reference - it is the built-in user
        # model, and pointing a ForeignKey at it is the normal way to do
        # this. Checking only the project's own apps reported that as a
        # broken reference and blocked a project that would have run.
        DJANGO_BUILTIN_APPS = {
            "auth", "admin", "contenttypes", "sessions",
            "messages", "staticfiles", "sites",
        }

        known_apps = {app for app in context.known_apps if app != "common"}
        known_apps |= DJANGO_BUILTIN_APPS

        # app_label -> set of model names actually defined in that app
        models_by_app: dict[str, set[str]] = {}
        for path, file_map in context.project_map.files.items():
            if path.name != "models.py" or file_map.syntax_error:
                continue
            app = path.parent.name
            models_by_app.setdefault(app, set()).update(
                name for name, info in file_map.classes.items() if info.is_model
            )

        issues: list[ValidationIssue] = []
        checks = 0

        for path, file_map in context.project_map.files.items():
            if path.name != "models.py" or file_map.syntax_error:
                continue

            rel_file = path.relative_to(context.project_root).as_posix()
            source = path.read_text(encoding="utf-8")

            try:
                tree = ast.parse(source)
            except SyntaxError:
                continue

            for node in ast.walk(tree):
                if not isinstance(node, ast.Call):
                    continue

                func = node.func
                field_name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
                if field_name not in RELATION_FIELDS or not node.args:
                    continue

                target = node.args[0]
                if not (isinstance(target, ast.Constant) and isinstance(target.value, str)):
                    continue  # direct class reference - nothing to validate

                ref = target.value
                if ref in ("self",):
                    continue

                checks += 1
                match = LAZY_REF.match(ref)

                if not match:
                    # Bare "ModelName" is only valid within the same app.
                    if "." not in ref:
                        app = path.parent.name
                        if ref not in models_by_app.get(app, set()):
                            issues.append(ValidationIssue(
                                kind="bad_model_reference",
                                file=rel_file,
                                message=(
                                    f"{field_name} references model '{ref}', which is "
                                    f"not defined in this app."
                                ),
                                target_file=rel_file,
                                symbol=ref,
                            ))
                    continue

                app_label, model_name = match.groups()

                if app_label not in known_apps:
                    suggestion = self._closest(app_label, known_apps)
                    issues.append(ValidationIssue(
                        kind="bad_model_reference",
                        file=rel_file,
                        message=(
                            f"{field_name} references \"{ref}\", but there is no app "
                            f"named '{app_label}' in this project. Installed apps are: "
                            f"{', '.join(sorted(known_apps))}."
                            + (f" Did you mean \"{suggestion}.{model_name}\"?" if suggestion else "")
                        ),
                        target_file=rel_file,
                        symbol=ref,
                    ))
                    continue

                defined = models_by_app.get(app_label, set())
                if defined and model_name not in defined:
                    issues.append(ValidationIssue(
                        kind="bad_model_reference",
                        file=rel_file,
                        message=(
                            f"{field_name} references \"{ref}\", but app '{app_label}' "
                            f"defines: {', '.join(sorted(defined)) or '(no models)'}."
                        ),
                        target_file=rel_file,
                        symbol=ref,
                    ))

        total = checks or 1
        score = 100.0 * (total - len(issues)) / total

        return ValidationResult(
            validator_name=self.name,
            passed=not issues,
            score=score,
            issues=issues,
        )

    @staticmethod
    def _closest(wrong: str, candidates: set[str]) -> str | None:
        import difflib
        matches = difflib.get_close_matches(wrong, candidates, n=1, cutoff=0.6)
        return matches[0] if matches else None
