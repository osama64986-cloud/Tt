"""Sukuna's Malevolent Shrine (v2): ONE cast, two stages, one effect entity (ab:domain_shrine).

  closed  a barrier dome in the Unlimited Void's manner (tools/domains.py: painted sky panels, a sphere that swells out
          of the caster's hand) in Sukuna's colours: near-black and dark crimson, red veins and sigils, no stars. The
          shrine rises inside it over a pool of blood.
  opened  (script sets ab:dphase 2, ~6 s in) the barrier cracks and breaks away in red-black shards; the open domain
          is left: the shrine on its blood pool, which spreads out to the wider cut zone.
  end     (ab:dphase 1, ~22 s, or the domain broken) the shrine sinks into the ground and the pool drains.

The shrine is redrawn after the anime: a dark Japanese shrine (deep red-black lacquered pillars, dark wooden two-tier
flared roof, ox horns growing out of the ridge) on a heap of skulls and bones - every skull its own small box, of
varied size and tilt, stacked in a rough pyramid round a core of bone rubble; the toothed maw sits inside the shrine
opening, between the front pillars (gums top and bottom, fangs on both jaws, a tongue, a dark throat set back).

Controller states: closed [closed, hold] -> opened [shatter, hold] -> end [hold, fade, sink]; closed -> broken
[shatter, hold, sink] when the domain ends before the barrier opened. hold only reads query.life_time, so it runs on
unchanged through every switch. Models face -z; the shrine stands behind the caster (+z)."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw

from fx_paint import Canvas, glow_lines, hexc, jagged, noise, ramp_layer, smooth
from domains import (U, TEX, S, _k, _face, _r, bone, box, quad, geo_file, dome_panels, dome_shatter, sphere_quads,
                     facing_quad, p_crack, p_ring)

SH_R = 15.0          # the barrier dome (blocks), the same size as the Void's
SH_Z = 6.0           # the mound's centre behind the caster
POOL_OPEN = 1.45     # the pool spreads this much when the barrier breaks (radius ~14 -> ~20)

REG = {"sky": (0, 0, 256, 96), "pool": (0, 96, 128, 128), "cap": (128, 96, 64, 64), "seed": (192, 96, 64, 64),
       "wood": (128, 160, 32, 32), "pillar": (160, 160, 32, 32), "crack": (192, 160, 64, 64), "roof": (128, 192, 64, 32),
       "rubble": (0, 224, 64, 32), "skull0": (64, 224, 16, 16), "skull1": (80, 224, 16, 16), "skull2": (96, 224, 16, 16),
       "cranium": (112, 224, 16, 16), "bone": (64, 240, 16, 16), "gum": (80, 240, 16, 16), "throat": (96, 240, 16, 16),
       "tongue": (112, 240, 16, 16), "tooth_dn": (128, 224, 16, 32), "tooth_up": (144, 224, 16, 32),
       "horn": (160, 224, 32, 16), "glow": (192, 224, 32, 32),
       "cranium1": (224, 224, 16, 16), "cranium2": (240, 224, 16, 16)}   # each skull face has its own cranium copy
SPRITES = ("tooth_dn", "tooth_up", "glow", "crack", "cap")   # transparent round their picture (edge texels cleared)
BLEND = ["pool", "glow", "cracks"]


# ------------------------------------------------------------------ painting
def _pil(w, h, col=(0, 0, 0, 0)):
    im = Image.new("RGBA", (w, h), col)
    return im, ImageDraw.Draw(im)


def p_sky(w, h):
    """the closed barrier seen from inside and out: near-black, crimson nebulae, branching red veins, faint sigils"""
    cv = Canvas(w, h)
    v, u = cv.v, cv.u
    cv.over(ramp_layer(cv, v, [(0, hexc("#2a0408")), (0.25, hexc("#120204")), (0.6, hexc("#060102")), (1.0, hexc("#0c0103"))]))
    n1 = noise(cv.W, cv.H, 3, 141, octaves=5, periodic_x=True)
    n2 = noise(cv.W, cv.H, 5, 142, octaves=4, periodic_x=True)
    cv.add(cv.layer(hexc("#5a0610"), smooth(0.5, 0.85, n1) * 0.42))
    cv.add(cv.layer(hexc("#9a0c18"), smooth(0.68, 0.95, n2) * 0.35))
    rng = random.Random(143)
    veins = []
    for k in range(14):   # veins climbing towards the crown of the dome, forking
        x = rng.uniform(0, w)
        y0 = rng.uniform(0.7, 1.0) * h
        p1 = (x + rng.uniform(-18, 18), rng.uniform(0.0, 0.35) * h)
        main = jagged((x, y0), p1, rng, depth=4, rough=0.22)
        veins.append(main)
        for _ in range(2):
            p0 = main[rng.randrange(3, len(main) - 2)]
            a = rng.uniform(-2.6, -0.5)
            veins.append(jagged(p0, (p0[0] + math.cos(a) * 14, p0[1] + math.sin(a) * 14), rng, depth=3, rough=0.3))
    lay = Canvas(w, h)
    glow_lines(lay, veins, hexc("#ff3a3a"), hexc("#8a0010"), width=0.5, glow=1.2, glow_alpha=0.6, core_alpha=0.7)
    cv.add(lay.px)
    sig = []
    for k in range(6):    # sigils: a ring with a slash through it and ticks round it
        cx, cy, r = (k + 0.5) * w / 6 + rng.uniform(-6, 6), rng.uniform(0.45, 0.8) * h, rng.uniform(5, 8)
        sig.append([(cx + math.cos(t / 12 * 2 * math.pi) * r, cy + math.sin(t / 12 * 2 * math.pi) * r) for t in range(13)])
        a = rng.uniform(0, math.pi)
        sig.append([(cx - math.cos(a) * r * 1.3, cy - math.sin(a) * r * 1.3), (cx + math.cos(a) * r * 1.3, cy + math.sin(a) * r * 1.3)])
        for t in range(0, 12, 3):
            b = t / 12 * 2 * math.pi + 0.3
            sig.append([(cx + math.cos(b) * r, cy + math.sin(b) * r), (cx + math.cos(b) * r * 1.35, cy + math.sin(b) * r * 1.35)])
    lay = Canvas(w, h)
    glow_lines(lay, sig, hexc("#e0202c"), hexc("#600008"), width=0.45, glow=0.9, glow_alpha=0.45, core_alpha=0.55)
    cv.add(lay.px)
    cv.px[..., 3] = 1.0
    return cv.done()


def p_cap(w, h):
    cv = Canvas(w, h)
    r, th = cv.polar()
    cv.over(ramp_layer(cv, r, [(0, hexc("#ff5a4a")), (0.12, hexc("#c0101c")), (0.35, hexc("#5a0610")), (0.7, hexc("#22030a")),
                                (1.0, hexc("#2a0408"))]))
    cv.add(cv.layer(hexc("#ff2a2a"), (0.5 + 0.5 * np.cos(th * 9)) ** 12 * smooth(0.95, 0.15, r) * 0.3))
    cv.px *= (r < 1.0)[..., None]
    return cv.done()


def p_seed(w, h):
    cv = Canvas(w, h)
    n = noise(cv.W, cv.H, 3, 155, octaves=4, periodic_x=True, periodic_y=True)
    cv.over(cv.layer(hexc("#070102"), np.ones((cv.H, cv.W))))
    cv.add(cv.layer(hexc("#6a0610"), smooth(0.55, 0.9, n) * 0.5))
    cv.add(cv.layer(hexc("#2a0206"), smooth(0.6, 0.9, 1 - n) * 0.4))
    return cv.done()


def p_pool(w, h):
    cv = Canvas(w, h)
    r, th = cv.polar()
    n = noise(cv.W, cv.H, 4, 195)
    rr = r + (n - 0.5) * 0.12   # a ragged edge, not a perfect disc
    cv.over(ramp_layer(cv, rr, [(0, hexc("#5e0810")), (0.55, hexc("#3a0408")), (0.9, hexc("#1c0204")), (1.0, hexc("#1c0204"))]))
    cv.add(cv.layer(hexc("#ff3a3a"), (0.5 + 0.5 * np.cos(r * 38 + n * 8)) ** 14 * 0.22 * smooth(1.0, 0.3, r)))
    cv.add(cv.layer(hexc("#ff9a9a"), smooth(0.82, 1.0, n) * 0.18 * smooth(0.9, 0.2, r)))
    cv.px *= smooth(1.0, 0.86, rr)[..., None]
    return cv.done()


def p_wood(w, h):
    im, d = _pil(w, h, (34, 12, 10, 255))
    rng = random.Random(161)
    for y in range(h):
        if rng.random() < 0.35:
            d.line([0, y, w, y], fill=(22, 7, 6, 255) if rng.random() < 0.7 else (52, 18, 14, 255))
    for _ in range(5):
        x, y = rng.randrange(w), rng.randrange(h)
        d.ellipse([x - 2, y - 1, x + 2, y + 1], outline=(18, 5, 4, 255))
    return im


def p_pillar(w, h):
    """deep red-black lacquer: dark at the edges, a dull red sheen down the middle, a few chips"""
    im, d = _pil(w, h)
    for x in range(w):
        t = abs(x / (w - 1) - 0.45) * 2
        c = (int(92 - 70 * t), int(10 - 6 * t), int(16 - 11 * t), 255)
        d.line([x, 0, x, h], fill=c)
    d.line([w // 3, 0, w // 3, h], fill=(128, 24, 28, 255))
    rng = random.Random(167)
    for _ in range(6):
        x, y = rng.randrange(w), rng.randrange(h)
        d.rectangle([x, y, x + 1, y + rng.randint(1, 3)], fill=(16, 3, 4, 255))
    return im


def p_roof(w, h):
    """dark roof tiles in rows, the eave edge trimmed in dull red"""
    im, d = _pil(w, h, (24, 12, 12, 255))
    for y in range(0, h - 5, 4):
        d.line([0, y, w, y], fill=(10, 4, 5, 255))
        off = 2 if (y // 4) % 2 else 0
        for x in range(off, w, 5):
            d.line([x, y, x, y + 3], fill=(14, 6, 7, 255))
            d.point((x + 2, y + 1), fill=(46, 22, 22, 255))
    d.rectangle([0, h - 5, w, h], fill=(110, 14, 18, 255))
    d.line([0, h - 4, w, h - 4], fill=(170, 30, 30, 255))
    return im


BONE, BONE_S, BONE_D, SOCK = (226, 214, 186), (180, 164, 134), (118, 100, 78), (20, 8, 8)


def p_rubble(w, h):
    """the heap's core: a jumble of dark bones and broken skulls (random, no repeat pattern)"""
    im, d = _pil(w, h, (20, 11, 9, 255))
    rng = random.Random(171)
    for _ in range(45):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        L, a = rng.uniform(3, 8), rng.uniform(0, math.pi)
        c = rng.choice([(70, 56, 44), (92, 76, 60), (60, 46, 36), (120, 104, 82)])
        d.line([x, y, x + math.cos(a) * L, y + math.sin(a) * L], fill=c + (255,), width=rng.choice([1, 1, 2]))
    for _ in range(9):
        x, y, k = rng.uniform(0, w - 6), rng.uniform(0, h - 6), rng.randint(4, 6)
        d.ellipse([x, y, x + k, y + k * 0.8], fill=(112, 98, 78, 255))
        d.point((x + k * 0.3, y + k * 0.45), fill=SOCK + (255,))
        d.point((x + k * 0.7, y + k * 0.45), fill=SOCK + (255,))
    for _ in range(40):
        d.point((rng.uniform(0, w), rng.uniform(0, h)), fill=(12, 6, 5, 255))
    return im


