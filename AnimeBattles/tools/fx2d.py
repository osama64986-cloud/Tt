"""2D painted ability effects: every energy beam, ball, flying slash, impact, shockwave and ground mark is a flat
painted picture on a few planes (alpha-blended textured quads), the way the anime draws them. Few entity types, many
looks: each type picks its painting from a texture array in its render controller with the synced int ab:skin.

  ab:fx2d_beam   a beam: a painted ribbon (white core, colour body, dark outline) on four planes crossed round the
                 shaft, stretched by ab:len (blocks), with a spiky flare at the hands and a round head at the front.
  ab:fx2d_orb    a ball: a painted disc (outline, body, white-hot heart, swirl strokes) on five crossed planes, turning.
  ab:fx2d_slash  a flying slash: a crescent blade (flat on the cut and upright facing along it) and a faded after-image;
                 Sukuna's rough pixel cut and Final Yuji's thin clean cut are skins of their own (approved looks).
  ab:fx2d_burst  an impact: a comic star burst with speed lines that pops open and shrinks away (about 0.45 s).
  ab:fx2d_wave   a shockwave: a painted ring flat on the ground that spreads out (about 0.5 s).
  ab:fx2d_mark   a ground mark: cracks, a crater, a scorch, a straight cut, a blood splat; it stays about 5 s and shrinks.

Every type has the same synced properties (BP): ab:skin (int), ab:size, ab:len, ab:pitch, ab:roll (floats). The
script (main.js spawnVfx / fx2d*) places them, faces them (yaw by rotation, pitch by ab:pitch), and removes them.
Animations, render controllers: files of their own (RP/animations/fx2d.animation.json,
RP/render_controllers/fx2d.render_controllers.json). Models face -z like the rest.

Run on its own for a contact sheet of every painting: python3 tools/fx2d.py <out.png>"""
import json
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from shiki_fx import Atlas, Geo, clampf

LT = "query.life_time"
# Every look the client draws comes from INT properties (the type the fighters' ab:form / ab:pose prove sync and read
# on the phone); sizes and lengths are tenths of a block, angles whole degrees. ab:sz reads at least 1 (0.1 block), and
# its default 10 draws the effect at size 1 even if the client never gets a value: nothing waits on a property to be seen.
# (The old float properties ab:size / ab:len / ab:pitch / ab:roll are gone; the script's vset() still takes those names.)
_PROP = {"size": "(math.max(query.property('ab:sz'), 1) * 0.1)", "len": "(query.property('ab:ln') * 0.1)",
         "pitch": "query.property('ab:pt')", "roll": "query.property('ab:rl')"}
P = lambda n: _PROP.get(n, f"query.property('ab:{n}')")   # noqa: E731
# W2: smooth motion, growth and fade drawn by the client, from a few more INT properties set once by the script:
#   ab:mv  speed in hundredths of a block per tick - an orb or a slash flies forward along its facing (yaw + ab:pt) from
#          where it was spawned, at most ab:ln tenths of a block; a beam's length grows at that speed up to ab:ln
#   ab:gr  grow-in time (ticks): the effect swells from ab:g0 % of its size to full size
#   ab:fo  the age (ticks) at which it starts to shrink away, over ab:fd ticks (0: never)
# The script keeps its own positions for the hits and does not move the entity while it flies, so nothing is
# teleported once per tick: the motion is the client's, smooth at any frame rate.
_T20 = f"({LT} * 20.0)"
# (R2: written without math.lerp - plain arithmetic only, the Molang the fighters that move on the iPhone use)
GROW = (f"(query.property('ab:gr') > 0 ? query.property('ab:g0') * 0.01 + (1.0 - query.property('ab:g0') * 0.01) * "
        f"math.clamp({_T20} / math.max(query.property('ab:gr'), 1), 0.0, 1.0) : 1.0)")
FADE = (f"(query.property('ab:fo') > 0 ? math.clamp(1.0 - ({_T20} - query.property('ab:fo')) / "
        f"math.max(query.property('ab:fd'), 1), 0.0, 1.0) : 1.0)")
FLY = (f"math.min(query.property('ab:mv') * 0.2 * {LT}, "
       f"(query.property('ab:ln') > 0 ? query.property('ab:ln') * 0.1 : 999.0))")


def fly_pos():
    """The fly bone's offset (model units): FLY blocks forward along the facing, tilted by ab:pt (+ looks down)."""
    return [0, f"-({FLY}) * 16.0 * math.sin({P('pitch')})", f"-({FLY}) * 16.0 * math.cos({P('pitch')})"]

# ------------------------------------------------------------------ palette: (outline, body, core)
# Skins 0..16 are the script's colour slots (main.js SLOT), so a technique keeps its colour; 17+ are named looks.
SKINS = [
    ("kame", (16, 70, 200), (89, 191, 255), (235, 250, 255)),        # 0 Kamehameha / SSB blue
    ("galick", (80, 16, 150), (191, 77, 255), (250, 225, 255)),      # 1 Galick Gun / Ego purple
    ("flash", (190, 130, 0), (255, 242, 102), (255, 255, 235)),      # 2 Final Flash yellow
    ("bigbang", (50, 120, 210), (153, 217, 255), (255, 255, 255)),   # 3 Big Bang pale blue
    ("red", (130, 0, 12), (255, 31, 31), (255, 215, 205)),           # 4 Gojo's Red, Cero, Kaioken
    ("blue", (8, 30, 150), (38, 115, 255), (191, 224, 255)),         # 5 Gojo's Blue, cursed energy
    ("purple", (60, 0, 120), (179, 51, 255), (240, 216, 255)),       # 6 Hollow Purple
    ("hakai", (30, 0, 50), (115, 13, 153), (225, 150, 255)),         # 7 Hakai / dark purple
    ("rasen", (30, 110, 225), (120, 200, 255), (255, 255, 255)),     # 8 Rasengan (swirl)
    ("gold", (175, 115, 0), (255, 217, 51), (255, 250, 215)),        # 9 ki yellow / gold
    ("white", (120, 130, 165), (217, 224, 255), (255, 255, 255)),    # 10 silver / white
    ("fire", (165, 30, 0), (255, 115, 20), (255, 236, 140)),         # 11 fire
    ("blood", (90, 0, 8), (191, 5, 20), (255, 154, 154)),            # 12 blood (pixel)
    ("dark", (200, 0, 26), (20, 4, 10), (80, 8, 22)),                # 13 black + red rim (haki, Getsuga Bankai)
    ("nika", (200, 185, 150), (255, 247, 217), (255, 255, 255)),     # 14 Nika white
    ("death", (160, 25, 140), (230, 77, 217), (255, 235, 250)),      # 15 Death Beam pink
    ("zoro", (20, 110, 40), (140, 242, 140), (235, 255, 235)),       # 16 Zoro green
    ("bolt", (40, 110, 230), (166, 224, 255), (255, 255, 255)),      # 17 lightning (Chidori, Kirin)
    ("water", (31, 95, 168), (89, 184, 255), (255, 255, 255)),       # 18 Water Breathing
    ("wind", (40, 140, 80), (153, 255, 179), (255, 255, 255)),       # 19 Wind Breathing
    ("thunder", (200, 140, 0), (255, 220, 40), (255, 255, 230)),     # 20 Thunder Breathing
    ("sun", (190, 40, 0), (255, 128, 31), (255, 240, 170)),          # 21 Sun / Flame Breathing
    ("sukuna", (15, 5, 8), (255, 255, 255), (255, 236, 230)),        # 22 Sukuna's cut (approved pixel look)
    ("yuji", (8, 8, 8), (255, 255, 255), (255, 255, 255)),           # 23 Final Yuji's cut (approved clean look)
    ("ofa", (20, 140, 50), (115, 255, 140), (240, 255, 240)),        # 24 One For All green lightning
    ("pink", (180, 40, 120), (255, 158, 209), (255, 240, 250)),      # 25 petals / Mitsuri / Hisoka
    ("hollow", (70, 0, 140), (179, 51, 255), (245, 230, 255)),       # 26 Hollow Purple's own painting (approved look)
    ("piercing", (90, 0, 8), (191, 5, 20), (255, 154, 154)),         # 27 Piercing Blood: pixel blood beam, spear tip (approved)
    ("love", (46, 0, 70), (206, 92, 255), (255, 236, 255)),         # 28 Yuta & Rika: Pure Love, Rika's black-violet cursed energy
    # W2: the looks of the techniques that had no 2D effect (each is used by name in main.js, W2 block)
    ("amaterasu", (55, 0, 22), (6, 4, 8), (38, 22, 48)),             # 29 Amaterasu: inky black flames, a dark crimson edge
    ("blaze", (200, 40, 0), (255, 120, 10), (255, 225, 90)),          # 30 Flame Breathing / Hinokami Kagura flames
    ("kamui", (18, 8, 28), (75, 55, 100), (175, 160, 200)),           # 31 Kamui: space twisting into a dark spiral
    ("shinra", (170, 175, 200), (235, 238, 250), (255, 255, 255)),    # 32 Shinra Tensei / barriers: a clear shock dome
    ("quake", (40, 50, 70), (220, 242, 255), (255, 255, 255)),        # 33 Gura Gura no Mi: the air cracks like glass
    ("hakibolt", (215, 10, 30), (10, 0, 4), (255, 80, 80)),           # 34 Conqueror's Haki: black lightning, red edge
    ("dust", (64, 54, 46), (140, 124, 108), (200, 188, 170)),         # 35 Decay, earth thrown up, dust
    ("ice", (80, 150, 210), (190, 232, 255), (250, 254, 255)),        # 36 Todoroki's ice
    ("whip", (30, 140, 90), (10, 12, 12), (40, 60, 50)),              # 37 Blackwhip: black tendrils, a green edge
    ("chain", (70, 76, 92), (190, 196, 212), (250, 252, 255)),        # 38 Kurapika's chains, Denji's starter chain
    ("wood", (58, 36, 18), (128, 88, 48), (176, 134, 84)),            # 39 Wood Release: trunks and roots
    ("bloodfire", (180, 20, 70), (255, 80, 140), (255, 200, 220)),    # 40 Nezuko's Exploding Blood: pink flames
]
FLAMES = ("amaterasu", "blaze", "bloodfire")
SKIN_IDS = {name: i for i, (name, *_) in enumerate(SKINS)}
MARKS = ["crack", "crater", "scorch", "gash", "splat", "trench", "decay"]
SS = 4


