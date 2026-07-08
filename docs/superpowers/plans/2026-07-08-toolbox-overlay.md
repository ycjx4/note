# Toolbox Overlay Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a play-time toolbox with an always-on-top instruction overlay, configurable global next-step controls, battle mode, route reload, and image zoom with drag panning.

**Architecture:** Keep route navigation centralized in `RouteHintApp`, and add focused helpers for toolbox settings, keyboard-trigger logic, global keyboard registration, overlay UI, and image viewing. Pure logic lives outside Tkinter where possible so it can be tested without a desktop session.

**Tech Stack:** Python 3, Tkinter, Pillow, `keyboard>=0.13`, `unittest`.

## Global Constraints

- Route prompt text remains data-driven: `instruction` stays in JSON route files and is not hardcoded into UI logic.
- Overlay displays only the current route `instruction`, plus previous and next arrow controls below it.
- Overlay arrow controls use a yellow hover border.
- Global keyboard callbacks must schedule Tkinter work through `root.after(0, ...)`.
- Rapid-press key is configurable, rapid-press count is configurable, and count values below `2` normalize to `2`.
- If the same key is configured for immediate next-step and rapid-press, rapid-press wins for that key.
- Keyboard-triggered step changes use a 300 ms cooldown; manual clicks do not.
- Global keyboard registration failure must not crash the app.
- Battle mode hides the main window with `withdraw()`, shows the overlay, and can restore the main window.
- Image zoom starts on double-click, wheel zooms, drag pans the zoomed image, and clicking outside the image exits zoom mode.
- Pan offsets are bounded enough that the image cannot be dragged completely out of view.
- Existing imported assets in `map_images/` and `routes/` are user data; do not stage them unless a task explicitly says so.

---

## File Structure

- Modify `requirements.txt`: add `keyboard>=0.13`.
- Modify `app/route_state.py`: add preserve-index reload support.
- Create `app/toolbox.py`: pure dataclasses and normalizers for toolbox settings.
- Create `app/hotkey_logic.py`: pure rapid-press and cooldown logic.
- Create `app/global_hotkeys.py`: optional wrapper around the `keyboard` package.
- Create `app/overlay.py`: Tkinter `Toplevel` overlay window.
- Create `app/image_viewer.py`: Tkinter image display helper with fit, zoom, and drag pan.
- Modify `app/ui.py`: wire toolbox UI, overlay, hotkeys, battle mode, route reload, and image viewer.
- Modify `README.md`: document toolbox controls, hotkey permissions, battle mode, route reload, and image zoom/pan.
- Modify `tests/test_core.py`: add route-state preserve-index tests.
- Create `tests/test_toolbox.py`: settings normalization tests.
- Create `tests/test_hotkey_logic.py`: rapid-press and cooldown tests.
- Create `tests/test_global_hotkeys.py`: fake keyboard-module registration tests.

---

### Task 1: Preserve Route Index On Route Reload

**Files:**
- Modify: `app/route_state.py`
- Test: `tests/test_core.py`

**Interfaces:**
- Consumes: Existing `RouteState.set_steps(steps)`.
- Produces: `RouteState.set_steps(steps: list[dict[str, Any]], preserve_index: bool = False) -> None`.

- [ ] **Step 1: Write failing tests**

Add these tests to `RouteStateTests` in `tests/test_core.py`:

```python
    def test_set_steps_can_preserve_current_index(self):
        state = RouteState()
        state.set_steps([{"title": "0"}, {"title": "1"}, {"title": "2"}])
        state.next_step()
        state.next_step()

        state.set_steps([{"title": "new-0"}, {"title": "new-1"}, {"title": "new-2"}], preserve_index=True)

        self.assertEqual(state.current_index, 2)
        self.assertEqual(state.current_step()["title"], "new-2")

    def test_set_steps_preserve_current_index_clamps_to_last_step(self):
        state = RouteState()
        state.set_steps([{"title": "0"}, {"title": "1"}, {"title": "2"}])
        state.next_step()
        state.next_step()

        state.set_steps([{"title": "new-0"}], preserve_index=True)

        self.assertEqual(state.current_index, 0)
        self.assertEqual(state.current_step()["title"], "new-0")

    def test_set_steps_preserve_current_index_handles_empty_steps(self):
        state = RouteState()
        state.set_steps([{"title": "0"}, {"title": "1"}])
        state.next_step()

        state.set_steps([], preserve_index=True)

        self.assertEqual(state.current_index, 0)
        self.assertIsNone(state.current_step())
```

- [ ] **Step 2: Run tests to verify failure**

Run: `python -m unittest tests.test_core.RouteStateTests -v`

Expected: FAIL with `TypeError: RouteState.set_steps() got an unexpected keyword argument 'preserve_index'`.

- [ ] **Step 3: Implement preserve-index behavior**

Replace `set_steps` in `app/route_state.py` with:

```python
    def set_steps(self, steps: list[dict[str, Any]], preserve_index: bool = False) -> None:
        previous_index = self.current_index
        self._steps = list(steps)
        if not self._steps:
            self.current_index = 0
        elif preserve_index:
            self.current_index = min(previous_index, len(self._steps) - 1)
        else:
            self.current_index = 0
```

- [ ] **Step 4: Run tests to verify pass**

Run: `python -m unittest tests.test_core.RouteStateTests -v`

Expected: PASS for all `RouteStateTests`.

- [ ] **Step 5: Commit**

```bash
git add app/route_state.py tests/test_core.py
git commit -m "Add route reload index preservation"
```

---

### Task 2: Toolbox Settings Normalization

**Files:**
- Create: `app/toolbox.py`
- Create: `tests/test_toolbox.py`

**Interfaces:**
- Produces:
  - `ToolboxSettings` dataclass.
  - `normalize_key_name(value: str) -> str`.
  - `ToolboxSettings.normalized() -> ToolboxSettings`.
  - `ToolboxSettings.uses_rapid_press_for(key_name: str) -> bool`.
  - `ToolboxSettings.uses_immediate_hotkey_for(key_name: str) -> bool`.

- [ ] **Step 1: Write failing tests**

Create `tests/test_toolbox.py`:

```python
import unittest

from app.toolbox import ToolboxSettings, normalize_key_name


class ToolboxSettingsTests(unittest.TestCase):
    def test_normalize_key_name_strips_and_lowercases(self):
        self.assertEqual(normalize_key_name("  F8 "), "f8")

    def test_rapid_press_count_clamps_to_two(self):
        settings = ToolboxSettings(rapid_press_count=1).normalized()

        self.assertEqual(settings.rapid_press_count, 2)

    def test_same_key_prefers_rapid_press_over_immediate_hotkey(self):
        settings = ToolboxSettings(next_hotkey="f", rapid_press_key="F", rapid_press_enabled=True).normalized()

        self.assertTrue(settings.uses_rapid_press_for("f"))
        self.assertFalse(settings.uses_immediate_hotkey_for("f"))

    def test_disabled_rapid_press_allows_immediate_hotkey(self):
        settings = ToolboxSettings(next_hotkey="f", rapid_press_key="f", rapid_press_enabled=False).normalized()

        self.assertFalse(settings.uses_rapid_press_for("f"))
        self.assertTrue(settings.uses_immediate_hotkey_for("f"))

    def test_empty_hotkey_is_not_used(self):
        settings = ToolboxSettings(next_hotkey=" ", rapid_press_key="f").normalized()

        self.assertFalse(settings.uses_immediate_hotkey_for(""))


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run tests to verify failure**

Run: `python -m unittest tests.test_toolbox -v`

Expected: FAIL with `ModuleNotFoundError: No module named 'app.toolbox'`.

- [ ] **Step 3: Implement toolbox settings**

Create `app/toolbox.py`:

```python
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
```

- [ ] **Step 4: Run tests to verify pass**

Run: `python -m unittest tests.test_toolbox -v`

Expected: PASS for all `ToolboxSettingsTests`.

- [ ] **Step 5: Commit**

```bash
git add app/toolbox.py tests/test_toolbox.py
git commit -m "Add toolbox settings model"
```

---

### Task 3: Rapid-Press And Cooldown Logic

**Files:**
- Create: `app/hotkey_logic.py`
- Create: `tests/test_hotkey_logic.py`

**Interfaces:**
- Consumes: `ToolboxSettings` from `app.toolbox`.
- Produces:
  - `CooldownGate(cooldown_seconds: float, clock: Callable[[], float])`.
  - `CooldownGate.allow() -> bool`.
  - `RapidPressDetector(required_count: int, window_seconds: float, clock: Callable[[], float])`.
  - `RapidPressDetector.record_press() -> bool`.

- [ ] **Step 1: Write failing tests**

Create `tests/test_hotkey_logic.py`:

```python
import unittest

from app.hotkey_logic import CooldownGate, RapidPressDetector


class FakeClock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


class CooldownGateTests(unittest.TestCase):
    def test_allows_first_call_and_blocks_inside_cooldown(self):
        clock = FakeClock()
        gate = CooldownGate(cooldown_seconds=0.3, clock=clock)

        self.assertTrue(gate.allow())
        clock.now = 0.2
        self.assertFalse(gate.allow())
        clock.now = 0.31
        self.assertTrue(gate.allow())


class RapidPressDetectorTests(unittest.TestCase):
    def test_triggers_once_when_count_reaches_threshold(self):
        clock = FakeClock()
        detector = RapidPressDetector(required_count=3, window_seconds=1.2, clock=clock)

        self.assertFalse(detector.record_press())
        clock.now = 0.2
        self.assertFalse(detector.record_press())
        clock.now = 0.4
        self.assertTrue(detector.record_press())
        self.assertFalse(detector.record_press())

    def test_discards_presses_outside_window(self):
        clock = FakeClock()
        detector = RapidPressDetector(required_count=3, window_seconds=1.0, clock=clock)

        self.assertFalse(detector.record_press())
        clock.now = 1.5
        self.assertFalse(detector.record_press())
        clock.now = 1.6
        self.assertFalse(detector.record_press())


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run tests to verify failure**

