from __future__ import annotations

from dataclasses import dataclass


def normalize_key_name(value: str) -> str:
    return str(value or "").strip().lower()


@dataclass(frozen=True)
class ToolboxSettings:
    overlay_enabled: bool = False
    next_hotkey: str = "f8"
    rapid_press_enabled: bool = True
    rapid_press_key: str = "f"
    rapid_press_count: int = 5
    rapid_press_window_seconds: float = 1.2
    keyboard_cooldown_ms: int = 300
    overlay_font_size: int = 22
    overlay_text_color: str = "white"
    overlay_hover_border_color: str = "yellow"

    def normalized(self) -> "ToolboxSettings":
        return ToolboxSettings(
            overlay_enabled=bool(self.overlay_enabled),
            next_hotkey=normalize_key_name(self.next_hotkey),
            rapid_press_enabled=bool(self.rapid_press_enabled),
            rapid_press_key=normalize_key_name(self.rapid_press_key),
            rapid_press_count=max(2, int(self.rapid_press_count)),
            rapid_press_window_seconds=max(0.1, float(self.rapid_press_window_seconds)),
            keyboard_cooldown_ms=max(0, int(self.keyboard_cooldown_ms)),
            overlay_font_size=max(10, int(self.overlay_font_size)),
            overlay_text_color=self.overlay_text_color or "white",
            overlay_hover_border_color=self.overlay_hover_border_color or "yellow",
        )

    def uses_rapid_press_for(self, key_name: str) -> bool:
        normalized_key = normalize_key_name(key_name)
        return self.rapid_press_enabled and bool(normalized_key) and normalized_key == self.rapid_press_key

    def uses_immediate_hotkey_for(self, key_name: str) -> bool:
        normalized_key = normalize_key_name(key_name)
        if not normalized_key:
            return False
        if self.uses_rapid_press_for(normalized_key):
            return False
        return normalized_key == self.next_hotkey
