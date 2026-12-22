"""Agent fix pass (a): textures redrawn after the audit (preview/audit_list.md).
Each entry here overrides earlier modules; blocks_agent_b and blocks_grass still
run after this.

House style: bright, clean, cheerful; a few flat tones per material, light from
the upper left, calm surfaces that tile without seams.  Where the game's design
is iconic (glazed terracotta, carved faces, glyphs) its layout is kept and
redrawn in a handful of our own clean tones."""
import colorsys

import numpy as np

from .blocks_polish6 import T, bevel, cells
from .blocks_polish7 import C, simple_from_game
from .blocks_refresh6 import vanilla_alpha, vanilla_image
from .core import N, STATS, fbm, rng_of, stack_frames, voronoi

yy, xx = np.mgrid[0:N, 0:N]
LUM = np.array([0.3, 0.59, 0.11])


# ------------------------------------------------------------------ helpers
def game(name, frame=0):
    """the game's texture as floats (RGBA), one frame"""
    im = vanilla_image(name)
    v = np.array(im).astype(float)
    return v[frame * N:(frame + 1) * N, :N]


def tidy(idx, passes=2, keep=()):
    """a pixel unlike all four neighbours follows them (no lonely specks)"""
    for _ in range(passes):
        nb = np.stack([np.roll(idx, 1, 0), np.roll(idx, -1, 0), np.roll(idx, 1, 1), np.roll(idx, -1, 1)])
        lone = (nb != idx).all(0)
        for k in keep:
            lone &= idx != k
        med = np.sort(nb, 0)[2]
        idx = np.where(lone, med, idx)
    return idx


def kq(name, k, frame=0, iters=20, mask=None):
    """k-means the game's colours into k flat tones: returns (idx, centres),
    tones sorted dark to light"""
    v = game(name, frame)
    rgb = v[..., :3]
    m = (v[..., 3] > 0) if mask is None else mask
    px = rgb[m]
    lum = px @ LUM
    cen = np.array([px[np.argmin(np.abs(lum - np.percentile(lum, q)))] for q in np.linspace(4, 96, k)])
    for _ in range(iters):
        d = ((px[:, None, :] - cen[None]) ** 2).sum(-1)
        lab = d.argmin(1)
        for j in range(k):
            if (lab == j).any():
                cen[j] = px[lab == j].mean(0)
    order = np.argsort(cen @ LUM)
    cen = cen[order]
    d = ((rgb[..., None, :] - cen[None, None]) ** 2).sum(-1)
    idx = d.argmin(-1)
    return idx, cen


def enrich(c, ds=0.08, dv=0.03):
    """a touch brighter and more colourful (our cheerful look)"""
    c = np.asarray(c, float)
    out = []
    for col in np.atleast_2d(c):
        h, s, v = colorsys.rgb_to_hsv(*(np.clip(col, 0, 255) / 255))
        s = min(1, s * (1 + ds) if s > 0.06 else s)
        v = min(1, v * (1 + dv) + dv * 0.2)
        out.append(np.array(colorsys.hsv_to_rgb(h, s, v)) * 255)
    return np.array(out).reshape(c.shape)


def hsv(c, dh=0.0, ds=0.0, dv=0.0):
    c = np.asarray(c, float)
    h, s, v = colorsys.rgb_to_hsv(*(np.clip(c, 0, 255) / 255))
    return np.array(colorsys.hsv_to_rgb((h + dh) % 1, min(1, max(0, s + ds)), min(1, max(0, v + dv)))) * 255


def soft(r, scale=4, amt=1.0):
    """tileable soft noise -1..1"""
    return (fbm(r, ((scale, 1.0), (scale * 2, 0.4))) * 2 - 1) * amt


def lonely_free(mask):
    nb = np.roll(mask, 1, 0) | np.roll(mask, -1, 0) | np.roll(mask, 1, 1) | np.roll(mask, -1, 1)
    return mask & nb


# ------------------------------------------------------------------ 1. glazed terracotta
COLOURS = ["white", "orange", "magenta", "light_blue", "yellow", "lime", "pink", "gray", "silver", "cyan",
           "purple", "blue", "brown", "green", "red", "black"]


def glazed(colour):
    """The game's own motif (it has to rotate into the big patterns), redrawn in
    five clean glaze tones: flat colour fields, lonely pixels tidied away, the
    colours a touch brighter."""
    name = "glazed_terracotta_" + colour
    if colour in ("yellow", "black", "silver", "pink"):          # finer motifs: one more tone, no tidy
        idx, cen = kq(name, 6)
    else:
        idx, cen = kq(name, 5)
        idx = tidy(idx, 1)
    pal = enrich(cen, 0.10, 0.04)
    return T(pal[idx], 0.45 + 0.05 * idx, rough=70)


# ------------------------------------------------------------------ 2. blackstone
BLACKSTONE = C((28, 23, 34), (42, 35, 50), (56, 48, 66), (72, 62, 84), (92, 81, 106))


