from __future__ import annotations

from collections.abc import Callable
from typing import Any

from app.hotkey_logic import CooldownGate, RapidPressDetector
from app.toolbox import ToolboxSettings


class GlobalHotkeyController:
    def __init__(
        self,
        settings: ToolboxSettings,
        scheduler: Callable[[Callable[[], None]], None],
        on_next_step: Callable[[], None],
        keyboard_module: Any | None = None,
    ) -> None:
        self.settings = settings.normalized()
        self.scheduler = scheduler
        self.on_next_step = on_next_step
        self.keyboard = keyboard_module
        self._handles: list[Any] = []
        self._cooldown = CooldownGate(self.settings.keyboard_cooldown_ms / 1000)
        self._rapid_detector = RapidPressDetector(
            self.settings.rapid_press_count,
            self.settings.rapid_press_window_seconds,
        )

    def start(self) -> tuple[bool, str]:
        self.stop()
        keyboard_module = self._keyboard_module()
        if keyboard_module is None:
            return False, "全局热键不可用，请安装 keyboard 依赖。"

        try:
            if self.settings.next_hotkey and self.settings.uses_immediate_hotkey_for(self.settings.next_hotkey):
                self._handles.append(keyboard_module.add_hotkey(self.settings.next_hotkey, self._on_immediate_hotkey))
            if self.settings.rapid_press_enabled and self.settings.rapid_press_key:
                self._handles.append(keyboard_module.on_press_key(self.settings.rapid_press_key, self._on_rapid_key))
        except Exception:
            self.stop()
            return False, "全局热键不可用，请尝试以管理员身份运行或关闭热键功能。"

        if not self._handles:
            return False, "未配置可用的全局热键。"
        return True, "全局热键已启用。"

    def stop(self) -> None:
        if self.keyboard is None and not self._handles:
            return
        keyboard_module = self._keyboard_module()
        if keyboard_module is not None:
            for handle in self._handles:
                try:
                    keyboard_module.unhook(handle)
                except Exception:
                    pass
        self._handles.clear()

    def _keyboard_module(self) -> Any | None:
        if self.keyboard is not None:
            return self.keyboard
        try:
            import keyboard
        except ImportError:
            return None
        self.keyboard = keyboard
        return keyboard

    def _on_immediate_hotkey(self) -> None:
        self._schedule_next_step()

    def _on_rapid_key(self, _event: object | None = None) -> None:
        if self._rapid_detector.record_press():
            self._schedule_next_step()

    def _schedule_next_step(self) -> None:
        if not self._cooldown.allow():
            return
        self.scheduler(self.on_next_step)