SKULL = [  # 16 x 16 front of a skull: B bone, S shade, D dark bone, X socket, '.' shadow behind it
    "....BBBBBBBB....",
    "..BBBBBBBBBBSS..",
    ".BBBBBBBBBBBBSS.",
    ".BBBBBBBBBBBBBS.",
    "BBBBBBBBBBBBBBSS",
    "BBXXXXBBBBXXXXSS",
    "BBXXXXXBBXXXXXSS",
    "BBXXXXXBBXXXXXBS",
    ".BBXXXBBBBXXXBS.",
    "..BBBBBXXBBBBS..",
    "...BBBBXXBBBSS..",
    "...SBBBBBBBBS...",
    "...BXBXBXBXBS...",
    "...SBBBBBBBSS...",
    "....SXBXBXBS....",
    ".....SSSSSS.....",
]


def p_skull(var):
    def fn(w, h):
        pal = {"B": BONE, "S": BONE_S, "D": BONE_D, "X": SOCK, ".": (34, 20, 16)}
        if var == 1:    # older, yellowed, cracked
            pal.update(B=(204, 190, 150), S=(150, 132, 100))
        if var == 2:    # blood-stained, jaw gone
            pal.update(B=(214, 196, 172), S=(150, 70, 60))
        im, d = _pil(w, h)
        for y, row in enumerate(SKULL):
            for x, ch in enumerate(row):
                c = pal[ch]
                if var == 2 and y >= 12:
                    c = pal["."]
                d.point((x, y), fill=c + (255,))
        if var == 1:
            d.line([5, 0, 7, 3, 6, 5], fill=BONE_D + (255,))
        if var == 2:
            d.line([10, 1, 12, 4], fill=(120, 10, 16, 255))
            d.point((11, 2), fill=(160, 16, 24, 255))
        return im
    return fn


