"""Per-(plate, camera) debounce so one vehicle pass = one decision/webhook.

Duplicate gate opens are unacceptable (research/PITFALLS.md #4). Dedup gates the
webhook fan-out; suppressed repeat reads within the window are not re-emitted.
Pure in-memory state, keyed by (normalized_plate, camera_id).
"""

from __future__ import annotations

import threading


class Debouncer:
    def __init__(self) -> None:
        self._last: dict[tuple[str, str], float] = {}
        self._lock = threading.Lock()

    def should_emit(self, plate: str, camera_id: str, now: float, window_seconds: float) -> bool:
        """True if this (plate, camera) read should be emitted (i.e. is not a
        duplicate within `window_seconds`). Updates last-seen when it emits.
        """
        key = (plate, camera_id)
        with self._lock:
            last = self._last.get(key)
            if last is not None and (now - last) < window_seconds:
                return False
            self._last[key] = now
            return True