def blackstone(top):
    """Soft rounded stones in our polished-blackstone purple-grey, packed
    together: each stone with a lit rim on its upper-left and a dark gap on its
    lower-right.  The top face has smaller stones."""
    r = rng_of("blackstone_b" + ("t" if top else "s"))
    ids, edge, dx, dy, pts = cells(r, 12 if top else 9)
    base = r.choice([2, 2, 3], size=len(pts))
    idx = base[ids].copy()
    lit = (np.roll(ids, 1, 0) != ids) | (np.roll(ids, 1, 1) != ids)
    gap = (np.roll(ids, -1, 0) != ids) | (np.roll(ids, -1, 1) != ids)
    idx[lit] += 1
    idx[(dx + dy) > 2.2] -= 1
    idx[gap] = 0
    idx[gap & lit] = 1
    rgb = BLACKSTONE[np.clip(idx, 0, 4)]
    return T(rgb, 0.2 + 0.15 * idx, rough=170)


# ------------------------------------------------------------------ 3. redstone ore
REDSTONE = C((120, 6, 8), (186, 12, 12), (232, 28, 22), (255, 86, 64), (255, 190, 172))


def redstone_ore(base, name):
    """Our stone (or deepslate) with the game's redstone clusters in bright,
    saturated red: dark red under-side, a hot red body and a pale glint."""
    v = game(name)
    rgb3 = v[..., :3]
    sat = rgb3.max(-1) - rgb3.min(-1)
    ore = (sat > 60) & (rgb3[..., 0] > rgb3[..., 1] + 40)
    ore = lonely_free(ore) | (ore & (sat > 140))
    l = rgb3 @ LUM
    tone = np.where(l > 110, 3, np.where(l > 70, 2, 1))
    below = ore & ~np.roll(ore, -1, 0)                       # bottom pixel of a cluster sits in shade
    tone = np.where(below & (tone > 1), tone - 1, tone)
    rgb = base.rgb[:N].astype(float).copy()
    rgb[ore] = REDSTONE[tone[ore]]
    top_left = ore & ~np.roll(ore, 1, 0) & ~np.roll(ore, 1, 1)
    rgb[top_left] = REDSTONE[4]
    shadow = ~ore & np.roll(np.roll(ore, 1, 0), 1, 1)        # a soft drop shadow lower-right
    rgb[shadow] = rgb[shadow] * 0.78
    hgt = np.where(ore, 0.8, base.height[:N])
    return T(rgb, hgt, rough=150, emis=np.where(ore, 60, 0))


# ------------------------------------------------------------------ 4. farmland
def farmland(dirt_tex, wet):
    """Tilled soil: our dirt with four soft furrows ploughed across it - a lit
    crest on each ridge and a dark, wavy trough below; wet soil is the same,
    darker and richer."""
    rgb = dirt_tex.rgb[:N].astype(float).copy()
    wob = np.round(np.sin((xx + 0.5) / N * 2 * np.pi * 2 + 0.6) * 0.6 +
                   (fbm(rng_of("farmland_a"), ((4, 1.0),), sy=4) - 0.5)).astype(int)
    y = (yy + wob) % 4
    gaps = fbm(rng_of("farmland_c"), ((8, 1.0),), sy=4) > 0.78
    trough = (y == 3)
    rgb[trough] *= np.where(gaps[trough], 0.82, 0.66)[:, None]
    crest = (y == 0) & ~gaps
    rgb[crest] = np.minimum(rgb[crest] * 1.10 + 8, 255)
    if wet:
        rgb = np.array([hsv(c, ds=0.08, dv=-0.24) for c in rgb.reshape(-1, 3)]).reshape(N, N, 3)
    hgt = np.choose(y, [0.75, 0.6, 0.5, 0.2])
    return T(rgb, hgt, rough=230 if not wet else 160)


# ------------------------------------------------------------------ 9. concrete
def concrete(colour):
    """One flat, even colour; two very soft blotches a shade off it.  No border,
    so walls read as one smooth surface."""
    name = "concrete_" + colour
    v = game(name)[..., :3].reshape(-1, 3).mean(0)
    base = enrich(v, 0.08, 0.03) if colour != "black" else np.array([24.0, 24, 30])
    if colour == "white":
        base = np.array([234.0, 236, 238])
    r = rng_of("concrete_a" + colour)
    n = fbm(r, ((2, 1.0), (4, 0.35)))
    amt = 0.035 if base @ LUM < 170 else 0.018
    k = 1.0 + np.where(n > 0.72, amt, np.where(n < 0.25, -amt, 0.0))
    if colour == "black":
        k = 1.0 + np.where(n > 0.72, 0.12, np.where(n < 0.25, -0.1, 0.0))
    rgb = np.clip(base[None, None] * k[..., None], 0, 255)
    return T(rgb, 0.5, rough=170)


# ------------------------------------------------------------------ 10. sand
SAND = C((206, 186, 130), (222, 204, 148), (234, 219, 163), (243, 232, 182), (250, 243, 206))
RED_SAND = C((150, 70, 22), (172, 84, 28), (190, 98, 36), (205, 116, 50), (222, 142, 76))


def grains(r, pal, light=0.10, dark=0.09):
    """calm sand: a flat base, a soft low blotch, and scattered single grains
    (light and dark), spaced apart so they never line up into streaks"""
    idx = np.full((N, N), 2)
    n = fbm(r, ((2, 1.0), (4, 0.5)))
    idx[n < 0.3] = 1
    taken = np.zeros((N, N), bool)
    for tone, rate in ((3, light), (1, dark), (4, light * 0.3), (0, dark * 0.3)):
        want = int(rate * N * N)
        t = 0
        while want > 0 and t < 2000:
            t += 1
            x, y = int(r.integers(N)), int(r.integers(N))
            near = taken[(y + np.arange(-1, 2))[:, None] % N, (x + np.arange(-1, 2))[None] % N]
            if near.any():
                continue
            idx[y, x] = tone
            taken[y, x] = True
            want -= 1
    return pal[idx], idx


