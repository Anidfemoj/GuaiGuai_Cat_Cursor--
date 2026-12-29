import json
import math
import os
import tempfile
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Optional, Tuple

from .catalog import PET_COUNT

Point = Tuple[int, int]
Bounds = Tuple[int, int, int, int]
CAT_WIDTHS = (48, 80, 112)
CURSOR_WIDTHS = (28, 36, 48)
SPEEDS = (430, 850, 1460)


@dataclass
class Settings:
    mode: str = "follow"
    skin: int = 0
    cat_size: int = 1
    speed: int = 1
    cursor_size: int = 1
    style: str = "paw"
    hearts: bool = True
    wheel_fx: bool = True

    @classmethod
    def load(cls, path: Path):
        allowed = dict(mode=("follow", "cursor"), skin=range(PET_COUNT), cat_size=range(3),
                       speed=range(3), cursor_size=range(3), style=("paw", "face"),
                       hearts=(True, False), wheel_fx=(True, False))
        result = cls()
        try:
            raw = json.loads(path.read_text("utf-8"))
        except (OSError, ValueError, RecursionError):
            return result
        if isinstance(raw, dict):
            for f in fields(result):
                value = raw.get(f.name)
                if type(value) is f.type and value in allowed[f.name]:
                    setattr(result, f.name, value)
        return result

    def save(self, path: Path):
        path.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile("w", dir=path.parent, prefix="settings-",
                                         suffix=".tmp", encoding="utf-8", delete=False) as f:
            temp = Path(f.name)
            try:
                json.dump(asdict(self), f, ensure_ascii=False, indent=2)
                f.write("\n")
            except Exception:
                f.close()
                temp.unlink(missing_ok=True)
                raise
        try:
            os.replace(temp, path)
        finally:
            temp.unlink(missing_ok=True)


def clamp(n, low, high):
    return max(low, min(n, high))


@dataclass(frozen=True)
class Pose:
    x: int
    y: int
    state: str
    phase: int
    left: bool
    moving: bool


class Gestures:
    """Immediate single press; upgrade the second press using Windows' limits."""
    def __init__(self, interval=.5, distance=(4, 4)):
        self.interval, self.distance = interval, distance
        self.reset()

    def reset(self):
        self.last = None
        self.point = (0, 0)

    def press(self, now, point):
        double = (self.last is not None and 0 <= now-self.last <= self.interval
                  and all(abs(a-b) <= limit for a, b, limit in
                          zip(point, self.point, self.distance)))
        self.last, self.point = (None if double else now), point
        return "grab" if double else "swipe"


