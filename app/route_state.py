from __future__ import annotations

from typing import Any


class RouteState:
    def __init__(self) -> None:
        self._steps: list[dict[str, Any]] = []
        self.current_index = 0

    @property
    def steps(self) -> list[dict[str, Any]]:
        return self._steps

    def set_steps(self, steps: list[dict[str, Any]], preserve_index: bool = False) -> None:
        previous_index = self.current_index
        self._steps = list(steps)
        if not self._steps:
            self.current_index = 0
        elif preserve_index:
            self.current_index = min(previous_index, len(self._steps) - 1)
        else:
            self.current_index = 0

    def current_step(self) -> dict[str, Any] | None:
        if not self._steps:
            return None
        return self._steps[self.current_index]

    def next_step(self) -> dict[str, Any] | None:
        if not self._steps:
            return None
        self.current_index = min(self.current_index + 1, len(self._steps) - 1)
        return self.current_step()

    def previous_step(self) -> dict[str, Any] | None:
        if not self._steps:
            return None
        self.current_index = max(self.current_index - 1, 0)
        return self.current_step()

    def progress_text(self) -> str:
        if not self._steps:
            return "0 / 0"
        return f"{self.current_index + 1} / {len(self._steps)}"
