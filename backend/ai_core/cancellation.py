from __future__ import annotations

import threading


class CancellationRegistry:
    """
    Lets a separate HTTP request ask a running generation to stop.

    Generation happens inside one long request, so the cancel signal has
    to cross threads. Rather than sharing WorkspaceState objects (which
    would be fragile), a session id is simply marked as cancelled here;
    the running pipeline checks the flag at safe points between agents
    and between generation waves.

    Cancellation is cooperative on purpose: killing a run mid-call would
    leave half-written files and orphaned subprocesses, so the pipeline
    always finishes the current step and stops cleanly.
    """

    _cancelled: set[str] = set()
    _lock = threading.Lock()

    @classmethod
    def request_cancel(cls, session_id) -> None:
        with cls._lock:
            cls._cancelled.add(str(session_id))

    @classmethod
    def is_cancelled(cls, session_id) -> bool:
        with cls._lock:
            return str(session_id) in cls._cancelled

    @classmethod
    def clear(cls, session_id) -> None:
        with cls._lock:
            cls._cancelled.discard(str(session_id))
