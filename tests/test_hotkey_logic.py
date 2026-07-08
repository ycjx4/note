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
