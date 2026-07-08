from __future__ import annotations

import tkinter as tk
from collections.abc import Callable

from app.toolbox import ToolboxSettings


TRANSPARENT_COLOR = "#010203"
ARROW_HITBOX_COLOR = "#111111"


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
        self._context_menu: tk.Menu | None = None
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
        self._context_menu = None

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
            self._refresh_context_menu()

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
        container.bind("<Button-3>", self._show_context_menu)

        label = tk.Label(
            container,
            textvariable=self.instruction_var,
            bg=TRANSPARENT_COLOR,
            fg=self.settings.overlay_text_color,
            font=("Microsoft YaHei UI", self.settings.overlay_font_size, "bold"),
            wraplength=520,
            justify="center",
        )
        label.grid(row=0, column=0, columnspan=2, pady=(0, 6))
        label.bind("<ButtonPress-1>", self._start_drag)
        label.bind("<B1-Motion>", self._drag_window)
        label.bind("<Button-3>", self._show_context_menu)

        previous_arrow = self._make_arrow(container, "←", self.on_previous)
        previous_arrow.grid(row=1, column=0, padx=10)
        next_arrow = self._make_arrow(container, "→", self.on_next)
        next_arrow.grid(row=1, column=1, padx=10)

        self._context_menu = tk.Menu(self.window, tearoff=False)
        self._refresh_context_menu()

    def _make_arrow(self, parent: tk.Frame, text: str, command: Callable[[], None]) -> tk.Frame:
        hitbox = tk.Frame(
            parent,
            bg=ARROW_HITBOX_COLOR,
            highlightthickness=0,
            highlightbackground=self.settings.overlay_hover_border_color,
            cursor="hand2",
        )
        label = tk.Label(
            hitbox,
            text=text,
            bg=ARROW_HITBOX_COLOR,
            fg=self.settings.overlay_text_color,
            borderwidth=0,
            relief="flat",
            font=("Microsoft YaHei UI", 18, "bold"),
            padx=12,
            pady=2,
            cursor="hand2",
        )
        label.grid(row=0, column=0, sticky="nsew")

        def on_enter(_event: tk.Event) -> None:
            hitbox.config(highlightthickness=2)

        def on_leave(_event: tk.Event) -> None:
            hitbox.config(highlightthickness=0)

        def on_click(_event: tk.Event) -> str:
            command()
            return "break"

        for widget in (hitbox, label):
            widget.bind("<Button-1>", on_click)
            widget.bind("<Button-3>", self._show_context_menu)
            widget.bind("<Enter>", on_enter)
            widget.bind("<Leave>", on_leave)
        return hitbox

    def _refresh_context_menu(self) -> None:
        if self._context_menu is None:
            return
        self._context_menu.delete(0, "end")
        if self._battle_mode:
            self._context_menu.add_command(label="退出战斗模式", command=self.on_exit_battle)

    def _show_context_menu(self, event: tk.Event) -> str | None:
        if not self._battle_mode or self._context_menu is None:
            return None
        if self._context_menu.index("end") is None:
            return None
        self._context_menu.tk_popup(event.x_root, event.y_root)
        self._context_menu.grab_release()
        return "break"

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