def _canvas(w, h):
    img = Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))
    return img, ImageDraw.Draw(img)


def _down(img, w, h, pixel=False):
    return img.resize((w, h), Image.NEAREST if pixel else Image.LANCZOS)


def _halo(img, col, radius, strength=1.0):
    a = img.getchannel("A").filter(ImageFilter.GaussianBlur(radius)).point(lambda v: min(255, int(v * strength)))
    h = Image.new("RGBA", img.size, col + (0,))
    h.putalpha(a)
    h.alpha_composite(img)
    return h


def _radial(n, fn):
    u, v = np.meshgrid((np.arange(n) + 0.5) / n - 0.5, (np.arange(n) + 0.5) / n - 0.5)
    r = np.hypot(u, v) * 2
    ang = np.arctan2(v, u)
    out = fn(r, ang)
    return Image.fromarray(np.clip(np.stack(out, -1), 0, 255).astype(np.uint8), "RGBA")


def _mix(a, b, t):
    t = np.clip(t, 0, 1)
    return [a[i] + (b[i] - a[i]) * t for i in range(3)]


# ------------------------------------------------------------------ paintings
def hollow_pic(n=64):
    """Hollow Purple as the approved sheet paints it (docs/redo/sheet_purple.png): a glossy violet sphere, darker
    swirling lines inside, a bright white-lilac heart, a hard white rim, thin white lightning crackling over it, and a
    soft violet halo round it."""
    rnd = random.Random(26)
    N = n * SS

    def f(r, ang):
        col = _mix((120, 30, 220), (205, 140, 255), (0.8 - r) / 0.6)
        col = _mix(col, (250, 240, 255), (0.3 - r) / 0.25)
        col = [np.where((r > 0.72) & (r <= 0.8), 255.0, col[i]) for i in range(3)]          # the white rim
        col = [np.where(r > 0.8, (150, 70, 255)[i], col[i]) for i in range(3)]
        a = np.where(r <= 0.8, 255, np.clip((1.0 - r) / 0.2, 0, 1) ** 1.5 * 200)
        return col + [a]
    img = _radial(N, f)
    d = ImageDraw.Draw(img)
    c, R = N / 2, N / 2 * 0.72
    for k in range(5):   # the swirl inside: dark violet and lilac strokes curling into the heart
        a0 = k * 2 * math.pi / 5 + rnd.uniform(-0.2, 0.2)
        pts = [(c + math.cos(a0 + t * 3.0) * R * (0.95 - 0.8 * t), c + math.sin(a0 + t * 3.0) * R * (0.95 - 0.8 * t)) for t in np.linspace(0, 1, 24)]
        d.line(pts, fill=(80, 10, 160, 255) if k % 2 else (235, 210, 255, 255), width=int(SS * 1.8), joint="curve")
    for k in range(5):   # thin white lightning over the surface and out past the rim
        a0 = rnd.uniform(0, 6.28)
        pts, rr = [(c + math.cos(a0) * R * 0.2, c + math.sin(a0) * R * 0.2)], R * 0.2
        for j in range(7):
            rr += R * 0.17
            aa = a0 + rnd.uniform(-0.35, 0.35)
            pts.append((c + math.cos(aa) * rr, c + math.sin(aa) * rr))
        d.line(pts, fill=(255, 255, 255, 255), width=max(1, int(SS * 0.8)))
    return _down(img, n, n)