def sand(red):
    rgb, idx = grains(rng_of("sand_a" + ("r" if red else "")), RED_SAND if red else SAND)
    return T(rgb, 0.4 + 0.05 * idx, rough=240)


# ------------------------------------------------------------------ 11. sandstone
SANDSTONE = C((198, 174, 114), (220, 200, 142), (235, 221, 167), (247, 239, 198))
RED_SANDSTONE = C((146, 64, 18), (174, 84, 28), (194, 102, 40), (214, 130, 64))


def sandstone(name, pal):
    """The game's sandstone layout - banded side, cobbled bottom, the panel of the
    cut face, the creeper / wither glyphs of the carved face - in four calm
    cream (or rust) tones: a flat body, soft shade lines, a lit edge."""
    rgb, idx = simple_from_game(name, pal, [9, 24, 86])
    return T(rgb, 0.35 + 0.1 * idx, rough=220)


def sandstone_top(red):
    pal = RED_SANDSTONE if red else SANDSTONE
    pal5 = np.vstack([pal[1], pal[1] * 0.4 + pal[2] * 0.6, pal[2], pal[2] * 0.4 + pal[3] * 0.6, pal[3]])
    rgb, idx = grains(rng_of("sandstone_top_a" + ("r" if red else "")), pal5, 0.05, 0.05)
    return T(rgb, 0.4 + 0.05 * idx, rough=220)


# ------------------------------------------------------------------ 12. terracotta
def terracotta(name):
    """Fired clay: one flat colour with two or three very soft horizontal bands
    that wrap seamlessly top to bottom, and a few tiny darker grains."""
    v = game(name)[..., :3].reshape(-1, 3).mean(0)
    base = enrich(v, 0.06, 0.03)
    r = rng_of("terracotta_a" + name)
    bump = np.round((fbm(r, ((4, 1.0),), sy=16) - 0.5) * 2.4)    # tileable along x: -1..1 row
    y = (yy + bump + int(r.integers(N))) % N
    k = np.where((y >= 2) & (y < 5), 1.03, np.where((y >= 9) & (y < 12), 0.962, 1.0))
    k = np.where(y == 13, 1.015, k)
    band = k - 1
    grain = r.random((N, N)) < 0.04
    k = np.where(grain, k * 0.94, k)
    rgb = np.clip(base[None, None] * k[..., None], 0, 255)
    return T(rgb, 0.5 + 2 * band, rough=200)


# ------------------------------------------------------------------ 15. soul sand / soil
SOUL = C((58, 38, 26), (74, 50, 35), (90, 63, 45), (108, 78, 57), (128, 96, 72))


def soul_sand():
    """Dark brown soul sand with three faint ghost faces pressed into it: a pale
    soft head, two dark eyes and a small open mouth."""
    r = rng_of("soul_sand_a")
    rgb, idx = grains(r, SOUL, 0.06, 0.06)
    idx = idx.copy()
    faces = [(4.5, 5.0), (12.0, 12.5)]
    for (cx, cy) in faces:
        dx = ((xx + 0.5 - cx + 8) % 16) - 8
        dy = ((yy + 0.5 - cy + 8) % 16) - 8
        head = (dx / 3.4) ** 2 + (dy / 3.9) ** 2 < 1
        idx[head] = 3
        idx[head & ((dx + dy) < -3.4)] = 4
        x0, y0 = int(np.floor(cx)), int(np.floor(cy))
        for ex in (-2, 1):                                        # eyes
            idx[(y0 - 2) % N, (x0 + ex) % N] = 0
            idx[(y0 - 1) % N, (x0 + ex) % N] = 0
        for (mx, my) in ((0, 1), (-1, 1), (0, 2), (-1, 2)):       # open mouth
            idx[(y0 + my) % N, (x0 + mx) % N] = 0 if my == 2 else 1
    rgb = SOUL[idx]
    return T(rgb, 0.3 + 0.1 * idx, rough=240)


def soul_soil():
    """Darker soil, its grains drawn into smooth flowing swirl bands."""
    r = rng_of("soul_soil_a")
    pal = SOUL * 0.86
    wob = fbm(r, ((2, 1.0), (4, 0.4))) * 2 - 1
    ph = (xx + 0.5) / N * 2 * np.pi + (yy + 0.5) / N * 2 * np.pi * 2 + wob * 1.6
    band = np.sin(ph)
    idx = np.where(band > 0.5, 3, np.where(band > -0.2, 2, 1))
    idx[band < -0.93] = 0
    sp = r.random((N, N))
    idx[(sp < 0.05) & (idx < 3)] += 1
    idx = tidy(idx, 1)
    return T(pal[idx], 0.3 + 0.1 * idx, rough=240)


