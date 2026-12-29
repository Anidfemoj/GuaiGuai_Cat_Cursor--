"""Soft 2.5D pet puppets, with independently animated paws."""
import math
from functools import lru_cache

from .catalog import COATS, DOG_KINDS, Coat
from .soft import SoftCanvas

INK = "61536a"
PINK = "ef9eb3"
CREAM = "fff1e4"
TAU = math.pi*2


def _ear(p, x, y, side, c):
    if c.kind in ("retriever", "collie", "fold"):
        p.ball(x+side*.3, y+2.4, 3.5, 5.5, c.shade, True)
        p.ball(x+side*.4, y+2.5, 2.3, 3.7, c.fur, True)
    else:
        tall = 5.0 if c.kind in ("corgi", "devon") else 3.0
        p.poly([(x-4.4, y+6), (x-3.1, y-2-tall), (x-1.6, y-2.5-tall),
                (x+4.3, y+5.3)], c.shade)
        p.poly([(x-3.8, y+4.7), (x-2.7, y-1.6-tall), (x-1.7, y-1.8-tall),
                (x+3.7, y+4.8)], c.fur)
        p.poly([(x-2.6, y+4), (x-2.0, y+.1-tall), (x+1.7, y+3.9)], "eab2b6")
        p.line([(x-2.8, y-1.4-tall), (x-1.7, y-1.9-tall)], c.light, .3)


def _draw_face(p, c, x, y, expression="open", phase=0, gaze=0):
    dog = c.kind in DOG_KINDS
    fluffy = c.kind in ("fluffy", "samoyed", "collie")
    rx, ry = (11.9, 9.4) if not dog else (11.5, 9.1)
    _ear(p, x-7.1, y-6.6, -1, c)
    _ear(p, x+7.1, y-6.6, 1, c)
    if fluffy:
        for side in (-1, 1):
            for j in range(3):
                p.ball(x+side*(9.3+j*.7), y+1.6+j*1.4, 3, 2.1, c.fur, True)
    p.ball(x, y, rx, ry, c.fur, True)
    if c.pattern == "calico":
        p.ball(x-5.5, y-2.4, 5.5, 5.1, c.stripe, True)
        p.ball(x+6, y-3.4, 4.6, 4.9, c.patch, True)
    elif c.pattern == "tortie":
        p.ball(x-6, y-2.5, 4, 4.7, c.patch, True)
        p.ball(x+5, y+2, 3.4, 2.7, c.stripe, True)
    elif c.pattern == "point":
        p.ball(x, y+1, 8.2, 6.6, c.patch, True)
    elif c.pattern == "bicolor":
        p.ball(x, y+3.7, 8.1, 4.5, c.patch, True)
        p.poly([(x-2, y+1), (x, y-7.1), (x+2.4, y+1)], c.patch)
    elif c.pattern in ("tabby", "shaded"):
        for side in (-1, 1):
            p.line([(x+side*9.5, y-1), (x+side*7.4, y-.4)], c.stripe, .36)
            p.line([(x+side*9.2, y+1), (x+side*7.7, y+1.5)], c.stripe, .30)
        if c.pattern == "tabby":
            for dx, length in ((-3, 2.1), (0, 3), (3, 2.1)):
                p.line([(x+dx, y-7.4), (x+dx*.65, y-7.4+length)], c.stripe, .45)
    cheek = c.patch if dog or c.pattern in ("bicolor", "tabby", "shaded") else c.light
    for side in (-1, 1):
        p.ball(x+side*4.7, y+4.3, 4.9, 3.45, cheek, True)
        p.ball(x+side*7.9, y+3.0, 1.5, .62, "efb5ba")
    for side in (-1, 1):
        ex, ey = x+side*4.75+gaze, y+.6
        if expression in ("sleep", "blink", "loaf", "drool"):
            p.line([(ex-1.65, ey), (ex-.9, ey+.7), (ex+.6, ey+.75), (ex+1.5, ey+.1)], INK, .30)
        else:
            eye = "8abce8" if c.eyes == "odd" and side < 0 else ("d4bd7d" if c.eyes == "odd" else c.eyes)
            p.ball(ex, ey, 2.35, 2.85, "514d60")
            p.ball(ex, ey+.1, 1.65, 2.1, eye)
            p.oval(ex+.2, ey-.1, .84, 1.84, "303247")
            p.ball(ex-.65, ey-1.05, .85, 1.0, "ffffff")
            p.oval(ex+.75, ey+1.15, .36, .40, "ffffff")
    p.ball(x+gaze*.4, y+3.8, 1.35 if dog else .95, .70, "665463" if dog else "d890a0")
    p.line([(x, y+4.3), (x, y+5.1), (x-1.2, y+5.65), (x-2.1, y+5.1)], INK, .17)
    p.line([(x, y+5.1), (x+1.2, y+5.65), (x+2.1, y+5.1)], INK, .17)
    if expression == "happy" and dog:
        p.ball(x, y+6.0, .85, 1.25, "efa4b5")
    if not dog:
        for side in (-1, 1):
            for dy in (-.8, .9):
                p.line([(x+side*8.1, y+4.4+dy*.4), (x+side*12.4, y+4.1+dy)], "ad91a3", .09)
    if expression == "drool":
        drip = .8+((phase+2) % 12)/12*2.4
        p.line([(x+2, y+5.6), (x+2.2, y+6+drip)], "8ed9ed", .26)
        p.ball(x+2.2, y+6.4+drip, .8, 1.1, "a1e0ee")
        p.oval(x+1.95, y+6.0+drip, .2, .4, "ecfcff")