def orb_pic(skin, n=64):
    name, rim, body, core = SKINS[skin]
    if name == "hollow":
        return hollow_pic(n)
    if name in FLAMES:
        return flame_pic(skin, n)
    if name == "kamui":
        return swirl_pic(skin, n)
    if name == "shinra":
        return bubble_pic(skin, n)
    rnd = random.Random(skin * 7 + 1)

    def f(r, ang):
        # cel bands: halo (soft) / outline ring / body / bright core (offset up-left), hard edges between them
        hl = np.hypot(np.cos(ang) * r + 0.18, np.sin(ang) * r + 0.18)
        col = _mix(body, core, (0.55 - hl) / 0.2)
        col = [np.where(r > 0.74, rim[i], col[i]) for i in range(3)]
        col = [np.where(r > 0.84, body[i], col[i]) for i in range(3)]
        a = np.where(r <= 0.84, 255, np.clip((1.0 - r) / 0.16, 0, 1) * 150)
        return col + [a]
    img = _radial(n * SS, f)
    d = ImageDraw.Draw(img)
    c, R = n * SS / 2, n * SS / 2 * 0.72
    # swirl strokes (Rasengan, Blue, Purple) or rays (Red, fire) painted over the body
    swirl = name in ("rasen", "blue", "purple", "kame", "galick", "bigbang", "hakai", "white", "wind", "water", "death")
    for k in range(4 if swirl else 0):
        a0 = k * math.pi / 2 + rnd.uniform(-0.2, 0.2)
        pts = [(c + math.cos(a0 + t * 2.4) * R * (0.15 + 0.8 * t), c + math.sin(a0 + t * 2.4) * R * (0.15 + 0.8 * t)) for t in np.linspace(0, 1, 18)]
        d.line(pts, fill=core + (235,), width=int(SS * 1.6), joint="curve")
    if not swirl and name not in ("blood", "piercing"):
        for k in range(10):
            a0 = k * math.pi / 5 + rnd.uniform(-0.15, 0.15)
            p0 = (c + math.cos(a0) * R * 0.9, c + math.sin(a0) * R * 0.9)
            p1 = (c + math.cos(a0) * R * 1.32, c + math.sin(a0) * R * 1.32)
            side = (math.cos(a0 + math.pi / 2) * SS * 2.2, math.sin(a0 + math.pi / 2) * SS * 2.2)
            d.polygon([(p0[0] + side[0], p0[1] + side[1]), p1, (p0[0] - side[0], p0[1] - side[1])], fill=body + (230,))
    if name in ("bolt", "ofa", "purple", "blue"):   # thin white crackles over the ball (the approved Purple look)
        for k in range(3):
            a0 = rnd.uniform(0, 6.28)
            pts, rr = [], R * 0.3
            for j in range(6):
                rr += R * 0.16
                pts.append((c + math.cos(a0 + rnd.uniform(-0.4, 0.4)) * rr, c + math.sin(a0 + rnd.uniform(-0.4, 0.4)) * rr))
            d.line(pts, fill=(255, 255, 255, 255), width=int(SS * 0.9))
    if name in ("blood", "piercing"):   # the approved pixel blood: a hard highlight and drips
        d.rectangle([c - R * 0.45, c - R * 0.5, c - R * 0.2, c - R * 0.3], fill=(255, 154, 154, 255))
        for k in range(5):
            x = c + rnd.uniform(-0.6, 0.6) * R
            d.line([(x, c + R * 0.6), (x, c + R * (0.85 + rnd.uniform(0, 0.35)))], fill=rim + (255,), width=int(SS * 2.2))
    return _down(img, n, n, pixel=name in ("blood", "piercing"))


def blood_strip(w=64, h=32):
    """Piercing Blood's shaft (docs/redo/blood_tex.png): hard pixel bands, dark edge / blood / pink core, dark flecks."""
    rnd = random.Random(27)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    bands = [(0, 32, (90, 0, 8)), (3, 29, (150, 0, 14)), (6, 26, (191, 5, 20)), (10, 22, (230, 40, 50)), (13, 19, (255, 154, 154))]
    for y0, y1, col in bands:
        d.rectangle([0, y0, w - 1, y1 - 1], fill=col + (255,))
    for k in range(10):   # dark flecks and pale glints running along the flow (wrapping, so the strip tiles)
        y = rnd.choice([4, 5, 8, 9, 23, 24, 27]) if k % 3 else rnd.choice([12, 20])
        x0, L = rnd.randrange(w), rnd.randrange(5, 14)
        col = (255, 200, 200) if k % 3 == 0 else (60, 0, 6)
        for off in (0, -w):
            d.line([(x0 + off, y), (x0 + off + L, y)], fill=col + (255,))
    return img


def spear_tip_pic(n=32):
    """Piercing Blood's spear tip: a stepped pixel diamond (stretched along the beam by the animation; its back half
    sits inside the shaft, so only the point shows past the end)."""
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = n / 2
    for half, col in ((c, (90, 0, 8)), (c * 0.78, (191, 5, 20)), (c * 0.5, (255, 154, 154)), (c * 0.2, (255, 235, 235))):
        for y in range(n):   # a stepped diamond (|dx| + |dy| < half), the same both ways so every crossed plane agrees
            dy = abs(y + 0.5 - c)
            w = int(half - dy)
            if w > 0:
                d.line([(c - w, y), (c + w - 1, y)], fill=col + (255,))
    return img


def star_pic(skin, n=64):
    name, rim, body, core = SKINS[skin]
    if name == "quake":
        return quake_pic(skin, n)
    if name == "hakibolt":
        return haki_pic(skin, n)
    if name == "kamui":
        return swirl_pic(skin, n)
    rnd = random.Random(skin * 13 + 5)
    img, d = _canvas(n, n)
    c = n * SS / 2

    def star(rin, rout, spikes, col, jit):
        pts = []
        for k in range(spikes * 2):
            a = k * math.pi / spikes + rnd.uniform(-jit, jit)
            r = (rout * rnd.uniform(0.75, 1.0)) if k % 2 == 0 else rin
            pts.append((c + math.cos(a) * r, c + math.sin(a) * r))
        d.polygon(pts, fill=col + (255,))
    R = c * 0.96
    star(R * 0.42, R, 12, rim, 0.06)
    star(R * 0.36, R * 0.86, 12, body, 0.05)
    star(R * 0.2, R * 0.55, 8, core, 0.08)
    d.ellipse([c - R * 0.22, c - R * 0.22, c + R * 0.22, c + R * 0.22], fill=(255, 255, 255, 255))
    for k in range(10):   # speed lines flying out
        a = rnd.uniform(0, 6.28)
        r0 = R * rnd.uniform(0.55, 0.7)
        d.line([(c + math.cos(a) * r0, c + math.sin(a) * r0), (c + math.cos(a) * R * 0.98, c + math.sin(a) * R * 0.98)],
               fill=(255, 255, 255, 230), width=int(SS * 1.2))
    img = _halo(img, body, SS * 2, 0.8)
    return _down(img, n, n)


def ring_pic(skin, n=64):
    name, rim, body, core = SKINS[skin]
    if name == "kamui":   # Kamui's twist as an upright disc facing the caster (the wave stood up by ab:pt)
        return swirl_pic(skin, n)
    rnd = random.Random(skin * 3 + 11)

    def f(r, ang):
        wob = 0.03 * np.sin(ang * 7 + skin)
        rr = r + wob
        col = _mix(body, core, (rr - 0.74) / 0.12)
        col = [np.where(rr > 0.9, rim[i], col[i]) for i in range(3)]
        a = np.where((rr > 0.62) & (rr <= 0.96), 255, 0)
        a = np.where((rr > 0.45) & (rr <= 0.62), (rr - 0.45) / 0.17 * 140, a)   # a soft inner wash
        return col + [a]
    img = _radial(n * SS, f)
    d = ImageDraw.Draw(img)
    c = n * SS / 2
    for k in range(14):   # dust chunks thrown off the edge
        a = rnd.uniform(0, 6.28)
        r = c * rnd.uniform(0.9, 0.98)
        s = SS * rnd.uniform(0.8, 1.6)
        x, y = c + math.cos(a) * r, c + math.sin(a) * r
        d.rectangle([x - s, y - s, x + s, y + s], fill=rim + (255,))
    return _down(img, n, n)


def beam_strip(skin, w=64, h=32):
    name, rim, body, core = SKINS[skin]
    if name == "chain":
        return chain_strip(skin, w, h)
    rnd = random.Random(skin * 5 + 2)
    y = (np.arange(h * SS) + 0.5) / (h * SS)
    t = np.abs(y - 0.5) * 2   # 0 at the middle, 1 at the edge
    col = _mix(body, core, (0.42 - t) / 0.12)
    col = [np.where(t > 0.72, rim[i], col[i]) for i in range(3)]
    col = [np.where(t > 0.82, body[i], col[i]) for i in range(3)]
    a = np.where(t <= 0.82, 255, np.clip((1 - t) / 0.18, 0, 1) * 140)
    arr = np.zeros((h * SS, w * SS, 4))
    for i in range(3):
        arr[..., i] = col[i][:, None]
    arr[..., 3] = a[:, None]
    img = Image.fromarray(arr.astype(np.uint8), "RGBA")
    d = ImageDraw.Draw(img)
    W = w * SS
    for k in range(9):   # streaks of light along the flow (wrapping round, so the strip tiles)
        yy = h * SS * rnd.uniform(0.25, 0.75)
        x0, L = rnd.uniform(0, W), rnd.uniform(W * 0.2, W * 0.55)
        colr = core if abs(yy / (h * SS) - 0.5) > 0.15 else body
        for off in (0, -W):
            d.line([(x0 + off, yy), (x0 + off + L, yy)], fill=colr + (255,), width=int(SS * 1.2))
    if name in ("bolt", "ofa", "thunder", "hakibolt", "whip"):   # jagged crackle running along the beam
        pts = [(x, h * SS * (0.5 + rnd.uniform(-0.3, 0.3))) for x in np.linspace(0, W, 12)]
        pts[-1] = (W, pts[0][1])
        d.line(pts, fill=(rim if name in ("hakibolt", "whip") else (255, 255, 255)) + (255,), width=int(SS * 1.4))
    return _down(img, w, h)