# ------------------------------------------------------------------ 16. coarse dirt
def coarse_dirt(dirt_tex):
    """Our dirt, scattered with gravel: cool grey stones (lit on their upper-left)
    and darker brown pebbles."""
    r = rng_of("coarse_dirt_a")
    rgb = dirt_tex.rgb[:N].astype(float).copy()
    hgt = dirt_tex.height[:N].copy()
    grey = C((92, 88, 88), (124, 120, 118), (160, 156, 152), (196, 192, 188))
    brown = C((86, 46, 20), (104, 60, 28))
    taken = np.zeros((N, N), bool)
    shapes = [((0, 0), (1, 0), (0, 1), (1, 1)), ((0, 0), (1, 0)), ((0, 0), (1, 0), (0, 1)), ((0, 0), (0, 1), (1, 1))]
    placed, t = 0, 0
    while placed < 16 and t < 3000:
        t += 1
        x, y = int(r.integers(N)), int(r.integers(N))
        sh = shapes[int(r.integers(len(shapes)))]
        cells_ = [((x + a) % N, (y + b) % N) for a, b in sh]
        ring = [((cx + a) % N, (cy + b) % N) for cx, cy in cells_ for a in (-1, 0, 1) for b in (-1, 0, 1)]
        if any(taken[q[1], q[0]] for q in ring):
            continue
        stone = placed % 3 != 2
        for (cx, cy), (a, b) in zip(cells_, sh):
            if stone:
                tone = 2 if (a + b) == 0 else (1 if (a + b) == 1 else 0)
                if len(sh) == 2:
                    tone = 2 if a == 0 else 1
                rgb[cy, cx] = grey[tone + (1 if len(sh) == 4 and (a + b) == 0 else 0)]
            else:
                rgb[cy, cx] = brown[1 if (a + b) == 0 else 0]
            hgt[cy, cx] = 0.8 if stone else 0.3
            taken[cy, cx] = True
        placed += 1
    return T(rgb, hgt, rough=240)


# ------------------------------------------------------------------ 24 / 38. furnace family
STONE = C((58, 58, 62), (68, 68, 72), (98, 98, 98), (108, 108, 108), (119, 119, 119), (129, 129, 129),
          (138, 138, 138), (160, 160, 162), (184, 184, 186))
HOLE = C((18, 16, 18), (28, 26, 28), (44, 42, 46))
IRON_D = C((40, 42, 50), (56, 58, 68), (78, 80, 92), (104, 106, 118), (140, 142, 154), (180, 182, 192))


def stone_cobble_top(seed, frame=True):
    """The top of a stone furnace: a few smooth rounded stones in our furnace
    greys, lit rims upper-left, soft dark joints, a thin frame round the edge."""
    r = rng_of(seed)
    ids, edge, dx, dy, pts = cells(r, 7)
    base = r.choice([4, 4, 5], size=len(pts))
    idx = base[ids].copy()
    lit = (np.roll(ids, 1, 0) != ids) | (np.roll(ids, 1, 1) != ids)
    gap = (np.roll(ids, -1, 0) != ids) | (np.roll(ids, -1, 1) != ids)
    idx[lit] += 1
    idx[(dx + dy) > 2.4] -= 1
    idx[gap] = 2
    idx[gap & lit] = 3
    if frame:
        idx[0, :] = 6
        idx[:, 0] = 6
        idx[15, :] = 1
        idx[:, 15] = 1
        idx[0, 15] = idx[15, 0] = 4
    return idx


def plate_mouth(rgb, kind, vertical):
    """a raised pale stone plate with the machine's mouth sunk in it: a round
    hole for the dispenser, a wide slot for the dropper"""
    d = np.hypot(xx - 7.5, yy - 7.5)
    if vertical:
        plate = d < 6.2
    else:
        plate = (np.abs(xx - 7.5) < 5) & (np.abs(yy - 7.5) < 5) & ~(
            (np.abs(xx - 7.5) > 3.6) & (np.abs(yy - 7.5) > 3.6))
    rgb[plate] = STONE[6]
    pin = plate & ~np.roll(plate, 1, 0) | plate & ~np.roll(plate, 1, 1)
    pout = plate & (~np.roll(plate, -1, 0) | ~np.roll(plate, -1, 1))
    rgb[pin] = STONE[8]
    rgb[pout] = STONE[3]
    ring = ~plate & (np.roll(plate, 1, 0) | np.roll(plate, 1, 1))        # its shadow on the wall
    rgb[ring] = STONE[1]
    if kind == "dispenser":
        hole = np.hypot(xx - 7.5, yy - 7.5) < 3.2
    else:
        hole = (np.abs(xx - 7.5) < 4) & (np.abs(yy - 7.5) < 1.6)
        hole &= ~((np.abs(xx - 7.5) > 3) & (np.abs(yy - 7.5) > 1))
    rgb[hole] = HOLE[0]
    wall = hole & ~np.roll(hole, 1, 0)                                   # the sunk wall catching light
    rgb[wall] = HOLE[1]
    lowr = hole & (~np.roll(hole, -1, 0) | ~np.roll(hole, -1, 1))
    rgb[lowr] = HOLE[2]
    lip = plate & ~hole & (np.roll(hole, 1, 0) | np.roll(hole, 1, 1))    # lit lip below-right of the hole
    rgb[lip] = STONE[8]
    lip2 = plate & ~hole & (np.roll(hole, -1, 0) | np.roll(hole, -1, 1))
    rgb[lip2] = STONE[4]
    return rgb, plate, hole


