import json
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from types import SimpleNamespace

from app.image_viewer import RouteImageViewer
from app.image_indexer import scan_map_images
from app.overlay import ARROW_HITBOX_COLOR, OverlayWindow
from app.route_loader import load_route
from app.route_state import RouteState
from app.toolbox import ToolboxSettings


class ImageIndexerTests(unittest.TestCase):
    def test_single_image_folder_includes_image_stem_in_map_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "map_images"
            folder = root / "┣" / "侧门在下"
            folder.mkdir(parents=True)
            (folder / "左路右路.png").write_bytes(b"not a real image")
            (folder / "route.txt").write_text("draft", encoding="utf-8")

            maps = scan_map_images(root, Path(tmp))

            self.assertEqual(len(maps), 1)
            self.assertEqual(maps[0].map_id, "┣__侧门在下__左路右路")
            self.assertEqual(maps[0].display_name, "┣ / 侧门在下 / 左路右路")
            self.assertEqual(maps[0].image_path, Path("map_images") / "┣" / "侧门在下" / "左路右路.png")
            self.assertEqual(maps[0].route_text_path, Path("map_images") / "┣" / "侧门在下" / "route.txt")

    def test_multi_image_folder_adds_stem_to_map_id(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "map_images"
            folder = root / "┣" / "侧门在下"
            folder.mkdir(parents=True)
            (folder / "a.png").write_bytes(b"")
            (folder / "b.webp").write_bytes(b"")

            maps = scan_map_images(root, Path(tmp))

            self.assertEqual([item.map_id for item in maps], ["┣__侧门在下__a", "┣__侧门在下__b"])
            self.assertEqual([item.display_name for item in maps], ["┣ / 侧门在下 / a", "┣ / 侧门在下 / b"])


class RouteLoaderTests(unittest.TestCase):
    def test_loads_valid_route_json(self):
        with tempfile.TemporaryDirectory() as tmp:
            routes = Path(tmp) / "routes"
            routes.mkdir()
            (routes / "┣__侧门在下.json").write_text(
                json.dumps(
                    {
                        "map_id": "┣__侧门在下",
                        "display_name": "┣ / 侧门在下",
                        "steps": [{"title": "0-1", "instruction": "左转直行", "arrival": "到达1"}],
                    },
                    ensure_ascii=False,
                ),
                encoding="utf-8",
            )

            result = load_route(routes, "┣__侧门在下")

            self.assertEqual(result.status, "loaded")
            self.assertEqual(result.steps[0]["title"], "0-1")

    def test_missing_route_reports_txt_draft_when_available(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = load_route(Path(tmp) / "routes", "missing", Path("map_images/demo/route.txt"))

            self.assertEqual(result.status, "missing")
            self.assertIn("已发现路线草稿 txt", result.message)

    def test_invalid_route_reports_invalid_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            routes = Path(tmp) / "routes"
            routes.mkdir()
            (routes / "bad.json").write_text("{bad json", encoding="utf-8")

            result = load_route(routes, "bad")

            self.assertEqual(result.status, "invalid")
            self.assertIn("路线 JSON 格式错误", result.message)

    def test_non_object_route_reports_invalid_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            routes = Path(tmp) / "routes"
            routes.mkdir()
            (routes / "bad.json").write_text("[]", encoding="utf-8")

            result = load_route(routes, "bad")

            self.assertEqual(result.status, "invalid")
            self.assertIn("路线 JSON 格式错误", result.message)


class RouteStateTests(unittest.TestCase):
    def test_navigation_stays_within_step_bounds_and_resets(self):
        state = RouteState()
        state.set_steps([{"title": "0-1"}, {"title": "1-2"}])

        self.assertEqual(state.current_index, 0)
        self.assertEqual(state.previous_step()["title"], "0-1")
        self.assertEqual(state.next_step()["title"], "1-2")
        self.assertEqual(state.next_step()["title"], "1-2")

        state.set_steps([{"title": "new"}])
        self.assertEqual(state.current_index, 0)
        self.assertEqual(state.current_step()["title"], "new")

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


class RouteImageViewerTests(unittest.TestCase):
    def test_zoomed_label_click_outside_displayed_image_exits_zoom(self):
        label = object()
        viewer = RouteImageViewer.__new__(RouteImageViewer)
        viewer.label = label
        viewer._zooming = True
        viewer._displayed_image_bounds = (10, 10, 90, 90)
        calls = []

        def reset_zoom():
            calls.append("reset")
            viewer._zooming = False

        viewer.reset_zoom = reset_zoom
        viewer._render = lambda: calls.append("render")

        RouteImageViewer._maybe_exit_zoom(
            viewer,
            SimpleNamespace(widget=label, x=5, y=50),
        )

        self.assertFalse(viewer._zooming)
        self.assertEqual(calls, ["reset", "render"])


class OverlayWindowTests(unittest.TestCase):
    def test_arrow_hitbox_matches_hover_box_and_is_clickable(self):
        next_calls = []
        root = tk.Tk()
        root.withdraw()
        overlay = OverlayWindow(
            root,
            ToolboxSettings(),
            on_previous=lambda: None,
            on_next=lambda: next_calls.append("next"),
            on_exit_battle=lambda: None,
        )
        try:
            overlay.show()
            root.update()
            next_hitbox = self._arrow_hitbox(overlay.window, "→")

            self.assertEqual(next_hitbox.cget("bg"), ARROW_HITBOX_COLOR)
            next_hitbox.event_generate("<Enter>")
            root.update()

            self.assertEqual(int(next_hitbox.cget("highlightthickness")), 2)
            self.assertEqual(next_hitbox.cget("highlightbackground"), "yellow")

            next_hitbox.event_generate("<Button-1>")
            root.update()

            self.assertEqual(next_calls, ["next"])
        finally:
            overlay.destroy()
            root.destroy()

    def test_battle_mode_uses_context_exit_without_visible_exit_button(self):
        exit_calls = []
        root = tk.Tk()
        root.withdraw()
        overlay = OverlayWindow(
            root,
            ToolboxSettings(),
            on_previous=lambda: None,
            on_next=lambda: None,
            on_exit_battle=lambda: exit_calls.append("exit"),
        )
        try:
            overlay.set_battle_mode(True)
            overlay.show()

            visible_exit_controls = [
                widget
                for widget in self._walk_widgets(overlay.window)
                if self._widget_text(widget) in {"退出", "退出战斗模式"}
            ]

            self.assertEqual(visible_exit_controls, [])
            context_menu = getattr(overlay, "_context_menu", None)
            self.assertIsNotNone(context_menu)
            self.assertEqual(context_menu.entrycget(0, "label"), "退出战斗模式")

            context_menu.invoke(0)

            self.assertEqual(exit_calls, ["exit"])
        finally:
            overlay.destroy()
            root.destroy()

    def _walk_widgets(self, widget):
        if widget is None:
            return
        yield widget
        for child in widget.winfo_children():
            yield from self._walk_widgets(child)

    def _widget_text(self, widget) -> str:
        try:
            return widget.cget("text")
        except tk.TclError:
            return ""

    def _arrow_hitbox(self, widget, arrow_text: str):
        for child in self._walk_widgets(widget):
            if isinstance(child, tk.Frame) and any(
                self._widget_text(grandchild) == arrow_text for grandchild in child.winfo_children()
            ):
                return child
        self.fail(f"Arrow hitbox not found: {arrow_text}")


if __name__ == "__main__":
    unittest.main()
