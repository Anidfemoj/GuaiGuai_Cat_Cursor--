import math
import random
from functools import lru_cache

from .drawing import Raster, rgba
from .soft import SoftCanvas


@lru_cache(maxsize=4)
def nursery(width, height):
    """Pink nebula with a deep-blue birth portal; vehicles animate separately."""
    p = SoftCanvas(450, 120, 1)
    for y in range(120):
        for x in range(450):
            t = y/119
            base = (255-8*t, 239-10*t, 247+5*t)
            glow = math.exp(-(((x-225)/83)**2+((y-68)/62)**2))*.78
            blue = (54, 74, 143)
            rgb = tuple(round(a*(1-glow)+b*glow) for a, b in zip(base, blue))
            p.raster.dot(x, y, rgb)
    for radius, color in ((49, "b2beec"), (44, "c1ccf4"), (37, "9aaee1")):
        points = [(225+math.cos(i/120*math.tau)*radius,
                   66+math.sin(i/120*math.tau)*radius*.77) for i in range(121)]
        p.line(points, color, .22)
    p.oval(225, 103, 59, 6, "b4b3dd")
    p.oval(225, 101, 51, 5, "d8d4f3")
    p.oval(225, 100, 42, 3.4, "f6e9fa")
    rand = random.Random(102)
    for _ in range(48):
        x, y = rand.randrange(16, 434), rand.randrange(25, 108)
        p.oval(x, y, .4+rand.random()*.5, .4+rand.random()*.5, "fff4ff")
    for x, y in ((145, 35), (291, 48), (175, 89), (280, 97), (333, 64)):
        p.line([(x-2, y), (x+2, y)], "fcf2ff", .18)
        p.line([(x, y-2), (x, y+2)], "fcf2ff", .18)
    return p.image(width, height)


def _cloud(p, x, y, size):
    for offset, color in ((2, "d1eeef"), (0, "fffef3")):
        for dx, dy, r in ((-8, 0, 5), (-2, -3, 7), (5, -1, 5), (10, 1, 3)):
            p.oval(x+dx*size, y+dy*size+offset, r*size, r*size, color)
        p.rect(round(x-12*size), y+offset, round(x+12*size), y+2+offset, color)


def _tree(p, x, y, size=1.):
    for dx, dy, r in ((-7, 0, 6), (-1, -4, 8), (7, 0, 6)):
        a, b, radius = x + dx*size, y + dy*size, r * size
        for lift, color in ((0, "63aa80"), (2, "87c982"), (4, "afdc82")):
            p.oval(a, b-lift, radius, radius*.92, color)
        p.rect(round(a)-2, round(b-radius)-2, round(a), round(b-radius)-2, "dcf29c")


def _fence(p, start, end, y):
    p.rect(start, y-6, end, y-3, "cc966d")
    p.rect(start, y-7, end, y-5, "ffe2aa")
    for x in range(start+3, end, 9):
        p.rect(x, y-10, x+4, y, "c68c68")
        p.rect(x, y-11, x+3, y-1, "ffe8bf")
        p.rect(x+1, y-12, x+2, y-1, "fff3cd")
        p.dot(x+2, y-6, "c99871")


def _flower(p, x, y, color):
    p.rect(x, y, x, y+4, "609968")
    p.rect(x+1, y+2, x+2, y+2, "609968")
    p.rect(x-1, y-2, x+1, y+2, color)
    p.rect(x-2, y-1, x+2, y+1, color)
    p.rect(x, y, x+1, y, "ffac38")


@lru_cache(maxsize=4)
def meadow(width, height):
    p = Raster(228, 84)
    rand = random.Random(1229)
    top, base = rgba("9adcf6"), rgba("fff6d3")
    for y in range(56):
        k = y / 55
        color = tuple(round(a*(1-k)+b*k) for a, b in zip(top, base))
        p.rect(0, y, 227, y, color)
    for radius, color in ((15, "fff6ba"), (13, "ffdc76"), (11, "ffe791")):
        p.oval(153, 22, radius, radius, color)
    for x, y, size in ((9, 28, 1.45), (55, 21, 1.), (80, 31, .57),
                       (169, 31, 1.03), (213, 30, 1.42)):
        _cloud(p, x, y, size)
    for x in range(p.w):
        far = round(46 - 4*math.sin(x/15) - 3*math.cos(x/24))
        mid = round(52 - 4*math.sin((x-10)/20) - 2*math.cos(x/7))
        p.rect(x, far, x, 66, "94d5b4")
        p.rect(x, far, x, far+1, "b0e4bc")
        p.rect(x, mid, x, 66, "80c18e")
        p.rect(x, mid, x, mid+3, "a5d88d")
    for x in range(-5, 234, 7):
        p.oval(x, 59, 6, rand.randint(4, 9), "77b780")
    _fence(p, 15, 76, 64)
    _fence(p, 154, 211, 64)
    for x, y, scale in ((27, 57, 1.), (9, 57, 1.7), (40, 62, .72),
                        (192, 60, .85), (218, 57, 1.65), (204, 59, 1.1)):
        _tree(p, x, y, scale)
    for y, color in ((61, "b8df78"), (63, "cee987"), (68, "b7df77"),
                     (74, "a4d675"), (81, "94ca6e")):
        p.rect(0, y, 227, 83, color)
    for _ in range(175):
        x, y = rand.randrange(228), rand.randrange(63, 84)
        shade = rand.choice(("94c867", "d9ee93", "ebf8ac"))
        p.rect(x, y, x+rand.randrange(1, 4), y, shade)
    for x, y in ((3, 68), (17, 62), (24, 69), (35, 76), (42, 64), (55, 72),
                 (67, 66), (80, 77), (145, 75), (157, 67), (174, 76), (180, 63),
                 (189, 67), (203, 76), (214, 65), (225, 70)):
        _flower(p, x, y, rand.choice(("fffaec", "fffaec", "ff99a3", "ffcc53")))
    for x, y in ((38, 35), (66, 12), (87, 22), (138, 37), (187, 21)):
        p.rect(x-1, y, x+1, y, "ffffec")
        p.rect(x, y-2, x, y+2, "ffffec")
    return p.image().scaled(width, height)
