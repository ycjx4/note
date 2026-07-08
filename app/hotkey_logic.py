from __future__ import annotations

import time
from collections.abc import Callable


class CooldownGate:
    def __init__(self, cooldown_seconds: float, clock: Callable[[], float] | None = None) -> None:
        self.cooldown_seconds = max(0.0, float(cooldown_seconds))
        self.clock = clock or time.monotonic
        self._last_allowed_at: float | None = None

    def allow(self) -> bool:
        now = self.clock()
        if self._last_allowed_at is None or now - self._last_allowed_at >= self.cooldown_seconds:
            self._last_allowed_at = now
            return True
        return False


class RapidPressDetector:
    def __init__(
        self,
        required_count: int,
        window_seconds: float,
        clock: Callable[[], float] | None = None,
    ) -> None:
        self.required_count = max(2, int(required_count))
        self.window_seconds = max(0.1, float(window_seconds))
        self.clock = clock or time.monotonic
        self._press_times: list[float] = []

    def record_press(self) -> bool:
        now = self.clock()
        earliest = now - self.window_seconds
        self._press_times = [press_time for press_time in self._press_times if press_time >= earliest]
        self._press_times.append(now)
        if len(self._press_times) >= self.required_count:
            self._press_times.clear()
            return True
        return False
