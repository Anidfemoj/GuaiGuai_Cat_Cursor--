from collections import deque
import ctypes as ct
import time

from . import native as win
from .art import portrait

NAME = "CatCursor.Panel.05b0c420"
WAKE = 0x8021
TRAY = 0x8022
WM_HOTKEY = 0x0312
HOTKEYS = {"show": (11, 0x77), "pause": (12, 0x78)}
ACTIONS = ("show", "follow", "cursor", "pause", "quit")


class Instance:
    def __enter__(self):
        ct.set_last_error(0)
        self.handle = win.check(win.create_mutex(None, False, "Local\\" + NAME))
        self.first = ct.get_last_error() != 183
        return self

    def send(self, action):
        for _ in range(40):
            hwnd = win.find_window(NAME, None)
            if hwnd:
                pid = win.DWORD()
                win.window_process(hwnd, win.ref(pid))
                win.allow_foreground(pid)
                win.check(win.post_message(hwnd, WAKE, ACTIONS.index(action), 0))
                return
            time.sleep(.05)
        raise OSError("已有 Cat Cursor 窗口正在启动，请稍后再试。")

    def __exit__(self, *_):
        win.close_handle(self.handle)


class Tray:
    def __init__(self, cleanup):
        self.events = deque()
        self.cleanup = cleanup
        self.present = False
        self.hotkeys = set()
        self.hwnd = self.icon = self.icon_skin = None
        self.mode, self.paused = "follow", False
        self.taskbar_created = win.register_message("TaskbarCreated")
        self.proc = win.PROC(self._dispatch)
        self.cls = win.WinClass()
        self.cls.instance, self.cls.name, self.cls.proc = win.MODULE, NAME, self.proc
        win.check(win.register_class(win.ref(self.cls)))
        self.hwnd = win.check(win.create_window(win.WS_EX_TOOLWINDOW, NAME, NAME,
                                                win.WS_POPUP, 0, 0, 0, 0,
                                                None, None, win.MODULE, None))
        self.data = win.NotifyIcon(ct.sizeof(win.NotifyIcon), self.hwnd, 1, 7, TRAY)
        for action, (identifier, key) in HOTKEYS.items():
            if win.register_hotkey(self.hwnd, identifier, 0x4003, key):
                self.hotkeys.add(action)

    def refresh(self, mode, paused, skin):
        self.mode, self.paused = mode, paused
        old = self.icon
        if self.icon_skin != skin:
            self.icon = win.make_icon(portrait(skin, 32).scaled(32, 32))
            self.icon_skin = skin
        self.data.icon = self.icon
        state = "已暂停" if paused else ("小猫跟随" if mode == "follow" else "猫咪光标")
        self.data.tip = "Cat Cursor · " + state + "\n单击打开面板，右键显示菜单"
        if self.present:
            self.present = bool(win.notify_icon(1, win.ref(self.data)))
        if not self.present:
            self.present = bool(win.notify_icon(0, win.ref(self.data)))
        if old and old != self.icon:
            win.destroy_icon(old)

    def _menu(self):
        menu = win.create_menu()
        if not menu:
            return
        try:
            def item(action, text, checked=False):
                flag = 8 if checked else 0
                win.append_menu(menu, flag, 1 + ACTIONS.index(action), text)

            def separator():
                win.append_menu(menu, 0x800, 0, None)

            item("show", "打开 Cat Cursor" + ("\tCtrl+Alt+F8" if "show" in self.hotkeys else ""))
            separator()
            item("follow", "小猫跟随", self.mode == "follow")
            item("cursor", "猫咪光标", self.mode == "cursor")
            separator()
            item("pause", ("继续运行" if self.paused else "暂停") +
                 ("\tCtrl+Alt+F9" if "pause" in self.hotkeys else ""))
            item("quit", "退出并恢复光标")
            x, y = win.position()
            win.set_foreground(self.hwnd)
            action = win.track_menu(menu, 0x182, x, y, 0, self.hwnd, None)
            win.post_message(self.hwnd, 0, 0, 0)
            if 0 < action <= len(ACTIONS):
                self.events.append(ACTIONS[action-1])
        finally:
            win.destroy_menu(menu)

    def _dispatch(self, hwnd, message, w_param, l_param):
        if message == TRAY:
            if l_param == 0x202:
                self.events.append("show")
            elif l_param == 0x205:
                self._menu()
            return 0
        if message == WAKE and 0 <= w_param < len(ACTIONS):
            self.events.append(ACTIONS[w_param])
            return 0
        if message == WM_HOTKEY:
            for action, (identifier, _) in HOTKEYS.items():
                if w_param == identifier:
                    self.events.append(action)
            return 0
        if message == self.taskbar_created and message:
            self.present = False
            self.events.append("tray")
            return 0
        if message == 0x0010:
            self.events.append("quit")
            return 0
        if message == 0x0011:
            return 1
        if message == 0x0016 and w_param:
            self.cleanup()
            return 0
        return win.default_proc(hwnd, message, w_param, l_param)

    def close(self):
        if self.present:
            win.notify_icon(2, win.ref(self.data))
            self.present = False
        for action in self.hotkeys:
            win.unregister_hotkey(self.hwnd, HOTKEYS[action][0])
        self.hotkeys.clear()
        if self.hwnd:
            win.destroy_window(self.hwnd)
            self.hwnd = None
        if self.icon:
            win.destroy_icon(self.icon)
            self.icon = None
        win.unregister_class(NAME, win.MODULE)
