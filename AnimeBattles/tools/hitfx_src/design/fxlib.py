"""Vector hit-spark renderer (original designs). Unit space: cell spans [-1,1]; +x = hit direction."""
import math, random
import numpy as np
from PIL import Image, ImageDraw

CELL = 128      # sprite cell size (px)
SS = 4          # supersampling
OPACITY = 0.60  # baked final opacity
RENDER = {'size': CELL}  # runtime render size (vector art -> any resolution)

# palettes: outer = tintable spike layer (fill, outline); inner = light-blue core layer
PALETTES = {
    "default": dict(fill=(255, 255, 255), line=(96, 160, 228), inner=(160, 214, 255), spark=(255, 255, 255)),
    "gold":    dict(fill=(255, 214, 92),  line=(196, 120, 10), inner=(255, 246, 200), spark=(255, 236, 150)),
    "red":     dict(fill=(255, 92, 84),   line=(160, 20, 28),  inner=(255, 210, 200), spark=(255, 170, 160)),
    "purple":  dict(fill=(196, 128, 255), line=(98, 40, 180),  inner=(236, 214, 255), spark=(220, 190, 255)),
    "blue":    dict(fill=(96, 176, 255),  line=(20, 80, 196),  inner=(210, 236, 255), spark=(170, 214, 255)),
}


class Frame:
    """One frame: draws groups with per-group alpha onto an outer and inner layer."""
    def __init__(self, pal, size=None, ss=SS):
        size = size or RENDER['size']
        self.pal = pal
        self.N = size * ss
        self.size = size
        self.ss = ss
        self.img = Image.new("RGBA", (self.N, self.N), (0, 0, 0, 0))

    def px(self, x, y):
        return ((x + 1) * 0.5 * self.N, (y + 1) * 0.5 * self.N)

    def unit(self, pixels):  # final-res pixels -> unit length
        return pixels * 2.0 / self.size

    def group(self, alpha, fn):
        """fn(draw_outer, draw_inner) draws polygons; layers composited outer then inner."""
        if alpha <= 0.01:
            return
        outer = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        inner = Image.new("RGBA", self.img.size, (0, 0, 0, 0))
        do, di = ImageDraw.Draw(outer), ImageDraw.Draw(inner)
        fn(self, do, di)
        layer = Image.alpha_composite(outer, inner)
        if alpha < 0.999:
            a = np.asarray(layer).copy()
            a[..., 3] = (a[..., 3].astype(np.float32) * alpha).astype(np.uint8)
            layer = Image.fromarray(a)
        self.img = Image.alpha_composite(self.img, layer)

    def poly(self, d, pts, col):
        if len(pts) >= 3:
            d.polygon([self.px(x, y) for x, y in pts], fill=col + (255,))

    def finish(self, opacity=OPACITY):
        im = self.img.convert("RGBa").reduce(self.ss).convert("RGBA")
        a = np.asarray(im).astype(np.float32)
        a[..., 3] *= opacity
        # colour-bleed fully transparent pixels to avoid dark fringes under bilinear filtering
        z = a[..., 3] < 1
        a[z, 0:3] = np.array(self.pal["fill"], np.float32)
        return Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8))


# ---------------------------------------------------------------- primitives
def diamond(cx, cy, ang, r0, r1, hw, waist=0.3):
    """Sharp two-ended spike from radius r0 to r1 along ang, max half-width hw at waist."""
    u = (math.cos(ang), math.sin(ang)); v = (-u[1], u[0])
    rm = r0 + (r1 - r0) * waist
    return [(cx + u[0] * r0, cy + u[1] * r0),
            (cx + u[0] * rm + v[0] * hw, cy + u[1] * rm + v[1] * hw),
            (cx + u[0] * r1, cy + u[1] * r1),
            (cx + u[0] * rm - v[0] * hw, cy + u[1] * rm - v[1] * hw)]


def spike(F, do, di, cx, cy, ang, r0, r1, hw, core=True, waist=0.3, outline=True):
    if r1 - r0 < 0.01 or hw <= 0.0005:
        return
    o = max(2.0 / 128, F.unit(0.9))  # 1 final px outline
    if outline:
        F.poly(do, diamond(cx, cy, ang, r0 - o * 1.4, r1 + o * 2.2, hw + o, waist), F.pal["line"])
    F.poly(do, diamond(cx, cy, ang, r0, r1, hw, waist), F.pal["fill"])
    if core:
        L = r1 - r0
        F.poly(di, diamond(cx, cy, ang, r0 + L * 0.10, r0 + L * 0.62, hw * 0.42, 0.35), F.pal["inner"])


def inner_spike(F, di, cx, cy, ang, r0, r1, hw, waist=0.3):
    if r1 - r0 < 0.01 or hw <= 0.0005:
        return
    F.poly(di, diamond(cx, cy, ang, r0, r1, hw, waist), F.pal["inner"])


