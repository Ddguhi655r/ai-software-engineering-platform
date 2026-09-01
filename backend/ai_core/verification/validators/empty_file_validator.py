from __future__ import annotations

from .base import BaseValidator, ValidationContext, ValidationResult, ValidationIssue

# Files that are legitimately empty by convention - never flagged.
LEGITIMATELY_EMPTY = {"__init__.py"}

# Files that carry implementation by convention. Empty is suspicious
# even if nothing imports from them yet (the module was planned to do
# something), but only *blocking* when something actually depends on it.
IMPLEMENTATION_FILES = {
    "models.py", "serializers.py", "views.py", "urls.py",
    "admin.py", "pagination.py", "permissions.py", "services.py",
    "filters.py", "utils.py",
}


class EmptyFileValidator(BaseValidator):
    """
    Detects files that exist but contain no implementation, and - the
    part that actually matters - decides whether that emptiness is
    legitimate or blocking, by checking whether any other file expects
    symbols from it.

    - __init__.py empty                        -> ignored (conventional)
    - implementation file empty, nothing imports it -> warning
    - ANY file empty and another file imports a symbol from it -> blocking
    """

    @property
    def name(self) -> str:
        return "empty_files"

    def validate(self, context: ValidationContext) -> ValidationResult:

        issues: list[ValidationIssue] = []
        warnings: list[str] = []
        checks_performed = 0

        # Which files does someone import a *symbol* from?
        expected_symbols: dict = {}
        for file_map in context.project_map.files.values():
            for local_import in file_map.local_imports:
                if local_import.imported_name is None:
                    continue
                expected_symbols.setdefault(local_import.target_file, []).append(
                    (file_map.path, local_import.imported_name)
                )

        for path, file_map in context.project_map.files.items():

            if file_map.syntax_error:
                continue

            checks_performed += 1

            if file_map.defined_names:
                continue  # not empty of implementation

            rel_file = path.relative_to(context.project_root).as_posix()
            dependents = expected_symbols.get(path, [])

            if dependents:
                who = ", ".join(
                    f"{p.relative_to(context.project_root).as_posix()} expects '{sym}'"
                    for p, sym in dependents
                )
                issues.append(ValidationIssue(
                    kind="empty_file",
                    file=rel_file,
                    message=(
                        f"'{rel_file}' defines nothing, but other files depend on it: {who}."
                    ),
                    target_file=rel_file,
                    symbol=dependents[0][1],
                ))
                continue

            if path.name in LEGITIMATELY_EMPTY:
                continue

            if path.name in IMPLEMENTATION_FILES:
                warnings.append(
                    f"'{rel_file}' is empty. Nothing imports from it, so this is "
                    f"not blocking, but this file type usually contains implementation."
                )

        total = checks_performed or 1
        score = 100.0 * (total - len(issues)) / total

        return ValidationResult(
            validator_name=self.name,
            passed=not issues,
            score=score,
            issues=issues,
            warnings=warnings,
        )