Run: `python -m unittest tests.test_hotkey_logic -v`

Expected: FAIL with `ModuleNotFoundError: No module named 'app.hotkey_logic'`.

- [ ] **Step 3: Implement hotkey logic**

Create `app/hotkey_logic.py`:

```python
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
```

- [ ] **Step 4: Run tests to verify pass**

Run: `python -m unittest tests.test_hotkey_logic -v`

Expected: PASS for all hotkey logic tests.

- [ ] **Step 5: Commit**

```bash
git add app/hotkey_logic.py tests/test_hotkey_logic.py
git commit -m "Add hotkey trigger logic"
```

---

### Task 4: Global Keyboard Controller

**Files:**
- Create: `app/global_hotkeys.py`
- Create: `tests/test_global_hotkeys.py`
- Modify: `requirements.txt`

**Interfaces:**
- Consumes:
  - `ToolboxSettings`.
  - `CooldownGate`.
  - `RapidPressDetector`.
- Produces:
  - `GlobalHotkeyController(settings, scheduler, on_next_step, keyboard_module=None)`.
  - `GlobalHotkeyController.start() -> tuple[bool, str]`.
  - `GlobalHotkeyController.stop() -> None`.

- [ ] **Step 1: Write failing tests**

Create `tests/test_global_hotkeys.py`:

```python
import unittest

from app.global_hotkeys import GlobalHotkeyController
from app.toolbox import ToolboxSettings


class FakeKeyboard:
    def __init__(self):
        self.hotkeys = {}
        self.hooks = []
        self.removed = []

    def add_hotkey(self, key, callback):
        self.hotkeys[key] = callback
        return ("hotkey", key)

    def on_press_key(self, key, callback):
        self.hooks.append((key, callback))
        return ("press", key)

    def unhook(self, handle):
        self.removed.append(handle)


class GlobalHotkeyControllerTests(unittest.TestCase):
    def test_same_key_registers_only_rapid_press_listener(self):
        keyboard = FakeKeyboard()
        scheduled = []
        next_calls = []
        settings = ToolboxSettings(next_hotkey="f", rapid_press_key="f", rapid_press_count=2).normalized()
        controller = GlobalHotkeyController(
            settings=settings,
            scheduler=lambda callback: scheduled.append(callback),
            on_next_step=lambda: next_calls.append("next"),
            keyboard_module=keyboard,
        )

        ok, message = controller.start()

        self.assertTrue(ok)
        self.assertIn("已启用", message)
        self.assertEqual(keyboard.hotkeys, {})
        self.assertEqual([key for key, _callback in keyboard.hooks], ["f"])

    def test_immediate_hotkey_schedules_next_step(self):
        keyboard = FakeKeyboard()
        scheduled = []
        next_calls = []
        settings = ToolboxSettings(next_hotkey="f8", rapid_press_enabled=False).normalized()
        controller = GlobalHotkeyController(
            settings=settings,
            scheduler=lambda callback: scheduled.append(callback),
            on_next_step=lambda: next_calls.append("next"),
            keyboard_module=keyboard,
        )
        controller.start()

        keyboard.hotkeys["f8"]()
        scheduled[0]()

        self.assertEqual(next_calls, ["next"])

    def test_stop_unhooks_registered_handles(self):
        keyboard = FakeKeyboard()
        settings = ToolboxSettings(next_hotkey="f8", rapid_press_key="f").normalized()
        controller = GlobalHotkeyController(
            settings=settings,
            scheduler=lambda callback: callback(),
            on_next_step=lambda: None,
            keyboard_module=keyboard,
        )
        controller.start()

        controller.stop()

        self.assertEqual(keyboard.removed, [("hotkey", "f8"), ("press", "f")])


if __name__ == "__main__":
    unittest.main()
```

- [ ] **Step 2: Run tests to verify failure**

Run: `python -m unittest tests.test_global_hotkeys -v`

Expected: FAIL with `ModuleNotFoundError: No module named 'app.global_hotkeys'`.

- [ ] **Step 3: Implement global hotkey controller**

Create `app/global_hotkeys.py`:

```python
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
```

- [ ] **Step 4: Add dependency**

Add this line to `requirements.txt`:

```text
keyboard>=0.13
```

- [ ] **Step 5: Run tests to verify pass**

Run: `python -m unittest tests.test_global_hotkeys tests.test_hotkey_logic tests.test_toolbox -v`

Expected: PASS for all listed tests.

- [ ] **Step 6: Commit**

```bash
git add app/global_hotkeys.py tests/test_global_hotkeys.py requirements.txt
git commit -m "Add global hotkey controller"
```

---

### Task 5: Overlay Window

**Files:**
- Create: `app/overlay.py`

