"""Flat 2D effects for Megumi's Ten Shadows: hand-painted pictures on flat planes (alpha-blended textured quads), drawn
by effect entities of their own, the way the anime draws them:

  ab:fx_water_jet   Max Elephant's flood: a stylised anime jet of water arcing out of the trunk, cel-painted (a deep
                    blue rim, a bright body, white streaks), flowing (three frames flick along it), widening as it falls.
  ab:fx_water_wave  where the water hits the ground: a ring of curling wave crests that spreads out and sinks, a disc of
                    foam and droplets thrown up.
  ab:fx_nue_bolts   Nue's electricity: jagged PINK lightning bolts (white core, magenta glow) crackling round its body,
                    flicking and jumping every frame, and a soft pink glow.
  ab:fx_heal_glow   Round Deer's reversed cursed technique: a soft green-white glow on the ground round its summoner,
                    columns of light and sparkles rising, all turning gently.

Each one draws at its full size from the moment it exists (no property to wait for): its animations run on
query.life_time, and the script (main.js SHIKI_FX) places, turns, moves and removes it. They face -z like the creatures.
Built from constructs.build_creatures (the render controllers / animations it is handed)."""
import json
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

LT = "query.life_time"
SS = 4   # supersampling of the paintings


# ------------------------------------------------------------------ painting
class Canvas:
    """A supersampled painting: colour and alpha drawn separately (so soft edges never darken), then shrunk."""
    def __init__(self, w, h, base=(255, 255, 255)):
        self.w, self.h = w, h
        self.rgb = Image.new("RGB", (w * SS, h * SS), base)
        self.a = Image.new("L", (w * SS, h * SS), 0)
        self.dr, self.da = ImageDraw.Draw(self.rgb), ImageDraw.Draw(self.a)

    def poly(self, pts, col, alpha=255):
        q = [(x * SS, y * SS) for x, y in pts]
        self.dr.polygon(q, fill=col)
        self.da.polygon(q, fill=alpha)

    def line(self, pts, col, width, alpha=255):
        q = [(x * SS, y * SS) for x, y in pts]
        self.dr.line(q, fill=col, width=max(1, int(width * SS)), joint="curve")
        self.da.line(q, fill=alpha, width=max(1, int(width * SS)), joint="curve")
        r = width * SS / 2
        for x, y in q:   # round caps and joints
            self.dr.ellipse([x - r, y - r, x + r, y + r], fill=col)
            self.da.ellipse([x - r, y - r, x + r, y + r], fill=alpha)

    def ellipse(self, cx, cy, rx, ry, col, alpha=255):
        box = [(cx - rx) * SS, (cy - ry) * SS, (cx + rx) * SS, (cy + ry) * SS]
        self.dr.ellipse(box, fill=col)
        self.da.ellipse(box, fill=alpha)

    def image(self, blur=0.0):
        rgb = self.rgb.resize((self.w, self.h), Image.LANCZOS)
        a = self.a
        if blur:
            a = a.filter(ImageFilter.GaussianBlur(blur * SS))
        a = a.resize((self.w, self.h), Image.LANCZOS)
        img = rgb.convert("RGBA")
        img.putalpha(a)
        return img


def field(w, h, fn):
    """A painting from a function of (u, v) arrays in [0, 1] -> (r, g, b, a) arrays (soft glows, gradients)."""
    u, v = np.meshgrid((np.arange(w) + 0.5) / w, (np.arange(h) + 0.5) / h)
    r, g, b, a = fn(u, v)
    arr = np.stack([np.broadcast_to(np.asarray(c, float), u.shape) for c in (r, g, b, a)], -1)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")


# water: the anime's cel-painted flood — a dark-blue rim, a bright cyan-blue body, a pale band and white streaks
W_RIM, W_BODY, W_LIGHT, W_FOAM = (24, 86, 196), (58, 150, 246), (140, 210, 255), (248, 252, 255)


