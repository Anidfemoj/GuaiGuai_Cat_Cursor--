import ctypes as ct
import os
from pathlib import Path
import subprocess
import sys

from . import native as win

SYNC = 0x00100000
EVENT_MODIFY = 0x0002
INFINITE = 0xffffffff


def _backup():
    shared = win.check(win.load_cursor(None, win.OCR_NORMAL))
    return win.check(win.copy_icon(shared))


def _set(handle):
    if not win.set_system_cursor(handle, win.OCR_NORMAL):
        error = ct.get_last_error()
        win.destroy_cursor(handle)
        raise ct.WinError(error)


def reload_scheme():
    win.check(win.system_parameters(win.SPI_SETCURSORS, 0, None, 0))


def _restore(backup):
    try:
        _set(backup)
    except OSError:
        reload_scheme()


def _name(pid, token, tag):
    return "Local\\CatCursor.{}.{}.{}".format(pid, token, tag)


def guard(pid, token):
    if pid <= 0 or len(token) != 24 or not all(ch in "0123456789abcdef" for ch in token):
        return 2
    handles, saved = [], None
    try:
        def keep(handle):
            handles.append(win.check(handle))
            return handle

        parent = keep(win.open_process(SYNC, False, pid))
        stop = keep(win.open_event(SYNC, False, _name(pid, token, "stop")))
        ready = keep(win.open_event(EVENT_MODIFY, False, _name(pid, token, "ready")))
        saved = _backup()
        win.check(win.set_event(ready))
        wait_set = (win.HANDLE * 2)(stop, parent)
        result = win.wait_many(2, wait_set, False, INFINITE)
        if result == 1:
            old, saved = saved, None
            _restore(old)
        return 0 if result in (0, 1) else 3
    except OSError:
        return 4
    finally:
        if saved:
            win.destroy_cursor(saved)
        for obj in handles:
            win.close_handle(obj)


def _guard_command():
    if getattr(sys, "frozen", False):
        return [sys.executable]
    exe = Path(sys.executable)
    gui = exe.with_name("pythonw.exe")
    return [str(gui if gui.exists() else exe), str(Path(__file__).resolve().parents[1] / "main.py")]


class CursorLease:
    def __init__(self):
        self.helper = self.stop = self.backup = self.key = None

    @property
    def healthy(self):
        return self.backup is None or (self.helper is not None and self.helper.poll() is None)

    def _begin(self):
        token, pid = os.urandom(12).hex(), os.getpid()
        ready = None
        try:
            self.backup = _backup()
            self.stop = win.check(win.create_event(None, True, False, _name(pid, token, "stop")))
            ready = win.check(win.create_event(None, True, False, _name(pid, token, "ready")))
            self.helper = subprocess.Popen(
                _guard_command() + ["--cursor-guard", str(pid), token],
                creationflags=subprocess.CREATE_NO_WINDOW, close_fds=True)
            process = win.check(win.open_process(SYNC, False, self.helper.pid))
            try:
                flags = win.wait_many(2, (win.HANDLE * 2)(ready, process), False, 5000)
                if flags != 0 or not self.healthy:
                    raise OSError("光标恢复保护没有启动，已保留原来的鼠标箭头。")
            finally:
                win.close_handle(process)
        except BaseException:
            self.close()
            raise
        finally:
            if ready:
                win.close_handle(ready)

    def apply(self, image, key):
        if self.key == key and self.healthy:
            return
        if not self.healthy:
            self.close()
            raise OSError("光标保护进程已结束，已恢复普通箭头。")
        if not self.backup:
            self._begin()
        try:
            handle = win.make_icon(image, hotspot=(0, 0))
            _set(handle)
            self.key = key
        except BaseException:
            self.close()
            raise

    def close(self):
        if self.backup:
            saved, self.backup = self.backup, None
            if self.key is not None:
                _restore(saved)
            else:
                win.destroy_cursor(saved)
        self.key = None
        if self.stop:
            win.set_event(self.stop)
            win.close_handle(self.stop)
            self.stop = None
        if self.helper:
            try:
                self.helper.wait(timeout=.8)
            except subprocess.TimeoutExpired:
                pass
            self.helper = None