**Interfaces:**
- Consumes:
  - `ToolboxSettings`.
  - `on_previous: Callable[[], None]`.
  - `on_next: Callable[[], None]`.
  - `on_exit_battle: Callable[[], None]`.
- Produces:
  - `OverlayWindow(master, settings, on_previous, on_next, on_exit_battle)`.
  - `show()`, `hide()`, `destroy()`, `set_instruction(text)`, `reset_position()`, `set_battle_mode(active)`.

- [ ] **Step 1: Create overlay implementation**

Create `app/overlay.py`:

```python
from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

from app.toolbox import ToolboxSettings


TRANSPARENT_COLOR = "#010203"


class OverlayWindow:
    def __init__(
        self,
        master: tk.Tk,
        settings: ToolboxSettings,
        on_previous: Callable[[], None],
        on_next: Callable[[], None],
        on_exit_battle: Callable[[], None],
    ) -> None:
        self.master = master
        self.settings = settings.normalized()
        self.on_previous = on_previous
        self.on_next = on_next
        self.on_exit_battle = on_exit_battle
        self.window: tk.Toplevel | None = None
        self.instruction_var = tk.StringVar(value="")
        self._drag_start: tuple[int, int] | None = None
        self._battle_mode = False

    def show(self) -> None:
        if self.window is None or not self.window.winfo_exists():
            self._create_window()
        assert self.window is not None
        self.window.deiconify()
        self.window.lift()
        self.window.attributes("-topmost", True)

    def hide(self) -> None:
        if self.window is not None and self.window.winfo_exists():
            self.window.withdraw()

    def destroy(self) -> None:
        if self.window is not None and self.window.winfo_exists():
            self.window.destroy()
        self.window = None

    def set_instruction(self, text: str) -> None:
        self.instruction_var.set(text or "")

    def reset_position(self) -> None:
        if self.window is None or not self.window.winfo_exists():
            self.show()
        assert self.window is not None
        self.window.geometry("+80+80")

    def set_battle_mode(self, active: bool) -> None:
        self._battle_mode = active
        if self.window is not None and self.window.winfo_exists():
            self._render_exit_button()

    def _create_window(self) -> None:
        self.window = tk.Toplevel(self.master)
        self.window.title("路线提示")
        self.window.geometry("+80+80")
        self.window.overrideredirect(True)
        self.window.attributes("-topmost", True)
        self.window.configure(bg=TRANSPARENT_COLOR)
        try:
            self.window.attributes("-transparentcolor", TRANSPARENT_COLOR)
        except tk.TclError:
            self.window.attributes("-alpha", 0.86)
            self.window.configure(bg="#202020")

        container = tk.Frame(self.window, bg=TRANSPARENT_COLOR, padx=10, pady=8)
        container.grid(row=0, column=0)
        container.bind("<ButtonPress-1>", self._start_drag)
        container.bind("<B1-Motion>", self._drag_window)

        label = tk.Label(
            container,
            textvariable=self.instruction_var,
            bg=TRANSPARENT_COLOR,
            fg=self.settings.overlay_text_color,
            font=("Microsoft YaHei UI", self.settings.overlay_font_size, "bold"),
            wraplength=520,
            justify="center",
        )
        label.grid(row=0, column=0, columnspan=3, pady=(0, 6))
        label.bind("<ButtonPress-1>", self._start_drag)
        label.bind("<B1-Motion>", self._drag_window)

        self._make_arrow(container, "←", self.on_previous).grid(row=1, column=0, padx=10)
        self._exit_holder = tk.Frame(container, bg=TRANSPARENT_COLOR)
        self._exit_holder.grid(row=1, column=1, padx=10)
        self._make_arrow(container, "→", self.on_next).grid(row=1, column=2, padx=10)
        self._render_exit_button()

    def _make_arrow(self, parent: tk.Frame, text: str, command: Callable[[], None]) -> tk.Label:
        label = tk.Label(
            parent,
            text=text,
            bg=TRANSPARENT_COLOR,
            fg=self.settings.overlay_text_color,
            borderwidth=2,
            relief="flat",
            font=("Microsoft YaHei UI", 18, "bold"),
            padx=12,
            pady=2,
            cursor="hand2",
        )
        label.bind("<Button-1>", lambda _event: command())
        label.bind("<Enter>", lambda _event: label.config(highlightthickness=2, highlightbackground=self.settings.overlay_hover_border_color))
        label.bind("<Leave>", lambda _event: label.config(highlightthickness=0))
        return label

    def _render_exit_button(self) -> None:
        if not hasattr(self, "_exit_holder"):
            return
        for child in self._exit_holder.winfo_children():
            child.destroy()
        if self._battle_mode:
            ttk.Button(self._exit_holder, text="退出", command=self.on_exit_battle).grid(row=0, column=0)

    def _start_drag(self, event: tk.Event) -> None:
        self._drag_start = (event.x_root, event.y_root)

    def _drag_window(self, event: tk.Event) -> None:
        if self.window is None or self._drag_start is None:
            return
        start_x, start_y = self._drag_start
        dx = event.x_root - start_x
        dy = event.y_root - start_y
        x = self.window.winfo_x() + dx
        y = self.window.winfo_y() + dy
        self.window.geometry(f"+{x}+{y}")
        self._drag_start = (event.x_root, event.y_root)
```

