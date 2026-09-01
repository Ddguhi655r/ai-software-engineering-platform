from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path


FILENAME_TO_GENERATOR = {
    "models.py": "django.model",
    "serializers.py": "django.serializer",
    "views.py": "django.view",
    "urls.py": "django.urls",
}


@dataclass
class FixAction:
    """
    The Root Cause Analyzer's verdict for one group of related issues:
    what actually needs to change, who is responsible for it, and why -
    computed once, deterministically, from the File Map / contracts /
    diagnostic report. AutoFixEngine only ever executes this decision;
    it never independently guesses which file is at fault.
    """

    category: str
    # "regenerate_target"    - the target file's own generator failed
    #                          to deliver what its contract promised.
    # "regenerate_referencing" - the target file is fine; the file(s)
    #                          that reference it used a name outside
    #                          their own contract.
    # "extend_file_map"      - the target file was never part of the
    #                          File Map at all - a planning gap, not a
    #                          generation bug.
    # "no_generator_available" - this file type has no generator
    #                          implemented at all; cannot be
    #                          auto-fixed until one is built.

    target_files: list[str] = field(default_factory=list)
    responsible_component: str = ""
    explanation: str = ""
    forbidden_symbol_hint: str | None = None
    inferred_generator: str | None = None
    inferred_module: str | None = None
    inferred_entity: str | None = None


class RootCauseAnalyzer:
    """
    Single responsibility: given a diagnostic report (grouped by the
    file a set of issues point to), determine WHY the problem exists -
    which Agent/Generator/prompt/File-Map step is actually responsible -
    and which concrete file(s) must be regenerated or created to resolve
    it. This runs strictly BEFORE any AI call; AutoFixEngine never
    "guesses and tries again" without this analysis.
    """

    def analyze(self, target_file: str, issues: list, state) -> FixAction:

        referencing_files = sorted({issue.file for issue in issues})
        missing_symbols = {issue.symbol for issue in issues if issue.symbol}

        # Does the target file even exist in the File Map at all? This
        # must be checked FIRST - if it doesn't, no referencing file's
        # contract could ever have legitimately authorized importing from
        # it, so an "unauthorized import" check alone would (incorrectly)
        # always blame the referencer, even for a file type this platform
        # has no generator for at all.
        target_in_map = next((f for f in state.file_map if f.path == target_file), None)

        if target_in_map is None:
            return self._analyze_file_map_gap(target_file, referencing_files, missing_symbols)

        contract = state.file_contracts.get(target_file)
        target_provides = set(contract.provides) if contract else set()

        if missing_symbols & target_provides:
            # The target file's own contract promises this exact symbol -
            # it simply failed to deliver it (missing or incomplete
            # generation). The target itself is at fault.
            return FixAction(
                category="regenerate_target",
                target_files=[target_file],
                responsible_component=(
                    f"{target_in_map.generator} generator for '{target_file}'"
                ),
                explanation=(
                    f"'{target_file}' is part of the File Map and its contract "
                    f"promises {sorted(target_provides & missing_symbols)}, but "
                    f"the file is missing or does not actually define it - "
                    f"generation did not succeed as expected. Regenerating "
                    f"'{target_file}' directly."
                ),
            )

        # The target exists but its contract does NOT claim to provide
        # this symbol - the fault is in whichever file(s) referenced it:
        # they used a name outside their own contract, regardless of
        # whether any of their contracts happen to authorize *something*
        # from this target.
        return FixAction(
            category="regenerate_referencing",
            target_files=referencing_files,
            responsible_component=(
                f"generator(s) for {', '.join(referencing_files)} - wrote an "
                f"import outside their File Map contract"
            ),
            explanation=(
                f"{', '.join(referencing_files)} imported "
                f"{sorted(missing_symbols)} from '{target_file}', but "
                f"'{target_file}' actually provides {sorted(target_provides) or '(nothing)'} "
                f"per its File Map contract. The referencing file(s) deviated "
                f"from the exact names they were given - regenerating them "
                f"with an explicit correction, not '{target_file}' itself."
            ),
            forbidden_symbol_hint=", ".join(sorted(missing_symbols)),
        )

    def _analyze_file_map_gap(self, target_file: str, referencing_files: list[str], missing_symbols: set[str]) -> FixAction:

        filename = Path(target_file).name
        inferred_generator = FILENAME_TO_GENERATOR.get(filename)

        if inferred_generator is None:
            return FixAction(
                category="no_generator_available",
                responsible_component="none",
                explanation=(
                    f"'{target_file}' does not match any file type this platform "
                    f"has a generator for (supported: models.py, serializers.py, "
                    f"views.py, urls.py). FileMapPrompt/BackendPrompt should never "
                    f"let generated code reference a file type with no generator - "
                    f"that is the real gap here. A new generator (and matching "
                    f"prompt + File Map rule) would need to be implemented before "
                    f"this specific class of file can be auto-fixed."
                ),
            )

        parts = Path(target_file).parts
        module = parts[1] if len(parts) > 2 and parts[0] == "backend" else None

        if module is None:
            return FixAction(
                category="no_generator_available",
                responsible_component="File Map Agent",
                explanation=(
                    f"Could not determine which Django app '{target_file}' "
                    f"belongs to from its path - it doesn't match the "
                    f"'backend/<module>/<file>' convention every other "
                    f"generated file follows. This indicates a malformed "
                    f"path, most likely written by the file that imports it "
                    f"rather than a genuine File Map entry."
                ),
            )

        entity = self._infer_entity(filename, missing_symbols)

        return FixAction(
            category="extend_file_map",
            target_files=[target_file],
            responsible_component="File Map Agent / FileMapAugmenter",
            explanation=(
                f"'{target_file}' is imported by {', '.join(referencing_files)} "
                f"but was never part of the File Map - a planning gap, not a "
                f"code generation bug. Adding it to the File Map, rebuilding the "
                f"Project Graph, and generating it now."
            ),
            inferred_generator=inferred_generator,
            inferred_module=module,
            inferred_entity=entity,
        )

    @staticmethod
    def _infer_entity(filename: str, missing_symbols: set[str]) -> str | None:

        if not missing_symbols:
            return None

        symbol = sorted(missing_symbols)[0]

        if filename == "serializers.py" and symbol.endswith("Serializer"):
            return symbol[: -len("Serializer")]
        if filename == "views.py" and symbol.endswith("ViewSet"):
            return symbol[: -len("ViewSet")]

        return symbol