def dispenser(kind, vertical, side_tex, top_idx):
    rgb = STONE[top_idx] if vertical else side_tex.rgb[:N].astype(float).copy()
    rgb, plate, hole = plate_mouth(rgb, kind, vertical)
    return T(rgb, np.where(hole, 0.0, np.where(plate, 0.8, 0.5)), rough=200)


def recolour_exact(tex, mapping, rows=None):
    """swap exact colours for others (every frame), optionally only in some rows"""
    rgb = tex.rgb.astype(float).copy()
    h = rgb.shape[0]
    rowmask = np.ones((h, N), bool)
    if rows is not None:
        rowmask = np.isin(np.arange(h) % N, rows)[:, None] & np.ones((1, N), bool)
    for src, dst in mapping.items():
        m = (np.abs(rgb - np.array(src, float)).sum(-1) < 1) & rowmask
        rgb[m] = dst
    t = tex.copy()
    t.rgb = np.clip(rgb, 0, 255).astype(np.uint8)
    return t


# the smoker's brown bricks become our furnace stone bricks; its wooden frame stays
SMOKER_BRICKS = {(97, 69, 36): STONE[2], (108, 80, 44): STONE[3], (118, 92, 54): STONE[4],
                 (128, 101, 63): STONE[5], (138, 111, 72): STONE[6],
                 (52, 50, 50): STONE[0], (62, 60, 60): STONE[1]}


def iron_band(rgb, y0):
    rgb[y0] = IRON_D[4]
    rgb[y0 + 1] = IRON_D[2]
    rgb[y0 + 2] = IRON_D[1]
    for x in (1, 6, 9, 14):
        rgb[(y0 + 1) % N, x] = IRON_D[5]
        rgb[(y0 + 2) % N, x] = IRON_D[0]


def slab(rgb, y0):
    """a smooth stone plinth from row y0 to the bottom"""
    rgb[y0] = STONE[8]
    rgb[y0 + 1:15] = STONE[6]
    rgb[y0 + 1:15, 0] = STONE[7]
    rgb[15] = STONE[3]


def blast_side(front):
    """The blast furnace: our stone bricks with an iron band riveted across the
    top and a smooth stone plinth along the bottom."""
    keep = front.rgb[:N].astype(float)
    side = keep.copy()
    side[4:8] = keep[0:4]                                             # plain brick courses where
    side[8:12] = np.roll(keep[0:4], 4, 1)                             # the front has its grille
    iron_band(side, 0)
    slab(side, 12)
    return T(side, 0.5, rough=180, metal=np.where(yy < 3, 180, 0))


def blast_front(tex):
    """the front keeps its grille; it gets the same iron band and plinth"""
    t = tex.copy()
    frames = t.rgb.shape[0] // N
    rgb = t.rgb.astype(float)
    for f in range(frames):
        fr = rgb[f * N:(f + 1) * N]
        grille = fr[12].copy()
        iron_band(fr, 0)
        slab(fr, 12)
        g = np.abs(grille - np.array([56, 59, 71])).sum(-1) < 2
        fr[12][g] = grille[g]
    t.rgb = np.clip(rgb, 0, 255).astype(np.uint8)
    return t


def blast_top():
    """a smooth dark stone lid inside an iron rim with four rivets"""
    idx = np.full((N, N), 4)
    r = rng_of("blast_top_a")
    n = fbm(r, ((2, 1.0), (4, 0.5)))
    idx[n > 0.7] = 5
    idx[n < 0.25] = 3
    rgb = STONE[idx]
    rgb[1:15, 1:15] = rgb[1:15, 1:15] * 0.82
    rgb[0, :] = IRON_D[4]
    rgb[:, 0] = IRON_D[4]
    rgb[15, :] = IRON_D[0]
    rgb[:, 15] = IRON_D[0]
    rgb[1, 1:15] = IRON_D[2]
    rgb[1:15, 1] = IRON_D[2]
    rgb[14, 1:15] = IRON_D[1]
    rgb[1:15, 14] = IRON_D[1]
    rgb[2, 2:14] = rgb[2, 2:14] * 0.8
    rgb[2:14, 2] = rgb[2:14, 2] * 0.8
    for (x, y) in ((1, 1), (14, 1), (1, 14), (14, 14)):
        rgb[y, x] = IRON_D[5]
    return T(rgb, 0.5, rough=170, metal=np.where((xx < 2) | (yy < 2) | (xx > 13) | (yy > 13), 180, 0))


def smoker_top(top_idx):
    """stone top with the smoker's round chimney hole"""
    rgb = STONE[top_idx]
    d = np.hypot(xx - 7.5, yy - 7.5)
    ring = d < 4.6
    rgb[ring] = STONE[6]
    rgb[ring & ((xx - 7.5) + (yy - 7.5) < -3)] = STONE[8]
    rgb[ring & ((xx - 7.5) + (yy - 7.5) > 3.5)] = STONE[3]
    hole = d < 3.0
    rgb[hole] = HOLE[0]
    rgb[hole & (d > 2.2) & ((xx - 7.5) + (yy - 7.5) > 0)] = HOLE[2]
    return T(rgb, np.where(hole, 0, 0.6), rough=200)


