import math
import tkinter as tk
from collections import OrderedDict
from functools import lru_cache

from .drawing import Image, rgba
from .model import clamp

PAPER = "#fff5fa"
WHITE = "#ffffff"
INK = "#51415d"
MUTED = "#978299"
BORDER = "#f0dce9"
ACCENT = "#cb729f"
ACTIVE = "#dfa0c2"
TINT = "#fce8f3"


@lru_cache(maxsize=128)
def rounded(w, h, r, color, border, stroke):
    r = min(r, w//2, h//2)
    inner, edge = rgba(color), rgba(border or color)
    rows = []
    for y in range(h):
        dy = max(0, r - min(y+.5, h-y-.5))
        corner = []
        for x in range(r):
            d = r + .5 - math.hypot(r-x-.5, dy)
            alpha = round(255 * clamp(d, 0, 1))
            t = clamp(d-stroke, 0, 1) if stroke else 1
            rgb = [round(a + (b-a)*t) for a, b in zip(edge[:3], inner[:3])]
            corner.append(bytes(rgb+[alpha]))
        mid = edge if min(y, h-1-y) < stroke else inner
        center = bytes(mid) * (w-2*r)
        rows.append(b"".join(corner) + center + b"".join(reversed(corner)))
    return Image(w, h, b"".join(rows))


class Board(tk.Canvas):
    def __init__(self, master, width, height, scale):
        self.scale = scale
        super().__init__(master, width=self.px(width), height=self.px(height),
                         bg=PAPER, highlightthickness=0, bd=0, takefocus=1)
        self.photos = OrderedDict()
        self.buttons = {}
        self.hover = self.pressed = self.focused = None
        self.bind("<Motion>", self._move)
        self.bind("<Leave>", self._leave)
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<ButtonRelease-1>", self._release)
        for key in ("Tab", "Right", "Down"):
            self.bind("<"+key+">", lambda e: self._travel(1))
        for key in ("Shift-Tab", "Left", "Up"):
            self.bind("<"+key+">", lambda e: self._travel(-1))
        for key in ("Return", "space", "KP_Enter"):
            self.bind("<"+key+">", self._activate)

    def px(self, number):
        return round(number * self.scale)

    def photo(self, picture):
        if picture not in self.photos:
            self.photos[picture] = tk.PhotoImage(master=self, data=picture.png(), format="png")
            if len(self.photos) > 512:
                self.photos.popitem(last=False)
        self.photos.move_to_end(picture)
        return self.photos[picture]

    def picture(self, x, y, image, anchor="center", **opts):
        return self.create_image(self.px(x), self.px(y), image=self.photo(image),
                                 anchor=anchor, **opts)

    def box(self, area, radius, color, border=None, stroke=1):
        x, y, w, h = area
        line = max(1, self.px(stroke)) if border else 0
        img = rounded(self.px(w), self.px(h), self.px(radius), color, border, line)
        return self.picture(x, y, img, anchor="nw")

    def label(self, x, y, text, size=14, color=INK, bold=False, anchor="w"):
        font = ("Microsoft YaHei UI", -self.px(size), "bold" if bold else "normal")
        return self.create_text(self.px(x), self.px(y), text=text, fill=color,
                                font=font, anchor=anchor)

    def line(self, points, color, width=1):
        return self.create_line(*(self.px(v) for v in points), fill=color,
                                width=max(1, self.px(width)), capstyle="round", joinstyle="round")

    def action(self, name, area, callback):
        self.buttons[name] = area, callback

    def focus_ring(self):
        if self.focused in self.buttons:
            (x, y, w, h), _ = self.buttons[self.focused]
            coords = (x+3, y+3, x+w-3, y+h-3)
            self.create_rectangle(*(self.px(n) for n in coords), outline="#624798", dash=(3, 2))

    def _hit(self, event):
        u, v = event.x/self.scale, event.y/self.scale
        for name, ((x, y, w, h), _) in self.buttons.items():
            if x <= u < x+w and y <= v < y+h:
                return name
        return None

    def _move(self, event):
        name = self._hit(event)
        if name != self.hover:
            self.hover = name
            self.configure(cursor="hand2" if name else "")
            self.paint()

    def _leave(self, event):
        if self.hover is not None:
            self.hover = None
            self.configure(cursor="")
            self.paint()

    def _press(self, event):
        self.focus_set()
        self.focused = None
        self.pressed = self._hit(event)
        if self.pressed is None:
            self.on_background(event)
        self.paint()

    def _release(self, event):
        name, self.pressed = self.pressed, None
        if name is not None and name == self._hit(event):
            self.buttons[name][1]()
        if self.winfo_exists() and self.winfo_ismapped():
            self.paint()

    def _travel(self, direction):
        names = list(self.buttons)
        if names:
            start = names.index(self.focused) if self.focused in names else (-1 if direction > 0 else 0)
            self.focused = names[(start+direction) % len(names)]
            self.paint()
        return "break"

    def _activate(self, event):
        if self.focused in self.buttons:
            self.buttons[self.focused][1]()
        return "break"


    def on_background(self, event):
        pass

    def paint(self):
        raise NotImplementedError