def crescent_pic(skin, w=128, h=32, after=False):
    """A crescent blade: convex edge at the top (v = 0, model -z: forward), outline / body / core cel bands."""
    name, rim, body, core = SKINS[skin]
    if name in ("sukuna", "yuji"):
        return _approved_cut(name, after, w, h)
    rnd = random.Random(skin * 17 + (3 if after else 0))
    W, H = w * 6, h * 6
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, by, R = W / 2, H * 0.92, W * 0.6

    def arc_y(a):
        m = math.cos(math.radians(60))
        return (math.cos(a) - m) / (1 - m) * H * 0.62

    def edge(lift, jag):
        out = []
        for k in range(61):
            a = math.radians(-60 + 120 * k / 60)
            env = max(0.0, 1 - (abs(a) / math.radians(60)) ** 1.4)
            out.append((cx + math.sin(a) * R, by - arc_y(a) - env * lift + rnd.uniform(-jag, jag) * env))
        return out
    inner = edge(0, 0)
    for col, lift in ((rim, H * 0.24), (body, H * 0.17), (core, H * 0.07)):
        d.polygon(edge(lift, 2) + inner[::-1], fill=col + (255,))
    img = _halo(img, body, 6, 1.0)
    out = img.resize((w, h), Image.LANCZOS)
    if after:
        out.putalpha(out.getchannel("A").point(lambda v: int(v * 0.45)))
    return out


def _approved_cut(name, after, w, h):
    import sukuna_cut as sc   # the approved painting code (copied from the anime-battles-addon branch's sukuna_fx)
    if name == "sukuna":
        pic = sc.rough_crescent(8, ink=(90, 4, 10), body=(200, 16, 28), core=(255, 120, 120), glow=(120, 0, 10),
                                chips=((200, 16, 28), (120, 0, 10)), alpha=0.55) if after else sc.rough_crescent(5)
    else:
        if after:
            return Image.new("RGBA", (w, h), (0, 0, 0, 0))   # Final Yuji: no after-image, no red
        pic = sc.rough_crescent(5, thin=0.55, **sc.CLEAN)
    return pic.resize((w, h), Image.NEAREST)


def mark_pic(kind, n=64):
    rnd = random.Random(MARKS.index(kind) * 31 + 7)
    img, d = _canvas(n, n)
    c = n * SS / 2
    DARK, MID, LIGHT = (28, 24, 26), (58, 52, 50), (120, 112, 104)

    def crack(x, y, a, L, wd, depth):
        pts = [(x, y)]
        for _ in range(6):
            a += rnd.uniform(-0.5, 0.5)
            x += math.cos(a) * L / 6
            y += math.sin(a) * L / 6
            pts.append((x, y))
        d.line(pts, fill=DARK + (235,), width=max(1, int(wd)), joint="curve")
        if depth and wd > SS:
            for k in range(rnd.randint(1, 2)):
                px, py = pts[rnd.randint(2, 5)]
                crack(px, py, a + rnd.choice([-1, 1]) * rnd.uniform(0.5, 1.0), L * 0.45, wd * 0.6, depth - 1)
    if kind == "crack":
        d.ellipse([c - SS * 5, c - SS * 5, c + SS * 5, c + SS * 5], fill=DARK + (220,))
        for k in range(9):
            crack(c, c, k * 0.7 + rnd.uniform(-0.2, 0.2), c * rnd.uniform(0.6, 0.95), SS * 2.2, 2)
    elif kind == "crater":
        d.ellipse([c - c * 0.62, c - c * 0.62, c + c * 0.62, c + c * 0.62], fill=MID + (235,))
        d.ellipse([c - c * 0.5, c - c * 0.46, c + c * 0.5, c + c * 0.54], fill=DARK + (240,))
        d.arc([c - c * 0.62, c - c * 0.62, c + c * 0.62, c + c * 0.62], 200, 340, fill=LIGHT + (255,), width=int(SS * 2))
        for k in range(12):
            a = k * 0.52 + rnd.uniform(-0.2, 0.2)
            crack(c + math.cos(a) * c * 0.58, c + math.sin(a) * c * 0.58, a, c * rnd.uniform(0.3, 0.42), SS * 2, 1)
        for k in range(10):   # rubble on the rim
            a = rnd.uniform(0, 6.28)
            r = c * rnd.uniform(0.62, 0.8)
            s = SS * rnd.uniform(1.2, 2.4)
            x, y = c + math.cos(a) * r, c + math.sin(a) * r
            d.rectangle([x - s, y - s, x + s, y + s], fill=(LIGHT if k % 2 else MID) + (255,))
    elif kind == "scorch":
        img = _radial(n * SS, lambda r, ang: [np.full(r.shape, 18.0), np.full(r.shape, 14.0), np.full(r.shape, 14.0),
                                              np.clip((0.95 - r - 0.08 * np.sin(ang * 9)) / 0.5, 0, 1) * 215])
        d = ImageDraw.Draw(img)
        for k in range(7):
            crack(c, c, k * 0.9 + rnd.uniform(-0.3, 0.3), c * rnd.uniform(0.5, 0.8), SS * 1.6, 1)
    elif kind == "gash":   # a straight cut in the ground along x (the slash's line)
        pts_t = [(c * 0.08 + k * c * 1.84 / 20, c - SS * 2.6 * math.sin(math.pi * k / 20) - rnd.uniform(0, SS)) for k in range(21)]
        pts_b = [(c * 0.08 + k * c * 1.84 / 20, c + SS * 2.6 * math.sin(math.pi * k / 20) + rnd.uniform(0, SS)) for k in range(20, -1, -1)]
        d.polygon(pts_t + pts_b, fill=DARK + (245,))
        for k in range(8):
            x = c * rnd.uniform(0.3, 1.7)
            crack(x, c, rnd.choice([-1, 1]) * math.pi / 2 + rnd.uniform(-0.6, 0.6), c * rnd.uniform(0.15, 0.32), SS * 1.4, 0)
    elif kind == "trench":   # what Hollow Purple tears out of the ground: a deep furrow along x, violet-burnt edges
        top = [(c * 0.04 + k * c * 1.92 / 24, c - c * 0.32 * math.sin(math.pi * (0.15 + 0.7 * k / 24)) - rnd.uniform(0, SS * 2)) for k in range(25)]
        bot = [(c * 0.04 + k * c * 1.92 / 24, c + c * 0.32 * math.sin(math.pi * (0.15 + 0.7 * k / 24)) + rnd.uniform(0, SS * 2)) for k in range(24, -1, -1)]
        d.polygon(top + bot, fill=(90, 40, 150, 200))
        inner = [(x, c + (y - c) * 0.72) for x, y in top + bot]
        d.polygon(inner, fill=(14, 8, 20, 250))
        for k in range(10):
            x = c * rnd.uniform(0.15, 1.85)
            crack(x, c + rnd.choice([-1, 1]) * c * 0.3, rnd.choice([-1, 1]) * math.pi / 2 + rnd.uniform(-0.5, 0.5), c * rnd.uniform(0.15, 0.3), SS * 1.4, 0)
    elif kind == "decay":   # Decay: the ground crumbling to dust - a web of fine cracks, flakes lifting off, grey dust
        img = _radial(n * SS, lambda r, ang: [np.full(r.shape, 120.0), np.full(r.shape, 108.0), np.full(r.shape, 96.0),
                                              np.clip((0.92 - r - 0.07 * np.sin(ang * 11)) / 0.4, 0, 1) * 150])
        d = ImageDraw.Draw(img)
        for k in range(14):
            crack(c, c, k * 0.45 + rnd.uniform(-0.2, 0.2), c * rnd.uniform(0.55, 0.92), SS * 1.4, 2)
        for k in range(26):   # flakes of crumbled ground
            a, r = rnd.uniform(0, 6.28), c * rnd.uniform(0.15, 0.85)
            x, y, sz = c + math.cos(a) * r, c + math.sin(a) * r, SS * rnd.uniform(1.0, 2.4)
            d.polygon([(x - sz, y), (x, y - sz * 0.8), (x + sz, y + sz * 0.3), (x - sz * 0.3, y + sz)], fill=(LIGHT if k % 3 else MID) + (255,))
    elif kind == "splat":
        BL, BM = (90, 0, 8), (175, 8, 22)
        d.ellipse([c - c * 0.4, c - c * 0.36, c + c * 0.42, c + c * 0.4], fill=BL + (240,))
        d.ellipse([c - c * 0.3, c - c * 0.28, c + c * 0.3, c + c * 0.28], fill=BM + (245,))
        for k in range(14):
            a = rnd.uniform(0, 6.28)
            r = c * rnd.uniform(0.45, 0.9)
            s = SS * rnd.uniform(1.2, 3.5)
            x, y = c + math.cos(a) * r, c + math.sin(a) * r
            d.ellipse([x - s, y - s, x + s, y + s], fill=(BM if k % 3 else BL) + (240,))
        return _down(img, n, n, pixel=True)
    return _down(img, n, n)