def water_strip(w, h, seed):
    """A seamless (along x) stretch of flowing water, x = the direction of flow."""
    rnd = random.Random(seed)
    c = Canvas(w, h, W_BODY)
    ph = [rnd.uniform(0, 6.28) for _ in range(4)]
    top = lambda x: h * (0.1 + 0.05 * math.sin(2 * math.pi * x / w * 2 + ph[0]) + 0.03 * math.sin(2 * math.pi * x / w * 5 + ph[1]))  # noqa: E731
    bot = lambda x: h * (0.9 + 0.05 * math.sin(2 * math.pi * x / w * 3 + ph[2]) + 0.03 * math.sin(2 * math.pi * x / w * 4 + ph[3]))  # noqa: E731
    xs = [i * w / 64 for i in range(65)]
    c.poly([(x, top(x)) for x in xs] + [(x, bot(x)) for x in reversed(xs)], W_RIM, 235)          # the rim
    c.poly([(x, top(x) + h * 0.07) for x in xs] + [(x, bot(x) - h * 0.07) for x in reversed(xs)], W_BODY, 225)
    c.poly([(x, h * (0.36 + 0.04 * math.sin(2 * math.pi * x / w * 3 + ph[1]))) for x in xs] +
           [(x, h * (0.62 + 0.04 * math.sin(2 * math.pi * x / w * 2 + ph[2]))) for x in reversed(xs)], W_LIGHT, 230)  # the pale band
    for _ in range(11):   # white streaks running with the flow (wrapped so the strip tiles)
        y = rnd.uniform(0.22, 0.78) * h
        x0, L = rnd.uniform(0, w), rnd.uniform(0.12, 0.4) * w
        wd = rnd.uniform(0.03, 0.07) * h
        for off in (-w, 0, w):
            c.line([(x0 + off, y), (x0 + off + L * 0.5, y + rnd.uniform(-1, 1) * h * 0.02), (x0 + off + L, y)], W_FOAM, wd, 250)
    for _ in range(6):    # foam curls along the edges
        x = rnd.uniform(0, w)
        for off in (-w, 0, w):
            for edge in (top, bot):
                y = edge(x) + (h * 0.07 if edge is top else -h * 0.07)
                c.ellipse(x + off, y, rnd.uniform(0.03, 0.06) * w, h * 0.05, W_FOAM, 240)
    return c.image()


def spray_fan(w, h):
    """The burst of spray at the mouth of the trunk: a fan of streaks and droplets opening to the right."""
    rnd = random.Random(7)
    c = Canvas(w, h, W_LIGHT)
    for k in range(9):
        a = (k / 8 - 0.5) * 1.1
        L = rnd.uniform(0.6, 0.95) * w
        c.line([(0, h / 2), (L * math.cos(a), h / 2 + L * math.sin(a))], W_FOAM if k % 2 else W_LIGHT, rnd.uniform(1.0, 2.2), 230)
    for _ in range(14):
        a, r = rnd.uniform(-0.6, 0.6), rnd.uniform(0.4, 1.0) * w
        c.ellipse(r * math.cos(a), h / 2 + r * math.sin(a), 1.3, 1.3, W_FOAM, 240)
    return c.image()


