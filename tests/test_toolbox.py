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