# ------------------------------------------------------------------ W2 paintings (the looks of the W2 skins)
def flame_pic(skin, n=64):
    """A tongue of fire (Amaterasu's black flames, Flame Breathing, Nezuko's pink blood flames): a round bulb at the
    bottom and licking tongues on top, cel bands outline / body / core, the bright core low in the flame."""
    name, rim, body, core = SKINS[skin]
    rnd = random.Random(skin * 19 + 4)
    W = n * SS
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    tongues = [(0.0, 1.55, 0.42), (-0.55, 0.95, 0.34), (0.6, 1.05, 0.34), (-1.05, 0.5, 0.3), (1.1, 0.45, 0.3)]
    tongues = [(a + rnd.uniform(-0.08, 0.08), h * rnd.uniform(0.9, 1.1), w) for a, h, w in tongues]

    def shape(scale, cy, drop=0.0):
        pts, R = [], W * 0.25 * scale
        for i in range(120):
            th = -math.pi + 2 * math.pi * i / 120          # 0 = straight up
            t = max([h * max(0.0, 1 - abs(th - a) / w) ** 1.6 for a, h, w in tongues] + [0.0])
            r = R * (1 + t * (1 - drop))
            pts.append((W / 2 + math.sin(th) * r, cy - math.cos(th) * r))
        return pts
    cy = W * 0.66
    d.polygon(shape(1.0, cy), fill=rim + (255,))
    d.polygon(shape(0.8, cy + W * 0.02, 0.15), fill=body + (255,))
    d.polygon(shape(0.48, cy + W * 0.06, 0.35), fill=core + (255,))
    for k in range(5):   # sparks flying off the tips
        x, y = W / 2 + rnd.uniform(-0.3, 0.3) * W, W * rnd.uniform(0.05, 0.3)
        r = SS * rnd.uniform(1.0, 2.0)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(body if k % 2 else rim) + (255,))
    img = _halo(img, rim, SS * 2, 0.7)
    return _down(img, n, n)


def swirl_pic(skin, n=64):
    """Kamui: space twisting into a point - dark spiral arms curling into a pale heart, see-through between the arms."""
    name, rim, body, core = SKINS[skin]
    W = n * SS
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c, R = W / 2, W / 2 * 0.94
    for k in range(5):
        a0 = k * 2 * math.pi / 5
        for j in range(60):
            t = j / 60
            a, r = a0 + t * 3.4 * math.pi, R * (1 - t) ** 1.1
            wd = SS * (0.6 + 4.2 * (1 - t) * t * 2.2)
            col = rim if k % 2 else body
            x, y = c + math.cos(a) * r, c + math.sin(a) * r
            d.ellipse([x - wd, y - wd, x + wd, y + wd], fill=col + (255,))
    d.ellipse([c - R * 0.16, c - R * 0.16, c + R * 0.16, c + R * 0.16], fill=core + (255,))
    d.ellipse([c - R * 0.07, c - R * 0.07, c + R * 0.07, c + R * 0.07], fill=(255, 255, 255, 255))
    img = _halo(img, body, SS * 2, 0.6)
    return _down(img, n, n)


def bubble_pic(skin, n=64):
    """Shinra Tensei / a barrier: a clear dome of force - a bright rim, a faint see-through skin, a curved glint."""
    name, rim, body, core = SKINS[skin]

    def f(r, ang):
        col = _mix(body, core, (r - 0.8) / 0.1)
        col = [np.where(r > 0.9, rim[i], col[i]) for i in range(3)]
        a = np.where((r > 0.78) & (r <= 0.95), 255, 0)
        a = np.where(r <= 0.78, np.clip((r - 0.35) / 0.43, 0, 1) ** 2 * 120, a)   # the faint skin, stronger at the edge
        return col + [a]
    img = _radial(n * SS, f)
    d = ImageDraw.Draw(img)
    W = n * SS
    d.arc([W * 0.2, W * 0.2, W * 0.8, W * 0.8], 200, 250, fill=(255, 255, 255, 255), width=int(SS * 2.2))
    return _down(img, n, n)


def quake_pic(skin, n=64):
    """Whitebeard's quake: the air itself cracks like a pane of glass - jagged white cracks with a dark hairline
    running out from a white-hot point, broken rings round them."""
    name, rim, body, core = SKINS[skin]
    rnd = random.Random(skin * 23 + 9)
    W = n * SS
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c, R = W / 2, W / 2 * 0.96
    lines = []
    for k in range(11):
        a = k * 2 * math.pi / 11 + rnd.uniform(-0.15, 0.15)
        pts, r = [(c, c)], 0
        while r < R * 0.95:
            r += R * rnd.uniform(0.12, 0.2)
            aa = a + rnd.uniform(-0.18, 0.18)
            pts.append((c + math.cos(aa) * min(r, R * 0.95), c + math.sin(aa) * min(r, R * 0.95)))
        lines.append(pts)
        if k % 2 == 0:   # a branch
            i = rnd.randint(2, max(2, len(pts) - 2))
            bx, by = pts[min(i, len(pts) - 1)]
            ba = a + rnd.choice([-1, 1]) * rnd.uniform(0.5, 0.9)
            lines.append([(bx, by), (bx + math.cos(ba) * R * 0.25, by + math.sin(ba) * R * 0.25)])
    for rr in (0.38, 0.66):   # the broken rings of the shattered pane
        for k in range(7):
            a0 = rnd.uniform(0, 360)
            d.arc([c - R * rr, c - R * rr, c + R * rr, c + R * rr], a0, a0 + rnd.uniform(18, 34), fill=rim + (255,), width=int(SS * 1.8))
    for pts in lines:
        d.line(pts, fill=rim + (255,), width=int(SS * 3.2), joint="curve")
    for pts in lines:
        d.line(pts, fill=body + (255,), width=int(SS * 1.6), joint="curve")
    d.ellipse([c - R * 0.14, c - R * 0.14, c + R * 0.14, c + R * 0.14], fill=core + (255,))
    img = _halo(img, body, SS * 2, 0.6)
    return _down(img, n, n)