def wave_crest(w, h, seed):
    """A curling wave crest, seamless along x: a translucent blue wall rising to curls topped with white foam."""
    rnd = random.Random(seed)
    c = Canvas(w, h, W_BODY)
    n = 3
    xs = [i * w / 96 for i in range(97)]
    crest = lambda x: h * (0.55 - 0.38 * math.sin(math.pi * ((x / w * n) % 1)) ** 2)  # noqa: E731
    c.poly([(0, h)] + [(x, crest(x)) for x in xs] + [(w, h)], W_RIM, 215)
    c.poly([(0, h)] + [(x, crest(x) + h * 0.06) for x in xs] + [(w, h)], W_BODY, 225)
    c.poly([(0, h)] + [(x, crest(x) + h * 0.3 + h * 0.05 * math.sin(x / w * 2 * math.pi * 4)) for x in xs] + [(w, h)], W_LIGHT, 195)
    for i in range(n):   # each crest curls over with a lip of foam
        cx = (i + 0.5) * w / n
        top = crest(cx)
        pts = [(cx - w / n * 0.42 + w / n * 0.84 * t / 20, crest(cx - w / n * 0.42 + w / n * 0.84 * t / 20) - h * 0.03) for t in range(21)]
        c.line(pts, W_FOAM, h * 0.07, 250)
        curl = [(cx + w / n * 0.25 * math.cos(a), top + h * 0.1 + h * 0.1 * math.sin(a)) for a in [math.pi * (1.5 + t / 10) for t in range(9)]]
        c.line(curl, W_FOAM, h * 0.05, 245)
        for _ in range(5):   # spray over the crest
            c.ellipse(cx + rnd.uniform(-0.35, 0.35) * w / n, top - rnd.uniform(0.05, 0.22) * h, h * 0.03, h * 0.03, W_FOAM, 230)
    for _ in range(6):    # foam streaks in the wall
        y, x0 = rnd.uniform(0.6, 0.9) * h, rnd.uniform(0, w)
        for off in (-w, 0, w):
            c.line([(x0 + off, y), (x0 + off + w * 0.18, y)], W_FOAM, h * 0.03, 160)
    return c.image()


def foam_disc(n):
    """Foam spreading on the ground: a broken white ring over a pale see-through pool."""
    rnd = random.Random(3)
    ph = [rnd.uniform(0, 6.28) for _ in range(3)]

    def f(u, v):
        x, y = u - 0.5, v - 0.5
        r = np.hypot(x, y) * 2
        a = np.arctan2(y, x)
        ring = np.exp(-((r - 0.82 - 0.04 * np.sin(a * 7 + ph[0])) / 0.07) ** 2) * (0.6 + 0.4 * np.sin(a * 11 + ph[1]) ** 2)
        ring2 = np.exp(-((r - 0.55 - 0.03 * np.sin(a * 5 + ph[2])) / 0.05) ** 2) * 0.6
        pool = np.clip(1 - r, 0, 1) ** 0.5 * 0.35
        k = np.clip(ring + ring2, 0, 1)
        col = [W_LIGHT[i] + (W_FOAM[i] - W_LIGHT[i]) * k for i in range(3)]
        alpha = np.where(r < 1, np.clip(pool + k, 0, 1) * 255, 0)
        return col[0], col[1], col[2], alpha
    return field(n, n, f)


def droplet(n):
    c = Canvas(n, n, W_LIGHT)
    c.poly([(n * 0.5, n * 0.05), (n * 0.78, n * 0.55), (n * 0.5, n * 0.95), (n * 0.22, n * 0.55)], W_RIM, 240)
    c.ellipse(n * 0.5, n * 0.62, n * 0.26, n * 0.3, W_BODY, 240)
    c.ellipse(n * 0.42, n * 0.55, n * 0.08, n * 0.12, W_FOAM, 250)
    return c.image()


# lightning: Nue's pink electricity — a white-hot core, a magenta stroke and a soft pink glow
PINK_CORE, PINK, PINK_GLOW = (250, 246, 255), (168, 84, 255), (186, 134, 255)   # R1B: violet, as the anime draws Nue's lightning


def bolt(w, h, seed, branches=2):
    """A jagged bolt from top to bottom (a vertical picture), with a branch or two."""
    rnd = random.Random(seed)
    pts, x = [], w / 2
    for i in range(13):
        y = h * i / 12
        pts.append((x, y))
        x = min(max(w / 2 + rnd.uniform(-0.32, 0.32) * w, w * 0.15), w * 0.85)
    br = []
    for _ in range(branches):
        i = rnd.randint(2, 8)
        bx, by = pts[i]
        b, d = [(bx, by)], rnd.choice((-1, 1))
        for k in range(4):
            bx = min(max(bx + d * rnd.uniform(0.05, 0.18) * w, w * 0.08), w * 0.92)
            by += h * rnd.uniform(0.04, 0.07)
            b.append((bx, by))
        br.append(b)
    glow = Canvas(w, h, PINK_GLOW)
    for p in [pts] + br:
        glow.line(p, PINK_GLOW, w * 0.32, 150)
    gl = glow.image(blur=w * 0.06)
    c = Canvas(w, h, PINK)
    for p in [pts] + br:
        c.line(p, PINK, w * 0.14, 255)
    c.line(pts, PINK_CORE, w * 0.06, 255)
    for b in br:
        c.line(b, PINK_CORE, w * 0.035, 255)
    out = gl.copy()
    out.alpha_composite(c.image())
    return out


