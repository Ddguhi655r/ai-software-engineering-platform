"""
Turns dry-run mode on for the duration of one request.

Both the agents and the code generators build their own AIEngine, so
there is no single object to swap. Rather than thread a flag through
every constructor - which would put dry-run wiring in files that have no
other reason to know it exists - the factory consults a thread-local
switch and hands back the offline engine while it is set.

Thread-local alone is not enough: code generation runs in parallel
worker threads, and a flag set on the request thread is invisible to
them - which is exactly how a "dry" run reached the network on its very
first test. So the switch is thread-local with a process-wide fallback,
and worker threads inherit the mode from the process while it is set.
"""

from __future__ import annotations

import threading
from contextlib import contextmanager

_state = threading.local()

# Set while any dry run is in progress, so worker threads spawned by the
# parallel code generator inherit the mode from their parent.
_process_lock = threading.Lock()
_process_depth = 0


def active() -> bool:
    local = getattr(_state, "dry_run", None)
    if local is not None:
        return local

    with _process_lock:
        return _process_depth > 0


def _set(value: bool | None) -> None:
    _state.dry_run = value


@contextmanager
def dry_run():
    """Everything built inside this block uses the offline engine."""
    global _process_depth

    previous = getattr(_state, "dry_run", None)
    _set(True)
    with _process_lock:
        _process_depth += 1

    try:
        yield
    finally:
        _set(previous)
        with _process_lock:
            _process_depth -= 1


def engine_for_current_mode():
    """The engine the current thread should use."""
    if active():
        from ai_core.dryrun.engine import DryRunEngine

        return DryRunEngine()

    from ai_core.engine.ai_engine import AIEngine

    return AIEngine()