# ------------------------------------------------------------------ redrawn from the game's layout
def from_game(name, k, passes=1, ds=0.10, dv=0.04, frame=0, alpha=True):
    """the game's layout in k flat tones of its own palette, a touch brighter"""
    idx, cen = kq(name, k, frame)
    idx = tidy(idx, passes) if passes else idx
    pal = enrich(cen, ds, dv)
    a = vanilla_alpha(name) if alpha else None
    return pal[idx], idx, a


def flat_game(name, k, passes=1, ds=0.10, dv=0.04, rough=200, **kw):
    rgb, idx, a = from_game(name, k, passes, ds, dv)
    return T(rgb, 0.3 + 0.1 * idx, alpha=a, rough=rough, **kw)


# ------------------------------------------------------------------ 25. hopper / cauldron
IRON_C = C((30, 30, 36), (46, 46, 54), (64, 64, 74), (88, 88, 98), (118, 118, 128), (156, 156, 166))


def iron_vessel(name, rim):
    """cast iron in a few cool greys on the game's own shape (and see-through
    map); a lit rim along the top edge"""
    rgb, idx = simple_from_game(name, IRON_C[:5], [12, 38, 66, 90])
    a = vanilla_alpha(name)
    if rim:
        rgb[0] = IRON_C[5]
        rgb[1] = IRON_C[3]
    solid = a > 0
    edge = solid & (~np.roll(solid, 1, 0) | ~np.roll(solid, 1, 1))     # lit where the shape faces upper-left
    if not rim:
        rgb[edge & (idx < 4)] = IRON_C[np.minimum(idx[edge & (idx < 4)] + 1, 5)]
    return T(rgb, 0.3 + 0.1 * idx, alpha=a, rough=120, metal=np.where(solid, 170, 0))


# ------------------------------------------------------------------ 27. raw ore blocks
def raw_block(name, k):
    rgb, idx, a = from_game(name, k, 1, 0.08, 0.05)
    return T(rgb, 0.3 + 0.1 * idx, rough=170, metal=60)


# ------------------------------------------------------------------ 28. basalt
BASALT = C((34, 36, 44), (48, 50, 60), (64, 66, 78), (84, 86, 100), (110, 112, 126))


def basalt(name):
    """dark cool grey: the game's columns on the sides, rings on the tops"""
    rgb, idx = simple_from_game(name, BASALT, [12, 38, 66, 90])
    idx = tidy(idx, 1)
    rgb = BASALT[idx]
    return T(rgb, 0.3 + 0.1 * idx, rough=200)


def smooth_basalt():
    r = rng_of("smooth_basalt_a")
    n = fbm(r, ((2, 1.0), (4, 0.5), (8, 0.2)))
    idx = np.where(n > 0.68, 3, np.where(n < 0.3, 1, 2))
    sp = r.random((N, N))
    idx[(sp < 0.04)] = 1
    idx[(sp > 0.97)] = 3
    idx = tidy(idx, 1)
    return T(BASALT[idx], 0.4 + 0.05 * idx, rough=150)


# ------------------------------------------------------------------ 29. nylium
def nylium_side(name, top_name, rack):
    """our netherrack below, the nylium's fungal layer (the game's drippy band)
    on top, in the top face's own tones"""
    v = game(name)[..., :3]
    vr = game("netherrack")[..., :3]
    band = np.abs(v - vr).sum(-1) > 20
    band &= (yy < 9)
    band = band | (yy < 2)
    band = lonely_free(band) | (yy < 2)
    rgb = rack.rgb[:N].astype(float).copy()
    idx, cen = kq(top_name, 4)
    pal = enrich(cen, 0.12, 0.05)
    l = v @ LUM
    tone = np.clip(((l - l[band].min()) / max(1, np.ptp(l[band])) * 4).astype(int), 0, 3)
    tone = np.maximum(tone, 1)
    rgb[band] = pal[tone][band]
    rgb[0] = pal[3]
    tip = band & ~np.roll(band, -1, 0)                              # drip tips sit in shade
    rgb[tip] = pal[0]
    return T(rgb, np.where(band, 0.7, rack.height[:N]), rough=200)


# ------------------------------------------------------------------ 30. nether bricks
NETHER = C((22, 10, 14), (54, 16, 23), (65, 23, 31), (75, 31, 38), (90, 42, 50))


def chiseled_nether():
    rgb, idx = simple_from_game("chiseled_nether_bricks", NETHER, [14, 40, 70, 92])
    return T(rgb, 0.3 + 0.1 * idx, rough=190)


def cracked_nether(bricks):
    """our nether bricks with the game's cracks drawn as clean dark lines"""
    v = game("cracked_nether_bricks")[..., :3] @ LUM
    vb = game("nether_brick")[..., :3] @ LUM
    crack = (vb - v) > 9
    crack = lonely_free(crack)
    rgb = bricks.rgb[:N].astype(float).copy()
    rgb[crack] = NETHER[0]
    lip = ~crack & np.roll(crack, 1, 0)
    rgb[lip] = np.minimum(rgb[lip] * 1.15 + 6, 255)
    return T(rgb, np.where(crack, 0.1, bricks.height[:N]), rough=190)