def soft_glow(n, col, power=1.6, peak=200):
    return field(n, n, lambda u, v: (*col, np.clip(1 - np.hypot(u - 0.5, v - 0.5) * 2, 0, 1) ** power * peak))


# healing: a gentle green-white light
HEAL, HEAL_CORE = (150, 255, 190), (240, 255, 244)


def heal_disc(n):
    def f(u, v):
        r = np.hypot(u - 0.5, v - 0.5) * 2
        a = np.arctan2(v - 0.5, u - 0.5)
        glow = np.clip(1 - r, 0, 1) ** 1.4 * 0.55
        ring = np.exp(-((r - 0.78) / 0.05) ** 2) * 0.9
        ticks = np.exp(-((r - 0.9) / 0.035) ** 2) * (np.cos(a * 12) > 0.6) * 0.8
        k = np.clip(glow + ring + ticks, 0, 1)
        col = [HEAL[i] + (HEAL_CORE[i] - HEAL[i]) * np.clip(ring + ticks, 0, 1) for i in range(3)]
        return col[0], col[1], col[2], np.where(r < 1, k * 255, 0)
    return field(n, n, f)


def heal_beam(w, h):
    def f(u, v):
        across = np.clip(1 - np.abs(u - 0.5) * 2, 0, 1) ** 1.5
        along = np.clip(v, 0, 1) ** 0.8 * np.clip((1 - v) * 6, 0, 1)   # fading out upward, a soft foot
        k = across * along
        return HEAL[0] + 80 * across, 255, HEAL[2] + 50 * across, np.clip(k * 330, 0, 235)
    return field(w, h, f)


def sparkle(n, col=HEAL_CORE):
    def f(u, v):
        x, y = np.abs(u - 0.5) * 2, np.abs(v - 0.5) * 2
        star = np.clip(1 - (np.sqrt(x) + np.sqrt(y)), 0, 1) * 2.2
        dot = np.clip(1 - np.hypot(x, y) * 2.5, 0, 1)
        return col[0], col[1], col[2], np.clip(star + dot, 0, 1) * 255
    return field(n, n, f)


# ------------------------------------------------------------------ geometry
class Atlas:
    """One texture per effect: pictures packed in shelves, each a UV rect (pixels)."""
    def __init__(self, w, h):
        self.img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        self.x = self.y = self.row = 0

    def add(self, pic):
        w, h = pic.size
        if self.x + w > self.img.width:
            self.x, self.y, self.row = 0, self.y + self.row, 0
        assert self.y + h <= self.img.height, "atlas full"
        self.img.paste(pic, (self.x, self.y))
        r = (self.x, self.y, w, h)
        self.x += w
        self.row = max(self.row, h)
        return r