def p_cranium(w, h):
    im, d = _pil(w, h, BONE + (255,))
    for x in range(w):
        t = x / (w - 1)
        if t > 0.6:
            d.line([x, 0, x, h], fill=BONE_S + (255,))
    d.line([0, h - 1, w, h - 1], fill=BONE_D + (255,))
    d.line([4, 3, 6, 6, 5, 9], fill=BONE_D + (255,))
    d.point((10, 4), fill=(240, 232, 212, 255))
    return im


def p_bone(w, h):
    im, d = _pil(w, h, BONE + (255,))
    d.line([0, 0, w, 0], fill=BONE_S + (255,))
    d.line([0, h - 1, w, h - 1], fill=BONE_D + (255,))
    d.line([0, h - 2, w, h - 2], fill=BONE_S + (255,))
    rng = random.Random(181)
    for _ in range(6):
        x, y = rng.randrange(w), rng.randrange(2, h - 3)
        d.line([x, y, x + 3, y], fill=BONE_S + (255,))
    return im


def p_flat(base, dots, seed):
    def fn(w, h):
        im, d = _pil(w, h, base + (255,))
        rng = random.Random(seed)
        for _ in range(10):
            d.point((rng.randrange(w), rng.randrange(h)), fill=dots + (255,))
        return im
    return fn


