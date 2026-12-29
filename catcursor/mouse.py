"""Observe press/wheel notifications without consuming or changing user input."""
from collections import deque
import ctypes as ct
from ctypes import wintypes as wt
from dataclasses import dataclass
import threading
import time

from . import native as win

HOOKPROC = ct.WINFUNCTYPE(win.LPARAM, ct.c_int, win.WPARAM, win.LPARAM)


class MouseInfo(ct.Structure):
    _fields_ = [("point", win.POINT), ("data", win.DWORD), ("flags", win.DWORD),
                ("time", win.DWORD), ("extra", win.WPARAM)]


set_hook = win.bind(win.user, "SetWindowsHookExW", win.HANDLE,
                    ct.c_int, HOOKPROC, win.HANDLE, win.DWORD)
next_hook = win.bind(win.user, "CallNextHookEx", win.LPARAM,
                     win.HANDLE, ct.c_int, win.WPARAM, win.LPARAM)
unhook = win.bind(win.user, "UnhookWindowsHookEx", win.BOOL, win.HANDLE)
get_message = win.bind(win.user, "GetMessageW", ct.c_int, ct.POINTER(wt.MSG),
                       win.HANDLE, win.UINT, win.UINT)
peek_message = win.bind(win.user, "PeekMessageW", win.BOOL, ct.POINTER(wt.MSG),
                        win.HANDLE, win.UINT, win.UINT, win.UINT)
post_thread = win.bind(win.user, "PostThreadMessageW", win.BOOL,
                       win.DWORD, win.UINT, win.WPARAM, win.LPARAM)
thread_id = win.bind(win.kernel, "GetCurrentThreadId", win.DWORD)
double_time = win.bind(win.user, "GetDoubleClickTime", win.UINT)


@dataclass(frozen=True)
class MouseEvent:
    kind: str
    now: float
    point: tuple
    delta: int = 0


class MouseEvents:
    def __init__(self):
        self.events = deque(maxlen=128)
        self.hook = self.thread = self.identifier = None
        self.error = None
        self.ready = threading.Event()
        self.closing = False
        self.primary_message = 0x204 if win.metric(23) else 0x201
        self.callback = HOOKPROC(self._dispatch)

    @property
    def available(self):
        return bool(self.hook and self.thread and self.thread.is_alive())

    def start(self):
        self.thread = threading.Thread(target=self._run, name="CatCursor.Mouse", daemon=True)
        self.thread.start()
        if not self.ready.wait(2):
            self.error = "鼠标事件监听启动超时"
            self.close()
        return self.available

    def _run(self):
        try:
            self.identifier = thread_id()
            message = wt.MSG()
            peek_message(ct.byref(message), None, 0, 0, 0)
            self.hook = win.check(set_hook(14, self.callback, win.MODULE, 0))
            self.ready.set()
            while not self.closing:
                result = get_message(ct.byref(message), None, 0, 0)
                if result <= 0:
                    if result < 0:
                        self.error = "鼠标事件消息循环已停止"
                    break
        except OSError as exc:
            self.error = str(exc)
        finally:
            if self.hook:
                unhook(self.hook)
                self.hook = None
            self.ready.set()

    def _dispatch(self, code, message, address):
        # Keep the hook short: artwork is generated later in Tk's main thread.
        try:
            if code >= 0 and not self.closing and message in (self.primary_message, 0x20A, 0x20E):
                info = ct.cast(address, ct.POINTER(MouseInfo)).contents
                point = (info.point.x, info.point.y)
                delta = ct.c_short(info.data >> 16).value if message != self.primary_message else 0
                self.events.append(MouseEvent("press" if message == self.primary_message else "wheel",
                                              time.perf_counter(), point, delta))
        finally:
            return next_hook(self.hook, code, message, address)

    def drain(self):
        result = []
        while self.events:
            try:
                result.append(self.events.popleft())
            except IndexError:
                break
        return result

    def close(self):
        self.closing = True
        if self.identifier:
            post_thread(self.identifier, 0x12, 0, 0)
        if self.thread and self.thread is not threading.current_thread():
            self.thread.join(timeout=1)
        self.events.clear()