@lru_cache(maxsize=96)
def _face_surface(c, expression, phase, gaze):
    p = SoftCanvas(34, 34)
    _draw_face(p, c, 17, 16, expression, phase, gaze)
    return p.raster


def _face(p, c, x, y, expression="open", phase=0, gaze=0):
    # Head geometry is shared across body frames; only breathing/limbs need redraw.
    phase = phase % 12 if expression == "drool" else 0
    p.stamp(_face_surface(c, expression, phase, gaze),
            round((x-17)*p.scale), round((y-16)*p.scale))


def _tail(p, c, phase, sleeping=False):
    wave = math.sin(phase/12*TAU)
    if sleeping:
        points = [(32, 23), (34, 27), (31, 30), (26, 31), (21, 30)]
    elif c.kind == "corgi":
        p.ball(29, 25, 3.7, 3.7, c.light, True)
        return
    else:
        points = [(27, 27), (33, 26), (35, 22), (34+wave*1.2, 18)]
    p.line(points, c.shade, 2.1)
    p.line([(x-.25, y-.3) for x, y in points], c.fur, 1.55)
    p.ball(*points[-1], 1.6, 1.8, c.light, True)


def _paw(p, c, x, y, raised=False, rear=False):
    color = c.shade if rear else (c.patch if c.pattern == "bicolor" else CREAM)
    p.ball(x, y, 3.25 if raised else 3.1, 3.1 if raised else 1.9, color, True)
    if raised:
        p.ball(x, y+.35, 1.45, 1.3, PINK)
        for dx, dy in ((-1.45, -1.2), (0, -1.65), (1.45, -1.2)):
            p.ball(x+dx, y+dy, .52, .65, "e9a2b2")
    else:
        for dx in (-.65, .65):
            p.line([(x+dx, y+.4), (x+dx, y+1.1)], "c9b2bb", .09)


def _collar(p, x, y):
    p.line([(x-4.5, y), (x, y+1), (x+4.5, y)], "d890b0", .7)
    p.ball(x, y+1.5, 1.2, 1.35, "ebc489")
    p.oval(x-.35, y+.9, .3, .4, "fff7dd")


def _sleep(p, c, phase, pose):
    breath = math.sin(phase/12*TAU)*.3
    p.ball(23, 25+breath, 12.7, 7.2+breath, c.fur, True)
    if c.pattern in ("tabby", "calico", "tortie"):
        for x in (24, 28, 32):
            p.line([(x, 20+breath), (x-1, 22+breath)], c.stripe, .52)
    _paw(p, c, 10, 31)
    _paw(p, c, 17, 31)
    _face(p, c, 13, (19.6 if pose == "loaf" else 21)+breath,
          "open" if pose == "loaf" else pose, phase)
    _tail(p, c, phase, True)
    if pose in ("sleep", "drool"):
        for x, y, size in ((28, 9-breath, 1.5), (33, 5+breath, 1.0)):
            p.line([(x-size, y), (x+size, y), (x-size, y+size*1.3), (x+size, y+size*1.3)], "af97bd", .16)


def _curl(p, c, phase):
    pulse = math.sin(phase/12*TAU)*.4
    p.ball(20, 22, 13.4+pulse, 11.3-pulse, c.fur, True)
    p.ball(20, 23, 10.2, 8.4, c.light, True)
    _face(p, c, 17.5, 21.5, "sleep", phase)
    p.line([(29, 15), (32, 21), (30, 28), (23, 31), (17, 29)], c.shade, 2.3)
    p.line([(29, 14.7), (31.5, 21), (29.5, 27.5), (23, 30.4), (17, 28.8)], c.fur, 1.7)
    p.ball(17, 28.8, 1.8, 1.7, c.light, True)
    _paw(p, c, 13, 30)


