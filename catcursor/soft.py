"""Cached shaded surfaces, rendered without image packages or a GPU."""
import math
from functools import lru_cache

from .drawing import Raster, rgba


@lru_cache(maxsize=384)
def sphere(rx, ry, color, fur=False):
    rx, ry = max(1, rx), max(1, ry)
    p = Raster(2*rx+4, 2*ry+4)
    rgb = rgba(color)[:3]
    for y in range(p.h):
        ny = (y-ry-1.5)/ry
        for x in range(p.w):
            nx = (x-rx-1.5)/rx
            radius = math.hypot(nx, ny)
            edge = (1-radius)*min(rx, ry)
            if fur and edge < 2:
                angle = math.atan2(ny, nx)
                edge += .4*math.sin(angle*41)+.22*math.cos(angle*73)
            alpha = max(0, min(255, round((edge+.7)*255)))
            if not alpha:
                continue
            nz = math.sqrt(max(0, 1-min(1, radius)**2))
            light = .70+.32*max(0, -.30*nx-.46*ny+.83*nz)
            glint = max(0, 1-math.hypot((nx+.28)*1.7, (ny+.35)*1.8))*15
            grain = (((x*19+y*37) ^ (x*y*3)) % 9-4)*.7 if fur else 0
            pixel = tuple(max(0, min(255, round(c*light+glint+grain))) for c in rgb)
            p.dot(x, y, pixel+(alpha,))
    return p


class SoftCanvas:
    def __init__(self, w=40, h=36, scale=4):
        self.scale = scale
        self.raster = Raster(round(w*scale), round(h*scale))

    def ball(self, x, y, rx, ry, color, fur=False):
        s = self.scale
        a, b = max(1, round(rx*s)), max(1, round(ry*s))
        self.stamp(sphere(a, b, color, fur), round(x*s)-a-2, round(y*s)-b-2)

    def stamp(self, raster, x, y):
        for j, row in enumerate(raster.rows):
            for i, color in enumerate(row):
                if color[3]:
                    self.raster.blend(x+i, y+j, color)

    def oval(self, x, y, rx, ry, color):
        s = self.scale
        self.raster.oval(x*s, y*s, rx*s, ry*s, color)

    def line(self, points, color, radius=.20):
        s = self.scale
        self.raster.line([(round(x*s), round(y*s)) for x, y in points], color, max(.5, radius*s))

    def poly(self, points, color):
        s = self.scale
        self.raster.poly([(round(x*s), round(y*s)) for x, y in points], color)

    def image(self, width=None, height=None, flip=False):
        image = self.raster.image(flip)
        return image.smooth_scaled(width, height) if width else image
