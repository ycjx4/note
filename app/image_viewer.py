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
        self._displayed_image_bounds: tuple[int, int, int, int] | None = None

        self.label.bind("<Double-Button-1>", self._enter_zoom)
        self.label.bind("<MouseWheel>", self._on_mouse_wheel)
        self.label.bind("<ButtonPress-1>", self._on_label_button_press)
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
        self._displayed_image_bounds = None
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

    def _on_label_button_press(self, event: tk.Event) -> None:
        if self._maybe_exit_zoom(event):
            return
        self._start_pan(event)

    def _maybe_exit_zoom(self, event: tk.Event) -> bool:
        if not self._zooming:
            return False
        if event.widget is self.label and self._point_is_in_displayed_image(event.x, event.y):
            return False
        self.reset_zoom()
        self._render()
        return True

    def _render(self) -> None:
        if self._source_image is None:
            self.show_message("该地图暂无图片")
            return
        available_width = max(100, self.parent.winfo_width() or 920)
        available_height = max(100, self.parent.winfo_height() or 420)
        base = self._source_image.copy()
        base.thumbnail((available_width, available_height))
        x = (available_width - base.width) // 2
        y = (available_height - base.height) // 2
        if self._zooming:
            width = max(1, int(base.width * self._zoom))
            height = max(1, int(base.height * self._zoom))
            base = base.resize((width, height))
            canvas = self.image_module.new("RGBA", (available_width, available_height), (0, 0, 0, 0))
            x = (available_width - width) // 2 + self._pan_x
            y = (available_height - height) // 2 + self._pan_y
            self._displayed_image_bounds = self._visible_bounds(x, y, width, height, available_width, available_height)
            self._paste_visible_region(canvas, base.convert("RGBA"), x, y)
            base = canvas
        else:
            self._displayed_image_bounds = self._visible_bounds(
                x,
                y,
                base.width,
                base.height,
                available_width,
                available_height,
            )
        self._photo_image = self.image_tk_module.PhotoImage(base)
        self.label.config(image=self._photo_image, text="")

    def _point_is_in_displayed_image(self, x: int, y: int) -> bool:
        return self._bounds_contain_point(self._displayed_image_bounds, x, y)

    @staticmethod
    def _bounds_contain_point(bounds: tuple[int, int, int, int] | None, x: int, y: int) -> bool:
        if bounds is None:
            return False
        left, top, right, bottom = bounds
        return left <= x < right and top <= y < bottom

    @staticmethod
    def _visible_bounds(
        x: int,
        y: int,
        width: int,
        height: int,
        container_width: int,
        container_height: int,
    ) -> tuple[int, int, int, int] | None:
        left = max(0, x)
        top = max(0, y)
        right = min(container_width, x + width)
        bottom = min(container_height, y + height)
        if right <= left or bottom <= top:
            return None
        return left, top, right, bottom

    def _paste_visible_region(self, canvas: Any, image: Any, x: int, y: int) -> None:
        left = max(0, -x)
        top = max(0, -y)
        right = min(image.width, canvas.width - x)
        bottom = min(image.height, canvas.height - y)
        if right <= left or bottom <= top:
            return
        visible = image.crop((left, top, right, bottom))
        canvas.alpha_composite(visible, (x + left, y + top))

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