def band(F, d, center, a, b, rot, t0, t1, w_fn, col, n=80):
    """Elliptical arc band from param t0..t1 (radians). w_fn(s, theta) -> half-width (unit)."""
    cx, cy = center
    cr, sr = math.cos(rot), math.sin(rot)
    outer, inner = [], []
    for i in range(n + 1):
        s = i / n
        t = t0 + (t1 - t0) * s
        ex, ey = a * math.cos(t), b * math.sin(t)
        # normal of ellipse
        nx, ny = b * math.cos(t), a * math.sin(t)
        ln = math.hypot(nx, ny) or 1
        nx, ny = nx / ln, ny / ln
        w = max(0.0, w_fn(s, t))
        for lst, sgn in ((outer, 1), (inner, -1)):
            px_, py_ = ex + nx * w * sgn, ey + ny * w * sgn
            lst.append((cx + px_ * cr - py_ * sr, cy + px_ * sr + py_ * cr))
    F.poly(d, outer + inner[::-1], col)


def taper(s, head=0.7):
    """0 at both ends, peak at `head` (sharp tips)."""
    if s < head:
        return math.sin(0.5 * math.pi * s / head) ** 1.2
    return math.cos(0.5 * math.pi * (s - head) / (1 - head)) ** 0.9


# ---------------------------------------------------------------- compound shapes
class StarSpec:
    def __init__(self, n=8, R=0.66, hole=0.20, hw=0.085, short=0.52, shw=0.055,
                 jitter=0.14, ajit=0.05, rot=None, seed=1, bias_dir=0.0, bias=0.10,
                 alt=0.0):
        self.n, self.R, self.hole, self.hw, self.short, self.shw = n, R, hole, hw, short, shw
        rng = random.Random(seed)
        self.rot = rng.uniform(0, 2 * math.pi / n) if rot is None else rot
        self.lens, self.angs = [], []
        for i in range(n):
            a = self.rot + 2 * math.pi * i / n + rng.uniform(-ajit, ajit)
            f = 1 + rng.uniform(-jitter, jitter) + bias * math.cos(a - bias_dir)
            if alt and i % 2:
                f *= (1 - alt)
            self.angs.append(a); self.lens.append(f)
        self.slens = [1 + rng.uniform(-jitter, jitter) for _ in range(n)]


def draw_star(F, do, di, sp, cx, cy, scale=1.0, width=1.0, hollow=0.0, shorts=True, core=True,
              shorts_hollow=None, spin=0.0):
    """hollow: 0..1 fraction of each spike eaten from the inside (decay)."""
    R = sp.R * scale
    r0 = sp.hole * R
    sh = hollow if shorts_hollow is None else shorts_hollow
    if shorts:
        step = math.pi / sp.n
        for a, l in zip(sp.angs, sp.slens):
            r1 = r0 * 1.05 + (R - r0) * sp.short * l
            rs = r0 * 1.05 + (r1 - r0 * 1.05) * sh
            inner_spike(F, di, cx, cy, a + step + spin, rs, r1, sp.shw * scale * width * (1 - 0.5 * sh))
    for a, l in zip(sp.angs, sp.lens):
        r1 = R * l
        rs = r0 + (r1 - r0) * hollow
        spike(F, do, di, cx, cy, a + spin, rs, r1, sp.hw * scale * width * (1 - 0.45 * hollow), core=core and hollow < 0.35)


def make_sparks(seed, n, dir_=0.0, spread=math.pi, bias=0.0):
    rng = random.Random(seed)
    out = []
    for i in range(n):
        a = dir_ + rng.uniform(-spread, spread)
        if bias:
            a = dir_ + (a - dir_) * (1 - bias)
        out.append((a, rng.uniform(0.85, 1.15), rng.uniform(0.7, 1.3)))
    return out


def draw_sparks(F, do, di, sparks, cx, cy, dist, size, life=1.0):
    """Tiny radial streak-diamonds flying out. life 1->0 shrinks them."""
    for a, dk, sk in sparks:
        d = dist * dk
        L = size * sk * life
        r0, r1 = d, d + L
        if r1 > 0.98:
            continue
        hw = L * 0.22
        spike(F, do, di, cx, cy, a, r0, r1, hw, core=False, waist=0.4, outline=life > 0.45)


def crescent(F, do, di, center, rad, a0, a1, thick, head=0.7, inner=True, erode=0.0, grow=1.0, squash=1.0, rot=0.0):
    """Sharp crescent arc from angle a0 to a1 (tail->head). erode wipes from tail; grow reveals to head."""
    s0, s1 = erode, min(1.0, grow)
    if s1 - s0 < 0.02:
        return
    t0 = a0 + (a1 - a0) * s0
    t1 = a0 + (a1 - a0) * s1

    def wf(s, t, k=1.0):
        ss_ = s0 + (s1 - s0) * s
        # taper relative to visible window so both visible ends stay sharp
        return thick * k * taper(s, head) * (0.55 + 0.45 * ss_)
    o = max(2.0 / 128, F.unit(0.9))
    band(F, do, center, rad, rad * squash, rot, t0, t1, lambda s, t: wf(s, t) + o * taper(s, head) ** 0.3, F.pal["line"])
    band(F, do, center, rad, rad * squash, rot, t0, t1, wf, F.pal["fill"])
    if inner:
        band(F, di, center, rad, rad * squash, rot, t0 + (t1 - t0) * 0.15, t1 - (t1 - t0) * 0.12,
             lambda s, t: wf(s, t, 0.38), F.pal["inner"])
