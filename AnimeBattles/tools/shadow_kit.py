"""Shared pieces for Sung Jinwoo's shadow soldiers (summons_v21b.py): painters in the mod's clean block style (flat
cel tones, crisp painted lines - like Mahoraga), the glowing parts (eyes, runes) kept in a second model that is drawn
unlit, the pool of shadow they rise out of, and eased keyframe tracks for their animations."""
import math

import models as M
import sculpt as S
from models import layered, _put, dark, light, mix

VIO, VIO_L, VIO_D = (124, 98, 255), (200, 192, 255), (60, 44, 130)
POOL, POOL2 = (14, 9, 22), (34, 20, 58)


# ------------------------------------------------------------------ painters: f(face, px, w, h, base)
FRONT, BACK, SIDES4 = ("north",), ("south",), ("north", "south", "east", "west")


def P(base, *details):
    """A part in the clean style: flat tone per face, contact shadow, rim light, then the painted details."""
    return layered(base, list(details))


def hline(fy, col, faces=SIDES4, x0=0.0, x1=1.0, thick=1):
    def f(face, px, w, h, base):
        if face in faces:
            y = min(h - 1, int(h * fy))
            for x in range(int(w * x0), max(int(w * x0) + 1, int(round(w * x1)))):
                for t in range(thick):
                    _put(px, w, h, x, y + t, col)
    return f


def vline(fx, col, faces=FRONT, y0=0.0, y1=1.0, thick=1):
    def f(face, px, w, h, base):
        if face in faces:
            x = min(w - 1, int(w * fx))
            for y in range(int(h * y0), max(int(h * y0) + 1, int(round(h * y1)))):
                for t in range(thick):
                    _put(px, w, h, x + t, y, col)
    return f


def rim_bottom(col, faces=SIDES4, rows=1):
    def f(face, px, w, h, base):
        if face in faces:
            for x in range(w):
                for r in range(rows):
                    _put(px, w, h, x, h - 1 - r, col)
    return f


def rim_top(col, faces=SIDES4, rows=1):
    def f(face, px, w, h, base):
        if face in faces:
            for x in range(w):
                for r in range(rows):
                    _put(px, w, h, x, r, col)
    return f


def border(col, faces=FRONT):
    def f(face, px, w, h, base):
        if face in faces:
            for x in range(w):
                _put(px, w, h, x, 0, col); _put(px, w, h, x, h - 1, col)
            for y in range(h):
                _put(px, w, h, 0, y, col); _put(px, w, h, w - 1, y, col)
    return f


def vee(col, fy0, fy1, faces=FRONT):
    """A V (the lower edge of a breastplate's pectoral plates) from the top corners to the middle."""
    def f(face, px, w, h, base):
        if face in faces:
            for x in range(w):
                t = abs(x - (w - 1) / 2) / max(1, (w - 1) / 2)
                _put(px, w, h, x, int(h * (fy1 + (fy0 - fy1) * t)), col)
    return f


def dots(col, pts, faces=FRONT):
    def f(face, px, w, h, base):
        if face in faces:
            for fx, fy in pts:
                _put(px, w, h, int(w * fx), int(h * fy), col)
    return f


def streaks(col, every=3, faces=SIDES4, y0=0.0, y1=1.0, offset=0):
    """Vertical strands (hair, plume, cloth folds)."""
    def f(face, px, w, h, base):
        if face in faces:
            for x in range(offset % every, w, every):
                for y in range(int(h * y0), int(h * y1)):
                    _put(px, w, h, x, y, col)
    return f


def flat(col):
    """Glow material: one colour on every face (it is drawn unlit), a white-hot core on the front."""
    def p(face, img):
        w, h = img.size
        px = img.load()
        for y in range(h):
            for x in range(w):
                px[x, y] = col + (255,)
    return p


def glow_core(col, core):
    def p(face, img):
        w, h = img.size
        px = img.load()
        for y in range(h):
            for x in range(w):
                inner = 0 < x < w - 1 and (h <= 2 or 0 < y < h - 1)
                px[x, y] = (core if inner and face == "north" else col) + (255,)
    return p


