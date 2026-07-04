from __future__ import annotations

import tkinter as tk
from pathlib import Path
from tkinter import ttk

from app.image_indexer import MapImage, scan_map_images
from app.route_loader import RouteResult, load_route
from app.route_state import RouteState

try:
    from PIL import Image, ImageTk
except ImportError:  # pragma: no cover - depends on local environment
    Image = None
    ImageTk = None


class RouteHintApp:
    def __init__(self, project_root: Path) -> None:
        self.project_root = Path(project_root)
        self.map_images_dir = self.project_root / "map_images"
        self.routes_dir = self.project_root / "routes"
        self.route_state = RouteState()
        self.maps: list[MapImage] = []
        self.selected_map: MapImage | None = None
        self.loaded_route: RouteResult | None = None
        self._photo_image = None

        self.root = tk.Tk()
        self.root.title("加页手记路线提示器")
        self.root.geometry("980x760")
        self.root.minsize(760, 560)

        self.map_var = tk.StringVar()
        self.show_image_var = tk.BooleanVar(value=True)

        self._build_widgets()
        self.refresh_maps()

    def run(self) -> None:
        self.root.mainloop()

    def _build_widgets(self) -> None:
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(2, weight=1)

        top = ttk.Frame(self.root, padding=10)
        top.grid(row=0, column=0, sticky="ew")
        top.columnconfigure(1, weight=1)

        ttk.Label(top, text="地图").grid(row=0, column=0, sticky="w", padx=(0, 8))
        self.map_combo = ttk.Combobox(top, textvariable=self.map_var, state="readonly")
        self.map_combo.grid(row=0, column=1, sticky="ew", padx=(0, 8))
        self.map_combo.bind("<<ComboboxSelected>>", self._on_map_selected)
        ttk.Button(top, text="刷新地图列表", command=self.refresh_maps).grid(row=0, column=2, padx=(0, 8))
        ttk.Checkbutton(
            top,
            text="显示地图",
            variable=self.show_image_var,
            command=self._toggle_image_area,
        ).grid(row=0, column=3)

        self.status_label = ttk.Label(self.root, text="", padding=(10, 0))
        self.status_label.grid(row=1, column=0, sticky="ew")

        self.image_frame = ttk.Frame(self.root, padding=(10, 10, 10, 4))
        self.image_frame.grid(row=2, column=0, sticky="nsew")
        self.image_frame.columnconfigure(0, weight=1)
        self.image_frame.rowconfigure(0, weight=1)
        self.image_label = ttk.Label(self.image_frame, text="该地图暂无图片", anchor="center")
        self.image_label.grid(row=0, column=0, sticky="nsew")

        route_frame = ttk.LabelFrame(self.root, text="路线提示", padding=12)
        route_frame.grid(row=3, column=0, sticky="ew", padx=10, pady=8)
        route_frame.columnconfigure(0, weight=1)

        self.step_title_label = ttk.Label(route_frame, text="未选择地图", font=("Microsoft YaHei UI", 18, "bold"))
        self.step_title_label.grid(row=0, column=0, sticky="w")
        self.progress_label = ttk.Label(route_frame, text="0 / 0")
        self.progress_label.grid(row=0, column=1, sticky="e")

        self.instruction_label = ttk.Label(route_frame, text="", wraplength=860, font=("Microsoft YaHei UI", 15))
        self.instruction_label.grid(row=1, column=0, columnspan=2, sticky="ew", pady=(10, 4))
        self.arrival_label = ttk.Label(route_frame, text="", wraplength=860, font=("Microsoft YaHei UI", 13))
        self.arrival_label.grid(row=2, column=0, columnspan=2, sticky="ew")

        bottom = ttk.Frame(self.root, padding=(10, 0, 10, 10))
        bottom.grid(row=4, column=0, sticky="ew")
        bottom.columnconfigure(2, weight=1)
        ttk.Button(bottom, text="上一步", command=self.previous_step).grid(row=0, column=0, padx=(0, 8))
        ttk.Button(bottom, text="下一步", command=self.next_step).grid(row=0, column=1, padx=(0, 16))
        ttk.Label(bottom, text="热键配置：待扩展").grid(row=0, column=2, sticky="w")
        ttk.Label(bottom, text="扩展按钮区：待扩展").grid(row=0, column=3, sticky="e")

    def refresh_maps(self) -> None:
        previous_id = self.selected_map.map_id if self.selected_map else None
        self.maps = scan_map_images(self.map_images_dir, self.project_root)
        self.map_combo["values"] = [item.display_name for item in self.maps]

        if not self.maps:
            self.selected_map = None
            self.route_state.set_steps([])
            self.map_var.set("")
            self._set_route_message("未在 map_images/ 中发现地图图片。")
            self._show_image_message("该地图暂无图片")
            return

        selected_index = 0
        if previous_id is not None:
            for index, item in enumerate(self.maps):
                if item.map_id == previous_id:
                    selected_index = index
                    break

        self.map_combo.current(selected_index)
        self._select_map(self.maps[selected_index])

    def _on_map_selected(self, _event: object | None = None) -> None:
        index = self.map_combo.current()
        if 0 <= index < len(self.maps):
            self._select_map(self.maps[index])

    def _select_map(self, map_image: MapImage) -> None:
        self.selected_map = map_image
        self.loaded_route = load_route(self.routes_dir, map_image.map_id, map_image.route_text_path)
        self.route_state.set_steps(self.loaded_route.steps if self.loaded_route.status == "loaded" else [])
        self.status_label.config(text=f"map_id: {map_image.map_id}")
        self._render_route()
        self._render_image()

    def previous_step(self) -> None:
        self.route_state.previous_step()
        self._render_route()

    def next_step(self) -> None:
        self.route_state.next_step()
        self._render_route()

    def _render_route(self) -> None:
        if self.loaded_route is None:
            self._set_route_message("未选择地图。")
            return

        if self.loaded_route.status != "loaded":
            self._set_route_message(self.loaded_route.message)
            return

        step = self.route_state.current_step()
        if step is None:
            self._set_route_message("该地图尚未配置路线提示。")
            return

        self.step_title_label.config(text=step.get("title", ""))
        self.instruction_label.config(text=step.get("instruction", ""))
        self.arrival_label.config(text=step.get("arrival", ""))
        self.progress_label.config(text=self.route_state.progress_text())

    def _set_route_message(self, message: str) -> None:
        self.step_title_label.config(text=message)
        self.instruction_label.config(text="")
        self.arrival_label.config(text="")
        self.progress_label.config(text="0 / 0")

    def _toggle_image_area(self) -> None:
        if self.show_image_var.get():
            self.image_frame.grid()
            self._render_image()
        else:
            self.image_frame.grid_remove()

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

        if Image is None or ImageTk is None:
            self._show_image_message("需要安装 Pillow 后才能显示图片：pip install -r requirements.txt")
            return

        try:
            with Image.open(image_path) as image:
                image.thumbnail((920, 420))
                self._photo_image = ImageTk.PhotoImage(image.copy())
        except Exception:
            self._show_image_message("地图图片无法读取")
            return

        self.image_label.config(image=self._photo_image, text="")

    def _show_image_message(self, message: str) -> None:
        self._photo_image = None
        self.image_label.config(image="", text=message)


def run_app(project_root: Path) -> None:
    RouteHintApp(project_root).run()
