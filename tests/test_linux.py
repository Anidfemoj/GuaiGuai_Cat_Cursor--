import os
import sys
import unittest
from unittest.mock import Mock, patch

from catcursor import linux_native
from catcursor.drawing import Image


class LinuxLayerTests(unittest.TestCase):
    def test_maps_before_drawing_and_redraws_after_hiding(self):
        backend = Mock()
        backend.display = 1
        layer = object.__new__(linux_native.Layer)
        layer.b, layer.window, layer.gc = backend, 2, 3
        layer.visible, layer.last, layer.size = False, None, None
        backend.malloc.return_value = 100
        backend.create_image.return_value = 101
        image = Image(1, 1, bytes((10, 20, 30, 255)))
        with patch.object(linux_native.ct, "memmove"):
            layer.draw(image, 10, 20)
            calls = [call[0] for call in backend.mock_calls]
            self.assertLess(calls.index("map"), calls.index("put_image"))
            layer.hide()
            layer.draw(image, 10, 20)
        self.assertEqual(backend.put_image.call_count, 2)
        self.assertEqual(backend.destroy_image.call_count, 2)
        layer.close()
        backend.destroy_window.assert_called_once()


@unittest.skipUnless(sys.platform.startswith("linux") and os.environ.get("DISPLAY"), "需要 Linux X11 测试环境")
class X11IntegrationTests(unittest.TestCase):
    def test_argb_overlay_pointer_and_cleanup(self):
        from catcursor import art
        backend = linux_native.X11()
        try:
            self.assertIsNotNone(backend.pointer())
            layer = backend.layer()
            layer.draw(art.cat(19, width=64), 50, 50)
            self.assertTrue(layer.visible)
            layer.hide()
            self.assertFalse(layer.visible)
            self.assertIsInstance(backend.events(), list)
        finally:
            backend.close()
        self.assertIsNone(backend.display)

    def test_application_starts_in_x11_and_wayland_preview(self):
        from catcursor.linux_app import LinuxApplication
        import tempfile
        from pathlib import Path
        for session in ("x11", "wayland"):
            with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {"XDG_SESSION_TYPE": session}):
                app = LinuxApplication()
                app.path = Path(directory)/"settings.json"
                try:
                    app._open()
                    app._tick()
                    app.root.update_idletasks()
                    self.assertNotIn("modecursor", app.panel.buttons)
                    if session == "wayland":
                        self.assertIsNone(app.backend)
                    else:
                        self.assertIsNotNone(app.backend)
                finally:
                    if app.backend:
                        app.backend.close()
                    if app.root:
                        app.root.destroy()


if __name__ == "__main__":
    unittest.main()
