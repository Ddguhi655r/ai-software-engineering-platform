from __future__ import annotations

import threading
import time
from collections import deque


class TokenBudgetLimiter:
    """
    Keeps request pacing under a provider's tokens-per-minute allowance
    BEFORE sending, instead of discovering the limit by being rejected.

    The previous behaviour sent every call at full speed, got HTTP 429 on
    most of them, then slept - so a generation spent minutes in backoff
    and burned quota on rejected requests. This tracks what has actually
    been spent in the last 60 seconds and waits only as long as needed
    for enough budget to free up.

    Estimation is intentionally conservative (~4 characters per token,
    plus the reserved completion budget): overestimating costs a little
    extra waiting, whereas underestimating causes the 429 storm this
    exists to prevent.
    """

    CHARS_PER_TOKEN = 4
    WINDOW_SECONDS = 60.0
    SAFETY_MARGIN = 0.90   # never plan to use the last 10% of the allowance

    def __init__(self, tokens_per_minute: int):
        self.limit = max(int(tokens_per_minute * self.SAFETY_MARGIN), 1000)
        self._spent: deque[tuple[float, int]] = deque()
        self._lock = threading.Lock()

    @classmethod
    def estimate_tokens(cls, text: str, reserved_completion: int = 0) -> int:
        return max(len(text) // cls.CHARS_PER_TOKEN, 1) + reserved_completion

    def _prune(self, now: float) -> None:
        while self._spent and now - self._spent[0][0] > self.WINDOW_SECONDS:
            self._spent.popleft()

    def _used(self, now: float) -> int:
        self._prune(now)
        return sum(tokens for _, tokens in self._spent)

    def acquire(self, tokens: int, label: str = "") -> float:
        """
        Blocks until `tokens` fit inside the rolling window, then records
        the spend. Returns how long it waited (for logging).
        """

        waited = 0.0

        while True:
            with self._lock:
                now = time.time()
                used = self._used(now)

                # The empty-window clause lets a single request larger
                # than the whole budget through, because otherwise it
                # would wait forever for room that can never appear.
                # That is why a log can show more used than the limit -
                # it is one oversized request, not a leak.
                if used + tokens <= self.limit:
                    self._spent.append((now, tokens))
                    return waited

                if not self._spent:
                    print(
                        f"[rate] One request needs {tokens} tokens, more than "
                        f"{self.name if hasattr(self, 'name') else 'this provider'}'s "
                        f"{self.limit}/minute budget. Sending it anyway - lower "
                        f"AI_BUDGET_CODEGEN in backend/.env if it is rejected."
                    )
                    self._spent.append((now, tokens))
                    return waited

                # Wait exactly until the oldest recorded spend ages out.
                oldest_at = self._spent[0][0]
                sleep_for = max(oldest_at + self.WINDOW_SECONDS - now, 0.1)

            sleep_for = min(sleep_for, 15.0)
            if waited == 0.0:
                print(
                    f"[rate] Pacing{' ' + label if label else ''}: "
                    f"{used}/{self.limit} tokens used this minute, "
                    f"waiting {sleep_for:.0f}s..."
                )
            time.sleep(sleep_for)
            waited += sleep_for

    def record_actual(self, tokens: int) -> None:
        """Adds an extra observed spend (e.g. a retry) to the window."""
        with self._lock:
            self._spent.append((time.time(), tokens))
