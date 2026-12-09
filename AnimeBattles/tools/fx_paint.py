"""Small painting kit for the effect textures (soft glows, gradients, swirls, lightning), drawn supersampled with
numpy and PIL and filtered down, so a 64 px sprite still has smooth anime-style falloffs.

Layers are premultiplied float arrays (h, w, 4) in 0..1 at SS x the final size; `done()` returns a straight-alpha
PIL image of the final size."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

SS = 4


def hexc(h, a=1.0):
    h = h.lstrip("#")
    return (int(h[0:2], 16) / 255, int(h[2:4], 16) / 255, int(h[4:6], 16) / 255, a)


class Canvas:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.W, self.H = w * SS, h * SS
        self.px = np.zeros((self.H, self.W, 4), np.float32)
        yy, xx = np.mgrid[0:self.H, 0:self.W].astype(np.float32)
        self.u = (xx + 0.5) / self.W     # 0..1 across
        self.v = (yy + 0.5) / self.H     # 0..1 down

    # -- coordinates centred on (cx, cy) in 0..1 units of the width / height
    def polar(self, cx=0.5, cy=0.5):
        dx, dy = (self.u - cx) * 2, (self.v - cy) * 2 * self.H / self.W
        return np.hypot(dx, dy), np.arctan2(dy, dx)

    def layer(self, rgb, alpha):
        """a premultiplied layer from a colour (tuple or (h, w, 3) array) and an alpha map"""
        a = np.clip(alpha, 0, 1).astype(np.float32)[..., None]
        c = np.broadcast_to(np.asarray(rgb, np.float32)[..., :3], (self.H, self.W, 3))
        return np.concatenate([c * a, a], axis=2)

    def over(self, lay):
        self.px = lay + self.px * (1 - lay[..., 3:4])
        return self

    def add(self, lay):
        """additive light: colour adds, alpha screens (kept premultiplied-valid)"""
        a = self.px[..., 3:4] + lay[..., 3:4] - self.px[..., 3:4] * lay[..., 3:4]
        rgb = np.minimum(self.px[..., :3] + lay[..., :3], a)
        self.px = np.concatenate([rgb, a], axis=2)
        return self

    def mask(self, draw_fn, blur=0.0):
        """a 0..1 mask painted with PIL at the supersampled size; draw_fn(ImageDraw, scale) with coordinates in final px"""
        im = Image.new("L", (self.W, self.H), 0)
        draw_fn(ImageDraw.Draw(im), SS)
        if blur:
            im = im.filter(ImageFilter.GaussianBlur(blur * SS))
        return np.asarray(im, np.float32) / 255.0

    def done(self):
        im = Image.fromarray((np.clip(self.px, 0, 1) * 255 + 0.5).astype(np.uint8), "RGBA")
        im = im.resize((self.w, self.h), Image.LANCZOS)
        a = np.asarray(im, np.float32)
        al = a[..., 3:4]
        rgb = np.where(al > 0, a[..., :3] * 255.0 / np.maximum(al, 1), 0)
        out = np.concatenate([np.clip(rgb, 0, 255), al], axis=2).astype(np.uint8)
        return Image.fromarray(out, "RGBA")


def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


def ramp(x, stops):
    """piecewise-linear colour ramp: stops = [(pos, (r, g, b, a)), ...] -> (h, w, 4) straight colour"""
    x = np.clip(x, stops[0][0], stops[-1][0])
    out = np.zeros(x.shape + (4,), np.float32)
    for (p0, c0), (p1, c1) in zip(stops, stops[1:]):
        m = (x >= p0) & (x <= p1)
        f = ((x - p0) / max(p1 - p0, 1e-6))[m][..., None]
        out[m] = np.asarray(c0, np.float32) * (1 - f) + np.asarray(c1, np.float32) * f
    return out


def ramp_layer(cv, x, stops):
    c = ramp(x, stops)
    return cv.layer(c[..., :3], c[..., 3])


def noise(w, h, cells, seed, octaves=4, periodic_x=False, periodic_y=False):
    """fractal value noise in 0..1, (h, w) float"""
    rng = np.random.default_rng(seed)
    out = np.zeros((h, w), np.float32)
    amp, tot = 1.0, 0.0
    for o in range(octaves):
        cx, cy = max(1, int(cells * 2 ** o)), max(1, int(cells * h / w * 2 ** o))
        g = rng.random((cy, cx)).astype(np.float32)
        tx, ty = (3 if periodic_x else 1), (3 if periodic_y else 1)
        big = np.tile(g, (ty, tx))
        im = Image.fromarray((big * 255).astype(np.uint8), "L").resize((w * tx, h * ty), Image.BICUBIC)
        a = np.asarray(im, np.float32) / 255.0
        if tx == 3:
            a = a[:, w:2 * w]
        if ty == 3:
            a = a[h:2 * h, :]
        out += a * amp
        tot += amp
        amp *= 0.5
    return out / tot


def jagged(p0, p1, rng, depth=5, rough=0.32):
    """a lightning polyline from p0 to p1 by midpoint displacement"""
    pts = [p0, p1]
    for d in range(depth):
        nxt = [pts[0]]
        for a, b in zip(pts, pts[1:]):
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            nx, ny = -(b[1] - a[1]) / (L or 1), (b[0] - a[0]) / (L or 1)
            off = rng.uniform(-1, 1) * L * rough
            nxt += [(mx + nx * off, my + ny * off), b]
        pts = nxt
    return pts


def glow_lines(cv, polylines, core_rgb, glow_rgb, width=0.7, glow=2.2, glow_alpha=0.85, core_alpha=1.0):
    """bright strokes with a soft coloured halo (additive)"""
    def draw(w_px):
        def fn(d, s):
            for pl in polylines:
                d.line([(x * s, y * s) for x, y in pl], fill=255, width=max(1, int(w_px * s)), joint="curve")
        return fn
    halo = cv.mask(draw(width * 2.2), blur=glow)
    core = cv.mask(draw(width), blur=0.25)
    cv.add(cv.layer(glow_rgb, halo * glow_alpha))
    cv.add(cv.layer(core_rgb, core * core_alpha))
    return cv
