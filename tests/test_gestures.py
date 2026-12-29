import tempfile
import unittest
from pathlib import Path

from catcursor.model import Chase, Gestures, MagicEffect, Settings

SCREEN = (0, 0, 1920, 1080)


class GestureTests(unittest.TestCase):
    def test_double_click_uses_time_and_distance_then_resets_pair(self):
        g = Gestures(.4, (3, 3))
        self.assertEqual(g.press(1., (100, 100)), "swipe")
        self.assertEqual(g.press(1.2, (102, 98)), "grab")
        self.assertEqual(g.press(1.3, (102, 98)), "swipe")
        self.assertEqual(g.press(2., (102, 98)), "swipe")
        self.assertEqual(g.press(2.1, (112, 98)), "swipe")
        g.reset()
        self.assertEqual(g.press(2.2, (112, 98)), "swipe")

    def test_grab_lifts_and_curl_keeps_twelve_frames(self):
        c = Chase()
        first = c.step(1., (800, 400), SCREEN, 80, 850)
        c.react(2., "grab")
        p = c.step(2.35, (800, 400), SCREEN, 80, 850)
        self.assertEqual(p.state, "grab")
        self.assertLess(p.y, first.y)
        self.assertTrue(p.moving)
        c.react(3., "curl")
        frames = [c.step(3.+i*.095, (800, 400), SCREEN, 80, 850) for i in range(12)]
        self.assertTrue(all(p.state == "curl" for p in frames))
        self.assertGreater(len(set(p.phase for p in frames)), 9)
        self.assertNotEqual(c.step(4.3, (800, 400), SCREEN, 80, 850).state, "curl")

    def test_loaf_sleep_drool_and_wake(self):
        c = Chase()
        c.step(1., (800, 400), SCREEN, 80, 850)
        for at, state in ((4.5, "loaf"), (7.2, "sleep"), (10.1, "drool"), (12., "sleep")):
            self.assertEqual(c.step(at, (800, 400), SCREEN, 80, 850).state, state)
        self.assertEqual(c.step(12.1, (820, 400), SCREEN, 80, 850).state, "run")

    def test_magic_is_bounded_and_expires_on_scaled_second_display(self):
        fx = MagicEffect()
        bounds = (-1280, -100, 0, 924)
        fx.press(1., (-1279, -99), bounds, 1.5, -120)
        for now in (1., 1.4, 2.2):
            x, y, size, phase, alpha = fx.frame(now)
            self.assertTrue(-1280 <= x <= -size)
            self.assertTrue(-100 <= y <= 924-size)
            self.assertTrue(0 <= phase < 24)
            self.assertTrue(0 < alpha <= 255)
        self.assertIsNone(fx.frame(2.4))
        fx.press(3., (0, 0), (0, 0, 100, 80), 3)
        self.assertEqual(fx.frame(3.)[2], 80)

    def test_old_preferences_migrate_and_new_pets_persist(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory)/"settings.json"
            path.write_text('{"skin":3,"mode":"cursor","hearts":false}', encoding="utf-8")
            old = Settings.load(path)
            self.assertEqual(old.skin, 3)
            self.assertTrue(old.wheel_fx)
            self.assertFalse(old.hearts)
            new = Settings(skin=23, wheel_fx=False)
            new.save(path)
            self.assertEqual(Settings.load(path), new)
            path.write_text('{"skin":24,"wheel_fx":1}', encoding="utf-8")
            self.assertEqual(Settings.load(path), Settings())


if __name__ == "__main__":
    unittest.main()
