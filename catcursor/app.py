import os
import time
import tkinter as tk
from dataclasses import replace
from pathlib import Path
from tkinter import messagebox

from . import art
from . import native as win
from .cursors import CursorLease
from .model import CAT_WIDTHS, CURSOR_WIDTHS, SPEEDS, Chase, ClickEffect, Settings
from .panel import HEIGHT, WIDTH, Panel
from .shell import Tray

ICON = Path(__file__).resolve().parents[1] / "assets" / "cat.ico"
DEFAULT_PATH = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "CatCursor" / "settings.json"
window_at = win.bind(win.user, "WindowFromPoint", win.HANDLE, win.POINT)
ancestor = win.bind(win.user, "GetAncestor", win.HANDLE, win.HANDLE, win.UINT)


class Application:
    def __init__(self, settings_path=DEFAULT_PATH):
        self.path = settings_path
        self.settings = Settings.load(self.path)
        self.paused = self.quitting = False
        self.error = None
        self.root = self.panel = self.tray = None
        self.cat_layer = self.heart_layer = None
        self.lease = CursorLease()
        self.chase, self.effect = Chase(), ClickEffect()
        self.screen = None
        self.next_check = self.next_preview = 0.
        self.primary = 2 if win.metric(23) else 1
        self.down = bool(win.get_key(self.primary) & 0x8000)
        self.save_warning = False

    def _open(self):
        self.root = tk.Tk(className="CatCursor")
        self.root.withdraw()
        self.root.title("Cat Cursor  ·  猫咪鼠标")
        self.root.resizable(False, False)
        if ICON.is_file():
            self.root.iconbitmap(default=str(ICON))
        self.root.report_callback_exception = self._failed
        self.root.protocol("WM_DELETE_WINDOW", self.quit)
        self.root.bind("<Escape>", lambda e: self.command("hide"))
        self.root.bind("<Control-q>", lambda e: self.quit())
        self.tray = Tray(self.lease.close)
        self._refresh_tray()
        self.cat_layer = win.Layer("Cat Cursor · Cat")
        self.heart_layer = win.Layer("Cat Cursor · Heart")
        self.screen = win.screen_for(*win.position())
        left, top, right, bottom = self.screen.work
        scale = min(self.screen.scale, (bottom-top-72)/HEIGHT, (right-left-32)/WIDTH)
        scale = max(.55, scale)
        self.panel = Panel(self.root, scale, self.settings, self.command,
                           self.tray.hotkeys, self.tray.present)
        w, h = round(WIDTH*scale), round(HEIGHT*scale)
        x, y = (left+right-w)//2, max(top, (top+bottom-h-32)//2)
        self.root.geometry(f"{w}x{h}+{x}+{y}")
        self.root.update_idletasks()
        self.hwnd = win.get_parent(self.root.winfo_id())
        self.show()
        self._apply()

    def _refresh_tray(self):
        self.tray.refresh(self.settings.mode, self.paused, self.settings.skin)

    def show(self):
        self.root.deiconify()
        self.root.lift()
        if not win.set_foreground(self.hwnd):
            win.window_pos(self.hwnd, -1, 0, 0, 0, 0, 0x13)
            win.window_pos(self.hwnd, -2, 0, 0, 0, 0, 0x13)
        self.panel.focus_set()
        self.next_preview = 0

    def _hide_effects(self):
        self.cat_layer.hide()
        self.heart_layer.hide()
        self.chase.reset()
        self.effect.start = -1

    def _pointer(self):
        s = self.settings
        width = round(CURSOR_WIDTHS[s.cursor_size] * self.screen.scale)
        key = s.skin, s.style, width
        if key != self.lease.key:
            self.lease.apply(art.pointer(*key), key)

    def _apply(self):
        self._hide_effects()
        if self.paused or self.settings.mode == "follow":
            self.lease.close()
        else:
            try:
                self._pointer()
            except OSError as exc:
                self._revert(str(exc))
                return
        self._refresh_tray()
        self.panel.update_state(self.settings, self.paused, self.tray.present)

    def _revert(self, reason):
        self.lease.close()
        self.settings = replace(self.settings, mode="follow")
        self._apply()
        self.show()
        messagebox.showwarning("Cat Cursor", "已切换到小猫跟随模式。\n\n" + reason, parent=self.root)

    def _save(self):
        try:
            self.settings.save(self.path)
        except OSError as exc:
            if not self.save_warning:
                self.save_warning = True
                messagebox.showwarning("Cat Cursor", f"本次修改已生效，偏好未能保存。\n{exc}", parent=self.root)

    def command(self, action, value=None):
        if action == "quit":
            self.quit()
            return
        if action == "show":
            self.show()
            return
        if action == "hide":
            if self.tray.present:
                self.root.withdraw()
            else:
                self.root.iconify()
            return
        if action == "tray":
            self._refresh_tray()
            self.panel.update_state(self.settings, self.paused, self.tray.present)
            if not self.tray.present and self.root.state() == "withdrawn":
                self.show()
            return
        old = self.settings
        if action == "pause":
            self.paused = not self.paused
        elif action == "reset":
            self.settings, self.paused = Settings(), False
        else:
            if action in ("follow", "cursor"):
                action, value = "mode", action
            self.settings = replace(self.settings, **{action: value})
            if action == "mode":
                self.paused = False
        self._apply()
        if old != self.settings:
            self._save()

    def _in_panel(self, point):
        if self.root.state() != "normal" or not win.contains(win.window_box(self.hwnd), point):
            return False
        hit = window_at(win.POINT(*point))
        return bool(hit and ancestor(hit, 2) == self.hwnd)

    def _desktop(self, now, check_screen):
        if self.paused:
            return 70
        point = win.cursor()
        down = bool(win.get_key(self.primary) & 0x8000)
        clicked, self.down = down and not self.down, down
        if point is None:
            self._hide_effects()
            return 70
        if check_screen or not win.contains(self.screen.bounds, point):
            self.screen = win.screen_for(*point)
            if self.settings.mode == "cursor":
                try:
                    self._pointer()
                except OSError as exc:
                    self._revert(str(exc))
        if self._in_panel(point):
            self._hide_effects()
            return 28
        s, bounds, scale = self.settings, self.screen.bounds, self.screen.scale
        busy = False
        if s.mode == "follow":
            width = round(CAT_WIDTHS[s.cat_size] * scale)
            pose = self.chase.step(now, point, bounds, width, SPEEDS[s.speed]*scale, clicked)
            image = art.cat(s.skin, pose.state, pose.phase, pose.left, width)
            self.cat_layer.draw(image, pose.x, pose.y)
            busy = pose.moving
        if clicked and s.hearts:
            self.effect.press(now, point, bounds, scale)
        frame = self.effect.frame(now) if s.hearts else None
        if frame is not None:
            x, y, width, alpha = frame
            self.heart_layer.draw(art.heart(width), x, y, alpha)
            busy = True
        else:
            self.heart_layer.hide()
        if s.mode == "cursor" and not s.hearts:
            return 70
        return 15 if busy else 25

    def _tick(self):
        while self.tray.events and not self.quitting:
            self.command(self.tray.events.popleft())
        if self.quitting:
            return
        now = time.perf_counter()
        due = now >= self.next_check
        if due:
            self.next_check = now + 1
            if not self.lease.healthy:
                self._revert("光标恢复保护已停止，已还原普通箭头。")
        delay = self._desktop(now, due)
        if not self.paused and now >= self.next_preview and self.root.state() == "normal":
            self.panel.animate(now)
            self.next_preview = now + .032
        spent = round((time.perf_counter()-now)*1000)
        self.root.after(max(6, delay-spent), self._tick)

    def _failed(self, exc_type, exception, traceback):
        self.error = exception.with_traceback(traceback)
        self.quit()

    def quit(self):
        self.quitting = True
        self.root.quit()

    def run(self):
        try:
            self._open()
            self.root.after(0, self._tick)
            self.root.mainloop()
            if self.error is not None:
                raise self.error
            return 0
        finally:
            try:
                self.lease.close()
            finally:
                for resource in (self.heart_layer, self.cat_layer, self.tray):
                    if resource is not None:
                        resource.close()
                if self.root is not None:
                    self.root.destroy()
