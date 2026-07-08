import json
import tempfile
import tkinter as tk
import unittest
from pathlib import Path
from unittest.mock import patch

from app import ui


class FakeOverlay:
    instances = []

    def __init__(self, master, settings, on_previous, on_next, on_exit_battle):
        self.master = master
        self.settings = settings
        self.on_previous = on_previous
        self.on_next = on_next
        self.on_exit_battle = on_exit_battle
        self.instructions = []
        self.battle_modes = []
        self.shown = 0
        self.hidden = 0
        self.destroyed = False
        self.reset_count = 0
        FakeOverlay.instances.append(self)

    def set_instruction(self, text):
        self.instructions.append(text)

    def show(self):
        self.shown += 1

    def hide(self):
        self.hidden += 1

    def set_battle_mode(self, active):
        self.battle_modes.append(active)

    def reset_position(self):
        self.reset_count += 1

    def destroy(self):
        self.destroyed = True


class FakeHotkeys:
    instances = []

    def __init__(self, settings, scheduler, on_next_step):
        self.settings = settings
        self.scheduler = scheduler
        self.on_next_step = on_next_step
        self.started = False
        self.stopped = False
        FakeHotkeys.instances.append(self)

    def start(self):
        self.started = True
        return True, "started"

    def stop(self):
        self.stopped = True


class RouteHintAppIntegrationTests(unittest.TestCase):
    def setUp(self):
        FakeOverlay.instances = []
        FakeHotkeys.instances = []

    def test_toolbox_overlay_hotkeys_and_reload_are_wired(self):
        with tempfile.TemporaryDirectory() as tmp:
            project_root = Path(tmp)
            map_folder = project_root / "map_images" / "zone"
            routes_dir = project_root / "routes"
            map_folder.mkdir(parents=True)
            routes_dir.mkdir()
            (map_folder / "path.png").write_bytes(b"not a real image")
            self._write_route(routes_dir / "zone__path.json", ["first", "second", "third"])

            with (
                patch.object(ui, "OverlayWindow", FakeOverlay, create=True),
                patch.object(ui, "GlobalHotkeyController", FakeHotkeys, create=True),
                patch.object(ui, "Image", None),
                patch.object(ui, "ImageTk", None),
            ):
                app = ui.RouteHintApp(project_root)
                app.root.withdraw()
                try:
                    app.next_step()

                    app.overlay_var.set(True)
                    app._toggle_overlay()

                    overlay = FakeOverlay.instances[-1]
                    self.assertEqual(overlay.instructions[-1], "second")
                    self.assertEqual(overlay.shown, 1)

                    app.next_hotkey_var.set(" F7 ")
                    app.rapid_press_key_var.set(" G ")
                    app.rapid_press_count_var.set(1)
                    app.apply_hotkeys()

                    hotkeys = FakeHotkeys.instances[-1]
                    self.assertTrue(hotkeys.started)
                    self.assertEqual(hotkeys.settings.next_hotkey, "f7")
                    self.assertEqual(hotkeys.settings.rapid_press_key, "g")
                    self.assertEqual(hotkeys.settings.rapid_press_count, 2)
                    self.assertEqual(app.hotkey_status_var.get(), "started")

                    self._write_route(routes_dir / "zone__path.json", ["new first", "new second"])
                    app.reload_current_route()

                    self.assertEqual(app.route_state.current_index, 1)
                    self.assertEqual(app._current_instruction(), "new second")
                    self.assertEqual(overlay.instructions[-1], "new second")

                    app.enter_battle_mode()
                    self.assertTrue(app.in_battle_mode)
                    self.assertEqual(overlay.battle_modes[-1], True)

                    app.exit_battle_mode()
                    self.assertFalse(app.in_battle_mode)
                    self.assertEqual(overlay.battle_modes[-1], False)
                    self.assertTrue(FakeHotkeys.instances[-1].stopped)
                    self.assertEqual(app.hotkey_status_var.get(), "全局热键未启用。")
                finally:
                    app.close()

            self.assertTrue(FakeOverlay.instances[-1].destroyed)

    def _write_route(self, path: Path, instructions: list[str]) -> None:
        path.write_text(
            json.dumps(
                {
                    "map_id": path.stem,
                    "display_name": "zone / path",
                    "steps": [
                        {"title": str(index), "instruction": instruction, "arrival": ""}
                        for index, instruction in enumerate(instructions)
                    ],
                },
                ensure_ascii=False,
            ),
            encoding="utf-8",
        )


if __name__ == "__main__":
    unittest.main()