- [ ] **Step 2: Run import smoke test**

Run: `python -m unittest tests.test_core -v`

Expected: PASS, confirming the new module does not break imports used by existing tests.

- [ ] **Step 3: Commit**

```bash
git add app/overlay.py
git commit -m "Add route instruction overlay window"
```

---

### Task 6: Image Viewer With Zoom And Drag Pan

**Files:**
- Create: `app/image_viewer.py`

**Interfaces:**
- Consumes: Pillow `Image`, `ImageTk`, and Tkinter parent frame.
- Produces:
  - `RouteImageViewer(parent, image_loader, message_callback)`.
  - `show_image(path: Path) -> None`.
  - `show_message(message: str) -> None`.
  - `reset_zoom() -> None`.
  - `is_zooming: bool` property.

- [ ] **Step 1: Create image viewer implementation**

Create `app/image_viewer.py`:

```python
from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import ttk
from typing import Any


class RouteImageViewer:
    def __init__(self, parent: ttk.Frame, image_module: Any, image_tk_module: Any) -> None:
        self.parent = parent
        self.image_module = image_module
        self.image_tk_module = image_tk_module
        self.label = ttk.Label(parent, text="该地图暂无图片", anchor="center")
        self.label.grid(row=0, column=0, sticky="nsew")
        self._source_image = None
        self._photo_image = None
        self._zoom = 1.0
        self._pan_x = 0
        self._pan_y = 0
        self._zooming = False
        self._drag_start: tuple[int, int] | None = None

        self.label.bind("<Double-Button-1>", self._enter_zoom)
        self.label.bind("<MouseWheel>", self._on_mouse_wheel)
        self.label.bind("<ButtonPress-1>", self._start_pan)
        self.label.bind("<B1-Motion>", self._pan)
        self.parent.bind("<Button-1>", self._maybe_exit_zoom)

    @property
    def photo_image(self):
        return self._photo_image

    @property
    def is_zooming(self) -> bool:
        return self._zooming

    def show_image(self, image_path: Path) -> None:
        self.reset_zoom()
        with self.image_module.open(image_path) as image:
            self._source_image = image.copy()
        self._render()

    def show_message(self, message: str) -> None:
        self._source_image = None
        self._photo_image = None
        self.label.config(image="", text=message)

    def reset_zoom(self) -> None:
        self._zoom = 1.0
        self._pan_x = 0
        self._pan_y = 0
        self._zooming = False
        self._drag_start = None

    def _enter_zoom(self, _event: tk.Event) -> None:
        if self._source_image is None:
            return
        self._zooming = True
        self.label.focus_set()

    def _on_mouse_wheel(self, event: tk.Event) -> None:
        if not self._zooming or self._source_image is None:
            return
        direction = 1 if event.delta > 0 else -1
        factor = 1.12 if direction > 0 else 1 / 1.12
        self._zoom = min(4.0, max(0.5, self._zoom * factor))
        self._bound_pan()
        self._render()

    def _start_pan(self, event: tk.Event) -> None:
        if not self._zooming or self._source_image is None:
            return
        self._drag_start = (event.x, event.y)

    def _pan(self, event: tk.Event) -> None:
        if not self._zooming or self._source_image is None or self._drag_start is None:
            return
        start_x, start_y = self._drag_start
        self._pan_x += event.x - start_x
        self._pan_y += event.y - start_y
        self._drag_start = (event.x, event.y)
        self._bound_pan()
        self._render()

    def _maybe_exit_zoom(self, event: tk.Event) -> None:
        if event.widget is not self.label and self._zooming:
            self.reset_zoom()
            self._render()

    def _render(self) -> None:
        if self._source_image is None:
            self.show_message("该地图暂无图片")
            return
        available_width = max(100, self.parent.winfo_width() or 920)
        available_height = max(100, self.parent.winfo_height() or 420)
        base = self._source_image.copy()
        base.thumbnail((available_width, available_height))
        if self._zooming:
            width = max(1, int(base.width * self._zoom))
            height = max(1, int(base.height * self._zoom))
            base = base.resize((width, height))
            canvas = self.image_module.new("RGBA", (available_width, available_height), (0, 0, 0, 0))
            x = (available_width - width) // 2 + self._pan_x
            y = (available_height - height) // 2 + self._pan_y
            canvas.alpha_composite(base.convert("RGBA"), (x, y))
            base = canvas
        self._photo_image = self.image_tk_module.PhotoImage(base)
        self.label.config(image=self._photo_image, text="")

    def _bound_pan(self) -> None:
        if self._source_image is None:
            return
        available_width = max(100, self.parent.winfo_width() or 920)
        available_height = max(100, self.parent.winfo_height() or 420)
        base_width, base_height = self._source_image.size
        scale = min(available_width / base_width, available_height / base_height, 1.0) * self._zoom
        scaled_width = int(base_width * scale)
        scaled_height = int(base_height * scale)
        max_x = max(0, (scaled_width - available_width) // 2)
        max_y = max(0, (scaled_height - available_height) // 2)
        self._pan_x = min(max_x, max(-max_x, self._pan_x))
        self._pan_y = min(max_y, max(-max_y, self._pan_y))
```