def _awake(p, c, phase, pose):
    t = phase/12*TAU
    running = pose in ("run", "leap")
    grab = pose in ("grab", "leap")
    swipe = pose in ("swipe", "pounce")
    bob = math.sin(t)*(.8 if running else .22)
    low = c.kind == "corgi"
    _tail(p, c, phase)
    p.ball(19, 25+bob, 11.5 if not low else 13, 7.7 if not low else 6.4, c.fur, True)
    p.ball(18, 26+bob, 7.6, 6.2 if not low else 4.8, c.patch if c.pattern == "bicolor" else c.light, True)
    for side in (-1, 1):
        stride = math.sin(t+(math.pi if side > 0 else 0))*3 if running else 0
        _paw(p, c, 18+side*7+stride, 31+bob, rear=True)
    paws = []
    for side in (-1, 1):
        reach = math.sin(math.pi*phase/11) if swipe and side < 0 else 0
        if grab:
            reach = max(0, math.sin(math.pi*phase/11+(0 if side < 0 else -.8)))
        if running:
            reach = math.sin(t+(0 if side < 0 else math.pi))*.5
        px = 18+side*3.6+(reach*10 if swipe or grab else reach*3)
        py = 31+bob-reach*(8 if swipe or grab else 2)
        paws.append((side, px, py, reach))
        p.line([(18+side*4.2, 25+bob), (px, py-1)], c.shade, 2.25)
        p.line([(18+side*4.1-.15, 24.5+bob), (px-.2, py-1.3)], c.fur, 1.6)
    _collar(p, 18, 23+bob)
    _face(p, c, 18.5+(1.2 if running or grab else 0), 13.9+bob,
          "blink" if pose == "blink" else "happy" if grab else "open", phase, .45 if running else 0)
    for side, px, py, reach in paws:
        _paw(p, c, px, py, raised=reach>.24 and (swipe or grab))
    if grab:
        x = 34.5-math.sin(math.pi*phase/11)*2
        p.line([(x+1, 31), (x+3, 30), (x+3, 28.5)], "b699b7", .18)
        p.ball(x, 31, 2.1, 1.3, "b7b4c8")
        p.ball(x-.9, 29.9, .7, .8, "d6c2d4")
        p.oval(x-1.5, 30.8, .2, .23, "6b5c79")


@lru_cache(maxsize=512)
def _cat(skin, pose, phase, left):
    p = SoftCanvas()
    c = COATS[skin]
    p.oval(20, 33.2, 12, 1.0, (111, 77, 126, 24))
    if pose in ("sleep", "drool", "loaf"):
        _sleep(p, c, phase, pose)
    elif pose == "curl":
        _curl(p, c, phase)
    else:
        _awake(p, c, phase, pose)
    return p.image(flip=left)


@lru_cache(maxsize=384)
def cat(skin, pose="sit", phase=0, left=False, width=80):
    image = _cat(skin, pose, phase % 12, False).scaled(width, round(width*.9))
    return image.mirrored() if left else image


@lru_cache(maxsize=96)
def portrait(skin, width=36):
    p = SoftCanvas(32, 30)
    _face(p, COATS[skin], 16, 17)
    return p.image(width, round(width*.94))


@lru_cache(maxsize=96)
def pointer(skin, style="paw", width=36):
    p = SoftCanvas(36, 36)
    c = COATS[skin]
    if style == "face":
        _face(p, c, 21, 21)
    elif style == "paw":
        p.ball(22, 25, 10.5, 8.5, c.fur, True)
        p.ball(22, 25, 8.6, 7.3, c.light, True)
        for x, y in ((12, 17), (18, 12), (25, 12), (31, 17)):
            p.ball(x, y, 3.6, 4.1, c.light, True)
            p.ball(x, y+.3, 2.1, 2.5, "f0afbe")
        p.ball(22, 25, 4.8, 4.4, "e49ab1")
        p.ball(19, 28, 3.6, 2.5, "f1b3c1")
        p.ball(25, 28, 3.6, 2.5, "f1b3c1")
    else:
        raise ValueError("未知光标样式")
    p.poly([(0, 0), (17, 6.5), (9.3, 9), (6.5, 17)], "766887")
    p.poly([(1, 1), (14.2, 6.3), (8.2, 8.1), (6.2, 14.1)], "fff4f4")
    return p.image().scaled(width, width)


@lru_cache(maxsize=12)
def arrow(width=24):
    p = SoftCanvas(20, 24)
    p.poly([(1, 0), (18, 14), (11, 14), (14, 21), (10, 23), (7, 16), (1, 21)], "947b9c")
    p.poly([(2, 2), (15, 13), (9, 13), (12, 20), (10, 21), (7, 14), (2, 18)], "fff1f5")
    return p.image(width)


