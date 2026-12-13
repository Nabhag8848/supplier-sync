from __future__ import annotations

from collections import defaultdict
from threading import Lock

from supplier_api.mock.scenarios import Scenario


class TransientFailureTracker:
    """Counts down transient failures per scenario (thread-safe for TestClient)."""

    def __init__(self, budget: int) -> None:
        self._budget = budget
        self._remaining: dict[Scenario, int] = defaultdict(lambda: budget)
        self._lock = Lock()

    def should_fail(self, scenario: Scenario) -> bool:
        if scenario not in (Scenario.TRANSIENT_503, Scenario.TRANSIENT_429):
            return False
        with self._lock:
            if self._remaining[scenario] <= 0:
                return False
            self._remaining[scenario] -= 1
            return True

    def reset(self) -> None:
        with self._lock:
            self._remaining.clear()


_tracker: TransientFailureTracker | None = None


def get_transient_tracker() -> TransientFailureTracker:
    global _tracker
    if _tracker is None:
        from supplier_api.config.settings import get_settings

        _tracker = TransientFailureTracker(get_settings().transient_failure_budget)
    return _tracker


def reset_transient_tracker(budget: int | None = None) -> TransientFailureTracker:
    global _tracker
    from supplier_api.config.settings import get_settings

    b = budget if budget is not None else get_settings().transient_failure_budget
    _tracker = TransientFailureTracker(b)
    return _tracker