class Geo:
    def __init__(self, ident, atlas):
        self.ident, self.atlas, self.bones = ident, atlas, []

    def bone(self, name, parent="root", pivot=(0, 0, 0), rotation=None):
        b = {"name": name, "pivot": [round(v, 3) for v in pivot], "cubes": []}
        if parent:
            b["parent"] = parent
        if rotation:
            b["rotation"] = [round(v, 3) for v in rotation]
        self.bones.append(b)
        return b

    @staticmethod
    def _uv(faces, r):
        return {f: {"uv": [r[0], r[1]], "uv_size": [r[2], r[3]]} for f in faces}

    def plane(self, bone, center, size, r, axis, rot=None, pivot=None):
        """A flat picture: axis "z" (facing front/back: size w x h), "x" (side: size depth x h), "y" (ground: w x depth)."""
        a, b_ = size
        # (an upright plane maps the same picture on all four side faces, the two edge-on ones having no area: crossed
        # planes then share one identical UV, which tools/check_uv_overlap.py knows is on purpose)
        if axis == "z":
            s, faces = [a, b_, 0], ("north", "south", "east", "west")
        elif axis == "x":
            s, faces = [0, b_, a], ("north", "south", "east", "west")
        else:
            s, faces = [a, 0, b_], ("up", "down")
        c = {"origin": [round(center[i] - s[i] / 2, 3) for i in range(3)], "size": [round(v, 3) for v in s], "uv": self._uv(faces, r)}
        if rot:
            c["rotation"] = [round(v, 3) for v in rot]
            c["pivot"] = [round(v, 3) for v in (pivot or center)]
        bone["cubes"].append(c)

    def json(self, bounds):
        bw, bh, off = bounds
        for b in self.bones:
            if not b["cubes"]:
                del b["cubes"]
        return {"format_version": "1.12.0", "minecraft:geometry": [{
            "description": {"identifier": f"geometry.ab.{self.ident}", "texture_width": self.atlas.img.width,
                            "texture_height": self.atlas.img.height, "visible_bounds_width": bw, "visible_bounds_height": bh,
                            "visible_bounds_offset": off},
            "bones": self.bones}]}


def clampf(x):
    return f"math.clamp({x}, 0.0, 1.0)"


# ------------------------------------------------------------------ Max Elephant: the water jet
JET_SEGS, JET_LEN, JET_DROP = 9, 104.0, 34.0    # model units: about 6.5 blocks out, falling 2.1 blocks to the ground
JET_T = 1.45                                     # seconds of flow before the stream is cut from the trunk


def jet_point(s):
    return (-JET_LEN * s, -JET_DROP * (0.3 * s + 0.7 * s * s))   # (z, y)


def water_jet():
    at = Atlas(512, 512)
    pics = [water_strip(256, 48, 11 + k) for k in range(3)]
    side = [at.add(p) for p in pics]
    top = [at.add(p.rotate(90, expand=True)) for p in pics]
    frames = list(zip(side, top))
    fan = at.add(spray_fan(64, 48))
    g = Geo("fx_water_jet", at)
    g.bone("root", parent=None)
    seg = 1.0 / JET_SEGS
    anim = {}
    for i in range(JET_SEGS):
        z0, y0 = jet_point(i * seg)
        z1, y1 = jet_point((i + 1) * seg)
        L = math.hypot(z1 - z0, y1 - y0)
        pitch = math.degrees(math.atan2(y0 - y1, z0 - z1))   # nose down (positive x rotation) as the stream falls
        wd = 13 + 20 * (i + 0.5) / JET_SEGS                    # it widens as it goes
        g.bone(f"s{i}", pivot=(0, y0, z0), rotation=(pitch, 0, 0))
        for k in range(3):
            b = g.bone(f"s{i}f{k}", parent=f"s{i}", pivot=(0, y0, z0))
            ctr = (0, y0, z0 - L * 0.56)
            g.plane(b, ctr, (L * 1.18, wd), frames[k][0], "x")                  # the side view of the stream
            g.plane(b, ctr, (wd, L * 1.18), frames[k][1], "y")                  # and seen from above / below
        d = 0.035 * i
        grow = clampf(f"({LT} - {d:.3f}) / 0.07")
        cut = clampf(f"({JET_T + d:.3f} - {LT}) / 0.07")
        anim[f"s{i}"] = {"scale": [f"{grow} * {cut}"] * 3,
                         "rotation": [f"math.sin({LT} * 900.0 + {i * 40}) * 1.2", f"math.sin({LT} * 700.0 + {i * 55}) * 1.6", 0]}
        for k in range(3):   # the flow: one of three paintings at a time, each segment a frame behind the last
            anim[f"s{i}f{k}"] = {"scale": [f"math.mod(math.floor({LT} * 14.0) + {2 * (JET_SEGS - i)}, 3) == {k} ? 1.0 : 0.0"] * 3}
    b = g.bone("nozzle", pivot=(0, 0, 0))
    g.plane(b, (0, 0, -10), (20, 16), fan, "x")
    g.plane(b, (0, 0, -10), (20, 16), fan, "x", rot=(0, 0, 90), pivot=(0, 0, 0))
    anim["nozzle"] = {"scale": [f"(1.0 + math.sin({LT} * 1500.0) * 0.15) * {clampf(f'{LT} / 0.08')} * {clampf(f'({JET_T} - {LT}) / 0.08')}"] * 3,
                      "rotation": [0, 0, f"{LT} * 400.0"]}
    animations = {"animation.ab.fx_water_jet.flow": {"loop": True, "bones": anim}}
    return g, animations, (16, 10, [0, -1, -3.5])


