from dataclasses import dataclass
from functools import lru_cache

from .drawing import Raster

INK = "422f3b"
EYE = "302433"
PINK = "ff958e"
CREAM = "fffbef"
BIB = "f3dfd1"
BELL = "ffcf52"
RIBBON = "f35c60"
HALO = (255, 255, 252, 210)


@dataclass(frozen=True)
class Coat:
    title: str
    fur: str
    stripe: str
    shade: str
    light: str
    patch: str


COATS = (
    Coat("橘白", "ffb252", "d86b2d", "ee8936", "ffcf76", "ffb252"),
    Coat("奶牛", "534e61", "373344", "403a4f", "756c81", "534e61"),
    Coat("蓝灰", "a3b4d0", "647693", "8091b0", "c8d5e9", "a3b4d0"),
    Coat("三花", "fffbef", "db6c32", "f4dfd1", "fffbef", "625565"),
)


@lru_cache(maxsize=64)
def _head(skin, expression="open", gaze=0):
    c = COATS[skin]
    face = Raster(27, 22)
    face.poly([(3, 10), (3, 2), (4, 1), (6, 1), (11, 6),
               (15, 6), (20, 1), (22, 1), (23, 2), (23, 10)], c.fur)
    face.oval(13, 12, 11.65, 7.9, c.fur)
    face.rect(5, 10, 21, 17, c.fur)
    for y, row in enumerate(face.rows):
        for x, pixel in enumerate(row):
            if not pixel[3]:
                continue
            color = c.fur
            if y > 15:
                color = c.shade
            if y < 7:
                color = c.light
            if skin == 3:
                color = ("ffb55d" if x < 12 and x + y < 24 else
                         c.patch if x > 15 and x - y > 6 else CREAM)
            if skin == 1 and ((x > 13 and y >= 9) or (x <= 13 and x+y >= 19)):
                color = CREAM
            if y >= 15 or (y >= 11 and abs(x-13) <= y-11):
                color = BIB if y >= 19 else CREAM
            face.dot(x, y, color)
    for side in (-1, 1):
        def at(x):
            return 13 + x * side

        face.poly([(at(9), 4), (at(9), 8), (at(6), 7)], PINK)
        face.line([(at(9), 4), (at(6), 7)], "b55959")
        if skin in (0, 2):
            face.rect(at(10)-1, 12, at(10)+1, 12, c.stripe)
            face.dot(at(9), 13, c.stripe)
        if skin != 1:
            face.line([(at(7), 3), (at(5), 5)], c.patch)
    if skin in (0, 2):
        for x, length in ((10, 2), (13, 3), (16, 2)):
            face.rect(x-1, 5, x, 5 + length-1, c.stripe)
            face.dot(x, 5+length, c.stripe)
    face.outline(INK)
    for sign in (-1, 1):
        eye = 13 + sign*5 + gaze
        if expression in ("sleep", "blink"):
            face.line([(eye-2, 13), (eye-1, 14), (eye+1, 14), (eye+2, 13)], EYE)
        elif expression == "happy":
            face.line([(eye-2, 13), (eye-1, 12), (eye+1, 12), (eye+2, 13)], EYE)
            face.rect(eye-1, 11, eye+1, 11, EYE)
        else:
            face.rect(eye-1, 11, eye+1, 14, EYE)
            face.rect(eye, 10, eye, 14, EYE)
            face.dot(eye-1, 11, "ffffff")
            face.dot(eye+1, 14, "664451")
        face.rect(12+sign*8, 15, 14+sign*8, 15, PINK)
        face.line([(13+sign*9, 14), (13+sign*12, 13)], INK)
        face.line([(13+sign*9, 16), (13+sign*12, 17)], INK)
    n = 13+gaze
    face.rect(n-1, 14, n+1, 14, "984b4e")
    face.dot(n, 15, INK)
    if expression == "happy":
        face.rect(n-1, 16, n+1, 17, INK)
        face.dot(n, 17, PINK)
    else:
        face.line([(n-2, 15), (n-1, 16), (n, 15), (n+1, 16), (n+2, 15)], INK)
    return face


