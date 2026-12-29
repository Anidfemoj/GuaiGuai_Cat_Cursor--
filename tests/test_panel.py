import sys
import unittest
from dataclasses import replace

import tkinter as tk
from catcursor.model import Settings
from catcursor.panel import Panel, WIDTH, HEIGHT


@unittest.skipUnless(sys.platform == "win32", "Windows Tk 界面检查")
class PanelTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.calls = []
        self.panel = Panel(self.root, .8, Settings(), lambda *a: self.calls.append(a),
                           {"show", "pause"}, True)
        self.root.update_idletasks()

    def tearDown(self):
        self.root.destroy()

    def test_twenty_four_pet_choices_fit_and_filter_without_overlap(self):
        choices = [name for name in self.panel.buttons if name.startswith("skin")]
        self.assertEqual(len(choices), 24)
        areas = [self.panel.buttons[name][0] for name in choices]
        for i, (x, y, w, h) in enumerate(areas):
            self.assertTrue(0 <= x < x+w <= WIDTH)
            self.assertTrue(0 <= y < y+h <= HEIGHT)
            for x2, y2, w2, h2 in areas[i+1:]:
                self.assertFalse(x < x2+w2 and x+w > x2 and y < y2+h2 and y+h > y2)
        self.panel._set_filter("dog")
        self.assertEqual(len([n for n in self.panel.buttons if n.startswith("skin")]), 6)
        self.panel.buttons["skin19"][1]()
        self.assertEqual(self.calls[-1], ("skin", 19))
        self.panel._set_filter("cat")
        self.assertEqual(len([n for n in self.panel.buttons if n.startswith("skin")]), 18)

    def test_cursor_settings_demo_and_keyboard_controls(self):
        self.panel.update_state(replace(Settings(), mode="cursor", skin=19), False, False)
        self.assertIn("styleface", self.panel.buttons)
        self.assertNotIn("speed0", self.panel.buttons)
        for name in ("demoswipe", "demograb", "democurl", "demodrool"):
            self.panel.buttons[name][1]()
            self.panel.animate(self.panel.touched+.05)
        self.panel._travel(1)
        self.assertIsNotNone(self.panel.focused)
        self.panel.update_state(Settings(), True, True)
        self.panel.demo("grab")
        self.assertIsNone(self.panel.preview.action)


if __name__ == "__main__":
    unittest.main()
