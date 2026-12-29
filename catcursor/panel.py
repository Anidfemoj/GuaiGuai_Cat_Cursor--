import math
import time
from functools import partial

from . import __version__, art
from .catalog import DOG_KINDS
from .model import Chase, Gestures, clamp
from .scene import nursery
from .widgets import Board, INK, MUTED, WHITE, BORDER, ACTIVE, ACCENT, TINT

WIDTH, HEIGHT = 900, 802
SKY = 240


class Panel(Board):
    def __init__(self, root, scale, settings, callback, hotkeys, tray,
                 cursor_supported=True, platform_note=""):
        super().__init__(root, WIDTH, HEIGHT, scale)
        self.settings, self.command = settings, callback
        self.hotkeys, self.tray = hotkeys, tray
        self.paused = False
        self.input_available = True
        self.cursor_supported, self.platform_note = cursor_supported, platform_note
        self.preview, self.gestures = Chase(), Gestures(distance=(7, 7))
        self.epoch = time.perf_counter()
        self.touched = self.magic_at = -10.
        self.filter = "all"
        self.override = None
        self.assets = {}
        self.bind("<MouseWheel>", self._wheel)
        self.pack()
        self.paint()

    def update_state(self, settings, paused, tray):
        self.settings, self.paused, self.tray = settings, paused, tray
        self.preview.reset()
        self.gestures.reset()
        self.epoch = time.perf_counter()
        self.touched = self.magic_at = -10.
        self.override = None
        self.paint()

    def _choice(self, key, value, area):
        name = key+str(value)
        self.action(name, area, partial(self.command, key, value))
        chosen = getattr(self.settings, key) == value
        bg = TINT if chosen else WHITE
        if name == self.pressed:
            bg = "#f6d5e9"
        elif name == self.hover:
            bg = "#fdf0f7"
        edge = ACCENT if chosen else (ACTIVE if name == self.hover else BORDER)
        return chosen, bg, edge

    def _header(self):
        self.picture(0, 0, nursery(self.px(WIDTH), self.px(SKY)), anchor="nw")
        self.label(28, 34, "乖乖 · 萌宠诞生", 25, INK, True)
        self.label(29, 65, "每一次靠近，都有软乎乎的回应", 12, "#9c7e9e")
        self.box((28, 85, 74, 23), 11, "#fff2f8")
        self.label(65, 96, "v"+__version__, 11, ACCENT, True, "center")
        self.label(28, 214, "粉色星云  /  深蓝梦境", 11, "#9b82aa")
        self.box((772, 24, 104, 33), 16, WHITE, "#ecdce9")
        self.action("pause", (772, 24, 104, 33), partial(self.command, "pause"))
        self.box((785, 37, 7, 7), 3.5, "#d49b68" if self.paused else "#78bca9")
        self.label(803, 40, "继续陪伴" if self.paused else "暂停陪伴", 12, INK, True)
        self.label(450, 224, "单击拍爪  ·  双击扑抓  ·  滚轮变成毛绒团", 11,
                   "#7777aa", anchor="center")
        for name in ("car", "plane", "magic", "cat", "heart"):
            self.assets[name] = self.create_image(0, 0, state="hidden")

    def _modes(self):
        self.label(24, 271, "陪伴方式", 17, INK, True)
        s = self.settings
        choices = (("follow", "萌宠跟随", "软乎乎地追着你跑", 295),
                   ("cursor", "萌宠光标", "让普通箭头也变可爱", 375))
        for value, title, detail, y in choices:
            chosen, bg, edge = self._choice("mode", value, (24, y, 264, 68))
            if value == "cursor" and not self.cursor_supported:
                self.buttons.pop("modecursor", None)
                detail, bg, edge = "此平台使用萌宠跟随与互动", "#fcf7fa", BORDER
            self.box((24, y, 264, 68), 16, bg, edge, 2 if chosen else 1)
            image = art.cat(s.skin, width=self.px(48)) if value == "follow" else art.pointer(s.skin, s.style, self.px(42))
            self.picture(60, y+34, image)
            self.label(96, y+24, title, 15, INK, True)
            self.label(96, y+46, detail, 11, MUTED)
            self.box((258, y+15, 14, 14), 7, ACCENT if chosen else "#fffafb", None if chosen else BORDER)
            if chosen:
                self.line((261, y+22, 264, y+25, 269, y+19), WHITE, 1.4)

    def _segments(self, key, title, labels, y):
        self.label(40, y, title, 12, INK, True)
        self.box((137, y-15, 135, 30), 10, "#fbf0f7")
        step = 131/len(labels)
        for i, (value, text) in enumerate(labels):
            area = (139+i*step, y-13, step, 26)
            chosen, bg, _ = self._choice(key, value, area)
            if chosen or self.hover == key+str(value):
                self.box(area, 8, WHITE if chosen else bg, BORDER if chosen else None)
            self.label(area[0]+step/2, y, text, 11, ACCENT if chosen else MUTED, chosen, "center")

    def _toggle(self, key, title, y):
        enabled = getattr(self.settings, key)
        self.action(key, (32, y-19, 246, 39), partial(self.command, key, not enabled))
        self.label(40, y, title, 12, INK, True)
        self.box((230, y-11, 40, 22), 11, ACCENT if enabled else "#d8cbd5")
        self.box((251 if enabled else 233, y-8, 16, 16), 8, WHITE)

    def _settings(self):
        self.box((24, 459, 264, 247), 18, WHITE, BORDER)
        follow = self.settings.mode == "follow"
        self._segments("cat_size" if follow else "cursor_size", "伙伴大小" if follow else "光标大小",
                       ((0, "小"), (1, "标准"), (2, "大")), 489)
        if follow:
            self._segments("speed", "跟随速度", ((0, "悠闲"), (1, "轻快"), (2, "飞奔")), 537)
        else:
            self._segments("style", "光标造型", (("paw", "肉垫"), ("face", "萌宠脸")), 537)
        for y in (513, 561, 609):
            self.line((40, y, 272, y), "#f5e9f1")
        self._toggle("hearts", "点击爱心", 585)
        self._toggle("wheel_fx", "滚轮彩蝶魔法", 633)
        self.label(40, 675, "安静时，会趴窝、入睡、偶尔流口水", 10, MUTED)
        self.label(40, 690, "设置即时生效，陪伴始终轻轻的", 10, MUTED)

    def _set_filter(self, value):
        self.filter = value
        self.paint()

    def _pets(self):
        self.label(312, 271, "选择你的毛茸茸伙伴", 17, INK, True)
        self.label(312, 294, "24 位伙伴 · 原有 4 种 + 新增 20 种", 11, MUTED)
        for i, (value, title) in enumerate((("all", "全部"), ("cat", "猫咪"), ("dog", "狗狗"))):
            x = 669+i*70
            chosen = self.filter == value
            self.action("filter"+value, (x, 259, 63, 27), partial(self._set_filter, value))
            self.box((x, 259, 63, 27), 13, TINT if chosen else WHITE, BORDER)
            self.label(x+31, 272, title, 11, ACCENT if chosen else MUTED, chosen, "center")
        self.box((312, 309, 564, 350), 18, WHITE, BORDER)
        visible = [(i, c) for i, c in enumerate(art.COATS)
                   if self.filter == "all" or (c.kind in DOG_KINDS) == (self.filter == "dog")]
        for index, (skin, coat) in enumerate(visible):
            x, y = 324+(index % 6)*91, 320+(index//6)*82
            chosen, bg, edge = self._choice("skin", skin, (x, y, 84, 76))
            self.box((x, y, 84, 76), 12, bg, edge, 2 if chosen else 1)
            self.picture(x+42, y+29, art.portrait(skin, self.px(47)))
            self.label(x+42, y+61, coat.title, 10 if len(coat.title)>4 else 11,
                       ACCENT if chosen else INK, chosen, "center")
        if len(visible) < 19:
            y = 320+math.ceil(len(visible)/6)*82+14
            if y < 610:
                self.label(594, y, "每个小伙伴，都有同样柔软的小脾气。", 12, MUTED, anchor="center")
        for i, (action, title) in enumerate((("swipe", "试试拍爪"), ("grab", "双爪扑抓"),
                                            ("curl", "彩蝶变团"), ("drool", "呼呼入睡"))):
            x = 312+i*143
            area = (x, 674, 135, 32)
            self.action("demo"+action, area, partial(self.demo, action))
            self.box(area, 12, TINT if self.hover == "demo"+action else WHITE, BORDER)
            self.label(x+67, 690, title, 11, ACCENT, anchor="center")

    def _footer(self):
        self.line((24, 726, 876, 726), BORDER)
        self.label(24, 752, art.COATS[self.settings.skin].title+" 正在陪着你", 12, INK, True)
        for name, x, width, title in (("reset", 434, 124, "恢复默认"), ("quit", 570, 90, "退出"),
                                      ("hide", 672, 204, "收起到托盘" if self.tray else "最小化")):
            area = (x, 738, width, 38)
            self.action(name, area, partial(self.command, name))
            self.box(area, 12, ACCENT if name == "hide" else WHITE, None if name == "hide" else BORDER)
            self.label(x+width/2, 757, title, 12, WHITE if name == "hide" else MUTED,
                       name == "hide", "center")
        show = "Ctrl + Alt + F8 打开面板" if "show" in self.hotkeys else "再次启动可打开面板"
        pause = "Ctrl + Alt + F9 暂停 / 继续" if "pause" in self.hotkeys else "退出时恢复原光标"
        hint = show+"     ·     "+pause
        if not self.input_available:
            hint = "滚轮监听暂不可用，可以使用面板上方的互动预览"
        if self.platform_note:
            hint = self.platform_note
        self.label(450, 790, hint, 10, MUTED, anchor="center")

    def demo(self, action):
        if self.paused:
            return
        now = time.perf_counter()
        self.touched, self.override = now, None
        if action == "drool":
            self.override = ("drool", now)
        else:
            self.preview.react(now, action)
        if action == "curl":
            self.magic_at = now

    def on_background(self, event):
        if event.y < self.px(SKY) and not self.paused:
            now = time.perf_counter()
            point = (event.x, event.y)
            self.demo(self.gestures.press(now, point))

    def _wheel(self, event):
        if event.y < self.px(SKY) and self.settings.wheel_fx and not self.paused:
            self.demo("curl")

    def paint(self):
        self.delete("all")
        self.buttons.clear()
        self._header()
        self._modes()
        self._settings()
        self._pets()
        self._footer()
        self.focus_ring()
        self.animate(time.perf_counter())

    def _place(self, name, x, y, image):
        item = self.assets[name]
        self.coords(item, self.px(x), self.px(y))
        self.itemconfigure(item, image=self.photo(image), state="normal")

    def animate(self, now):
        s, t = self.settings, now-self.epoch
        motion = 0 if self.paused else t
        self._place("car", 171+math.sin(motion*.5)*7, 159+math.sin(motion*1.3)*5, art.hover_car(self.px(152)))
        flight = motion % 16
        self._place("plane", 731-math.sin(motion*.25)*18,
                    132-math.sin(flight/16*math.pi)*39, art.airplane(self.px(126)))
        for name in ("cat", "magic", "heart"):
            self.itemconfigure(self.assets[name], state="hidden")
        local_x = (self.winfo_pointerx()-self.winfo_rootx())/self.scale
        local_y = (self.winfo_pointery()-self.winfo_rooty())/self.scale
        inside = 300 < local_x < 650 and 65 < local_y < 220 and self.hover is None
        if s.mode == "follow" or now-self.touched < 4:
            size = (122, 146, 166)[s.cat_size]
            target = local_x if inside else (545+math.sin(t*.9)*30 if t % 26 < 12 else 545)
            pose = self.preview.step(now, (round(target), 164), (310, 62, 655, 219), size,
                                     (130, 240, 400)[s.speed])
            state, phase = pose.state, pose.phase
            if self.paused:
                state, phase = "sleep", 0
            if self.override and now-self.override[1] < 4:
                state, phase = self.override[0], int(t*4) % 12
            self._place("cat", pose.x+size/2, pose.y+round(size*.9)/2,
                        art.cat(s.skin, state, phase, pose.left, self.px(size)))
        else:
            self._place("cat", 451, 146+math.sin(motion*2)*3,
                        art.pointer(s.skin, s.style, self.px((100, 116, 132)[s.cursor_size])))
        if not self.paused and now-self.magic_at < 1.32:
            self._place("magic", 454, 143, art.magic(int((now-self.magic_at)*18) % 24, self.px(212)))
        if s.hearts and not self.paused and 0 <= now-self.touched < .65:
            self._place("heart", 498, 92-(now-self.touched)*35, art.heart(self.px(23)))
