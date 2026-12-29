"""Linux desktop companion (X11) and foreground playground (Wayland)."""
from dataclasses import replace
import os
from pathlib import Path
import sys
import time
import tkinter as tk

from . import __version__, art
from .model import CAT_WIDTHS, SPEEDS, Chase, ClickEffect, Gestures, MagicEffect, Settings
from .panel import WIDTH, HEIGHT, Panel


class LinuxApplication:
    def __init__(self):
        config = Path(os.environ.get("XDG_CONFIG_HOME", Path.home()/".config"))
        self.path = config/"GuaiGuaiCat"/"settings.json"
        self.settings = replace(Settings.load(self.path), mode="follow")
        self.root = self.panel = self.backend = None
        self.paused = False
        self.chase, self.effect = Chase(), ClickEffect()
        self.gestures, self.magic = Gestures(), MagicEffect()
        self.down = False
        self.last_mask = 0
        self.lock = None

    def _open(self):
        self.root = tk.Tk(className="GuaiGuaiCat")
        self.root.withdraw()
        self.root.title("GuaiGuai Cat · 萌宠诞生 " + __version__ + " · Linux")
        self.root.resizable(False, False)
        self.icon = tk.PhotoImage(master=self.root, data=art.portrait(0, 64).png(), format="png")
        self.root.iconphoto(True, self.icon)
        note = "X11 桌面陪伴  ·  Esc 最小化  ·  Ctrl + Q 退出"
        if os.environ.get("XDG_SESSION_TYPE", "").lower() == "wayland" or not os.environ.get("DISPLAY"):
            note = "Wayland：窗口内互动模式；切换到 X11 会话可使用桌面跟随"
        else:
            try:
                from .linux_native import X11
                self.backend = X11()
                self.magic_layer, self.pet_layer, self.heart_layer = (
                    self.backend.layer(), self.backend.layer(), self.backend.layer())
                if not self.backend.raw_available:
                    note = "X11 基础跟随模式；安装 libxi6 后可启用完整点击与滚轮互动"
            except OSError as error:
                if self.backend:
                    self.backend.close()
                    self.backend = None
                note = str(error)+"；可在窗口内互动"
        scale = min(1.5, max(.55, min(self.root.winfo_screenwidth()/(WIDTH+50),
                                         (self.root.winfo_screenheight()-90)/HEIGHT)))
        self.panel = Panel(self.root, scale, self.settings, self.command, set(), False,
                           cursor_supported=False, platform_note=note)
        self.panel.bind("<Button-4>", lambda e: self.panel._wheel(e))
        self.panel.bind("<Button-5>", lambda e: self.panel._wheel(e))
        w, h = round(WIDTH*scale), round(HEIGHT*scale)
        self.root.geometry("%dx%d+%d+%d" % (w, h, max(0, (self.root.winfo_screenwidth()-w)//2),
                                           max(0, (self.root.winfo_screenheight()-h)//2)))
        self.root.protocol("WM_DELETE_WINDOW", self.quit)
        self.root.bind("<Escape>", lambda e: self.command("hide"))
        self.root.bind("<Control-q>", lambda e: self.quit())
        self.root.bind("<Control-Alt-F9>", lambda e: self.command("pause"))
        self.root.deiconify()
        self.panel.focus_set()
        self.failure = None
        self.root.report_callback_exception = self._failed

    def _failed(self, exc_type, error, trace):
        self.failure = error.with_traceback(trace)
        self.quit()

    def _hide(self):
        if self.backend:
            for layer in (self.pet_layer, self.magic_layer, self.heart_layer):
                layer.hide()
        self.chase.reset()
        self.magic.start = self.effect.start = -10.

    def command(self, action, value=None):
        if action == "quit":
            self.quit()
            return
        if action == "hide":
            self.root.iconify()
            return
        if action == "pause":
            self.paused = not self.paused
        elif action == "reset":
            self.settings, self.paused = Settings(), False
        else:
            if action == "mode" and value == "cursor":
                return
            self.settings = replace(self.settings, **{action: value})
            if action == "mode":
                self.paused = False
        self._hide()
        self.gestures.reset()
        self.panel.update_state(self.settings, self.paused, False)
        try:
            self.settings.save(self.path)
        except OSError as error:
            print("偏好保存失败：", error, file=sys.stderr)

    def _in_panel(self, point):
        if self.root.state() != "normal":
            return False
        x, y = self.root.winfo_rootx(), self.root.winfo_rooty()
        return x <= point[0] < x+self.root.winfo_width() and y <= point[1] < y+self.root.winfo_height()

    def _desktop(self, now):
        if not self.backend:
            return
        events, pointer = self.backend.events(), self.backend.pointer()
        if not pointer or self.paused:
            self._hide()
            return
        x, y, mask = pointer
        point, bounds = (x, y), self.backend.bounds
        if self._in_panel(point):
            self._hide()
            self.last_mask = mask
            return
        if not self.backend.raw_available:
            from .linux_native import Event
            rising = mask & ~self.last_mask
            if rising & (1 << 8):
                events.append(Event("press", now, point, 0))
        self.last_mask = mask
        clicked = False
        for event in events:
            if self._in_panel(event.point):
                continue
            if event.kind == "press":
                self.chase.react(now, self.gestures.press(event.now, event.point))
                clicked = True
            elif self.settings.wheel_fx:
                self.chase.react(now, "curl")
                self.magic.press(now, point, bounds, 1., event.delta)
        s = self.settings
        width = CAT_WIDTHS[s.cat_size]
        pose = self.chase.step(now, point, bounds, width, SPEEDS[s.speed])
        self.pet_layer.draw(art.cat(s.skin, pose.state, pose.phase, pose.left, width), pose.x, pose.y)
        self.magic.center = (pose.x+width/2, pose.y+round(width*.9)/2)
        frame = self.magic.frame(now) if s.wheel_fx else None
        if frame:
            mx, my, size, phase, alpha = frame
            self.magic_layer.draw(art.magic(phase, size), mx, my, alpha)
        else:
            self.magic_layer.hide()
        if clicked and s.hearts:
            self.effect.press(now, point, bounds, 1.)
        heart = self.effect.frame(now) if s.hearts else None
        if heart:
            hx, hy, size, alpha = heart
            self.heart_layer.draw(art.heart(size), hx, hy, alpha)
        else:
            self.heart_layer.hide()

    def _tick(self):
        now = time.perf_counter()
        self._desktop(now)
        if not self.paused and self.root.state() == "normal":
            self.panel.animate(now)
        self.root.after(30, self._tick)

    def quit(self):
        if self.root:
            self.root.quit()

    def run(self):
        import fcntl
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.lock = (self.path.parent/"instance.lock").open("a")
        try:
            try:
                fcntl.flock(self.lock.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                print("GuaiGuai Cat 已在此账户下运行，请打开原来的窗口。")
                return 0
            self._open()
            self.root.after(0, self._tick)
            self.root.mainloop()
            if self.failure is not None:
                raise self.failure
            return 0
        finally:
            if self.backend:
                self.backend.close()
            if self.root:
                self.root.destroy()
            self.lock.close()


def main(args=None):
    if args:
        print("Linux：python3 main.py 启动，Ctrl+Q 或关闭窗口退出。")
        return 0 if args == ["--help"] else 2
    return LinuxApplication().run()
