import sys
import unittest
from unittest.mock import Mock, patch

if sys.platform == "win32":
    from catcursor import art, cursors, native, mouse
    import ctypes as ct


@unittest.skipUnless(sys.platform == "win32", "仅适用于 Windows 的光标资源测试")
class CursorTests(unittest.TestCase):
    def test_private_icon_and_cursor(self):
        image = art.pointer(1, "face", 36)
        pointer = native.make_icon(image, (0, 0))
        self.assertTrue(native.destroy_cursor(pointer))
        icon = native.make_icon(image)
        self.assertTrue(native.destroy_icon(icon))

    def test_guard_initialization_and_close(self):
        session = cursors.CursorLease()
        try:
            session._begin()
            process = session.helper
            self.assertTrue(session.healthy)
            self.assertTrue(session.backup)
            self.assertIsNone(session.key)
        finally:
            session.close()
        self.assertEqual(process.wait(timeout=3), 0)
        self.assertIsNone(session.backup)

    def test_change_style_keeps_first_backup(self):
        lease = cursors.CursorLease()
        lease.backup = 123
        lease.helper = Mock()
        lease.helper.poll.return_value = None
        with patch.object(native, "make_icon", side_effect=[100, 101]) as create:
            with patch.object(cursors, "_set") as assign, patch.object(cursors, "_restore") as restore:
                lease.apply(None, "paw")
                lease.apply(None, "paw")
                lease.apply(None, "face")
                lease.close()
                lease.close()
                self.assertEqual(create.call_count, 2)
                self.assertEqual(assign.call_count, 2)
                restore.assert_called_once_with(123)

    def test_stopped_guard_rolls_back(self):
        lease = cursors.CursorLease()
        lease.backup, lease.key = 456, "face"
        lease.helper = Mock()
        lease.helper.poll.return_value = 1
        with patch.object(cursors, "_restore") as restore, patch.object(cursors, "_set") as assign:
            with self.assertRaises(OSError):
                lease.apply(None, "paw")
            restore.assert_called_once_with(456)
            assign.assert_not_called()
        self.assertIsNone(lease.key)


@unittest.skipUnless(sys.platform == "win32", "Windows 鼠标事件检查")
class MouseTests(unittest.TestCase):
    def test_hook_start_and_close_releases_thread(self):
        events = mouse.MouseEvents()
        try:
            self.assertTrue(events.start(), events.error)
            self.assertTrue(events.available)
        finally:
            events.close()
        self.assertFalse(events.available)
        self.assertFalse(events.thread.is_alive())

    def test_wheel_press_and_ignored_input_are_forwarded(self):
        events = mouse.MouseEvents()
        info = mouse.MouseInfo(native.POINT(-100, 50), 0xff880000, 0, 0, 0)
        with patch.object(mouse, "next_hook", return_value=17) as forward:
            self.assertEqual(events._dispatch(0, 0x20A, ct.addressof(info)), 17)
            self.assertEqual(events._dispatch(0, events.primary_message, ct.addressof(info)), 17)
            self.assertEqual(events._dispatch(0, 0x200, ct.addressof(info)), 17)
            self.assertEqual(events._dispatch(-1, 0x20A, 0), 17)
            self.assertEqual(forward.call_count, 4)
        captured = events.drain()
        self.assertEqual([e.kind for e in captured], ["wheel", "press"])
        self.assertEqual(captured[0].delta, -120)
        self.assertEqual(captured[0].point, (-100, 50))
        self.assertEqual(events.drain(), [])

    def test_hook_failure_falls_back_without_leaving_thread(self):
        events = mouse.MouseEvents()
        with patch.object(mouse, "set_hook", return_value=0):
            self.assertFalse(events.start())
        events.close()
        self.assertIsNotNone(events.error)
        self.assertFalse(events.thread.is_alive())


if __name__ == "__main__":
    unittest.main()
