from __future__ import annotations

import os
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed

from ai_core.models.workspace_state import WorkspaceState
from ai_core.codegen.registry import GeneratorRegistry
from ai_core.codegen.file_splitter import FileSplitter
from ai_core.codegen.project_graph import GENERATOR_RANK


class CodeGenerator:
    """
    Generates all project files using the registered generators.

    Files are generated in dependency waves: everything at the same rank
    in the Project Graph (all models, then all serializers, then all
    views, then all urls) is independent, so a wave runs in parallel
    while waves themselves stay strictly ordered. A serializer still
    never starts before its model exists.

    This matters beyond speed: the provider rate limiter is shared and
    thread-safe, so it paces the concurrent calls against the same
    per-minute budget rather than each thread racing ahead - the wall
    time drops without increasing the chance of hitting a rate limit.
    """

    # Modest by design: free-tier providers limit requests per minute, so
    # a high number would just queue inside the rate limiter anyway.
    MAX_WORKERS = int(os.environ.get("CODEGEN_WORKERS", "4"))

    def generate(self, state: WorkspaceState) -> WorkspaceState:

        total = len(state.file_map)
        if total == 0:
            return state

        generatable, skipped = self._partition(state)

        for file in skipped:
            if file.content:
                # Already complete - produced deterministically rather
                # than by a generator (e.g. the __init__ that re-exports
                # a module's split models). It still has to be written.
                state.add_generated_file(file)
                continue

            state.log(
                f"Skipped '{file.path}': no generator registered "
                f"for '{file.generator or '(none)'}'."
            )

        if not generatable:
            state.set_progress(90)
            return state

        lock = threading.Lock()
        completed = len(skipped)

        for rank in sorted({GENERATOR_RANK.get(f.generator, 99) for f in generatable}):

            wave = [f for f in generatable if GENERATOR_RANK.get(f.generator, 99) == rank]

            if state.cancelled:
                state.log("Generation cancelled - stopping.")
                return state

            workers = min(self.MAX_WORKERS, len(wave))

            if workers <= 1:
                # Sequential path must still process EVERY file in the
                # wave, not just the first one.
                results = [self._generate_one(state, f) for f in wave]
            else:
                with ThreadPoolExecutor(max_workers=workers) as pool:
                    futures = {pool.submit(self._generate_one, state, f): f for f in wave}
                    results = [future.result() for future in as_completed(futures)]

            for file, error in results:
                with lock:
                    completed += 1
                    if error:
                        # One file failing must not discard everything
                        # already produced - log it and carry on.
                        state.log(f"Failed to generate '{file.path}': {error}")
                    else:
                        state.add_generated_file(file)
                    # Naming the file matters more than the number: a
                    # bar that only moves says "still working", while a
                    # filename says "working on your books module".
                    state.set_progress(
                        80 + int((completed / total) * 10),
                        f"{completed}/{total} - {file.path}",
                    )

        # Size review: report only. Rewriting a file at this point would
        # invalidate imports the other generated files already contain,
        # so oversized files are surfaced as warnings rather than
        # silently restructured.
        for suggestion in FileSplitter().review(state.generated_files):
            state.log(f"[Size] {suggestion.describe()}")

        return state

    # --------------------------------------------------

    @staticmethod
    def _partition(state):
        """
        Splits the file map into what still needs generating and what
        does not.

        A file carried over from an interrupted attempt is already done.
        Regenerating it would cost another provider call for a file that
        exists, and - because generation is not deterministic - could
        return a different implementation than the one other files were
        written against.
        """

        already_done = {
            file.path: file
            for file in (state.generated_files or [])
            if file.content
        }

        generatable, skipped = [], []

        for file in state.file_map:
            done = already_done.get(file.path)
            if done is not None:
                skipped.append(done)
                continue

            if file.generator and GeneratorRegistry.exists(file.generator):
                generatable.append(file)
            else:
                skipped.append(file)

        # Everything is being re-added below, so start from empty rather
        # than double-counting the restored files.
        state.generated_files = []

        if already_done:
            state.log(
                f"Resuming: {len(already_done)} file(s) already generated "
                f"will be reused."
            )

        return generatable, skipped

    @staticmethod
    def _generate_one(state, file):
        """
        Runs one generator. Each call gets its OWN generator instance
        (GeneratorRegistry.get constructs a new one), which is what makes
        parallel execution safe - generators keep per-file state such as
        the active contract on the instance.
        """
        try:
            generator = GeneratorRegistry.get(file.generator)
            return generator.generate(state=state, file=file), None
        except Exception as ex:
            return file, f"{type(ex).__name__}: {ex}"