def water_wave():
    at = Atlas(256, 256)
    crest = [at.add(wave_crest(128, 48, 31 + k)) for k in range(2)]
    disc = at.add(foam_disc(128))
    drop = at.add(droplet(16))
    g = Geo("fx_water_wave", at)
    g.bone("root", parent=None)
    R, N = 22.0, 10
    T = 1.15
    anim = {}
    for ring, (rad, hgt, delay, pic) in enumerate(((R, 24.0, 0.0, crest[0]), (R * 0.62, 17.0, 0.16, crest[1]))):
        g.bone(f"ring{ring}")
        for k in range(N):
            b = g.bone(f"r{ring}c{k}", parent=f"ring{ring}", pivot=(0, 0, 0), rotation=(0, k * 360 / N + ring * 18, 0))
            g.plane(b, (0, hgt / 2, -rad), (2 * math.pi * rad / N * 1.3, hgt), pic, "z")
        t = f"({LT} - {delay})"
        spread = f"(0.35 + 2.2 * (1.0 - math.pow(1.0 - {clampf(f'{t} / {T - delay:.2f}')}, 2.0)))"
        rise = f"{clampf(f'{t} / 0.12')} * {clampf(f'({T} - {LT}) / 0.55')}"
        anim[f"ring{ring}"] = {"scale": [spread, f"{rise} * (1.0 + math.sin({LT} * 800.0) * 0.06)", spread],
                               "rotation": [0, f"{LT} * {12 if ring else -9}.0", 0]}
    b = g.bone("foam")
    g.plane(b, (0, 0.4, 0), (2 * R * 1.25, 2 * R * 1.25), disc, "y")
    anim["foam"] = {"scale": [f"(0.4 + 2.0 * {clampf(f'{LT} / 0.8')}) * {clampf(f'({T + 0.1} - {LT}) / 0.35')}", 1,
                              f"(0.4 + 2.0 * {clampf(f'{LT} / 0.8')}) * {clampf(f'({T + 0.1} - {LT}) / 0.35')}"],
                    "rotation": [0, f"{LT} * 20.0", 0]}
    rnd = random.Random(5)
    for k in range(12):   # droplets thrown up and out, falling back
        a = k / 12 * 360 + rnd.uniform(-12, 12)
        b = g.bone(f"d{k}", pivot=(0, 0, 0), rotation=(0, a, 0))
        sz = rnd.uniform(3.0, 5.0)
        g.plane(b, (0, 4, -R * 0.5), (sz, sz * 1.3), drop, "z")
        g.plane(b, (0, 4, -R * 0.5), (sz, sz * 1.3), drop, "x")
        vz, vy, t0 = rnd.uniform(26, 44), rnd.uniform(36, 56), rnd.uniform(0.0, 0.15)
        t = f"math.max({LT} - {t0:.2f}, 0.0)"
        anim[f"d{k}"] = {"position": [0, f"{vy:.1f} * {t} - 70.0 * {t} * {t}", f"-{vz:.1f} * {t}"],
                         "scale": [f"{clampf(f'({LT} - {t0:.2f}) / 0.05')} * {clampf(f'(0.95 - {LT}) / 0.15')}"] * 3}
    animations = {"animation.ab.fx_water_wave.splash": {"loop": "hold_on_last_frame", "animation_length": T + 0.2, "bones": anim}}
    return g, animations, (14, 6, [0, 1, 0])