def p_throat(w, h):
    cv = Canvas(w, h)
    r, _ = cv.polar()
    cv.over(ramp_layer(cv, r, [(0, hexc("#020001")), (0.5, hexc("#140204")), (1.0, hexc("#3a050a"))]))
    cv.px[..., 3] = 1.0
    return cv.done()


def p_tooth(up):
    """a long pointed fang, ivory with a shaded side and a dark outline; transparent round it"""
    def fn(w, h):
        im, d = _pil(w, h)
        poly = [(1, 0), (w - 2, 0), (w // 2, h - 1)]
        d.polygon(poly, fill=(236, 226, 200, 255), outline=(60, 40, 30, 255))
        d.polygon([(w // 2 + 1, 1), (w - 3, 1), (w // 2, h - 4)], fill=(186, 168, 136, 255))
        d.line([(3, 1), (w // 2 - 1, h - 6)], fill=(252, 248, 236, 255))
        return im.transpose(Image.FLIP_TOP_BOTTOM) if up else im
    return fn


def p_horn(w, h):
    im, d = _pil(w, h)
    for x in range(w):
        t = x / (w - 1)
        col = tuple(int(a + (b - a) * t ** 1.4) for a, b in zip((34, 6, 8), (232, 220, 192)))
        d.line([x, 0, x, h], fill=col + (255,))
        if x % 5 == 0 and t < 0.8:
            d.line([x, 0, x, h], fill=tuple(int(c * 0.65) for c in col) + (255,))
    d.line([0, 0, w, 0], fill=(20, 4, 5, 255))
    return im


def p_glow(w, h):
    cv = Canvas(w, h)
    r, _ = cv.polar()
    cv.add(cv.layer(hexc("#ff1a1a"), np.exp(-(r / 0.45) ** 2) * 0.85))
    cv.add(cv.layer(hexc("#ffb0a0"), np.exp(-(r / 0.12) ** 2) * 0.8))
    return cv.done()


def texture(path):
    painters = {"sky": p_sky, "pool": p_pool, "cap": p_cap, "seed": p_seed, "wood": p_wood, "pillar": p_pillar,
                "crack": p_crack(hexc("#ffd8d0"), hexc("#ff1a1a"), seed=9, width=0.8), "roof": p_roof, "rubble": p_rubble,
                "skull0": p_skull(0), "skull1": p_skull(1), "skull2": p_skull(2), "cranium": p_cranium, "cranium1": p_cranium,
                "cranium2": p_cranium, "bone": p_bone,
                "gum": p_flat((70, 6, 12), (110, 16, 24), 191), "throat": p_throat, "tongue": p_flat((160, 24, 40), (200, 60, 70), 193),
                "tooth_dn": p_tooth(False), "tooth_up": p_tooth(True), "horn": p_horn, "glow": p_glow}
    im = Image.new("RGBA", (TEX, TEX), (0, 0, 0, 0))
    for name, (x, y, w, h) in REG.items():
        tile = painters[name](w, h)
        if name in SPRITES:
            a = np.asarray(tile).copy()
            a[0, :, 3] = a[-1, :, 3] = a[:, 0, 3] = a[:, -1, 3] = 0
            tile = Image.fromarray(a, "RGBA")
        im.paste(tile, (x, y))
    im.save(path)


# ------------------------------------------------------------------ geometry (blocks -> model units)
def B(center, size, reg, rot=None, pivot=None, faces=None):
    """a box in blocks; `faces` overrides single faces' regions (e.g. a skull's face on its south side)"""
    c = box([v * U for v in center], [v * U for v in size], REG[reg], rot=rot, pivot=[v * U for v in pivot] if pivot else None)
    for f, r in (faces or {}).items():
        c["uv"][f] = _face(REG[r])
    return c


def Q(center, w, h, reg, rot=None):
    return quad([v * U for v in center], w * U, h * U, REG[reg], rot=rot)


def heap():
    """the mound: an octagonal core of bone rubble in three steps, skulls of every size heaped round it facing out at
    odd angles, long bones sticking out"""
    Z = SH_Z
    out = []
    levels = [(0.0, 1.15, 4.7), (1.15, 2.25, 3.7), (2.25, 3.2, 2.9)]   # y0, y1, radius
    for y0, y1, r in levels:
        a = 2 * r * 0.9
        for yaw in (0, 45):
            out.append(B([0, (y0 + y1) / 2, Z], [a, y1 - y0, a], "rubble", rot=[0, yaw, 0], pivot=[0, (y0 + y1) / 2, Z]))
    rng = random.Random(211)
    skulls = []
    for (y0, y1, r), n in zip(levels, (21, 16, 11)):
        for k in range(n):
            a = (k + rng.uniform(-0.3, 0.3)) * 2 * math.pi / n
            s = rng.uniform(0.65, 1.1) * (1.0 if y0 < 2 else 0.85)
            rr = r * 0.97 + s * rng.uniform(0.15, 0.4)   # on the core's face, sticking out of it
            y = rng.uniform(y0 + s * 0.4, y1 + s * 0.15)
            skulls.append((a, rr, y, s))
    for k in range(5):   # a few fallen at the foot of the heap
        a = rng.uniform(0, 2 * math.pi)
        skulls.append((a, rng.uniform(4.9, 6.2), 0.3, rng.uniform(0.45, 0.7)))
    for a, rr, y, s in skulls:
        x, z = math.sin(a) * rr, math.cos(a) * rr
        psi = math.degrees(a) + rng.uniform(-28, 28)
        face = rng.choice(["skull0", "skull0", "skull1", "skull2"])
        out.append(B([x, y, Z + z], [s, s * 0.95, s * 0.9], "cranium" + face[-1].replace("0", ""), rot=[rng.uniform(-30, 8), psi, rng.uniform(-22, 22)],
                     pivot=[x, y, Z + z], faces={"south": face}))
    for k in range(9):  # long bones and ribs poking out of the heap
        a = 2 * math.pi * k / 9 + rng.uniform(-0.2, 0.2)
        lv = levels[k % 3]
        rr = lv[2] * 0.85
        x, z, y = math.sin(a) * rr, math.cos(a) * rr, rng.uniform(lv[0] + 0.3, lv[1])
        L = rng.uniform(1.3, 2.2)
        out.append(B([x, y + L / 2, Z + z], [0.22, L, 0.22], "bone", rot=[rng.uniform(-50, 50), math.degrees(a), rng.uniform(-50, 50)],
                     pivot=[x, y, Z + z]))
    return out


def shrine_body():
    """the shrine on the heap's top: deck, four lacquered pillars, beams, walls; the maw fills the front opening"""
    Z, y0 = SH_Z, 3.2
    out = [B([0, y0 + 0.15, Z], [5.4, 0.3, 4.4], "wood")]
    top = y0 + 0.3 + 3.8
    for x in (-2.0, 2.0):
        for dz in (-1.7, 1.7):
            out.append(B([x, (y0 + 0.3 + top) / 2, Z + dz], [0.5, top - y0 - 0.3, 0.5], "pillar"))
    for dz in (-1.7, 1.7):
        out.append(B([0, top - 0.2, Z + dz], [4.9, 0.4, 0.45], "pillar"))
    for x in (-2.0, 2.0):
        out.append(B([x, top - 0.2, Z], [0.45, 0.4, 3.9], "pillar"))
        out.append(B([x, (y0 + top) / 2 + 0.1, Z + 0.2], [0.22, top - y0 - 0.8, 2.9], "wood"))   # side walls
    out.append(B([0, (y0 + top) / 2 + 0.1, Z + 1.6], [3.6, top - y0 - 0.8, 0.22], "wood"))        # back wall
    # the maw between the front pillars: gums top and bottom, cheeks, a throat set back, tongue, fangs on both jaws
    fz = Z - 1.55
    ytop, ybot = top - 0.4, y0 + 0.3
    out.append(B([0, ytop - 0.35, Z - 0.75], [3.5, 0.7, 1.6], "gum"))
    out.append(B([0, ybot + 0.25, Z - 0.75], [3.5, 0.5, 1.6], "gum"))
    for x in (-1.62, 1.62):
        out.append(B([x, (ytop + ybot) / 2, Z - 0.75], [0.3, ytop - ybot, 1.6], "gum"))
    out.append(B([0, (ytop + ybot) / 2, Z + 0.15], [3.3, ytop - ybot - 0.6, 0.2], "throat"))
    out.append(B([0, ybot + 0.6, Z - 0.5], [1.5, 0.22, 1.3], "tongue", rot=[-8, 0, 0], pivot=[0, ybot + 0.6, Z - 0.5]))
    for k in range(7):
        x = -1.35 + k * 0.45
        L = 0.75 + 0.45 * (1 - abs(k - 3) / 3)
        out.append(Q([x, ytop - 0.7 - L / 2, fz], 0.42, L, "tooth_dn"))
        out.append(Q([x, ybot + 0.5 + L * 0.42, fz + 0.05], 0.38, L * 0.85, "tooth_up"))
    return out


def roof():
    """two tiers of dark, flared roof in stepped slabs with upturned corners; a ridge; ox horns grow from its ends"""
    Z = SH_Z
    out = []
    base = 3.2 + 0.3 + 3.8
    tiers = [(base, [(8.2, 6.8), (7.0, 5.7), (5.6, 4.4), (4.0, 3.0)]), (base + 1.9, [(5.8, 4.6), (4.6, 3.5), (3.2, 2.2)])]
    for y, steps in tiers:
        for k, (w, d) in enumerate(steps):
            out.append(B([0, y + 0.13 + k * 0.28, Z], [w, 0.3, d], "roof"))
        w, d = steps[0]
        for sx in (-1, 1):   # upturned corners
            for sz in (-1, 1):
                cx, cz = sx * (w / 2 - 0.1), Z + sz * (d / 2 - 0.1)
                out.append(B([cx + sx * 0.35, y + 0.3, cz + sz * 0.35], [0.95, 0.22, 0.3], "roof",
                             rot=[0, sx * sz * -45, sx * 28], pivot=[cx, y + 0.15, cz]))
        if y == base:
            out.append(B([0, y + 1.35, Z], [2.8, 0.5, 2.0], "wood"))   # between the tiers
    ry = base + 1.9 + 0.13 + 3 * 0.28 + 0.1
    out.append(B([0, ry, Z], [3.4, 0.36, 0.5], "pillar"))
    for sx in (-1, 1):
        out.append(B([sx * 1.75, ry + 0.12, Z], [0.4, 0.6, 0.6], "pillar"))
    return out, ry


def horns(ry):
    """ox horns: rooted in the ridge's ends, they sweep out sideways, then curve up and in at the tips"""
    Z = SH_Z
    out = []
    for sx in (-1, 1):
        x, y, ang = sx * 1.6, ry, 78.0
        for L, t in ((1.1, 0.6), (1.0, 0.5), (0.9, 0.42), (0.8, 0.34), (0.7, 0.26), (0.55, 0.18)):
            r = math.radians(ang)
            cx, cy = x + sx * math.sin(r) * L / 2, y + math.cos(r) * L / 2
            out.append(B([cx, cy, Z], [t, L + t * 0.8, t], "horn", rot=[0, 0, sx * ang], pivot=[cx, cy, Z]))
            x, y, ang = x + sx * math.sin(r) * L, y + math.cos(r) * L, ang - 22
    return out


def geometry():
    bones = [{"name": "root", "pivot": [0, 0, 0]}]
    r = SH_R * U
    sy = 1.5 * U
    bones.append(bone("seed", [0, sy, 0], sphere_quads([0, sy, 0], 1.0 * U, REG["seed"], n=10, lats=(-75, -45, -15, 15, 45, 75))))
    bones.append(bone("dome", [0, 0, 0]))
    panels, info = dome_panels("b", SH_R, REG["sky"])
    bones += panels
    top = math.radians(72)
    cy = r * math.sin(top) * 0.985
    bones.append(bone("cap", [0, cy, 0], [quad([0, cy, 0], 2 * r * math.cos(top) * 1.12, 2 * r * math.cos(top) * 1.12, REG["cap"], rot=[90, 0, 0])], parent="dome"))
    cr = []
    for k in range(10):
        psi, la = k * 36 + (k % 2) * 14, 16 + (k % 3) * 17
        cr.append(facing_quad(psi, la, r * 0.95, 9.5 * U, REG["crack"]))
        cr.append(facing_quad(psi, la, r * 1.03, 10 * U, REG["crack"]))
    bones.append(bone("cracks", [0, 0, 0], cr))
    bones.append(bone("pool", [0, 0, 0], [quad([0, 0.05, 0], 28 * U, 28 * U, REG["pool"], rot=[90, 0, 0])]))
    rf, ry = roof()
    bones.append(bone("shrine", [0, 0, SH_Z * U], heap() + shrine_body() + rf + horns(ry)))
    gz = (SH_Z - 0.2) * U
    bones.append(bone("glow", [0, 5.2 * U, gz], [quad([0, 5.2 * U, gz], 3.0 * U, 3.0 * U, REG["glow"])], parent="shrine"))
    return geo_file("geometry.ab.domain_shrine", bones, 2 * SH_R + 12, SH_R + 6, SH_R / 2), info


def animations(info):
    LT = "query.life_time"
    A = {}
    c = {"seed": {"scale": _k([(0, S(0.05)), (0.15, S(0.6)), (0.45, S(2.6)), (0.8, S(8)), (1.06, S(15.8)), (1.12, S(15.8)), (1.13, S(0))]),
                  "rotation": _k([(0, [0, 0, 0]), (1.13, [0, 120, 0])])},
         "dome": {"scale": _k([(0, S(0)), (1.05, S(0)), (1.06, S(1))])},
         "cracks": {"scale": S(0)},
         "pool": {"scale": _k([(0, [0, 1, 0]), (1.06, [0, 1, 0]), (1.6, S(1.08)), (1.8, S(1))])},
         "shrine": {"position": _k([(0, [0, -13 * U, 0]), (1.1, [0, -13 * U, 0]), (2.3, [0, 0.4 * U, 0]), (2.5, [0, 0, 0])]),
                    "scale": _k([(0, S(0)), (1.06, S(0)), (1.07, S(1))])},
         "glow": {"scale": _k([(0, S(0)), (2.3, S(0)), (2.6, S(1.4)), (2.8, S(1))])}}
    A["closed"] = {"loop": "hold_on_last_frame", "animation_length": 2.8, "bones": c}
    A["hold"] = {"loop": True, "bones": {
        "dome": {"rotation": [0, f"{LT} * 2.0", 0]},
        "glow": {"scale": S(f"1.0 + math.sin({LT} * 260.0) * 0.18")},
        "pool": {"rotation": [0, f"{LT} * 1.5", 0]}}}
    sh = dome_shatter(info, 17, t0=0.3, t1=1.4)
    sh["seed"] = {"scale": S(0)}
    sh["cracks"] = {"scale": _k([(0, S(0)), (0.03, S(0.35)), (0.14, S(1.0)), (0.36, S(1.0)), (0.42, S(0))])}
    sh["cap"] = {"position": _k([(0, [0, 0, 0]), (0.3, [0, 0, 0]), (1.3, [0, -5 * U, 0])]),
                 "rotation": _k([(0, [0, 0, 0]), (0.3, [0, 0, 0]), (1.3, [35, 0, -30])]),
                 "scale": _k([(0, S(1)), (0.3, S(1)), (1.3, S(0))])}
    sh["pool"] = {"scale": _k([(0, S(1)), (0.4, S(1)), (1.4, [POOL_OPEN, 1, POOL_OPEN])])}
    A["shatter"] = {"loop": "hold_on_last_frame", "animation_length": 1.4, "bones": sh}
    A["fade"] = {"loop": "hold_on_last_frame", "animation_length": 1.3, "bones": {   # the end, once the barrier is gone
        "dome": {"scale": S(0)}, "seed": {"scale": S(0)}, "cracks": {"scale": S(0)},
        "pool": {"scale": _k([(0, [POOL_OPEN, 1, POOL_OPEN]), (0.5, [POOL_OPEN, 1, POOL_OPEN]), (1.3, [0, 1, 0])])}}}
    A["sink"] = {"loop": "hold_on_last_frame", "animation_length": 1.3, "bones": {
        "shrine": {"position": _k([(0, [0, 0, 0]), (0.15, [0, 0.3 * U, 0]), (1.25, [0, -13 * U, 0])]),
                   "scale": _k([(0, S(1)), (1.25, S(1)), (1.3, S(0))])},
        "glow": {"scale": _k([(0, S(1)), (0.1, S(1.8)), (0.3, S(0))])}}}
    return {f"animation.ab.domain_shrine.{k}": v for k, v in A.items()}


ANIMS = ["closed", "hold", "shatter", "fade", "sink"]


def controller():
    P = "query.property('ab:dphase')"
    return {"controller.animation.ab.domain_shrine": {"initial_state": "closed", "states": {
        "closed": {"animations": ["closed", "hold"], "transitions": [{"opened": f"{P} == 2"}, {"broken": f"{P} == 1"}]},
        "opened": {"animations": ["shatter", "hold"], "transitions": [{"end": f"{P} == 1"}]},
        "broken": {"animations": ["shatter", "hold", "sink"]},
        "end": {"animations": ["hold", "fade", "sink"]}}}}


def parts():
    geo, info = geometry()
    return geo, animations(info)