# ------------------------------------------------------------------ two models: the body and its glow
class Shade:
    """A shadow's model under construction: .m is the lit body, .g the glowing parts (same bones)."""

    def __init__(self, pivots, parents, rest=None):
        self.m, self.g = M.Model(), M.Model()
        bones = S.bones_from(pivots, parents)
        for b in bones:
            if rest and b["name"] in rest:
                b["rotation"] = rest[b["name"]]
        self.m.bones = bones
        self.g.bones = [dict(b) for b in bones]

    def box(self, bone, frm, size, paint, **kw):
        self.m.box(bone, frm, size, paint, **kw)

    def at(self, bone, center, size, paint, rot=None):
        S.box_at(self.m, bone, center, size, paint, rot=rot)

    def glow(self, bone, center, size, col, core=None, rot=None):
        S.box_at(self.g, bone, center, size, glow_core(col, core) if core else flat(col), rot=rot)

    def pool(self, r):
        """The pool of shadow on the ground it rises out of (bone "pool", hidden except while it rises or sinks):
        a black-violet disc with a glowing violet ring."""
        for k in range(4):
            S.box_at(self.m, "pool", [0, 0.15, 0], [2 * r, 0.25, 2 * r * 0.42], P(POOL), rot=[0, 45 * k, 0])
        for k in range(4):
            S.box_at(self.m, "pool", [0, 0.25, 0], [1.4 * r, 0.25, 1.4 * r * 0.42], P(POOL2), rot=[0, 22.5 + 45 * k, 0])
        n = 16
        for i in range(n):
            a = 2 * math.pi * i / n
            S.box_at(self.g, "pool", [math.cos(a) * r * 0.97, 0.3, math.sin(a) * r * 0.97], [2 * math.pi * r / n + 0.2, 0.3, 0.6],
                     flat(VIO if i % 2 else VIO_L), rot=[0, -math.degrees(a) + 90, 0])
        for i in range(6):  # wisps of shadow licking up from the ring
            a = 2 * math.pi * (i + 0.3) / 6
            S.box_at(self.m, "pool", [math.cos(a) * r * 0.8, 1.2, math.sin(a) * r * 0.8], [1.2, 2.4, 1.2], P(POOL2), rot=[0, 30 * i, 8])


# ------------------------------------------------------------------ animation tracks
def _ease(f, kind):
    if kind == "lin":
        return f
    if kind == "in":
        return f * f * f
    if kind == "out":
        return 1 - (1 - f) ** 3
    if kind == "back":  # overshoots, then settles
        c = 1.7
        return 1 + (c + 1) * (f - 1) ** 3 + c * (f - 1) ** 2
    return 4 * f * f * f if f < 0.5 else 1 - (-2 * f + 2) ** 3 / 2   # in-out


def track(keys, step=0.05):
    """Eased keyframes: keys = [(t, value), (t, value, ease-into-this-key), ...]; value a number (uniform scale) or a
    3-vector. Sampled densely so the game's linear blend between samples reads as smooth easing."""
    keys = [(k[0], k[1] if isinstance(k[1], (list, tuple)) else [k[1]] * 3, k[2] if len(k) > 2 else "io") for k in keys]
    out = {}

    def put(t, v):
        out[f"{round(t, 3)}"] = [round(x, 2) for x in v]
    put(keys[0][0], keys[0][1])
    for (t0, v0, _), (t1, v1, e) in zip(keys, keys[1:]):
        n = max(1, int(round((t1 - t0) / step)))
        for i in range(1, n + 1):
            f = _ease(i / n, e)
            put(t0 + (t1 - t0) * i / n, [a + (b - a) * f for a, b in zip(v0, v1)])
    return out


def cycle(length, fn, step=0.05):
    """A looping track sampled from fn(phase 0..1) -> 3-vector."""
    n = max(2, int(round(length / step)))
    return {f"{round(length * i / n, 3)}": [round(x, 2) for x in fn(i / n)] for i in range(n + 1)}


def anim(length, bones, loop="hold_on_last_frame"):
    a = {"loop": loop, "bones": bones}
    if length:
        a["animation_length"] = length
    return a


def sinw(ph, amp, k=1.0, off=0.0):
    return amp * math.sin(2 * math.pi * (ph * k + off))


def rise(depth, t_end=1.0, extra=None):
    """ARISE: the pool of shadow spreads, the soldier climbs out of it head first (bowed, then straightening), the
    pool closes. Held on its last frame: everything at rest, the pool gone."""
    b = {
        "pool": {"scale": track([(0, 0.0), (0.22, 1.08, "out"), (0.3, 1.0), (t_end - 0.22, 1.0), (t_end, 0.0, "in")])},
        "root": {"position": track([(0, [0, -depth, 0]), (0.12, [0, -depth, 0]), (t_end - 0.18, [0, 0.8, 0], "out"), (t_end - 0.05, [0, 0, 0])])},
        "body": {"rotation": track([(0, [24, 0, 0]), (0.3, [24, 0, 0]), (t_end - 0.1, [0, 0, 0])])},
        "head": {"rotation": track([(0, [20, 0, 0]), (0.45, [20, 0, 0]), (t_end - 0.05, [0, 0, 0])])},
    }
    for k, v in (extra or {}).items():
        b[k] = v
    return anim(t_end, b)


def sink(depth, t_end=0.45, extra=None):
    """Dismissed or slain: the pool opens under it and it sinks back into the shadow."""
    b = {
        "pool": {"scale": track([(0, 0.0), (0.1, 1.0, "out"), (t_end - 0.05, 1.0), (t_end, 0.0)])},
        "root": {"position": track([(0, [0, 0, 0]), (0.06, [0, 0.6, 0]), (t_end - 0.05, [0, -depth, 0], "in"), (t_end, [0, -depth, 0])])},
        "body": {"rotation": track([(0, [0, 0, 0]), (t_end - 0.05, [16, 0, 0])])},
    }
    for k, v in (extra or {}).items():
        b[k] = v
    return anim(t_end, b)