# ------------------------------------------------------------------ Nue: pink lightning round its body
def nue_bolts():
    at = Atlas(256, 128)
    bolts = [at.add(bolt(28, 112, 41 + k, branches=2 if k % 2 else 1)) for k in range(5)]
    glow = at.add(soft_glow(64, PINK_GLOW, 1.8, 170))
    g = Geo("fx_nue_bolts", at)
    g.bone("root", parent=None)
    rnd = random.Random(9)
    anim = {}
    for k in range(14):   # bolts all round the body and out along the wings
        wing = k >= 8
        tilt = (rnd.uniform(-35, 35), rnd.uniform(0, 360), 90 + rnd.uniform(-20, 20) if wing else rnd.uniform(-40, 40))
        g.bone(f"b{k}", pivot=(0, 0, 0), rotation=tilt)
        b = g.bone(f"b{k}p", parent=f"b{k}", pivot=(0, 0, 0))
        L = rnd.uniform(36, 52) if not wing else rnd.uniform(44, 60)
        off = rnd.uniform(5, 12) if not wing else rnd.uniform(20, 44) * (1 if k % 2 else -1)   # R1B: out along its wider wings
        g.plane(b, (0, off if wing else 0, -off if not wing else 0), (L * 0.25, L), bolts[k % 5], "z")
        ph = rnd.uniform(0, 10)
        # each bolt flashes on two frames in five and jumps to a new angle every time it does
        anim[f"b{k}p"] = {"scale": [f"math.mod(math.floor({LT} * 22.0 + {ph:.2f}), 5) < 2 ? (0.8 + math.mod(math.floor({LT} * 22.0 + {ph:.2f}) * 0.37, 0.4)) : 0.0"] * 3,
                          "rotation": [0, f"math.floor({LT} * 11.0 + {ph:.2f}) * 67.0", f"math.mod(math.floor({LT} * 11.0 + {ph:.2f}) * 23.0, 50.0) - 25.0"]}
    for k in range(2):
        b = g.bone(f"g{k}", pivot=(0, 0, 0))
        g.plane(b, (0, 0, 0), (60, 60), glow, "z" if k == 0 else "x")
        anim[f"g{k}"] = {"scale": [f"1.0 + math.sin({LT} * 1300.0 + {k * 90}) * 0.15"] * 3}
    animations = {"animation.ab.fx_nue_bolts.crackle": {"loop": True, "bones": anim}}
    return g, animations, (10, 10, [0, 0, 0])