def haki_pic(skin, n=64):
    """Conqueror's Haki: black lightning bolts with a red edge crackling out from a black heart."""
    name, rim, body, core = SKINS[skin]
    rnd = random.Random(skin * 29 + 3)
    W = n * SS
    img = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c, R = W / 2, W / 2 * 0.95
    bolts = []
    for k in range(9):
        a = k * 2 * math.pi / 9 + rnd.uniform(-0.2, 0.2)
        pts, r = [(c, c)], 0
        for j in range(6):
            r += R * rnd.uniform(0.13, 0.18)
            side = (j % 2 * 2 - 1) * rnd.uniform(0.12, 0.3)
            pts.append((c + math.cos(a + side) * min(r, R), c + math.sin(a + side) * min(r, R)))
        bolts.append(pts)
    for pts in bolts:
        d.line(pts, fill=rim + (255,), width=int(SS * 4.2), joint="curve")
    for pts in bolts:
        d.line(pts, fill=body + (255,), width=int(SS * 2.0), joint="curve")
    d.ellipse([c - R * 0.22, c - R * 0.22, c + R * 0.22, c + R * 0.22], fill=rim + (255,))
    d.ellipse([c - R * 0.16, c - R * 0.16, c + R * 0.16, c + R * 0.16], fill=body + (255,))
    img = _halo(img, rim, SS * 2, 0.7)
    return _down(img, n, n)


def chain_strip(skin, w=64, h=32):
    """A chain along the beam: links seen flat (rings) and edge-on (bars), outline / body / glint."""
    name, rim, body, core = SKINS[skin]
    img, d = _canvas(w, h)
    W, H = w * SS, h * SS
    L = W / 4
    for k in range(4):
        x0 = k * L
        if k % 2 == 0:
            d.ellipse([x0 - L * 0.1, H * 0.3, x0 + L * 1.1, H * 0.7], outline=rim + (255,), width=int(SS * 3.2))
            d.ellipse([x0 + L * 0.0, H * 0.34, x0 + L * 1.0, H * 0.66], outline=body + (255,), width=int(SS * 1.8))
            d.arc([x0 + L * 0.1, H * 0.36, x0 + L * 0.9, H * 0.64], 200, 300, fill=core + (255,), width=int(SS * 1.0))
        else:
            d.rounded_rectangle([x0 - L * 0.15, H * 0.43, x0 + L * 1.15, H * 0.57], radius=SS * 2, fill=rim + (255,))
            d.rounded_rectangle([x0 - L * 0.1, H * 0.46, x0 + L * 1.1, H * 0.54], radius=SS * 1, fill=body + (255,))
    return _down(img, w, h)


# ------------------------------------------------------------------ alpha test
_BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 + 1 / 32.0


def alpha_tested(img):
    """The picture as the entity_alphatest material draws it: every pixel fully there or fully gone. Soft parts (the
    glow round a painting, a faded after-image) become an ordered dither of solid pixels, so they keep their weight
    instead of vanishing under the alpha cut; the colour of a cut-away pixel is kept (no dark fringe when filtered)."""
    a = np.asarray(img.convert("RGBA")).astype(np.float32)
    h, w = a.shape[:2]
    thr = np.tile(_BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]
    al = a[..., 3] / 255.0
    a[..., 3] = np.where(al >= 0.92, 255, np.where(al > thr * 0.92, 255, 0))
    return Image.fromarray(a.astype(np.uint8), "RGBA")


# ------------------------------------------------------------------ geometry + animations (one per type)
U = 16


def _cross(g, bone, size, r, n=5, flat=True):
    """A picture on crossed planes through the bone's origin: upright facing z, x, the two diagonals, and flat."""
    g.plane(bone, (0, 0, 0), (size, size), r, "z")
    g.plane(bone, (0, 0, 0), (size, size), r, "x")
    if n >= 5:
        g.plane(bone, (0, 0, 0), (size, size), r, "z", rot=(0, 45, 0), pivot=(0, 0, 0))
        g.plane(bone, (0, 0, 0), (size, size), r, "z", rot=(0, -45, 0), pivot=(0, 0, 0))
    if flat:
        g.plane(bone, (0, 0, 0), (size, size), r, "y")



# ------------------------------------------------------------------ R2: a 3D core under the 2D painting
# The big signature techniques (chosen by the script: ab:c3 = 1) get a solid core - a rounded voxel ball, an
# octagonal rod - inside their painted planes: the painting's outline and glow stay round it as the 2D layer, the
# solid gives it volume. Entities draw with ignore_lighting, so the shading is painted on the faces: the top in the
# technique's white-hot core colour, the sides from core to body (lighter at the top), the bottom in the body colour.
# Every core cube shares ONE uv map (top / sides / bottom swatches), so no pixel is borrowed from another part.
C3 = "query.property('ab:c3')"
SW = 16   # each swatch: 16 x 16 px


def core_swatches(skin):
    """Three swatches side by side (48 x 16): top (core colour), side (core to body, top to bottom), bottom (body)."""
    name, rim, body, core = SKINS[skin]
    if name == "hollow":
        rim, body, core = (120, 30, 220), (179, 51, 255), (245, 230, 255)
    img = Image.new("RGBA", (3 * SW, SW))
    px = img.load()
    for y in range(SW):
        t = y / (SW - 1)
        side = tuple(int(round(v)) for v in _mix(core, body, 0.2 + 0.25 * t))
        for x in range(SW):
            px[x, y] = tuple(int(round(v)) for v in _mix(core, body, 0.06)) + (255,)
            px[SW + x, y] = side + (255,)
            px[2 * SW + x, y] = tuple(int(round(v)) for v in _mix(body, rim, 0.18)) + (255,)
    return img


def core_uv(x0, y0):
    top = {"uv": [x0, y0], "uv_size": [SW, SW]}
    side = {"uv": [x0 + SW, y0], "uv_size": [SW, SW]}
    bot = {"uv": [x0 + 2 * SW, y0], "uv_size": [SW, SW]}
    return {"up": top, "down": bot, "north": side, "south": side, "east": side, "west": side}


def solid(bone, center, size, uv, rot=None):
    c = {"origin": [round(center[i] - size[i] / 2, 3) for i in range(3)], "size": [round(v, 3) for v in size], "uv": uv}
    if rot:
        c["rotation"] = [round(v, 3) for v in rot]
        c["pivot"] = [round(v, 3) for v in center]
    bone["cubes"].append(c)


def voxel_ball(bone, center, r, uv):
    """A voxel ball of radius r (px): seven layers, each an octagon (a square and the same square turned 45 degrees)
    as wide as the sphere at that height, so it reads round from every side without corners poking out."""
    for yc in (-0.84, -0.56, -0.28, 0.0, 0.28, 0.56, 0.84):
        w = r * math.sqrt(max(0.0, 1.0 - (abs(yc) + 0.07) ** 2))
        side = round(2 * w / 1.12, 2)
        c = (center[0], center[1] + yc * r, center[2])
        solid(bone, c, (side, round(0.29 * r, 2), side), uv)
        solid(bone, c, (side, round(0.29 * r, 2), side), uv, rot=(0, 45, 0))