# ------------------------------------------------------------------ 31. mushroom blocks
def mushroom_red():
    """bright red cap with four round white spots, each lit upper-left and
    shaded lower-right, all whole inside the tile"""
    red = C((150, 20, 22), (184, 30, 30), (212, 44, 40), (232, 70, 60))
    white = C((206, 196, 196), (236, 230, 228), (255, 252, 248))
    n = fbm(rng_of("mush_red_a"), ((2, 1.0), (4, 0.4)))
    idx = np.where(n > 0.7, 3, np.where(n < 0.28, 1, 2))
    rgb = red[idx]
    for (cx, cy, rad) in ((4.0, 4.5, 2.6), (11.5, 3.5, 2.1), (10.5, 11.0, 2.7), (3.5, 12.0, 2.1)):
        d = np.hypot(xx + 0.5 - cx, yy + 0.5 - cy)
        spot = d < rad
        rgb[spot] = white[1]
        rgb[spot & ((xx + 0.5 - cx) + (yy + 0.5 - cy) > rad * 0.7)] = white[0]
        rgb[spot & ((xx + 0.5 - cx) + (yy + 0.5 - cy) < -rad * 0.8)] = white[2]
        rim = ~spot & (d < rad + 1) & ((xx + 0.5 - cx) + (yy + 0.5 - cy) > 0)
        rgb[rim] = red[0]
    return T(rgb, 0.5, rough=200)


def mushroom_brown():
    brown = C((122, 86, 60), (142, 102, 72), (160, 118, 86), (196, 164, 130))
    r = rng_of("mush_brown_a")
    n = fbm(r, ((2, 1.0), (4, 0.5)))
    idx = np.where(n > 0.55, 2, 1)
    idx[n < 0.2] = 0
    for _ in range(7):
        x, y = int(r.integers(N)), int(r.integers(N))
        idx[y, x] = 3
    return T(brown[idx], 0.5, rough=200)


# ------------------------------------------------------------------ 34. copper stages
COPPER_TONES = [(158, 51, 21), (175, 64, 30), (193, 78, 41), (211, 94, 53), (226, 106, 64), (240, 119, 75), (255, 132, 87)]
STAGE_BASE = {
    "exposed_": C((130, 84, 52), (144, 97, 63), (159, 111, 74), (173, 125, 85), (186, 137, 96), (199, 149, 106), (212, 161, 118)),
    "weathered_": C((77, 147, 111), (82, 154, 116), (88, 160, 120), (93, 166, 125), (97, 172, 130), (102, 177, 135), (107, 183, 140)),
}
STAGE_PATCH = {
    "exposed_": C((92, 118, 90), (115, 143, 110), (127, 154, 119), (139, 165, 129)),
    "weathered_": C((84, 138, 90), (109, 164, 110), (119, 176, 121), (130, 188, 132)),
}


def copper_stage(stage, shape_tex, block_tex):
    """the clean cut / chiseled copper drawing, in this stage's metal tones, with
    patina on the very same small patches as the stage's plain block"""
    src = shape_tex.rgb[:N].astype(float)
    t = np.zeros((N, N), int)
    for i, c in enumerate(COPPER_TONES):
        t[np.abs(src - np.array(c)).sum(-1) < 2] = i
    blk = block_tex.rgb[:N].astype(float)
    patch_cols = STAGE_PATCH[stage]
    if stage == "exposed_":
        patch = blk[..., 1] > blk[..., 0]
    else:
        patch = (blk[..., 2] < blk[..., 1] * 0.72)
    rgb = STAGE_BASE[stage][t]
    pt = np.array([0, 0, 1, 2, 2, 3, 3])[t]
    rgb[patch] = patch_cols[pt][patch]
    return T(rgb, 0.3 + 0.08 * t, rough=110, metal=np.where(patch, 40, 170))


# ------------------------------------------------------------------ 39. carved pumpkin
def pumpkin_face(side, lit):
    """our pumpkin with the game's carved face: the cut-outs dark inside with a
    lit lower-right inner wall (or, lit, glowing yellow with a hot core)"""
    v = game("pumpkin_face_off")[..., :3]
    hole = (v @ LUM) < 70
    hole = lonely_free(hole)
    rgb = side.rgb[:N].astype(float).copy()
    flesh = C((250, 196, 90))[0]
    if lit:
        glow = C((214, 120, 20), (255, 186, 40), (255, 228, 120), (255, 248, 200))
        rgb[hole] = glow[1]
        core = hole & np.roll(hole, 1, 0) & np.roll(hole, -1, 0) & np.roll(hole, 1, 1) & np.roll(hole, -1, 1)
        rgb[core] = glow[2]
        rgb[hole & ~np.roll(hole, 1, 0)] = glow[0]                      # the top wall in shade
        emis = np.where(hole, 255, 0)
    else:
        dark = C((40, 16, 6), (70, 30, 8), (120, 56, 10))
        rgb[hole] = dark[0]
        rgb[hole & ~np.roll(hole, -1, 0)] = dark[2]                     # lower inner wall catches light
        rgb[hole & ~np.roll(hole, -1, 1) & np.roll(hole, -1, 0)] = dark[1]
        emis = 0
    rim = ~hole & (np.roll(hole, -1, 0) | np.roll(hole, -1, 1))         # cut edge above-left of a hole
    rgb[rim] = rgb[rim] * 0.82
    cut = ~hole & (np.roll(hole, 1, 0))                                 # pale cut flesh just below a hole
    rgb[cut] = rgb[cut] * 0.6 + flesh * 0.4
    return T(rgb, np.where(hole, 0.1, 0.6), rough=200, emis=emis)


