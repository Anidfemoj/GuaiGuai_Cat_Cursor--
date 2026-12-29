import struct
import zlib
from dataclasses import dataclass
from functools import cached_property, lru_cache

CLEAR = (0, 0, 0, 0)


@lru_cache(maxsize=512)
def rgba(value):
    if isinstance(value, tuple):
        return value if len(value) == 4 else value + (255,)
    return tuple(bytes.fromhex(value.lstrip("#"))) + (255,)


@dataclass(frozen=True)
class Image:
    w: int
    h: int
    data: bytes

    @cached_property
    def win_pixels(self):
        src = self.data
        dest = bytearray(len(src))
        dest[0::4], dest[1::4] = src[2::4], src[1::4]
        dest[2::4], dest[3::4] = src[0::4], src[3::4]
        for i, a in enumerate(src[3::4]):
            if 0 < a < 255:
                for j in range(i * 4, i * 4 + 3):
                    dest[j] = (dest[j] * a + 127) // 255
        return bytes(dest)

    def scaled(self, width, height=None):
        height = height or round(width * self.h / self.w)
        if (width, height) == (self.w, self.h):
            return self
        xs = [int((x + .5) * self.w / width) * 4 for x in range(width)]
        lines = []
        for y in range(self.h):
            row = self.data[y * self.w * 4:(y + 1) * self.w * 4]
            lines.append(b"".join(row[x:x+4] for x in xs))
        return Image(width, height, b"".join(
            lines[int((y + .5) * self.h / height)] for y in range(height)))

    def smooth_scaled(self, width, height=None):
        """Alpha-aware filtering for the soft 1.0.2 artwork."""
        width = max(1, round(width))
        height = max(1, round(height or width*self.h/self.w))
        if (width, height) == (self.w, self.h):
            return self
        xs = []
        for x in range(width):
            sx = max(0., min(self.w-1., (x+.5)*self.w/width-.5))
            ix = int(sx)
            xs.append((ix, min(ix+1, self.w-1), sx-ix))
        out = bytearray(width*height*4)
        for y in range(height):
            sy = max(0., min(self.h-1., (y+.5)*self.h/height-.5))
            iy, fy = int(sy), sy-int(sy)
            row0, row1 = iy*self.w*4, min(iy+1, self.h-1)*self.w*4
            for x, (ix, jx, fx) in enumerate(xs):
                samples = ((row0+ix*4, (1-fx)*(1-fy)), (row0+jx*4, fx*(1-fy)),
                           (row1+ix*4, (1-fx)*fy), (row1+jx*4, fx*fy))
                alpha = sum(self.data[i+3]*weight for i, weight in samples)
                index = (y*width+x)*4
                out[index+3] = round(alpha)
                if alpha:
                    for channel in range(3):
                        out[index+channel] = min(255, round(sum(
                            self.data[i+channel]*self.data[i+3]*weight
                            for i, weight in samples)/alpha))
        return Image(width, height, bytes(out))

    def mirrored(self):
        stride = self.w*4
        return Image(self.w, self.h, b"".join(
            b"".join(self.data[y+x:y+x+4] for x in range(stride-4, -1, -4))
            for y in range(0, len(self.data), stride)))

    def png(self):
        def chunk(tag, payload):
            return (struct.pack(">I", len(payload)) + tag + payload +
                    struct.pack(">I", zlib.crc32(tag + payload)))

        ihdr = struct.pack(">2I5B", self.w, self.h, 8, 6, 0, 0, 0)
        stride = self.w * 4
        pixels = b"".join(b"\0" + self.data[i:i+stride]
                          for i in range(0, len(self.data), stride))
        return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
                chunk(b"IDAT", zlib.compress(pixels, 4)) + chunk(b"IEND", b""))


class Raster:
    def __init__(self, w, h, fill=CLEAR):
        self.w, self.h = w, h
        self.rows = [[rgba(fill)] * w for _ in range(h)]

    def image(self, flip=False):
        return Image(self.w, self.h, b"".join(
            bytes(px) for row in self.rows for px in (reversed(row) if flip else row)))

    def dot(self, x, y, color):
        if 0 <= x < self.w and 0 <= y < self.h:
            self.rows[y][x] = rgba(color)

    def blend(self, x, y, color):
        if not (0 <= x < self.w and 0 <= y < self.h):
            return
        front = rgba(color)
        if front[3] == 255:
            self.rows[y][x] = front
        elif front[3]:
            back = self.rows[y][x]
            f = front[3]/255
            a = front[3] + back[3]*(1-f)
            self.rows[y][x] = tuple(round((front[k]*front[3]+back[k]*back[3]*(1-f))/a)
                                    for k in range(3)) + (round(a),)

    def rect(self, x0, y0, x1, y1, color):
        x0, x1 = max(0, x0), min(self.w - 1, x1)
        if x0 > x1:
            return
        line = [rgba(color)] * (x1 - x0 + 1)
        for y in range(max(y0, 0), min(self.h, y1 + 1)):
            self.rows[y][x0:x1 + 1] = line

    def oval(self, x, y, rx, ry, color):
        import math
        for j in range(math.ceil(y - ry), math.floor(y + ry) + 1):
            dx = rx * math.sqrt(max(0, 1 - ((j - y) / ry) ** 2))
            self.rect(math.ceil(x - dx), j, math.floor(x + dx), j, color)

    def line(self, points, color, radius=0):
        for (x, y), (a, b) in zip(points, points[1:]):
            count = max(abs(a - x), abs(b - y), 1)
            for i in range(count + 1):
                u = round(x + (a - x) * i / count)
                v = round(y + (b - y) * i / count)
                if radius:
                    self.oval(u, v, radius, radius, color)
                else:
                    self.dot(u, v, color)

    def poly(self, points, color):
        import math
        path = tuple(points) + (points[0],)
        ys = [p[1] for p in points]
        for y in range(min(ys), max(ys) + 1):
            xs = sorted(x + (a - x) * (y - j) / (k - j)
                        for (x, j), (a, k) in zip(path, path[1:])
                        if min(j, k) <= y < max(j, k))
            for left, right in zip(xs[::2], xs[1::2]):
                self.rect(math.ceil(left), y, math.floor(right), y, color)
        self.line(path, color)

    def outline(self, color, diagonal=False):
        pixels = set()
        offsets = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        if diagonal:
            offsets.extend([(1, 1), (1, -1), (-1, 1), (-1, -1)])
        for y, row in enumerate(self.rows):
            for x, pix in enumerate(row):
                if pix[3]:
                    for i, j in offsets:
                        u, v = x+i, y+j
                        if 0 <= u < self.w and 0 <= v < self.h and not self.rows[v][u][3]:
                            pixels.add((u, v))
        for x, y in pixels:
            self.dot(x, y, color)

    def stamp(self, other, x, y):
        for j, row in enumerate(other.rows):
            for i, c in enumerate(row):
                if c[3]:
                    self.dot(x + i, y + j, c)

    def sprite(self, x, y, rows, colors):
        for j, row in enumerate(rows):
            for i, symbol in enumerate(row):
                if symbol in colors:
                    self.dot(x+i, y+j, colors[symbol])