def type_orb():
    at = Atlas(64, 80)
    r = at.add(Image.new("RGBA", (64, 64)))
    g = Geo("fx2d_orb", at)
    g.bone("fly", parent=None)
    g.bone("root", parent="fly")
    g.bone("spin")
    _cross(g, g.bones[-1], U, r, flat=False)   # upright only: a flat disc through a ball reads as a planet's ring
    core = g.bone("core")   # R2: the solid heart of the ball (ab:c3), inside the painted disc's rim and glow
    voxel_ball(core, (0, 0, 0), 3.8, core_uv(0, 64))
    sz = f"{P('size')} * {GROW} * {FADE}"
    anim = {"fly": {"position": fly_pos()}, "root": {"scale": [sz] * 3},
            "spin": {"rotation": [0, f"{LT} * 240.0", 0],
                     "scale": [f"1.0 + math.sin({LT} * 1400.0) * 0.05"] * 3},
            "core": {"scale": [C3] * 3}}

    def paint(s):
        img = Image.new("RGBA", (64, 80))
        img.paste(orb_pic(s), (0, 0))
        img.paste(core_swatches(s), (0, 64))
        return img
    return g, {"animation.ab.fx2d_orb.spin": {"loop": True, "bones": anim}}, (128, 128, [0, 0, 0]), paint, (64, 80)


def type_burst():
    at = Atlas(64, 64)
    r = at.add(Image.new("RGBA", (64, 64)))
    g = Geo("fx2d_burst", at)
    g.bone("root", parent=None)
    g.bone("pop")
    _cross(g, g.bones[-1], U, r)
    s = f"{P('size')} * (0.35 + 0.85 * {clampf(f'{LT} / 0.07')}) * {clampf(f'(0.45 - {LT}) / 0.22')}"
    anim = {"root": {"scale": [s] * 3}, "pop": {"rotation": [0, f"{LT} * 160.0", f"{LT} * 90.0"]}}
    return g, {"animation.ab.fx2d_burst.pop": {"loop": "hold_on_last_frame", "animation_length": 0.45, "bones": anim}}, (16, 16, [0, 0, 0]), star_pic, (64, 64)


def type_wave():
    at = Atlas(64, 64)
    r = at.add(Image.new("RGBA", (64, 64)))
    g = Geo("fx2d_wave", at)
    g.bone("root", parent=None)
    a = g.bone("ring_a")
    g.plane(a, (0, 1, 0), (2 * U, 2 * U), r, "y")
    b = g.bone("ring_b")
    g.plane(b, (0, 2, 0), (2 * U, 2 * U), r, "y")
    grow = lambda t0, k: f"{P('size')} * {k} * (0.12 + 0.88 * {clampf(f'({LT} - {t0}) / 0.32')}) * {FADE}"   # noqa: E731
    # W2: ab:pt stands the ring up (90: an upright disc facing along the entity's yaw - Kamui's twist, a ripple)
    anim = {"root": {"rotation": [P("pitch"), 0, 0]},
            "ring_a": {"scale": [grow(0, 1.0), 1, grow(0, 1.0)], "rotation": [0, f"{LT} * 60.0", 0]},
            "ring_b": {"scale": [grow(0.08, 0.7), 1, grow(0.08, 0.7)], "rotation": [0, f"-{LT} * 90.0", 0]}}
    return g, {"animation.ab.fx2d_wave.spread": {"loop": True, "bones": anim}}, (32, 32, [0, 0, 0]), ring_pic, (64, 64)


def type_mark():
    at = Atlas(64, 64)
    r = at.add(Image.new("RGBA", (64, 64)))
    g = Geo("fx2d_mark", at)
    g.bone("root", parent=None)
    m = g.bone("decal")
    g.plane(m, (0, 0.4, 0), (2 * U, 2 * U), r, "y")
    s = f"{P('size')} * (0.55 + 0.45 * {clampf(f'{LT} / 0.1')}) * {clampf(f'(5.0 - {LT}) / 0.8')} * {GROW}"   # W2: GROW spreads it (Decay)
    anim = {"root": {"rotation": [0, P("roll"), 0]}, "decal": {"scale": [s, 1, s]}}
    return g, {"animation.ab.fx2d_mark.stay": {"loop": "hold_on_last_frame", "animation_length": 5.0, "bones": anim}}, (16, 4, [0, 0, 0]), None, (64, 64)


def type_beam():
    at = Atlas(64, 80)
    strip = at.add(Image.new("RGBA", (64, 32)))
    at.x, at.y, at.row = 0, 32, 0
    flare = at.add(Image.new("RGBA", (32, 32)))
    head = at.add(Image.new("RGBA", (32, 32)))
    at.x, at.y, at.row = 0, 64, 0
    at.add(Image.new("RGBA", (3 * SW, SW)))   # R2: the core swatches
    g = Geo("fx2d_beam", at)
    g.bone("root", parent=None)
    sh = g.bone("shaft")
    for rot in (0, 90, 45, -45):   # the ribbon crossed four ways round the shaft (u runs along it)
        g.plane(sh, (0, 0, -U / 2), (U, 10), strip, "x", rot=(0, 0, rot) if rot else None, pivot=(0, 0, 0))
    mz = g.bone("muzzle")
    _cross(g, mz, 12, flare)
    hd = g.bone("head")
    _cross(g, hd, 13, head)
    # R2: the solid core (ab:c3): an octagonal rod along the shaft (not turning, so its painted shading stays put) and a
    # round voxel head at the tip, inside the ribbon's outline and glow
    cr = g.bone("core")
    uv = core_uv(0, 64)
    solid(cr, (0, 0, -U / 2), (5.6, 5.6, U), uv)
    solid(cr, (0, 0, -U / 2), (5.6, 5.6, U), uv, rot=(0, 0, 45))
    hc = g.bone("headcore")
    voxel_ball(hc, (0, 0, 0), 5.0, uv)
    # R2 (the user: "the Kamehameha should go out like a progress bar from 1% to 100%, along its length, not widen"):
    # the width is fixed from the first frame (no pulse, no swelling); only the length grows, the tip travelling out
    # from the hands at the script's speed (ab:mv) up to ab:ln. When it ends (ab:fo / ab:fd, set by fadeVfx) it does
    # not narrow either: its tail leaves the hands and runs out along the beam after the tip.
    sz = P('size')
    ln = f"(query.property('ab:mv') > 0 ? math.min({P('len')}, query.property('ab:mv') * 0.2 * {LT}) : {P('len')})"
    k = f"(query.property('ab:fo') > 0 ? math.clamp(({_T20} - query.property('ab:fo')) / math.max(query.property('ab:fd'), 1), 0.0, 1.0) : 0.0)"
    tail = f"({ln} * {k})"
    sp = f"({P('skin')} == 27 ? 1.0 : 0.0)"
    anim = {"root": {"rotation": [P("pitch"), 0, 0]},
            "shaft": {"position": [0, 0, f"-{tail} * {U}.0"],
                      "scale": [sz, sz, f"math.max({ln} - {tail}, 0.01)"], "rotation": [0, 0, f"{LT} * 200.0"]},
            # the glow at the hands: a round flare of the beam's own colour (no spiky star), gone once the tail leaves
            "muzzle": {"scale": [f"{sz} * 1.4 * (1.0 - {k})"] * 3, "rotation": [0, f"{LT} * 400.0", 0]},
            # Piercing Blood (skin 27): the head is a spear tip, long along the beam, that does not tumble
            "head": {"position": [0, 0, f"-{ln} * {U}.0 - {sp} * {sz} * 3.0"],
                     "scale": [f"{sz} * 1.25 * (1.0 - {sp} * 0.3) * (1.0 - {k})"] * 2
                     + [f"{sz} * 1.25 * (1.0 + {sp} * 1.8) * (1.0 - {k})"],
                     "rotation": [f"{LT} * 300.0 * (1.0 - {sp})", 0, f"{LT} * 200.0 * {sp}"]},
            "core": {"position": [0, 0, f"-{tail} * {U}.0"],
                     "scale": [f"{sz} * {C3}", f"{sz} * {C3}", f"math.max({ln} - {tail}, 0.01) * {C3}"]},
            "headcore": {"position": [0, 0, f"-{ln} * {U}.0"], "scale": [f"{sz} * 1.25 * {C3} * (1.0 - {k})"] * 3}}

    def paint(s):
        img = Image.new("RGBA", (64, 80))
        spear = SKINS[s][0] == "piercing"
        img.paste(blood_strip() if spear else beam_strip(s), (0, 0))
        img.paste(orb_pic(s, 32), (0, 32))   # R2: the flare at the hands is round, not a spiky star
        img.paste(spear_tip_pic(32) if spear else orb_pic(s, 32), (32, 32))
        img.paste(core_swatches(s), (0, 64))
        return img
    return g, {"animation.ab.fx2d_beam.flow": {"loop": True, "bones": anim}}, (128, 128, [0, 0, 0]), paint, (64, 80)