@lru_cache(maxsize=24)
def heart(width=24):
    p = SoftCanvas(24, 24)
    p.ball(8, 9, 6, 6, "f7accb")
    p.ball(16, 9, 6, 6, "ec87b2")
    p.poly([(2.8, 11), (21.2, 11), (12, 22)], "ed98bc")
    p.line([(5, 7), (6, 5.8), (8, 5.5)], "ffe8f6", .65)
    return p.image(width, width)


def _butterfly(p, x, y, size, color, flap):
    span = size*(.4+.6*abs(flap))
    for side in (-1, 1):
        p.ball(x+side*span*.55, y-size*.27, span*.64, size*.52, color)
        p.ball(x+side*span*.42, y+size*.35, span*.46, size*.35, "c3c9ff")
        p.oval(x+side*span*.5, y-size*.35, span*.20, size*.23, "fff0ff")
    p.line([(x, y-size*.45), (x, y+size*.55)], "f9eaff", max(.15, size*.10))


@lru_cache(maxsize=48)
def magic(phase, width=200):
    p = SoftCanvas(80, 80, 2)
    t = phase/24*TAU
    for radius, color in ((29, (73, 89, 205, 30)), (27, (77, 131, 233, 70)),
                           (25, (131, 187, 255, 130))):
        points = [(40+math.cos(i/80*TAU)*radius, 49+math.sin(i/80*TAU)*radius*.42)
                  for i in range(81)]
        p.line(points, color, .38)
    colors = ("f2a9d2", "9bbcf8", "b9a4ed", "a8e5dc", "f5d0a6", "d4a4ea")
    for i, color in enumerate(colors):
        a = t+i/6*TAU
        x, y = 40+math.cos(a)*29, 37+math.sin(a)*22
        _butterfly(p, x, y, 3.4, color, math.sin(t*3+i))
        p.ball(x-2, y+4, .55, .55, "e4efff")
    for i in range(14):
        a = i*2.399+t*.45
        radius = 17+(i*7)%22
        x, y = 40+math.cos(a)*radius, 40+math.sin(a)*radius*.78
        p.oval(x, y, .35+(i%3)*.12, .35+(i%3)*.12, "d4dfff")
    return p.image().scaled(width, width)


@lru_cache(maxsize=16)
def hover_car(width=120):
    p = SoftCanvas(64, 32, 3)
    p.oval(31, 28, 24, 1.6, (126, 106, 193, 35))
    for x in (16, 48):
        p.ball(x, 23, 6.2, 5, "3f517b")
        p.ball(x, 23, 3.5, 3.1, "a9d7f5")
        p.ball(x-.6, 22.5, 1.8, 1.5, "eefbff")
    p.ball(32, 18, 27, 6.8, "718fcd")
    p.poly([(15, 16), (23, 6), (39, 5), (49, 15)], "8ca9e4")
    p.poly([(23, 7), (28, 7), (28, 14), (17, 14)], "e1effc")
    p.poly([(30, 7), (38, 7), (46, 14), (30, 14)], "c2def4")
    p.line([(10, 17), (53, 17)], "d8d9ff", .6)
    p.ball(54, 17, 3.2, 1, "e7faff")
    p.ball(8, 19, 2.5, 1, "f4b6d7")
    return p.image(width)


@lru_cache(maxsize=16)
def airplane(width=116):
    p = SoftCanvas(64, 40, 3)
    p.poly([(26, 23), (17, 37), (23, 37), (41, 21)], "9b9fdb")
    p.poly([(28, 19), (16, 4), (24, 5), (43, 20)], "e0c7e8")
    p.ball(33, 21, 26, 4.8, "ece4fb")
    p.poly([(51, 20), (47, 9), (52, 10), (59, 21)], "8ba8df")
    p.ball(9, 20, 5, 2.4, "b4cae9")
    for x in range(19, 43, 5):
        p.oval(x, 20, 1, 1.2, "91aacf")
    p.line([(15, 24), (52, 24)], "bdbbea", .24)
    return p.image(width)


def app_icon():
    import struct
    image = portrait(0, 128)
    entries, payload = [], bytearray()
    sizes = (16, 24, 32, 48, 64, 128, 256)
    for size in sizes:
        blob = image.smooth_scaled(size, size).png()
        entries.append(struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32,
                                   len(blob), 6+16*len(sizes)+len(payload)))
        payload.extend(blob)
    return struct.pack("<HHH", 0, 1, len(sizes))+b"".join(entries)+payload