- [ ] **Step 2: Run import smoke test**

Run: `python -m unittest tests.test_core -v`

Expected: PASS.

- [ ] **Step 3: Commit**

```bash
git add app/image_viewer.py
git commit -m "Add zoomable route image viewer"
```

---

### Task 7: Integrate Toolbox, Overlay, Hotkeys, Route Reload, And Image Viewer

**Files:**
- Modify: `app/ui.py`

**Interfaces:**
- Consumes all modules from Tasks 1-6.
- Produces user-facing controls and unified navigation methods.

- [ ] **Step 1: Update imports and initialization**

Add imports in `app/ui.py`:

```python
from app.global_hotkeys import GlobalHotkeyController
from app.image_viewer import RouteImageViewer
from app.overlay import OverlayWindow
from app.toolbox import ToolboxSettings
```

Add these fields near the end of `__init__`, before `_build_widgets()`:

```python
        self.toolbox_settings = ToolboxSettings()
        self.overlay_var = tk.BooleanVar(value=self.toolbox_settings.overlay_enabled)
        self.rapid_press_var = tk.BooleanVar(value=self.toolbox_settings.rapid_press_enabled)
        self.next_hotkey_var = tk.StringVar(value=self.toolbox_settings.next_hotkey)
        self.rapid_press_key_var = tk.StringVar(value=self.toolbox_settings.rapid_press_key)
        self.rapid_press_count_var = tk.IntVar(value=self.toolbox_settings.rapid_press_count)
        self.hotkey_status_var = tk.StringVar(value="全局热键未启用。")
        self.overlay: OverlayWindow | None = None
        self.hotkeys: GlobalHotkeyController | None = None
        self.image_viewer: RouteImageViewer | None = None
        self.in_battle_mode = False
```

- [ ] **Step 2: Replace image label setup**

In `_build_widgets`, replace:

```python
        self.image_label = ttk.Label(self.image_frame, text="该地图暂无图片", anchor="center")
        self.image_label.grid(row=0, column=0, sticky="nsew")
```

with:

```python
        self.image_viewer = RouteImageViewer(self.image_frame, Image, ImageTk) if Image is not None and ImageTk is not None else None
        self.image_label = self.image_viewer.label if self.image_viewer is not None else ttk.Label(
            self.image_frame,
            text="该地图暂无图片",
            anchor="center",
        )
        if self.image_viewer is None:
            self.image_label.grid(row=0, column=0, sticky="nsew")
```

- [ ] **Step 3: Replace bottom reserved controls with toolbox**

Replace the current `bottom` widget construction with:

```python
        bottom = ttk.Frame(self.root, padding=(10, 0, 10, 10))
        bottom.grid(row=4, column=0, sticky="ew")
        bottom.columnconfigure(8, weight=1)
        ttk.Button(bottom, text="上一步", command=self.previous_step).grid(row=0, column=0, padx=(0, 8))
        ttk.Button(bottom, text="下一步", command=self.next_step).grid(row=0, column=1, padx=(0, 12))
        ttk.Checkbutton(bottom, text="显示悬浮窗", variable=self.overlay_var, command=self._toggle_overlay).grid(row=0, column=2, padx=(0, 8))
        ttk.Button(bottom, text="进入战斗模式", command=self.enter_battle_mode).grid(row=0, column=3, padx=(0, 8))
        ttk.Button(bottom, text="重置悬浮窗位置", command=self.reset_overlay_position).grid(row=0, column=4, padx=(0, 8))
        ttk.Button(bottom, text="刷新当前路线", command=self.reload_current_route).grid(row=0, column=5, padx=(0, 8))

        hotkey_row = ttk.Frame(self.root, padding=(10, 0, 10, 8))
        hotkey_row.grid(row=5, column=0, sticky="ew")
        ttk.Label(hotkey_row, text="下一步热键").grid(row=0, column=0, padx=(0, 4))
        ttk.Entry(hotkey_row, textvariable=self.next_hotkey_var, width=8).grid(row=0, column=1, padx=(0, 10))
        ttk.Checkbutton(hotkey_row, text="启用连按", variable=self.rapid_press_var).grid(row=0, column=2, padx=(0, 8))
        ttk.Label(hotkey_row, text="连按键").grid(row=0, column=3, padx=(0, 4))
        ttk.Entry(hotkey_row, textvariable=self.rapid_press_key_var, width=8).grid(row=0, column=4, padx=(0, 10))
        ttk.Label(hotkey_row, text="连按次数").grid(row=0, column=5, padx=(0, 4))
        ttk.Spinbox(hotkey_row, from_=2, to=20, textvariable=self.rapid_press_count_var, width=5).grid(row=0, column=6, padx=(0, 10))
        ttk.Button(hotkey_row, text="应用热键", command=self.apply_hotkeys).grid(row=0, column=7, padx=(0, 10))
        ttk.Label(hotkey_row, textvariable=self.hotkey_status_var).grid(row=0, column=8, sticky="w")
```

