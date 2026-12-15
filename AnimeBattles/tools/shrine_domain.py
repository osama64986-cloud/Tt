"""Sukuna's Malevolent Shrine (v2): ONE cast, two stages, one effect entity (ab:domain_shrine).

  closed  a barrier dome in the Unlimited Void's manner (tools/domains.py: painted sky panels, a sphere that swells out
          of the caster's hand) in Sukuna's colours: near-black and dark crimson, red veins and sigils, no stars. The
          shrine rises inside it over a pool of blood.
  opened  (script sets ab:dphase 2, ~6 s in) the barrier cracks and breaks away in red-black shards; the open domain
          is left: the shrine on its blood pool, which spreads out to the wider cut zone.
  end     (ab:dphase 1, ~22 s, or the domain broken) the shrine sinks into the ground and the pool drains.

The shrine (v3) follows the anime's front view and the manga (docs: JJK wiki references): an open pavilion with no
walls - four tall pillars glowing bright red; the front opening is a giant mouth (big blunt upper teeth hanging under
the front beam along an arch, lower teeth rising from the floor, a black throat behind); one broad, low hip roof in
teal tiles about 1.8x the pillar span, bright red eaves sweeping up at the corners, a small upper gable with a round
teal ornament; four bone-grey crescent horns on the roof curving up and in; all on a low, wide heap of ox skulls
(long muzzles, curved horns), ribs and long bones, with dead black trees at its corners.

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
SH_Z = 6.0           # the shrine's centre behind the caster
POOL_OPEN = 1.45     # the pool spreads this much when the barrier breaks (radius ~14 -> ~20)

REG = {"sky": (0, 0, 256, 96), "pool": (0, 96, 128, 128), "cap": (128, 96, 64, 64), "seed": (192, 96, 64, 64),
       "deck": (128, 160, 32, 32), "pillar": (160, 160, 32, 32), "crack": (192, 160, 64, 64), "roof": (128, 192, 64, 32),
       "rubble": (0, 224, 64, 32), "oxface": (64, 224, 16, 16), "oxbone": (80, 224, 16, 16), "snout": (96, 224, 16, 16),
       "bone": (112, 224, 16, 16), "tooth": (64, 240, 16, 16), "black": (80, 240, 16, 16), "branch": (96, 240, 16, 16),
       "teal": (112, 240, 16, 16), "gable": (128, 224, 32, 16), "trim": (128, 240, 32, 16), "horn": (160, 224, 32, 16),
       "glow": (192, 224, 32, 32), "lintel": (224, 224, 16, 16), "snoutside": (240, 224, 16, 16),
       "eave": (224, 240, 32, 16)}
SPRITES = ("glow", "crack", "cap", "gable")   # transparent round their picture (edge texels cleared)
BLEND = ["pool", "glow", "cracks"]

# the colours: bright red pillars and eaves (the user's call over the anime's orange cast), teal roof tiles, pale grey teeth and horns, bluish bone
PIL_HI, PIL_MID, PIL_LO = (255, 74, 80), (232, 32, 42), (156, 15, 22)   # bright light red, no orange
TEAL, TEAL_D = (43, 79, 74), (29, 58, 56)
BONE, BONE_S, BONE_D, SOCK = (214, 219, 224), (142, 151, 163), (96, 104, 116), (10, 10, 14)
TOOTH, TOOTH_S = (216, 216, 208), (160, 160, 152)
HORN0, HORN1 = (200, 200, 192), (138, 138, 132)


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




def p_deck(w, h):
    im, d = _pil(w, h, (22, 16, 16, 255))
    rng = random.Random(161)
    for y in range(0, h, 4):
        d.line([0, y, w, y], fill=(12, 8, 8, 255))
    for _ in range(14):
        d.point((rng.randrange(w), rng.randrange(h)), fill=(44, 30, 28, 255))
    return im


def p_pillar(w, h):
    """lacquer lit from within: a bright light-red core down the middle, deeper red at the edges"""
    im, d = _pil(w, h)
    for x in range(w):
        t = abs(x / (w - 1) - 0.5) * 2
        if t < 0.35:
            c = tuple(int(a + (b - a) * t / 0.35) for a, b in zip(PIL_HI, PIL_MID))
        else:
            c = tuple(int(a + (b - a) * (t - 0.35) / 0.65) for a, b in zip(PIL_MID, PIL_LO))
        d.line([x, 0, x, h], fill=c + (255,))
    for y in (2, h - 4):
        d.line([0, y, w, y], fill=PIL_LO + (255,))
    return im


def p_lintel(w, h):
    im, d = _pil(w, h, PIL_MID + (255,))
    d.line([0, 2, w, 2], fill=PIL_HI + (255,))
    d.line([0, h - 3, w, h - 3], fill=PIL_LO + (255,))
    for x in range(0, w, 4):
        d.point((x, h // 2), fill=PIL_LO + (255,))
    return im


def p_roof(w, h):
    """teal tiles in rows of round-ended tiles, the eave edge (bottom strip) red like the pillars"""
    im, d = _pil(w, h, TEAL_D + (255,))
    for y in range(0, h - 6, 4):
        d.line([0, y, w, y], fill=(16, 34, 33, 255))
        off = 2 if (y // 4) % 2 else 0
        for x in range(off, w, 4):
            d.line([x, y + 1, x, y + 3], fill=(18, 38, 36, 255))
            d.point((x + 2, y + 1), fill=(70, 112, 104, 255))
            d.point((x + 1, y + 2), fill=TEAL + (255,))
    d.rectangle([0, h - 6, w, h], fill=PIL_MID + (255,))
    d.line([0, h - 5, w, h - 5], fill=PIL_HI + (255,))
    d.line([0, h - 1, w, h - 1], fill=PIL_LO + (255,))
    return im


def p_eave(w, h):
    """the broad lower roof's edge: bright red, tile ends in a dark row along the top"""
    im, d = _pil(w, h, PIL_MID + (255,))
    for x in range(0, w, 3):
        d.rectangle([x, 0, x + 1, 3], fill=(96, 8, 14, 255))
    d.line([0, 5, w, 5], fill=PIL_HI + (255,))
    d.line([0, h - 2, w, h - 2], fill=PIL_LO + (255,))
    return im


