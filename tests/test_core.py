import struct
import tempfile
import unittest
from pathlib import Path

from catcursor import art
from catcursor.drawing import Image
from catcursor.model import CAT_WIDTHS, CURSOR_WIDTHS, SPEEDS, Chase, ClickEffect, Settings, Gestures, MagicEffect

SCREEN = (0, 0, 1920, 1080)
SECOND = (-1280, -100, 0, 924)
ROOT = Path(__file__).resolve().parents[1]


class PreferenceTests(unittest.TestCase):
    def test_first_launch_and_broken_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "options.json"
            self.assertEqual(Settings.load(path), Settings())
            for text in ("{", "[]", "null", "42", '"bad"'):
                path.write_text(text, encoding="utf-8")
                self.assertEqual(Settings.load(path), Settings())

    def test_only_valid_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "options.json"
            text = '{"skin":true,"speed":-2,"hearts":0,"mode":"cursor","style":"none","unknown":1}'
            path.write_text(text, encoding="utf-8")
            self.assertEqual(Settings.load(path), Settings(mode="cursor"))

    def test_round_trip_and_overwrite(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "新建目录" / "settings.json"
            for setting in (Settings("cursor", 3, 0, 2, 2, "face", False), Settings()):
                setting.save(path)
                self.assertEqual(Settings.load(path), setting)
            self.assertEqual(list(path.parent.iterdir()), [path])


class MotionTests(unittest.TestCase):
    def test_four_corners_and_second_monitor(self):
        for screen in (SCREEN, SECOND):
            l, t, r, b = screen
            for width in CAT_WIDTHS:
                for point in ((l, t), (l, b-1), (r-1, t), (r-1, b-1)):
                    p = Chase().step(1, point, screen, width, 850, True)
                    self.assertTrue(l <= p.x <= r-width)
                    self.assertTrue(t <= p.y <= b-round(width*.9))
                    self.assertFalse(p.x <= point[0] < p.x+width)

    def test_transition_between_displays(self):
        chase = Chase()
        chase.step(2., (800, 300), SCREEN, 64, 850)
        p = chase.step(2.02, (-700, 100), SECOND, 64, 850)
        self.assertTrue(-1280 <= p.x < -64)
        self.assertFalse(p.moving)

    def test_chase_direction_changes(self):
        chase = Chase()
        for i in range(481):
            x = 380+(240-abs(i-240))*5
            p = chase.step(1+i/60, (x, 400), SCREEN, 64, 850)
            if 40 <= i <= 240:
                self.assertLess(p.x+64, x)
                self.assertFalse(p.left)
            elif i >= 280:
                self.assertGreater(p.x, x)
                self.assertTrue(p.left)

    def test_sleep_wake_and_click(self):
        c = Chase()
        def step(t, click=False):
            return c.step(t, (805, 400), SCREEN, 64, 850, click)
        first = step(1.)
        self.assertEqual(first.state, "sit")
        self.assertEqual(step(3.2).state, "blink")
        self.assertEqual(step(7.3).state, "sleep")
        self.assertEqual(step(7.4, True).state, "swipe")
        self.assertEqual(step(7.61).y, first.y)
        self.assertEqual(step(8.).y, first.y)
        self.assertEqual(step(8.1).state, "sit")

    def test_speed_and_settling(self):
        times = []
        for speed in SPEEDS:
            c = Chase()
            c.step(0, (460, 500), SCREEN, 64, speed)
            for frame in range(1, 241):
                p = c.step(frame/60, (1500, 500), SCREEN, 64, speed)
                if not p.moving:
                    times.append(frame)
                    break
            self.assertLess(p.x+64, 1500)
        self.assertEqual(len(times), 3)
        self.assertTrue(times[0] > times[1] > times[2])

    def test_no_flip_on_pointer_jitter(self):
        c = Chase()
        directions = set()
        for i in range(90):
            p = c.step(i/60, (900+i%3, 455), SCREEN, 64, 850)
            directions.add(p.left)
        self.assertEqual(len(directions), 1)

    def test_edge_hysteresis(self):
        chase = Chase()
        for i in range(240):
            x = min(i*2, 78) + i%3
            p = chase.step(i/60, (x, 440), SCREEN, 64, 850)
            if i > 80:
                self.assertGreater(p.x, x)
                self.assertTrue(p.left)

    def test_click_fades_even_at_edge(self):
        fx = ClickEffect()
        self.assertIsNone(fx.frame(0))
        fx.press(1, (-1, -100), SECOND, 1.5)
        for t in (1, 1.12, 1.38, 1.57):
            x, y, size, alpha = fx.frame(t)
            self.assertTrue(-1280 <= x <= -size and -100 <= y <= 924-size)
            self.assertTrue(0 < alpha <= 255)
        self.assertIsNone(fx.frame(1.60))


class GraphicTests(unittest.TestCase):
    def test_windows_pixel_order(self):
        pixel = Image(1, 1, bytes((200, 100, 50, 128)))
        self.assertEqual(pixel.win_pixels, bytes((25, 50, 100, 128)))

    def test_frames_and_mirroring(self):
        for skin in (0, 18, 19):
            for pose in ("sit", "blink", "swipe", "grab", "curl", "loaf", "sleep", "drool", "run"):
                for phase in (0, 5, 11):
                    frame = art.cat(skin, pose, phase, False, 40)
                    mirror = art.cat(skin, pose, phase, True, 40)
                    self.assertEqual((frame.w, frame.h), (40, 36))
                    self.assertIn(255, frame.data[3::4])
                    self.assertIn(0, frame.data[3::4])
                    self.assertEqual(frame.data[3::4], b"".join(
                        mirror.data[y*160+3:(y+1)*160:4][::-1] for y in range(36)))

    def test_twenty_new_pets_have_distinct_art(self):
        self.assertEqual(len(art.COATS), 24)
        self.assertEqual(tuple(c.title for c in art.COATS[:4]), ("橘白", "奶牛", "蓝灰", "三花"))
        images = [art.cat(i, width=48).data for i in range(24)]
        self.assertEqual(len(set(images)), 24)
        self.assertIn("哈士奇", [c.title for c in art.COATS])
        self.assertIn("柯基", [c.title for c in art.COATS])

    def test_gestures_and_sleep_are_visually_distinct(self):
        poses = ("sit", "swipe", "grab", "curl", "loaf", "sleep", "drool")
        images = [art.cat(0, pose, 5, width=64).data for pose in poses]
        self.assertEqual(len(set(images)), len(poses))
        self.assertNotEqual(art.magic(0).data, art.magic(8).data)
        self.assertTrue(any(0 < a < 255 for a in art.cat(0, width=80).data[3::4]))

    def test_pointer_shapes(self):
        for size in CURSOR_WIDTHS:
            for skin in range(4):
                paw = art.pointer(skin, "paw", size)
                face = art.pointer(skin, "face", size)
                self.assertNotEqual(paw.data, face.data)
                for image in (paw, face):
                    self.assertEqual((image.w, image.h), (size, size))
                    self.assertGreater(image.data[3], 0)
                    self.assertEqual(image.data[-1], 0)
        with self.assertRaises(ValueError):
            art.pointer(0, "invalid")

    def test_application_icon(self):
        icon = art.app_icon()
        self.assertEqual((ROOT/"assets"/"cat.ico").read_bytes(), icon)
        self.assertEqual(struct.unpack_from("<HHH", icon), (0, 1, 7))
        for i in range(7):
            length, start = struct.unpack_from("<II", icon, 6+i*16+8)
            self.assertTrue(icon[start:start+length].startswith(b"\x89PNG\r\n\x1a\n"))
            self.assertLessEqual(start+length, len(icon))


class SourceTests(unittest.TestCase):
    def test_all_python_files_compile(self):
        paths = list(ROOT.glob("*.py")) + list(ROOT.glob("*.pyw"))
        for folder in ("catcursor", "tests"):
            paths.extend((ROOT / folder).rglob("*.py"))
        for file in paths:
            src = file.read_bytes()
            compile(src, str(file), "exec")


if __name__ == "__main__":
    unittest.main()