def type_slash():
    at = Atlas(128, 64)
    blade = at.add(Image.new("RGBA", (128, 32)))
    after = at.add(Image.new("RGBA", (128, 32)))
    g = Geo("fx2d_slash", at)
    g.bone("fly", parent=None)
    g.bone("root", parent="fly")
    g.bone("roll", parent="root")  # the roll turns the cut about its own line of flight, THEN the pitch tilts that line
    b = g.bone("blade", parent="roll")
    g.plane(b, (0, 0, -1), (2 * U, U / 2), blade, "y")     # flat on the cut, the edge leading (-z)
    g.plane(b, (0, 0, 0), (2 * U, U / 2), blade, "z")      # upright, seen from the front and the back
    g.plane(b, (0, 0, 2), (1.4 * U, U / 3), blade, "x")     # edge-on from the side: a streak of the blade along its flight
    a = g.bone("after", parent="roll")
    g.plane(a, (0, 0, 5), (1.85 * U, U / 2.2), after, "y")
    g.plane(a, (0, 0, 10), (1.65 * U, U / 2.5), after, "y")
    sz = f"{P('size')} * {GROW} * {FADE}"
    anim = {"fly": {"position": fly_pos()}, "root": {"rotation": [P("pitch"), 0, 0], "scale": [sz] * 3},
            "roll": {"rotation": [0, 0, P("roll")]}, "blade": {"scale": [f"0.35 + 0.7 * {clampf(f'{LT} / 0.06')}", 1, 1]},
            "after": {"scale": [clampf(f"({LT} - 0.03) / 0.08"), 1, 1]}}

    def paint(s):
        img = Image.new("RGBA", (128, 64))
        img.paste(crescent_pic(s), (0, 0))
        img.paste(crescent_pic(s, after=True), (0, 32))
        return img
    return g, {"animation.ab.fx2d_slash.cut": {"loop": True, "bones": anim}}, (128, 128, [0, 0, 0]), paint, (128, 64)


# the user (2.9.10): the painted star burst (fx2d_burst) and the painted ground ring (fx2d_wave) are removed from the
# add-on entirely - no entities, models, animations or textures are written for them any more
TYPES = {"fx2d_beam": type_beam, "fx2d_orb": type_orb, "fx2d_slash": type_slash, "fx2d_mark": type_mark}


def skins_of(name):
    return MARKS if name == "fx2d_mark" else [s[0] for s in SKINS]


def paintings(name):
    g, anims, bounds, paint, size = TYPES[name]()
    if name == "fx2d_mark":
        return g, anims, bounds, [mark_pic(k) for k in MARKS]
    return g, anims, bounds, [paint(i) for i in range(len(SKINS))]


def _bp(ident, nskin):
    i = lambda lo, hi, dv: {"type": "int", "range": [lo, hi], "default": dv, "client_sync": True}   # noqa: E731
    return {"format_version": "1.21.60", "minecraft:entity": {
        "description": {"identifier": ident, "is_spawnable": False, "is_summonable": True,
                        "properties": {"ab:skin": i(0, nskin - 1, 0), "ab:sz": i(0, 400, 10), "ab:ln": i(0, 800, 0),
                                       "ab:pt": i(-90, 90, 0), "ab:rl": i(-360, 360, 0),
                                       "ab:mv": i(0, 1000, 0), "ab:gr": i(0, 400, 0), "ab:g0": i(0, 100, 15),
                                       "ab:fo": i(0, 2400, 0), "ab:fd": i(0, 200, 5), "ab:c3": i(0, 1, 0)}},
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


def build(RP, BP):
    an_all, rc_all = {}, {}
    for name in TYPES:
        g, anims, bounds, pics = paintings(name)
        tdir = os.path.join(RP, "textures", "entity", "fx2d", name)
        os.makedirs(tdir, exist_ok=True)
        keys = skins_of(name)
        for k, pic in zip(keys, pics):
            alpha_tested(pic).save(os.path.join(tdir, f"{k}.png"))
        flat = {0: ("east", "west"), 1: ("up", "down"), 2: ("north", "south")}
        for bone in g.bones:   # one picture on crossed planes: both faces of a plane name the same rect; the
            for c in bone.get("cubes", []):   # edge-on faces (no area) are left out, as on the fighters' flat parts
                if 0 not in c["size"]:
                    continue   # R2: a solid core cube keeps its own per-face uv
                r = next(iter(c["uv"].values()))
                c["uv"] = {f: dict(r) for f in flat[c["size"].index(0)]}
        with open(os.path.join(RP, "models", "entity", f"{name}.geo.json"), "w") as f:
            json.dump(g.json(bounds), f, indent=1)
        an_all.update(anims)
        ident = f"ab:{name}"
        with open(os.path.join(BP, "entities", f"{name}.json"), "w") as f:
            json.dump(_bp(ident, len(keys)), f, indent=1)
        amap = {k.split(".")[-1]: k for k in anims}
        client = {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
            "identifier": ident,
            "materials": {"default": "entity_alphatest"},
            "textures": {f"s{i}": f"textures/entity/fx2d/{name}/{k}" for i, k in enumerate(keys)},
            "geometry": {"default": f"geometry.ab.{name}"},
            "animations": amap,
            "scripts": {"animate": list(amap)},
            "render_controllers": [f"controller.render.ab.{name}"]}}}
        with open(os.path.join(RP, "entity", f"{name}.entity.json"), "w") as f:
            json.dump(client, f, indent=1)
        rc_all[f"controller.render.ab.{name}"] = {
            "arrays": {"textures": {"Array.skin": [f"Texture.s{i}" for i in range(len(keys))]}},
            "geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
            "textures": [f"Array.skin[{P('skin')}]"], "ignore_lighting": True}
    with open(os.path.join(RP, "animations", "fx2d.animation.json"), "w") as f:
        json.dump({"format_version": "1.10.0", "animations": an_all}, f, indent=1)
    with open(os.path.join(RP, "render_controllers", "fx2d.render_controllers.json"), "w") as f:
        json.dump({"format_version": "1.10.0", "render_controllers": rc_all}, f, indent=1)


if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "fx2d_sheet.png"
    rows = []
    for name in TYPES:
        _, _, _, pics = paintings(name)
        rows.append((name, pics))
    cw = 140
    sheet = Image.new("RGBA", (cw * len(SKINS), cw * len(rows)), (96, 106, 126, 255))
    d = ImageDraw.Draw(sheet)
    for ri, (name, pics) in enumerate(rows):
        for ci, p in enumerate(pics):
            k = min((cw - 14) / p.width, (cw - 14) / p.height)
            q = p.resize((max(1, int(p.width * k)), max(1, int(p.height * k))), Image.NEAREST)
            sheet.alpha_composite(q, (ci * cw + 7, ri * cw + 12))
            d.text((ci * cw + 4, ri * cw), f"{name[5:]}:{(skins_of(name))[ci]}", fill=(255, 255, 255, 255))
    sheet.save(out)