def p_trim(w, h):
    """the bracket band under the eaves: red blocks on dark"""
    im, d = _pil(w, h, (70, 6, 12, 255))
    for x in range(0, w, 4):
        d.rectangle([x, 3, x + 2, h - 4], fill=PIL_MID + (255,))
        d.line([x, 3, x + 2, 3], fill=PIL_HI + (255,))
    return im


def p_gable(w, h):
    """the small upper gable's face: a dark teal triangle, red edged"""
    im, d = _pil(w, h)
    d.polygon([(0, h - 1), (w - 1, h - 1), (w // 2, 0)], fill=TEAL_D + (255,), outline=PIL_MID + (255,))
    d.line([(1, h - 2), (w // 2, 1), (w - 2, h - 2)], fill=PIL_HI + (255,))
    return im


def p_rubble(w, h):
    """the heap's core: dark, a jumble of bluish bones and ribs"""
    im, d = _pil(w, h, (30, 34, 46, 255))
    rng = random.Random(171)
    for _ in range(14):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        d.ellipse([x, y, x + rng.uniform(4, 9), y + rng.uniform(3, 6)], fill=(16, 18, 26, 255))
    for _ in range(40):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        L, a = rng.uniform(3, 9), rng.uniform(0, math.pi)
        c = rng.choice([BONE_D, BONE_S, (110, 120, 136), (70, 78, 92), (52, 58, 72)])
        d.line([x, y, x + math.cos(a) * L, y + math.sin(a) * L], fill=c + (255,), width=rng.choice([1, 1, 2]))
    for _ in range(6):   # ribs: arcs
        x, y = rng.uniform(0, w - 12), rng.uniform(0, h - 8)
        d.arc([x, y, x + 12, y + 10], 200, 340, fill=(130, 138, 150, 255))
    return im


OX = [  # 16 x 16 front of an ox skull: broad brow, two deep sockets, a long face narrowing down
    "BBBBBBBBBBBBBBBB",
    "BBBBBBBBBBBBBBSS",
    "SBBBBBBBBBBBBBSS",
    "BXXXXBBBBBBXXXXS",
    "BXXXXXBBBBXXXXXS",
    "BXXXXXBBBBXXXXXS",
    "SBXXXBBBBBBXXXSS",
    ".SBBBBBBBBBBBSS.",
    "..SBBBBBBBBBBS..",
    "...BBBBBBBBBBS..",
    "...SBBBBBBBBS...",
    "....BBBBBBBBS...",
    "....SBBBBBBS....",
    "....SBBBBBBS....",
    ".....BBBBBS.....",
    ".....SSSSSS.....",
]


def p_oxface(w, h):
    pal = {"B": BONE, "S": BONE_S, "X": SOCK, ".": (18, 20, 24)}
    im, d = _pil(w, h)
    for y, row in enumerate(OX):
        for x, ch in enumerate(row):
            d.point((x, y), fill=pal[ch] + (255,))
    d.line([7, 1, 8, 6], fill=BONE_D + (255,))   # a crack down the brow
    return im


def p_snout(w, h):
    """the muzzle's end: two dark nostril holes, a ragged edge"""
    im, d = _pil(w, h, BONE + (255,))
    d.rectangle([3, 5, 6, 11], fill=SOCK + (255,))
    d.rectangle([9, 5, 12, 11], fill=SOCK + (255,))
    d.line([0, h - 1, w, h - 1], fill=BONE_D + (255,))
    d.line([0, h - 2, w, h - 2], fill=BONE_S + (255,))
    return im


def p_bonetex(w, h, seed=181):
    im, d = _pil(w, h, BONE + (255,))
    d.line([0, 0, w, 0], fill=(236, 240, 244, 255))
    d.line([0, h - 1, w, h - 1], fill=BONE_D + (255,))
    d.rectangle([0, h - 5, w, h - 2], fill=BONE_S + (255,))
    rng = random.Random(seed)
    for _ in range(6):
        x, y = rng.randrange(w), rng.randrange(2, h - 6)
        d.line([x, y, x + 3, y], fill=BONE_S + (255,))
    return im


def p_tooth(w, h):
    """a big blunt tooth: pale grey-white, shaded down one side and at the root"""
    im, d = _pil(w, h, TOOTH + (255,))
    d.rectangle([w - 4, 0, w, h], fill=TOOTH_S + (255,))
    d.line([2, 0, 2, h], fill=(240, 240, 234, 255))
    d.line([0, 0, w, 0], fill=(120, 116, 110, 255))
    return im


def p_branch(w, h):
    im, d = _pil(w, h, (10, 8, 8, 255))
    for y in range(0, h, 3):
        d.line([0, y, w, y + 1], fill=(26, 20, 18, 255))
    return im


def p_teal(w, h):
    cv = Canvas(w, h)
    r, _ = cv.polar()
    cv.over(ramp_layer(cv, r, [(0, hexc("#c8fff4")), (0.4, hexc("#3fd6c8")), (0.8, hexc("#1d6a66")), (1.0, hexc("#103a38"))]))
    cv.px[..., 3] = 1.0
    return cv.done()


def p_glow(w, h):
    """the round cyan ornament's halo on the front gable"""
    cv = Canvas(w, h)
    r, _ = cv.polar()
    cv.add(cv.layer(hexc("#2ad6c8"), np.exp(-(r / 0.5) ** 2) * 0.7))
    cv.add(cv.layer(hexc("#d8fff8"), np.exp(-(r / 0.14) ** 2) * 0.9))
    return cv.done()


def p_horn(w, h):
    """u = root to tip: pale bone-grey at the root darkening to the tip, faint growth rings"""
    im, d = _pil(w, h)
    for x in range(w):
        t = x / (w - 1)
        col = tuple(int(a + (b - a) * t ** 1.3) for a, b in zip(HORN0, HORN1))
        d.line([x, 0, x, h], fill=col + (255,))
        if x % 5 == 0 and t < 0.85:
            d.line([x, 0, x, h], fill=tuple(int(c * 0.82) for c in col) + (255,))
    d.line([0, h - 1, w, h - 1], fill=(90, 90, 86, 255))
    return im


def texture(path):
    painters = {"sky": p_sky, "pool": p_pool, "cap": p_cap, "seed": p_seed, "deck": p_deck, "pillar": p_pillar,
                "crack": p_crack(hexc("#ffd8d0"), hexc("#ff1a1a"), seed=9, width=0.8), "roof": p_roof, "rubble": p_rubble,
                "oxface": p_oxface, "oxbone": lambda w, h: p_bonetex(w, h, 183), "snout": p_snout, "bone": p_bonetex,
                "tooth": p_tooth, "black": lambda w, h: _pil(w, h, (4, 3, 4, 255))[0], "branch": p_branch, "teal": p_teal,
                "gable": p_gable, "trim": p_trim, "eave": p_eave, "horn": p_horn, "glow": p_glow, "lintel": p_lintel,
                "snoutside": lambda w, h: p_bonetex(w, h, 187)}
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


def aim(d):
    """the cube rotation that turns a box's long (y) axis to the direction d (model space), as the game applies
    cube rotations (x first, then y)"""
    n = math.sqrt(sum(c * c for c in d))
    dx, dy, dz = (c / n for c in d)
    a = math.acos(max(-1.0, min(1.0, dy)))
    b = math.atan2(-dx, dz) if a > 1e-6 else 0.0
    return [-math.degrees(a), -math.degrees(b), 0]


def chain(start, dirs, lengths, thick, reg):
    """a curved limb (horn, branch): segments laid end to end along `dirs`, each overlapping the next"""
    out, p = [], list(start)
    for d, L, t in zip(dirs, lengths, thick):
        n = math.sqrt(sum(c * c for c in d))
        u = [c / n for c in d]
        ctr = [p[i] + u[i] * L / 2 for i in range(3)]
        out.append(B(ctr, [t, L + t * 0.7, t], reg, rot=aim(u), pivot=ctr))
        p = [p[i] + u[i] * L for i in range(3)]
    return out


def bend(d0, d1, n):
    """n directions turning smoothly from d0 to d1"""
    return [[d0[i] + (d1[i] - d0[i]) * k / (n - 1) for i in range(3)] for k in range(n)]


SPAN_X, SPAN_Z = 2.6, 1.8        # pillar centres (half spans)
DECK = 1.5                       # the heap's top / the shrine floor
LINTEL = 6.2                     # underside of the front beam


def heap():
    """low, wide heap: a dark core of bones, ox skulls round it facing out (each with its own curved horns), long
    bones and ribs, dead black trees at the corners"""
    Z = SH_Z
    out = []
    for (y0, y1, rx, rz) in ((0.0, 0.85, 5.6, 4.6), (0.85, DECK, 4.4, 3.4)):
        for yaw in (0, 45):
            k = 0.92 if yaw else 1.0
            out.append(B([0, (y0 + y1) / 2, Z], [2 * rx * k, y1 - y0, 2 * rz * k], "rubble", rot=[0, yaw, 0] if yaw else None,
                         pivot=[0, (y0 + y1) / 2, Z]))
    rng = random.Random(311)
    skulls = [(a, 5.4, 0.75, 1.75) for a in (0.0, 0.75, -0.75, 1.5, -1.5, 2.3, -2.3, math.pi)]
    skulls += [(a, 4.0, 1.55, 1.25) for a in (0.38, -0.38, 1.1, -1.1)]
    for a, rr, y, s in skulls:
        a += rng.uniform(-0.08, 0.08)
        n = math.hypot(math.sin(a), math.cos(a) * 0.85)
        o = [math.sin(a) / n, 0, math.cos(a) * 0.85 / n]   # outward (unit), on the heap's oval
        side = [o[2], 0, -o[0]]
        p = [math.sin(a) * rr, y, Z + math.cos(a) * rr * 0.85]
        psi = math.degrees(math.atan2(o[0], o[2])) + rng.uniform(-15, 15)
        tilt = rng.uniform(-12, 6)
        out.append(B(p, [0.95 * s, 0.8 * s, 0.75 * s], "oxbone", rot=[tilt, psi, 0], pivot=p, faces={"south": "oxface"}))
        sp = [p[0] + o[0] * 0.65 * s, p[1] - 0.18 * s, p[2] + o[2] * 0.65 * s]
        out.append(B(sp, [0.5 * s, 0.42 * s, 0.75 * s], "snoutside", rot=[tilt + 8, psi, 0], pivot=sp, faces={"south": "snout"}))
        for sg in (-1, 1):   # horns: out sideways, then sweeping up and forward
            st = [p[0] + side[0] * sg * 0.42 * s, p[1] + 0.25 * s, p[2] + side[2] * sg * 0.42 * s]
            d0 = [side[0] * sg, 0.15, side[2] * sg]
            d1 = [side[0] * sg * 0.55 + o[0] * 0.35, 0.8, side[2] * sg * 0.55 + o[2] * 0.35]
            out += chain(st, bend(d0, d1, 2), [0.55 * s, 0.5 * s], [0.2 * s, 0.13 * s], "horn")
    for k in range(6):   # long bones and ribs jutting out
        a = 2 * math.pi * (k + 0.5) / 6 + rng.uniform(-0.2, 0.2)
        rr = rng.uniform(3.6, 4.6)
        st = [math.sin(a) * rr, rng.uniform(0.6, 1.3), Z + math.cos(a) * rr * 0.85]
        d = [math.sin(a) * 0.7, rng.uniform(0.4, 0.9), math.cos(a) * 0.6]
        out += chain(st, [d], [rng.uniform(1.4, 2.0)], [0.2], "bone")
    for sx in (-1, 1):   # dead black trees at the heap's corners
        for sz in (-1, 1):
            st = [sx * 4.2, 0.6, Z + sz * 3.0]
            trunk = [sx * 0.25, 1, sz * 0.15]
            out += chain(st, bend(trunk, [sx * 0.5, 1, sz * 0.4], 2), [1.6, 1.3], [0.3, 0.2], "branch")
            out += chain([st[0] + sx * 0.4, st[1] + 1.6, st[2]], [[sx * 0.9, 0.7, -sz * 0.3]], [1.1], [0.14], "branch")
    return out


def pavilion():
    """no walls: four tall glowing pillars, the beams, a dark floor; the front opening is a giant mouth - big blunt
    upper teeth hanging from an arched gum line under the front beam, lower teeth rising from the floor, a black
    throat behind"""
    Z = SH_Z
    out = [B([0, DECK + 0.15, Z], [2 * SPAN_X + 1.2, 0.3, 2 * SPAN_Z + 1.0], "deck")]
    y0, y1 = DECK + 0.3, LINTEL + 0.7
    for x in (-SPAN_X, SPAN_X):
        for dz in (-SPAN_Z, SPAN_Z):
            w = 0.55 if dz < 0 else 0.45
            out.append(B([x, (y0 + y1) / 2, Z + dz], [w, y1 - y0, w], "pillar"))
    for dz in (-SPAN_Z, SPAN_Z):
        out.append(B([0, LINTEL + 0.35, Z + dz], [2 * SPAN_X + 0.9, 0.7, 0.55], "lintel"))
    for x in (-SPAN_X, SPAN_X):
        out.append(B([x, LINTEL + 0.35, Z], [0.5, 0.6, 2 * SPAN_Z], "lintel"))
    out.append(B([0, (y0 + LINTEL) / 2 + 0.2, Z + SPAN_Z - 0.1], [2 * SPAN_X - 0.6, LINTEL - y0 + 0.4, 0.2], "black"))  # the throat
    fz = Z - SPAN_Z + 0.05
    inner = SPAN_X - 0.45
    n = 7
    for k in range(n):   # upper teeth along an arch: short in the middle, long canines at the sides
        t = (k + 0.5) / n * 2 - 1
        x = t * inner * 0.92
        drop = 0.35 + 0.9 * abs(t) ** 2.2
        top = LINTEL - 0.05 - drop * 0.55
        L = 0.75 + 0.75 * abs(t) ** 1.6
        out.append(B([x, top - L / 2, fz], [2 * inner / n * 0.86, L, 0.45], "tooth"))
    for k in range(n - 1):  # lower teeth rising from the floor
        t = (k + 0.5) / (n - 1) * 2 - 1
        x = t * inner * 0.88
        L = 0.55 + 0.45 * abs(t) ** 1.5
        out.append(B([x, y0 + L / 2, fz + 0.05], [2 * inner / (n - 1) * 0.84, L, 0.42], "tooth"))
    for sx in (-1, 1):   # the corners of the jaw: a fang each side
        out.append(B([sx * (inner - 0.1), LINTEL - 2.0, fz], [0.35, 1.3, 0.4], "tooth", rot=[0, 0, sx * 10], pivot=[sx * inner, LINTEL - 1.4, fz]))
    return out


def roof():
    """one broad, low, heavy hip roof (about 1.8x the pillar span) in teal tiles, its bright red eaves sweeping up at
    the corners, a bracket band under it; a small gable on top with a round teal ornament at the front"""
    Z = SH_Z
    out = []
    y = LINTEL + 0.7
    out.append(B([0, y + 0.2, Z], [2 * SPAN_X + 1.6, 0.4, 2 * SPAN_Z + 1.4], "trim"))          # bracket band
    steps = [(9.6, 7.4, 0.35), (8.4, 6.2, 0.35), (6.8, 4.8, 0.4), (5.0, 3.4, 0.45)]
    yy = y + 0.4
    for k, (w, d, h) in enumerate(steps):
        out.append(B([0, yy + h / 2, Z], [w, h, d], "eave" if k == 0 else "roof"))
        yy += h * 0.85
    w, d, _ = steps[0]
    for sx in (-1, 1):   # the corners sweep up
        for sz in (-1, 1):
            st = [sx * (w / 2 - 0.6), y + 0.55, Z + sz * (d / 2 - 0.5)]
            out += chain(st, bend([sx * 0.9, 0.12, sz * 0.7], [sx * 0.7, 0.6, sz * 0.5], 2), [0.9, 0.5], [0.3, 0.22], "lintel")
    gy = yy
    for sx in (-1, 1):   # the upper gable: two roof planes meeting at a ridge
        out.append(B([sx * 0.95, gy + 0.55, Z], [2.2, 0.3, 3.0], "roof", rot=[0, 0, sx * 28], pivot=[sx * 0.95, gy + 0.55, Z]))
    ridge = gy + 1.15
    out.append(B([0, ridge, Z], [0.5, 0.35, 3.3], "lintel"))
    out.append(Q([0, gy + 0.55, Z - 1.45], 3.4, 1.15, "gable"))
    out.append(B([0, gy + 0.55, Z - 1.55], [0.55, 0.55, 0.2], "teal"))
    out.append(B([0, gy + 0.55, Z + 1.55], [0.55, 0.55, 0.2], "teal"))
    return out, ridge, yy


def horns(ridge, roof_top):
    """four crescents on the roof (two big pairs, curving up and in), rooted in the roof"""
    Z = SH_Z
    out = []
    for sx in (-1, 1):
        for (x0, y0, size) in ((3.2, roof_top - 0.3, 1.0), (1.5, ridge - 0.1, 0.75)):
            st = [sx * x0, y0, Z]
            dirs = [[sx * math.cos(t), math.sin(t), 0] for t in (math.radians(a) for a in (32, 60, 88, 116, 144))]
            out += chain(st, dirs, [l * size for l in (0.95, 0.9, 0.85, 0.75, 0.65)],
                         [t * size for t in (0.5, 0.42, 0.35, 0.28, 0.2)], "horn")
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
    rf, ridge, roof_top = roof()
    bones.append(bone("shrine", [0, 0, SH_Z * U], heap() + pavilion() + rf + horns(ridge, roof_top)))
    gy = roof_top + 0.55
    gz = (SH_Z - 1.7) * U
    bones.append(bone("glow", [0, gy * U, gz], [quad([0, gy * U, gz], 1.6 * U, 1.6 * U, REG["glow"])], parent="shrine"))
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