def _tail(img, skin, points):
    c = COATS[skin]
    fur = c.patch if skin == 3 else c.fur
    img.line(points, INK, 3.15)
    img.line(points, fur, 2.15)
    for x, y in points[1:-1:2]:
        img.oval(x, y, 2.1, 1.1, c.stripe)
    img.oval(*points[-1], 2.1, 2.1, CREAM)


def _paw(img, x, y, rx=2.45, color=CREAM):
    img.oval(x, y, rx+1, 2.55, INK)
    img.oval(x, y, rx, 1.65, color)
    img.dot(x, y+1, "e1c4b9")


def _collar(img, x, y):
    img.rect(x-5, y, x+5, y+1, RIBBON)
    img.oval(x, y+1, 2.05, 2.05, INK)
    img.oval(x, y+1, 1.6, 1.6, BELL)
    img.dot(x-1, y, CREAM)
    img.dot(x, y+2, "bb662d")


def _sit(img, skin, phase, pose):
    c = COATS[skin]
    wag = (0, 1, 2, 1, 0, -1, -2, -1)[phase]
    _tail(img, skin, [(24, 29), (29, 28), (32, 25), (33, 22), (33+wag, 19)])
    img.oval(18, 24, 10.65, 8.4, INK)
    img.oval(18, 24, 9.65, 7.4, c.shade)
    img.oval(18, 25, 6.6, 6.2, CREAM)
    img.line([(12, 26), (13, 29)], INK)
    img.line([(24, 26), (23, 29)], INK)
    img.rect(18, 28, 18, 31, INK)
    _paw(img, 14, 30)
    jump = pose == "pounce"
    if jump:
        _paw(img, 26, 25, 2.7)
        img.dot(26, 25, PINK)
    else:
        _paw(img, 22, 30)
    bob = int(phase in (2, 3, 4, 5)) - int(jump)
    _collar(img, 18, 22+bob)
    expr = "happy" if jump else ("blink" if pose == "blink" else "open")
    img.stamp(_head(skin, expr), 5, 2+bob)


def _run(img, skin, phase, pose):
    c = COATS[skin]
    bob = (1, 0, -1, 0, 1, 0, -1, 0)[phase]
    wave = (0, 1, 2, 3, 2, 0, -1, -1)[phase]
    _tail(img, skin, [(14, 23+bob), (10, 21+bob), (7, 18),
                      (6, 15+wave), (5, 12+wave)])
    stride = (-4, -2, 2, 4, 3, 1, -2, -4)[phase]
    for back, x in ((True, 13), (False, 25)):
        far = x + (stride if back else -stride)
        _paw(img, far, 28 + int(phase in (3, 4, 5)), 2.55, c.shade)
    img.oval(18, 22+bob, 11.5, 7.5, INK)
    img.oval(18, 22+bob, 10.45, 6.55, c.fur if skin != 3 else "ffac58")
    img.oval(20, 25+bob, 7.4, 3.45, CREAM)
    for x in (11, 14, 17):
        img.line([(x, 18+bob), (x+1, 21+bob)], c.stripe)
    for back, x in ((True, 13), (False, 25)):
        foot_x = x + (-stride if back else stride)
        foot_y = 29+int(phase in (0, 1, 7))-int(phase in (3, 4, 5))
        img.line([(x, 25+bob), (foot_x, foot_y)], INK, 2.7)
        img.line([(x, 24+bob), (foot_x, foot_y)], c.fur, 1.65)
        _paw(img, foot_x+1, foot_y)
    _collar(img, 25, 22+bob)
    img.stamp(_head(skin, "happy" if pose == "leap" else "open", 1), 12, 2+bob)


def _sleep(img, skin, phase, left):
    c = COATS[skin]
    bob = int(phase in (3, 4, 5, 6))
    img.oval(24, 23+bob, 12.6, 8.85, INK)
    img.oval(24, 23+bob, 11.6, 7.85, c.fur)
    for x in (26, 30):
        img.line([(x, 16+bob), (x-1, 20+bob)], c.stripe)
    _paw(img, 10, 30)
    _paw(img, 17, 30)
    img.stamp(_head(skin, "sleep"), 1, 9+bob)
    _tail(img, skin, [(33, 24), (32, 27), (29, 29), (26, 30), (23, 30)])
    z = ("xxxx", "...x", "..x.", ".x..", "xxxx")
    if left:
        z = tuple(row[::-1] for row in z)
    for x, y in ((25, 8-bob), (31, 4-bob)):
        img.sprite(x, y, z, {"x": "555077"})