- [ ] **Step 4: Add unified navigation and overlay sync methods**

Add these methods to `RouteHintApp`:

```python
    def previous_step(self) -> None:
        self.route_state.previous_step()
        self._render_route()

    def next_step(self) -> None:
        self.route_state.next_step()
        self._render_route()

    def _current_instruction(self) -> str:
        step = self.route_state.current_step()
        if step is None or self.loaded_route is None or self.loaded_route.status != "loaded":
            return ""
        return str(step.get("instruction", ""))

    def _sync_overlay(self) -> None:
        if self.overlay is not None:
            self.overlay.set_instruction(self._current_instruction())
```

Then remove the earlier duplicate `previous_step` and `next_step` definitions if they still exist.

- [ ] **Step 5: Update route rendering to sync overlay**

At the end of the successful route branch in `_render_route`, after progress text is set, add:

```python
        self._sync_overlay()
```

At the end of `_set_route_message`, add:

```python
        self._sync_overlay()
```

- [ ] **Step 6: Add toolbox settings and hotkey methods**

Add these methods:

```python
    def _settings_from_ui(self) -> ToolboxSettings:
        return ToolboxSettings(
            overlay_enabled=self.overlay_var.get(),
            next_hotkey=self.next_hotkey_var.get(),
            rapid_press_enabled=self.rapid_press_var.get(),
            rapid_press_key=self.rapid_press_key_var.get(),
            rapid_press_count=self.rapid_press_count_var.get(),
        ).normalized()

    def _ensure_overlay(self) -> OverlayWindow:
        if self.overlay is None:
            self.overlay = OverlayWindow(
                self.root,
                self._settings_from_ui(),
                self.previous_step,
                self.next_step,
                self.exit_battle_mode,
            )
            self.overlay.set_instruction(self._current_instruction())
        return self.overlay

    def _toggle_overlay(self) -> None:
        overlay = self._ensure_overlay()
        if self.overlay_var.get():
            overlay.show()
        else:
            overlay.hide()

    def reset_overlay_position(self) -> None:
        self._ensure_overlay().reset_position()

    def apply_hotkeys(self) -> None:
        settings = self._settings_from_ui()
        if self.hotkeys is not None:
            self.hotkeys.stop()
        self.hotkeys = GlobalHotkeyController(
            settings=settings,
            scheduler=lambda callback: self.root.after(0, callback),
            on_next_step=self.next_step,
        )
        ok, message = self.hotkeys.start()
        self.hotkey_status_var.set(message)
```

- [ ] **Step 7: Add battle mode methods**

Add these methods:

```python
    def enter_battle_mode(self) -> None:
        self.in_battle_mode = True
        self.overlay_var.set(True)
        overlay = self._ensure_overlay()
        overlay.set_battle_mode(True)
        overlay.show()
        self.apply_hotkeys()
        self.root.withdraw()

    def exit_battle_mode(self) -> None:
        self.in_battle_mode = False
        if self.overlay is not None:
            self.overlay.set_battle_mode(False)
        if self.hotkeys is not None:
            self.hotkeys.stop()
            self.hotkey_status_var.set("全局热键未启用。")
        self.root.deiconify()
        self.root.lift()
```

- [ ] **Step 8: Add route reload**

Add this method:

```python
    def reload_current_route(self) -> None:
        if self.selected_map is None:
            return
        self.loaded_route = load_route(self.routes_dir, self.selected_map.map_id, self.selected_map.route_text_path)
        self.route_state.set_steps(self.loaded_route.steps if self.loaded_route.status == "loaded" else [], preserve_index=True)
        self._render_route()
```

- [ ] **Step 9: Update image rendering to use `RouteImageViewer`**

Replace `_render_image` with:

```python
    def _render_image(self) -> None:
        if not self.show_image_var.get():
            return
        if self.selected_map is None:
            self._show_image_message("该地图暂无图片")
            return

        image_path = self.project_root / self.selected_map.image_path
        if not image_path.exists():
            self._show_image_message("地图图片未找到")
            return

        if Image is None or ImageTk is None or self.image_viewer is None:
            self._show_image_message("需要安装 Pillow 后才能显示图片：pip install -r requirements.txt")
            return

        try:
            self.image_viewer.show_image(image_path)
            self._photo_image = self.image_viewer.photo_image
        except Exception:
            self._show_image_message("地图图片无法读取")
```

Replace `_show_image_message` with:

