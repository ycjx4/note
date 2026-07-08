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