class Chase:
    def __init__(self):
        self.last: Optional[float] = None
        self.monitor: Optional[Bounds] = None
        self.x = self.y = self.stride = 0.0
        self.side = 1
        self.turn_at = 0
        self.edge_side = 0
        self.last_motion = 0.
        self.jump = -1.
        self.anchor = None
        self.action = None
        self.action_at = -10.

    def reset(self):
        self.last = self.monitor = self.anchor = None
        self.jump = -1.
        self.action = None

    def react(self, now, action):
        if action not in ("swipe", "grab", "curl"):
            raise ValueError("未知的萌宠动作")
        self.action, self.action_at = action, now
        self.last_motion = now
        if action == "grab":
            self.jump = now

    def step(self, now: float, target: Point, bounds: Bounds,
             width: int, speed: float, click: bool = False, gesture=None) -> Pose:
        px, py = target
        x0, y0, x1, y1 = bounds
        height = round(width * .9)
        dt = 0 if self.last is None else clamp(now - self.last, 0, .06)
        fresh = self.monitor != bounds or self.last is None
        self.last, self.monitor = now, bounds
        gap = round(width * .65) + 5
        margin = gap + width / 2
        if fresh:
            self.side = 1 if px >= (x0+x1) / 2 else -1
            self.turn_at = px
            self.edge_side = 0
        advance = (px-self.turn_at) * self.side
        if advance >= 0:
            self.turn_at = px
        elif advance < -width*.48:
            self.side = -self.side
            self.turn_at = px
        if px < x0+margin:
            self.edge_side = -1
        elif px > x1-margin:
            self.edge_side = 1
        elif min(px-x0, x1-px) > margin + width*.25:
            self.edge_side = 0
        side = self.edge_side or self.side
        tx = clamp(px - side*gap, x0 + width/2, x1 - width/2)
        ty = clamp(py + height*.38 + 4, y0 + height/2, y1 - height/2)
        if fresh:
            self.x, self.y = tx, ty
            self.jump = -1.
            self.last_motion = now
            if self.action and now-self.action_at > 1.16:
                self.action = None
        if self.anchor is None or math.dist(self.anchor, target) >= 3:
            self.anchor, self.last_motion = target, now
        if gesture is not None or click:
            self.react(now, gesture or "swipe")
        dx, dy = tx-self.x, ty-self.y
        distance = math.hypot(dx, dy)
        if distance > 1:
            gain = 1 - math.exp(-dt * (8 + speed / 110))
            reach = min(distance * gain, dt * (speed + max(distance-350, 0) * 1.5))
            self.x += dx * reach / distance
            self.y += dy * reach / distance
            self.stride += min(reach / max(4, width * .16), dt * 24)
        else:
            self.x, self.y = tx, ty

        running = distance > width*.105
        elapsed = now - self.action_at
        duration = {"swipe": .52, "grab": .78, "curl": 1.16}.get(self.action, 0)
        reacting = 0 <= elapsed < duration
        jumping = reacting and self.action == "grab"
        idle = max(0., now - self.last_motion)
        if reacting:
            state = self.action
            phase = min(11, int(elapsed/duration*12))
        elif running:
            self.last_motion = now
            state = "run"
            phase = int(self.stride) % 12
        elif idle > 6:
            state = "drool" if 8.5 < idle % 14 < 10.4 else "sleep"
            phase = int(idle * 3.2) % 12
        elif idle > 3.3:
            state, phase = "loaf", int(idle * 3.2) % 12
        else:
            state = "blink" if 2.15 < idle % 2.9 < 2.32 else "sit"
            phase = int(idle * 5) % 12
        lift = math.sin(math.pi * elapsed / .78) * height * .30 if jumping else 0
        x = round(clamp(self.x-width/2, x0, x1-width))
        y = round(clamp(self.y-height/2-lift, y0, y1-height))
        left = dx < 0 if running and abs(dx) > width*.1 else side < 0
        return Pose(x, y, state, phase, left, running or reacting or distance > 1)


class ClickEffect:
    def __init__(self):
        self.start = -1.
        self.xy = (0, 0)
        self.bounds = (0, 0, 0, 0)
        self.scale = 1.

    def press(self, now: float, target: Point, bounds: Bounds, scale: float):
        self.start, self.xy, self.bounds, self.scale = now, target, bounds, scale

    def frame(self, now):
        t = (now - self.start) / .59
        if not 0 <= t < 1:
            return None
        left, top, right, bottom = self.bounds
        x, y = self.xy
        size = round(24 * self.scale)
        drift = math.sin(1.6 * math.pi * t) * 6 * self.scale
        vertical = (14 + 48*(1 - (1-t)**2)) * self.scale
        x = x+drift-size/2 + (12 if x < right-32 else -12)*self.scale
        y = y + vertical if y - top < 86*self.scale else y - vertical - size
        strength = min(1., t*12 + .35, (1-t)*2.6)
        return (round(clamp(x, left, right-size)), round(clamp(y, top, bottom-size)),
                size, round(strength*255))


class MagicEffect:
    def __init__(self):
        self.start = -10.
        self.center = (0, 0)
        self.bounds = (0, 0, 0, 0)
        self.scale = 1.
        self.direction = 1

    def press(self, now, center, bounds, scale, direction=1):
        self.start, self.center, self.bounds = now, center, bounds
        self.scale, self.direction = scale, 1 if direction >= 0 else -1

    def frame(self, now):
        progress = (now-self.start)/1.32
        if not 0 <= progress < 1:
            return None
        l, t, r, b = self.bounds
        size = min(round(200*self.scale), r-l, b-t)
        x, y = self.center
        alpha = round(255*min(1., progress*8+.5, (1-progress)*4))
        phase = int(progress*24) % 24
        if self.direction < 0:
            phase = 23-phase
        return (round(clamp(x-size/2, l, r-size)),
                round(clamp(y-size/2, t, b-size)), size, phase, alpha)