# ------------------------------------------------------------------ Round Deer: the healing glow
def heal_glow():
    at = Atlas(256, 128)
    disc = at.add(heal_disc(128))
    beam = at.add(heal_beam(24, 96))
    spark = at.add(sparkle(24))
    g = Geo("fx_heal_glow", at)
    g.bone("root", parent=None)
    T = 1.4
    env = f"{clampf(f'{LT} / 0.2')} * {clampf(f'({T} - {LT}) / 0.35')}"
    anim = {"root": {"scale": [env, 1, env]}}
    b = g.bone("disc")
    g.plane(b, (0, 0.3, 0), (44, 44), disc, "y")
    anim["disc"] = {"rotation": [0, f"{LT} * 45.0", 0]}
    for k in range(6):
        b = g.bone(f"beam{k}", pivot=(0, 0, 0), rotation=(0, k * 60, 0))
        g.plane(b, (0, 18, -15), (7, 36), beam, "z")
        g.plane(b, (0, 18, -15), (7, 36), beam, "x")
        anim[f"beam{k}"] = {"scale": [1, f"{clampf(f'({LT} - {k * 0.05:.2f}) / 0.25')} * (0.85 + math.sin({LT} * 500.0 + {k * 60}) * 0.15)", 1]}
    g.bone("spin", pivot=(0, 0, 0))
    anim["spin"] = {"rotation": [0, f"-{LT} * 60.0", 0]}
    rnd = random.Random(2)
    for k in range(10):
        b = g.bone(f"sp{k}", parent="spin", pivot=(0, 0, 0), rotation=(0, rnd.uniform(0, 360), 0))
        r = rnd.uniform(6, 18)
        sz = rnd.uniform(3, 5.5)
        g.plane(b, (0, 0, -r), (sz, sz), spark, "z")
        g.plane(b, (0, 0, -r), (sz, sz), spark, "x")
        ph = rnd.uniform(0, 1)
        y = f"math.mod({LT} * 26.0 + {ph * 34:.1f}, 34.0)"
        anim[f"sp{k}"] = {"position": [0, y, 0], "scale": [f"math.clamp(1.0 - {y} / 34.0, 0.0, 1.0) * 1.2"] * 3}
    animations = {"animation.ab.fx_heal_glow.glow": {"loop": "hold_on_last_frame", "animation_length": T, "bones": anim}}
    return g, animations, (5, 5, [0, 1.5, 0])


FX = {"fx_water_jet": water_jet, "fx_water_wave": water_wave, "fx_nue_bolts": nue_bolts, "fx_heal_glow": heal_glow}


# ------------------------------------------------------------------ the entities
def build(RP, BP, rc_all, an_all):
    tdir = os.path.join(RP, "textures", "entity", "fx")
    os.makedirs(tdir, exist_ok=True)
    for name, fn in FX.items():
        geo, anims, bounds = fn()
        with open(os.path.join(RP, "models", "entity", f"{name}.geo.json"), "w") as f:
            json.dump(geo.json(bounds), f, indent=1)
        geo.atlas.img.save(os.path.join(tdir, f"{name}.png"))
        an_all.update(anims)
        ident = f"ab:{name}"
        bp = {"format_version": "1.21.60", "minecraft:entity": {
            "description": {"identifier": ident, "is_spawnable": False, "is_summonable": True},
            "components": {
                "minecraft:type_family": {"family": ["ab_vfx", "inanimate"]},
                "minecraft:collision_box": {"width": 0.01, "height": 0.01},
                "minecraft:physics": {"has_gravity": False, "has_collision": False},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
                "minecraft:health": {"value": 1, "max": 1},
                "minecraft:knockback_resistance": {"value": 1},
                "minecraft:fire_immune": True},
            "events": {"minecraft:entity_spawned": {}}}}
        with open(os.path.join(BP, "entities", f"{name}.json"), "w") as f:
            json.dump(bp, f, indent=1)
        amap = {k.split(".")[-1]: k for k in anims}
        client = {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
            "identifier": ident,
            "materials": {"default": "entity_alphablend"},
            "textures": {"default": f"textures/entity/fx/{name}"},
            "geometry": {"default": f"geometry.ab.{name}"},
            "animations": amap,
            "scripts": {"animate": list(amap)},
            "render_controllers": [f"controller.render.ab.{name}"]}}}
        with open(os.path.join(RP, "entity", f"{name}.entity.json"), "w") as f:
            json.dump(client, f, indent=1)
        rc_all[f"controller.render.ab.{name}"] = {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
                                                  "textures": ["Texture.default"], "ignore_lighting": True}


if __name__ == "__main__":   # quick look at the paintings: python3 tools/shiki_fx.py <out dir>
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    for name, fn in FX.items():
        g, _, _ = fn()
        bg = Image.new("RGBA", g.atlas.img.size, (60, 60, 70, 255))
        bg.alpha_composite(g.atlas.img)
        bg.save(os.path.join(out, f"{name}.png"))