@lru_cache(maxsize=240)
def _cat(skin, pose, phase, left):
    img = Raster(40, 36)
    if pose in ("run", "leap"):
        _run(img, skin, phase, pose)
    elif pose == "sleep":
        _sleep(img, skin, phase, left)
    else:
        _sit(img, skin, phase, pose)
    img.outline(HALO)
    return img.image(left)


@lru_cache(maxsize=280)
def cat(skin, pose="sit", phase=0, left=False, width=80):
    return _cat(skin, pose, phase % 8, left).scaled(width)


@lru_cache(maxsize=32)
def portrait(skin, width=36):
    img = Raster(29, 25)
    img.stamp(_head(skin), 1, 2)
    img.outline(HALO)
    return img.image().scaled(width)


@lru_cache(maxsize=32)
def pointer(skin, style="paw", width=32):
    p = Raster(32, 32)
    c = COATS[skin]
    p.poly([(1, 1), (17, 8), (9, 10), (6, 17)], CREAM)
    p.line([(6, 15), (7, 9), (15, 8)], c.fur)
    if style == "face":
        p.stamp(_head(skin), 4, 8)
        p.outline(INK)
    elif style == "paw":
        p.oval(18, 21, 10.8, 8.7, c.fur if skin != 3 else "ffb962")
        p.oval(19, 21, 8.6, 7.1, CREAM)
        for i, (x, y) in enumerate(((8, 16), (13, 10), (20, 9), (26, 14))):
            p.oval(x, y, 3.7, 4.4, c.patch if skin == 3 and i % 2 else c.fur)
            p.oval(x, y, 2.55, 3.3, CREAM)
            p.oval(x, y, 1.8, 2.2, "ff898d")
            p.dot(x, y-1, "ffd7cf")
        p.oval(18, 20, 4.65, 4.65, "d9586f")
        p.oval(15, 23, 3.75, 2.7, "d9586f")
        p.oval(21, 23, 3.75, 2.7, "d9586f")
        p.oval(18, 20, 4.45, 3.8, "ff9296")
        p.oval(15, 22, 3.6, 2.6, "ff9296")
        p.oval(21, 22, 3.6, 2.6, "ff9296")
        p.rect(16, 18, 17, 18, "ffcdc3")
        p.outline(INK, diagonal=True)
    else:
        raise ValueError("未知光标样式")
    p.outline(HALO)
    return p.image().scaled(width)


@lru_cache(maxsize=12)
def arrow(width=24):
    p = Raster(18, 22)
    p.poly([(2, 1), (15, 13), (10, 13), (13, 19), (10, 20), (7, 14), (2, 18)], CREAM)
    p.outline(INK, diagonal=True)
    return p.image().scaled(width)


@lru_cache(maxsize=32)
def heart(width=22):
    p = Raster(13, 12)
    p.sprite(0, 0, (
        ".............",
        "..###...###..",
        ".#+++###+++#.",
        "#+ww+++++++=#",
        "#+w++++++++=#",
        "#+++++++++==#",
        ".#+++++++==#.",
        "..#+++++==#..",
        "...#+++==#...",
        "....#+==#....",
        ".....#=#.....",
        "......#......",
    ), {"#": "ae3f59", "+": "ff7985", "=": "f44d65", "w": "ffdce0"})
    p.outline(HALO)
    return p.image().scaled(width)


def app_icon():
    import struct
    base = Raster(30, 30)
    base.stamp(_head(0), 1, 4)
    base.outline(CREAM)
    img = base.image()
    sizes = (16, 24, 32, 48, 64, 128, 256)
    entries, payload = [], bytearray()
    for size in sizes:
        blob = img.scaled(size).png()
        entries.append(struct.pack("<BBBBHHII", size % 256, size % 256, 0, 0, 1, 32,
                                   len(blob), 6 + 16 * len(sizes) + len(payload)))
        payload.extend(blob)
    return struct.pack("<HHH", 0, 1, len(sizes)) + b"".join(entries) + payload