def build(out, flip, variations):
    out["blackstone"] = blackstone(False)
    out["blackstone_top"] = blackstone(True)
    out["redstone_ore"] = redstone_ore(out["stone"], "redstone_ore")
    out["deepslate/deepslate_redstone_ore"] = redstone_ore(out["deepslate/deepslate"], "deepslate/deepslate_redstone_ore")
    out["farmland_dry"] = farmland(out["dirt"], False)
    out["farmland_wet"] = farmland(out["dirt"], True)
    for c in COLOURS:
        out["concrete_" + c] = concrete(c)
    out["sand"] = sand(False)
    out["red_sand"] = sand(True)
    for red, pal in ((False, SANDSTONE), (True, RED_SANDSTONE)):
        pre = "red_sandstone" if red else "sandstone"
        for face in ("normal", "bottom", "smooth", "carved"):
            out[pre + "_" + face] = sandstone(pre + "_" + face, pal)
        out[pre + "_top"] = sandstone_top(red)
    out["hardened_clay"] = terracotta("hardened_clay")
    for c in COLOURS:
        out["hardened_clay_stained_" + c] = terracotta("hardened_clay_stained_" + c)
    out["soul_sand"] = soul_sand()
    out["soul_soil"] = soul_soil()
    out["coarse_dirt"] = coarse_dirt(out["dirt"])
    top = stone_cobble_top("furnace_top_a")
    out["furnace_top"] = T(STONE[top], 0.3 + 0.07 * top, rough=200)
    for kind in ("dispenser", "dropper"):
        out[kind + "_front_horizontal"] = dispenser(kind, False, out["furnace_side"], top)
        out[kind + "_front_vertical"] = dispenser(kind, True, out["furnace_side"], top)
    out["blast_furnace_side"] = blast_side(out["blast_furnace_front_off"])
    out["blast_furnace_front_off"] = blast_front(out["blast_furnace_front_off"])
    out["blast_furnace_front_on"] = blast_front(out["blast_furnace_front_on"])
    out["blast_furnace_top"] = blast_top()
    for nm in ("smoker_side", "smoker_front_off", "smoker_front_on"):
        out[nm] = recolour_exact(out[nm], SMOKER_BRICKS, rows=list(range(2, 14)))
    out["smoker_top"] = smoker_top(stone_cobble_top("smoker_top_a"))
    sb = stone_cobble_top("smoker_bottom_a", frame=False)
    out["smoker_bottom"] = T(STONE[sb], 0.3 + 0.07 * sb, rough=200)
    for nm, rim in (("hopper_outside", True), ("hopper_inside", False), ("hopper_top", False),
                    ("cauldron_side", True), ("cauldron_inner", False), ("cauldron_top", False),
                    ("cauldron_bottom", False)):
        out[nm] = iron_vessel(nm, rim)
    for nm in ("bee_nest_top", "bee_nest_bottom", "bee_nest_side", "bee_nest_front", "bee_nest_front_honey",
               "beehive_front", "beehive_front_honey", "beehive_side", "beehive_top"):
        out[nm] = flat_game(nm, 6, 1, 0.10, 0.05)
    out["raw_iron_block"] = raw_block("raw_iron_block", 5)
    out["raw_gold_block"] = raw_block("raw_gold_block", 5)
    out["raw_copper_block"] = raw_block("raw_copper_block", 6)
    for nm in ("basalt_side", "basalt_top", "polished_basalt_side", "polished_basalt_top"):
        out[nm] = basalt(nm)
    out["smooth_basalt"] = smooth_basalt()
    out["crimson_nylium_top"] = flat_game("crimson_nylium_top", 4, 2, 0.12, 0.05)
    out["warped_nylium_top"] = flat_game("warped_nylium_top", 4, 2, 0.12, 0.05)
    out["crimson_nylium_side"] = nylium_side("crimson_nylium_side", "crimson_nylium_top", out["netherrack"])
    out["warped_nylium_side"] = nylium_side("warped_nylium_side", "warped_nylium_top", out["netherrack"])
    out["chiseled_nether_bricks"] = chiseled_nether()
    out["cracked_nether_bricks"] = cracked_nether(out["nether_brick"])
    out["mushroom_block_skin_red"] = mushroom_red()
    out["mushroom_block_skin_brown"] = mushroom_brown()
    for nm in ("honey_side", "honey_top", "honey_bottom"):
        out[nm] = flat_game(nm, 5, 1, 0.08, 0.05, rough=60)
    out["honeycomb"] = flat_game("honeycomb", 5, 1, 0.08, 0.05)
    for stage in ("exposed_", "weathered_"):
        out[stage + "cut_copper"] = copper_stage(stage, out["cut_copper"], out[stage + "copper"])
        out[stage + "chiseled_copper"] = copper_stage(stage, out["chiseled_copper"], out[stage + "copper"])
    out["pumpkin_face_off"] = pumpkin_face(out["pumpkin_side"], False)
    out["pumpkin_face_on"] = pumpkin_face(out["pumpkin_side"], True)
    for c in COLOURS:
        out["glazed_terracotta_" + c] = glazed(c)
