import math
import time
from functools import partial

from . import art
from .model import Chase, clamp
from .scene import meadow
from .widgets import Board, INK, MUTED, WHITE, BORDER, ACTIVE, ACCENT, TINT, rounded

WIDTH, HEIGHT = 456, 650
SKY = 168
SOFT = "#faf4ef"
DARK = "#a83b23"


class Panel(Board):
    def __init__(self, root, scale, settings, callback, hotkeys, tray):
        super().__init__(root, WIDTH, HEIGHT, scale)
        self.settings, self.command = settings, callback
        self.hotkeys, self.tray = hotkeys, tray
        self.paused = False
        self.preview = Chase()
        self.epoch = time.perf_counter()
        self.touched = -10.
        self.assets = {}
        self.pack()
        self.paint()

    def update_state(self, settings, paused, tray):
        self.settings, self.paused, self.tray = settings, paused, tray
        self.preview.reset()
        self.epoch = time.perf_counter()
        self.touched = -10.
        self.paint()

    def _choice(self, key, value, area):
        name = key + str(value)
        self.action(name, area, partial(self.command, key, value))
        selected = getattr(self.settings, key) == value
        bg = TINT if selected else WHITE
        if name == self.pressed:
            bg = "#ffdfc9"
        elif name == self.hover and not selected:
            bg = "#fff6ed"
        border = ACTIVE if selected else ("#f2b392" if name == self.hover else BORDER)
        return selected, bg, border

    def _status(self):
        self.box((16, 15, 82, 30), 15, WHITE)
        self.box((29, 26, 8, 8), 4, "#e49947" if self.paused else "#32af78")
        self.label(44, 29, "已暂停" if self.paused else "运行中", 13, INK, True)
        area = (362, 15, 78, 30)
        self.action("pause", area, partial(self.command, "pause"))
        self.box(area, 15, TINT if self.hover == "pause" else WHITE)
        if self.paused:
            coords = (378, 24, 378, 36, 388, 30)
            self.create_polygon(*(self.px(n) for n in coords), fill=INK)
        else:
            for x in (378, 384):
                self.box((x, 24, 3, 12), 1.5, INK)
        self.label(395, 29, "继续" if self.paused else "暂停", 13, INK, True)

    def _modes(self):
        self.label(22, 193, "鼠标模式", 16, INK, True)
        s = self.settings
        icons = (art.cat(s.skin, width=self.px(48)), art.pointer(s.skin, s.style, self.px(37)))
        choices = (("follow", "小猫跟随", "追着鼠标跑"), ("cursor", "猫咪光标", "替换普通箭头"))
        for i, (mode, title, desc) in enumerate(choices):
            x = 22 + i*212
            area = (x, 212, 200, 70)
            chosen, bg, edge = self._choice("mode", mode, area)
            self.box(area, 14, bg, edge, 2 if chosen else 1)
            self.picture(x+33, 247, icons[i])
            self.label(x+64, 236, title, 16, INK, True)
            self.label(x+64, 258, desc, 13, MUTED)
            self.box((x+169, 224, 18, 18), 9, ACCENT if chosen else WHITE, None if chosen else BORDER)
            if chosen:
                self.line((x+174, 233, x+177, 236, x+182, 230), WHITE, 2)

    def _skins(self):
        self.label(22, 309, "猫咪花色", 16, INK, True)
        for i, coat in enumerate(art.COATS):
            x, y = 22 + i*105, 328
            area = x, y, 97, 49
            chosen, bg, edge = self._choice("skin", i, area)
            self.box(area, 12, bg, edge, 2 if chosen else 1)
            self.picture(x+28, y+25, art.portrait(i, self.px(36)))
            self.label(x+51, y+24, coat.title, 14, DARK if chosen else INK, chosen)

    def _segments(self, key, title, labels, y):
        self.label(40, y-1, title, 14, INK, True)
        self.box((190, y-17, 226, 34), 11, SOFT)
        step = 222 / len(labels)
        for i, (value, text) in enumerate(labels):
            area = (192+i*step, y-15, step, 30)
            selected, bg, _ = self._choice(key, value, area)
            if selected:
                self.box(area, 9, WHITE, "#f0c4ab")
            elif self.hover == key + str(value):
                self.box(area, 9, bg)
            self.label(area[0]+step/2, y-1, text, 13, DARK if selected else MUTED, selected, "center")

    def _settings(self):
        self.box((22, 395, 412, 156), 16, WHITE, BORDER)
        for y in (447, 499):
            self.line((40, y, 416, y), "#f1ebe6")
        follow = self.settings.mode == "follow"
        sizes = ((0, "小"), (1, "标准"), (2, "大"))
        self._segments("cat_size" if follow else "cursor_size", "小猫大小" if follow else "光标大小", sizes, 421)
        if follow:
            self._segments("speed", "跟随速度", ((0, "悠闲"), (1, "轻快"), (2, "飞奔")), 473)
        else:
            self._segments("style", "光标造型", (("paw", "猫爪"), ("face", "猫脸")), 473)
        self.label(40, 524, "点击爱心", 14, INK, True)
        self.picture(113, 525, art.heart(self.px(17)))
        enabled = self.settings.hearts
        self.action("hearts", (32, 501, 392, 47), partial(self.command, "hearts", not enabled))
        self.box((372, 513, 44, 24), 12, ACCENT if enabled else "#c2bdba")
        self.box((395 if enabled else 375, 516, 18, 18), 9, WHITE)

    def _footer(self):
        close_label = "收起到托盘" if self.tray else "最小化"
        items = (("reset", 22, 100, "恢复默认"), ("quit", 224, 74, "退出"),
                 ("hide", 308, 126, close_label))
        for name, x, width, title in items:
            area = (x, 571, width, 42)
            self.action(name, area, partial(self.command, name))
            hovered = self.hover == name
            if name == "hide":
                bg = "#cc4529" if hovered or self.pressed == name else ACCENT
                self.box(area, 12, bg)
            elif name == "quit":
                self.box(area, 12, TINT if hovered else WHITE, BORDER)
            elif hovered:
                self.box(area, 12, TINT)
            color = WHITE if name == "hide" else (MUTED if name == "reset" else INK)
            self.label(x+width/2, 591, title, 14, color, name != "reset", "center")
        show = "Ctrl + Alt + F8 打开面板" if "show" in self.hotkeys else "再次启动可打开面板"
        pause = "Ctrl + Alt + F9 暂停或继续" if "pause" in self.hotkeys else "退出时恢复光标"
        self.label(WIDTH/2, 631, show + "    ·    " + pause, 12, MUTED, anchor="center")

    def on_background(self, event):
        if event.y < self.px(SKY) and not self.paused:
            self.touched = time.perf_counter()
            self.preview.jump = self.preview.last_motion = self.touched

    def paint(self):
        self.delete("all")
        self.buttons.clear()
        self.picture(0, 0, meadow(self.px(WIDTH), self.px(SKY)), anchor="nw")
        for name in ("shadow", "cat", "arrow", "heart"):
            self.assets[name] = self.create_image(0, 0, state="hidden")
        self._status()
        self._modes()
        self._skins()
        self._settings()
        self._footer()
        self.focus_ring()
        self.animate(time.perf_counter())

    def _place(self, layer, x, y, image):
        item = self.assets[layer]
        self.coords(item, self.px(x), self.px(y))
        self.itemconfigure(item, image=self.photo(image), state="normal")

    def animate(self, now):
        s, t = self.settings, now - self.epoch
        local_x = (self.winfo_pointerx()-self.winfo_rootx()) / self.scale
        local_y = (self.winfo_pointery()-self.winfo_rooty()) / self.scale
        inside = 0 <= local_x < WIDTH and 0 <= local_y < SKY and self.hover is None
        delta = now-self.touched
        for tag in ("cat", "arrow", "heart"):
            self.itemconfigure(self.assets[tag], state="hidden")
        if s.mode == "follow":
            size = (60, 84, 104)[s.cat_size]
            wave = clamp(math.cos(t*.88) * 2.6, -1, 1)
            target = local_x if inside else 228 + wave*72
            point = (round(target), 92)
            pose = self.preview.step(now, point, (4, 0, WIDTH-4, 144), size, (130, 270, 480)[s.speed])
            x, y = pose.x + size/2, pose.y + round(size*.9)/2
            state, phase, left = pose.state, pose.phase, pose.left
            if self.paused:
                x, y, state, phase, left = 228, 144-size*.45, "sleep", 0, False
            elif not inside:
                self._place("arrow", target, 72+math.sin(t*3)*5, art.arrow(self.px(24)))
            self._place("cat", x, y, art.cat(s.skin, state, phase, left, self.px(size)))
        else:
            x, y = 228, 89 if self.paused else 89+math.sin(t*2.6)*4
            size = (60, 79, 96)[s.cursor_size]
            self._place("arrow", x, y, art.pointer(s.skin, s.style, self.px(size)))
        shade = rounded(self.px(size*.79), self.px(8), self.px(4), "#8fbd63", None, 0)
        self._place("shadow", x, 139, shade)
        if s.hearts and not self.paused and (delta < .65 or (not inside and t % 7.14 < 1.2)):
            rise = delta*32 if delta < .65 else math.sin(t*3)*3
            hx = x + (-1 if x > WIDTH/2 else 1)*size*.36
            self._place("heart", hx, max(18, y-size*.43-rise), art.heart(self.px(21)))