```python
    def _show_image_message(self, message: str) -> None:
        self._photo_image = None
        if self.image_viewer is not None:
            self.image_viewer.show_message(message)
        else:
            self.image_label.config(image="", text=message)
```

- [ ] **Step 10: Add close cleanup**

In `__init__`, after window setup, add:

```python
        self.root.protocol("WM_DELETE_WINDOW", self.close)
```

Add:

```python
    def close(self) -> None:
        if self.hotkeys is not None:
            self.hotkeys.stop()
        if self.overlay is not None:
            self.overlay.destroy()
        self.root.destroy()
```

- [ ] **Step 11: Run tests and smoke import**

Run: `python -m unittest discover -s tests -v`

Expected: PASS for all tests.

Run: `python -m py_compile app/ui.py app/overlay.py app/image_viewer.py app/global_hotkeys.py app/toolbox.py app/hotkey_logic.py`

Expected: no output and exit code 0.

- [ ] **Step 12: Commit**

```bash
git add app/ui.py
git commit -m "Integrate toolbox overlay controls"
```

---

### Task 8: README Update And Manual Verification

**Files:**
- Modify: `README.md`

**Interfaces:**
- Consumes: Completed UI behavior from Tasks 1-7.
- Produces: User-facing documentation and manual test evidence.

- [ ] **Step 1: Update README usage notes**

Add this section after the current image display dependency note:

```markdown
## 工具箱和战斗模式

主窗口底部提供工具箱：

- `显示悬浮窗`：打开只显示当前 `instruction` 的置顶提示窗。
- `进入战斗模式`：隐藏主窗口、显示悬浮窗并启用全局热键。
- `重置悬浮窗位置`：把悬浮窗移回默认位置。
- `刷新当前路线`：重新读取当前地图的 JSON，方便修改测试中的提示词。
- `下一步热键`：配置全局下一步热键。
- `启用连按`、`连按键`、`连按次数`：配置连续快速按键触发下一步。

全局热键使用 `keyboard` 依赖。部分 Windows 环境可能需要以管理员身份运行，
否则程序会继续可用，但工具箱会提示全局热键不可用。

悬浮窗显示当前路线步骤的 `instruction`，下方有左右箭头用于上一步和下一步。
鼠标移到箭头点击范围时，边框会变为黄色。

图片区域支持双击进入缩放模式。进入后，滚轮缩放地图，按住图片拖动可以平移
放大后的地图，点击图片之外退出缩放模式。
```

- [ ] **Step 2: Run automated verification**

Run: `python -m unittest discover -s tests -v`

Expected: PASS for all tests.

Run: `python -m py_compile main.py app/*.py`

Expected: no output and exit code 0.

- [ ] **Step 3: Run local UI manual verification**

Run: `python main.py`

Verify:

- Selecting a map still loads its route and image.
- Main window previous and next buttons still work.
- `刷新当前路线` reloads edited JSON text without restarting.
- `显示悬浮窗` opens a topmost instruction overlay.
- Overlay left and right arrows navigate route steps.
- Overlay arrows show a yellow hover border.
- `进入战斗模式` hides the main window and shows the overlay.
- Overlay exit control restores the main window.
- Applying a global hotkey shows a success or permission message.
- Rapid-press settings accept any key name supported by the `keyboard` package.
- Double-clicking the image enters zoom mode.
- Mouse wheel zooms the image.
- Dragging while zoomed pans the image.
- Clicking outside the image exits zoom mode.

- [ ] **Step 4: Commit docs**

```bash
git add README.md
git commit -m "Document toolbox overlay usage"
```

---

## Self-Review

Spec coverage:

- Toolbox controls are covered by Tasks 2, 4, 7, and 8.
- Overlay instruction, arrows, hover border, and battle exit are covered by Task 5 and integrated in Task 7.
- Configurable global next-step hotkey is covered by Tasks 2, 4, and 7.
- Configurable rapid-press key and count are covered by Tasks 2, 3, 4, and 7.
- 300 ms keyboard cooldown is covered by Task 3 and used by Task 4.
- Battle mode is covered by Task 7.
- Route JSON reload for experimental `instruction` text is covered by Tasks 1 and 7.
- Image zoom and drag pan are covered by Task 6 and integrated in Task 7.
- README and manual verification are covered by Task 8.
- GitHub asset guidance remains in the design spec; implementation tasks avoid staging imported assets.

Completeness scan:

- This plan contains no empty marker words or unspecified implementation steps.
- Each code-producing task includes concrete code blocks and verification commands.

Type consistency:

- `ToolboxSettings.normalized()` returns `ToolboxSettings` and is used consistently by hotkey and overlay modules.
- `GlobalHotkeyController.start()` returns `tuple[bool, str]` and is consumed by `RouteHintApp.apply_hotkeys`.
- `OverlayWindow` methods used by `RouteHintApp` match the names defined in Task 5.
- `RouteImageViewer.photo_image` is used by `RouteHintApp._render_image` to retain a Tk image reference.
