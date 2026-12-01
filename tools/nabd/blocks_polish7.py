"""Seventh pass, by hand: the showpieces the player wants pushed further -
ancient debris, magma, spore blossom (and its leafy base), smithing table and
amethyst.  House style: clean shapes, light from the upper left."""
import numpy as np

from .blocks_polish6 import T, cells
from .blocks_refresh6 import vanilla_alpha, vanilla_image
from .core import N, STATS, fbm, rng_of, stack_frames

yy, xx = np.mgrid[0:N, 0:N]


def C(*cols):
    return np.array(cols, float)


def wrap(d):
    return ((d + N / 2) % N) - N / 2


# ------------------------------------------------------------------ ancient debris
CRUST = C((44, 30, 34), (58, 40, 42), (72, 50, 50), (86, 62, 58))
ORE = C((92, 60, 62), (118, 82, 76), (146, 106, 92))
PALE = C((176, 148, 134), (214, 192, 176), (244, 232, 218))
LINE = (32, 20, 24)


def nodule_field(nods, p=2.6):
    """normalised superellipse distance to the nearest nodule, plus offsets"""
    best = np.full((N, N), 9.0)
    bdx = np.zeros((N, N))
    bdy = np.zeros((N, N))
    for (cx, cy, rx, ry) in nods:
        dx, dy = wrap(xx + 0.5 - cx), wrap(yy + 0.5 - cy)
        d = ((np.abs(dx) / rx) ** p + (np.abs(dy) / ry) ** p) ** (1 / p)
        m = d < best
        best[m], bdx[m], bdy[m] = d[m], dx[m], dy[m]
    return best, bdx, bdy


def agate(d, dx, dy, rgb, top=False):
    """old-metal nuggets: a pale lit rim, a dark violet-grey metal body shaded like
    a dome (bright upper-left, deep lower-right), and a sharp pale glint"""
    body = C((70, 52, 62), (92, 70, 80), (116, 92, 100), (144, 120, 124))
    inside = d < 1
    s = (dx + dy) / np.maximum(1e-3, np.hypot(dx, dy))        # -1.4 lit side .. +1.4 shade side
    rgb[(d >= 1) & (d < 1.2)] = LINE
    shade = np.where(s < -0.7, 3, np.where(s < 0.3, 2, np.where(s < 1.0, 1, 0)))
    shade = np.where(d < 0.45, np.minimum(shade + 1, 3), shade)
    rgb[inside] = body[shade][inside]
    rim = inside & (d >= 0.78)
    rgb[rim & (s < 0)] = PALE[2]
    rgb[rim & (s >= 0) & (s < 0.9)] = PALE[0]
    rgb[rim & (s >= 0.9)] = ORE[0]
    if top:                                                    # a second, inner pale ring for the top face
        ring = inside & (d >= 0.42) & (d < 0.54)
        rgb[ring & (s < 0.3)] = PALE[1]
        rgb[ring & (s >= 0.3)] = body[0]
    glint = inside & (d > 0.25) & (d < 0.6) & (np.abs(dx - dy) < 0.6) & (dx < 0)
    rgb[glint] = PALE[2]
    return rgb


def ancient_debris(top):
    r = rng_of("ancient7" + ("t" if top else "s"))
    n = fbm(r, ((4, 1.0), (8, 0.5)))
    idx = np.clip((n * 4).astype(int), 0, 3)
    idx[r.random((N, N)) < 0.05] = 0
    rgb = CRUST[idx]
    crack = (fbm(rng_of("ancient7c"), ((4, 1.0),)) * 8).astype(int) % 4 == 0
    rgb[crack & (idx < 2)] = LINE
    if top:
        nods = [(8, 8, 6.0, 6.0), (0.5, 0.5, 2.3, 2.3)]
    else:
        nods = [(4.6, 5.0, 4.0, 3.4), (11.6, 11.2, 4.4, 4.0), (12.4, 2.8, 2.8, 2.2), (3.4, 13.0, 2.6, 2.4)]
    d, dx, dy = nodule_field(nods)
    rgb = agate(d, dx, dy, rgb, top)
    hgt = np.where(d < 1, 0.8 - 0.3 * d, 0.3 + 0.1 * idx)
    metal = np.where(d < 1, 120, 20)
    return T(rgb, hgt, rough=140, metal=metal)


# ------------------------------------------------------------------ magma
def magma(frames):
    """Cooled crust plates, each domed and lit, with ember pores; between them
    cracks of varying width - deep orange, yellow-white where they run widest -
    whose glow spills onto the plate edges and travels slowly along the cracks."""
    r = rng_of("magma7")
    ids, edge, dx, dy, pts = cells(r, 8)
    width = 0.55 + 0.75 * fbm(rng_of("magma7w"), ((2, 1.0), (4, 0.5)))
    crack = edge < width
    core = edge < width * 0.42
    halo = ~crack & (edge < width + 1.0)
    rock = C((40, 16, 18), (58, 22, 22), (78, 30, 26), (102, 42, 30))
    s = (dx + dy)
    tone = np.where(s < -2.0, 3, np.where(s < 0.5, 2, 1))
    tone[r.random((N, N)) < 0.06] = 0
    pores = (r.random((N, N)) < 0.035) & ~crack & ~halo
    phase = fbm(rng_of("magma7p"), ((2, 1.0),)) * 2 * np.pi
    out = []
    for f in range(frames):
        w = 0.5 + 0.5 * np.cos(2 * np.pi * f / frames + phase)
        rgb = rock[tone]
        hc = C((150, 44, 16))[0]
        rgb[halo] = rgb[halo] * (0.55 - 0.15 * w[halo, None]) + hc * (0.45 + 0.15 * w[halo, None])
        rgb[crack] = C((236, 98, 18))[0] * (1 - 0.2 * w[crack, None]) + C((255, 150, 30))[0] * 0.2 * w[crack, None]
        rgb[core] = C((255, 186, 52))[0] * (1 - w[core, None]) + C((255, 236, 150))[0] * w[core, None]
        rgb[pores] = (200, 70, 20)
        emis = np.where(core, 255, np.where(crack, 210, np.where(halo, 70 + 50 * w, np.where(pores, 120, 0))))
        out.append(T(rgb, np.where(crack, 0.1, 0.4 + 0.12 * tone), rough=190, emis=emis))
    return stack_frames(out)


# ------------------------------------------------------------------ spore blossom
def spore_blossom():
    """The hanging bloom, drawn as five petals fanning out from the stalk: each
    petal lit on its left and folded darker on its right, deep magenta at the base
    fading to a soft blush-white tip, fine dark seams between petals, and a
    little green sepal cup where the bloom meets the stalk."""
    a = vanilla_alpha("spore_blossom")
    m = a > 0
    bx, by = 7.5, 16.5
    ang = np.arctan2(xx + 0.5 - bx, by - (yy + 0.5))           # -pi/2 .. pi/2 across the fan
    rad = np.hypot(xx + 0.5 - bx, by - (yy + 0.5))
    k = 5
    u = (ang + 1.35) / 2.7 * k
    seg = np.clip(u.astype(int), 0, k - 1)
    s = u - seg                                                # 0 left .. 1 right inside a petal
    pink = C((128, 30, 84), (176, 52, 118), (214, 84, 150), (236, 122, 176), (248, 168, 206), (255, 214, 232))
    t = np.clip((rad - 2.5) / 11.0, 0, 1)                      # 0 at base .. 1 at the tip
    idx = 1 + (t * 3.6).astype(int)
    idx = idx + (s < 0.35).astype(int) - (s > 0.72).astype(int)
    idx[(seg == 2)] += 1                                       # middle petal faces us: brightest
    idx = np.clip(idx, 0, 5)
    rgb = pink[idx]
    seam = (s < 0.13) & (seg > 0) & (t < 0.85)
    rgb[seam] = pink[0]
    edge = m & ~(np.roll(m, -1, 0) & np.roll(m, 1, 0) & np.roll(m, -1, 1) & np.roll(m, 1, 1))
    lower_right = edge & ((xx > 7) | (yy > 11))
    rgb[edge & ~lower_right] = np.minimum(rgb[edge & ~lower_right] + 24, 255)
    rgb[lower_right] = rgb[lower_right] * 0.78
    tip = m & (t > 0.92)
    rgb[tip] = pink[5]
    green = C((62, 110, 46), (92, 148, 60), (130, 180, 76))
    cup = m & (yy >= 14)
    rgb[cup] = green[1]
    rgb[cup & (xx < 7)] = green[2]
    rgb[cup & (xx > 9)] = green[0]
    rgb[m & (yy == 13) & (np.abs(xx - 7.5) < 3)] = pink[1]
    rgb[15, 7:9] = (226, 150, 64)
    return T(rgb, np.where(m, 0.6, 0), alpha=a, rough=200, sss=150)


def spore_blossom_base():
    """The leafy rosette on the ceiling: eight leaves radiating from the middle,
    each with a pale mid-vein, lit on the side toward the upper-left."""
    a = vanilla_alpha("spore_blossom_base")
    m = a > 0
    dx, dy = xx + 0.5 - 8, yy + 0.5 - 8
    ang = np.arctan2(dy, dx)
    u = (ang + np.pi) / (2 * np.pi) * 8
    s = u - np.floor(u)
    rad = np.hypot(dx, dy)
    g = C((44, 92, 36), (62, 118, 44), (86, 146, 56), (114, 172, 70), (156, 204, 98))
    idx = 2 + (s < 0.4).astype(int) - (s > 0.75).astype(int)
    idx = idx + ((dx + dy) < -3).astype(int) - ((dx + dy) > 4).astype(int)
    idx = np.clip(idx, 0, 4)
    rgb = g[idx]
    vein = (np.abs(s - 0.5) < 0.09) & (rad > 1.5)
    rgb[vein] = g[4]
    rgb[(np.abs(s) < 0.08) | (s > 0.94)] = g[0]
    rgb[rad < 2.2] = (190, 70, 130)
    rgb[rad < 1.2] = (230, 120, 170)
    return T(rgb, np.where(m, 0.5, 0), alpha=a, rough=200)


# ------------------------------------------------------------------ smithing table
IRON = C((34, 36, 44), (50, 54, 64), (68, 72, 84), (90, 94, 108), (118, 122, 136), (156, 160, 174))
PLANK = C((62, 24, 24), (82, 34, 32), (102, 44, 38), (124, 58, 46), (146, 74, 56))
STEEL = C((120, 124, 134), (170, 174, 184), (214, 218, 226), (244, 246, 250))
HANDLE = C((96, 60, 34), (132, 88, 50), (164, 116, 70))


def planks(r, y0=4, y1=14):
    rgb = np.zeros((N, N, 3))
    n = fbm(r, ((16, 1.0),), sx=4)
    idx = 2 + (n > 0.62).astype(int) - (n < 0.35).astype(int)
    for y in range(y0, y1 + 1):
        if (y - y0) % 4 == 3:
            idx[y, :] = 0                                     # plank seam
        elif (y - y0) % 4 == 0:
            idx[y, :] += 1                                    # lit top edge of each plank
    rgb[:] = PLANK[np.clip(idx, 0, 4)]
    return rgb


def iron_band(rgb, y0, y1):
    rgb[y0:y1 + 1] = IRON[2]
    rgb[y0] = IRON[4]
    rgb[y1] = IRON[0]
    for x in (1, 14):
        rgb[(y0 + y1) // 2, x] = IRON[5]


def smithing(face):
    r = rng_of("smithing7" + face)
    if face == "top":
        n = fbm(r, ((4, 1.0), (8, 0.5)))
        idx = 2 + (n > 0.6).astype(int) - (n < 0.3).astype(int)
        idx[r.random((N, N)) < 0.04] = 4                      # scuffs
        rgb = IRON[np.clip(idx, 0, 5)]
        worn = (np.abs(xx - 7.5) < 4.5) & (np.abs(yy - 7.5) < 4.5)
        rgb[worn] = rgb[worn] * 0.8 + IRON[4] * 0.2           # polished by use
        rgb[0, :] = IRON[4]; rgb[:, 0] = IRON[4]
        rgb[15, :] = IRON[0]; rgb[:, 15] = IRON[0]
        rgb[1, 1:15] = IRON[3]; rgb[1:15, 1] = IRON[3]
        rgb[14, 1:15] = IRON[1]; rgb[1:15, 14] = IRON[1]
        rgb[7, 2:14] = IRON[1]                                # a seam across the plate
        rgb[8, 2:14] = IRON[3]
        for (x, y) in ((2, 2), (13, 2), (2, 13), (13, 13)):
            rgb[y, x] = IRON[5]
            rgb[y + 1, x] = IRON[0]
        return T(rgb, 0.6, rough=110, metal=210)
    if face == "bottom":
        rgb = planks(r, 0, 15)
        return T(rgb, 0.5, rough=190)
    rgb = planks(r)
    iron_band(rgb, 0, 3)
    iron_band(rgb, 15, 15)
    rgb[15] = IRON[1]
    for x0 in (0, 15):                                        # corner posts
        rgb[4:15, x0] = IRON[3] if x0 == 0 else IRON[1]
    metal = np.zeros((N, N))
    metal[:4] = 200
    if face == "front":
        rgb[4, 2:14] = IRON[0]                                # shadow under the band
        # tongs: two arms with a pivot, hanging from the band
        for y in range(4, 13):
            rgb[y, 3] = STEEL[2]
            rgb[y, 5] = STEEL[1]
        rgb[7, 4] = STEEL[3]
        rgb[12, 2] = STEEL[1]; rgb[12, 6] = STEEL[0]
        rgb[5:13, 6] = np.minimum(rgb[5:13, 6], PLANK[1])     # cast shadow
        # hammer: wooden handle, steel head
        for y in range(6, 14):
            rgb[y, 10] = HANDLE[2]
            rgb[y, 11] = HANDLE[0]
        rgb[4:6, 8:14] = STEEL[1]
        rgb[4, 8:14] = STEEL[3]
        rgb[5, 13] = STEEL[0]
        rgb[6:14, 12] = np.minimum(rgb[6:14, 12], PLANK[1])
    else:                                                     # side: an iron bracket in each lower corner
        for (x, sx) in ((1, 1), (14, -1)):
            for i in range(3):
                rgb[14 - i, x + sx * i] = IRON[4] if sx > 0 else IRON[2]
    return T(rgb, np.where(metal > 0, 0.8, 0.5), rough=170, metal=metal)


# ------------------------------------------------------------------ amethyst
def amethyst(budding):
    """Gem facets: every facet carries its own gradient (the way a cut face catches
    light), lit lavender seams on the upper-left of each facet, deep violet seams
    on the lower-right, and star sparkles."""
    r = rng_of("amethyst7" + ("b" if budding else ""))
    pal = C((58, 30, 110), (84, 46, 150), (112, 66, 184), (138, 90, 214), (168, 120, 236), (204, 166, 250), (240, 222, 255))
    # a lattice of cut gems: diamonds tiling the face, each split into four facets
    # lit from the upper-left, a bright table in the middle, a dark girdle round it
    cx = np.round((xx + 0.5) / 4) * 4
    cy = np.round((yy + 0.5) / 4) * 4
    bad = ((cx / 4 + cy / 4) % 2) != 0                          # snap to the checkerboard lattice
    ddx, ddy = xx + 0.5 - cx, yy + 0.5 - cy
    alt_x = np.where(np.abs(ddx) > np.abs(ddy), cx + 4 * np.sign(ddx), cx)
    alt_y = np.where(np.abs(ddx) > np.abs(ddy), cy, cy + 4 * np.sign(ddy))
    cx, cy = np.where(bad, alt_x, cx), np.where(bad, alt_y, cy)
    dx, dy = xx + 0.5 - cx, yy + 0.5 - cy
    l1 = np.abs(dx) + np.abs(dy)
    gem = ((cx % N) * 7 + (cy % N) * 3).astype(int)
    off = r.integers(-1, 1, 64)[gem % 64]
    idx = np.where((dx < 0) & (dy < 0), 5, np.where(dy < 0, 4, np.where(dx < 0, 3, 2))) + off
    idx[l1 < 1.2] = 6
    rim = l1 > 3.0
    idx[rim & ((dx + dy) < 0)] = 5
    idx[rim & ((dx + dy) >= 0)] = 0
    idx = np.clip(idx, 0, 6)
    rgb = pal[idx]
    for (x, y) in ((3, 5), (11, 11)):                          # two star sparkles
        rgb[y, x] = pal[6]
        for ddx, ddy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            rgb[(y + ddy) % N, (x + ddx) % N] = pal[5]
    for _ in range(5):
        x, y = int(r.integers(N)), int(r.integers(N))
        rgb[y, x] = pal[6]
    if budding:                                                # sockets where buds grow
        for (x, y) in ((2, 10), (9, 3), (13, 13), (7, 8)):
            rgb[y, x] = pal[0]
            rgb[y, x + 1] = pal[0]
            rgb[y - 1, x] = pal[6]
            rgb[y - 1, x + 1] = pal[5]
    return T(rgb, 0.4 + 0.08 * idx, rough=40, sss=70)


def simple_from_game(name, pal, cuts=None, keep_top=False):
    """Keep the game's simple layout, redrawn in a few clean tones of our palette:
    the game's light and dark become flat steps, lonely pixels are tidied away."""
    v = np.array(vanilla_image(name).convert("RGB"))[:N, :N].astype(float)
    lum = v @ [0.3, 0.59, 0.11]
    lo, hi = np.percentile(lum, 3), np.percentile(lum, 97)
    t = np.clip((lum - lo) / max(1, hi - lo), 0, 0.999)
    k = len(pal)
    idx = np.searchsorted(np.percentile(t, cuts), t) if cuts is not None else (t * k).astype(int)
    for _ in range(2):                                          # tidy: a pixel unlike all four neighbours follows them
        nb = np.stack([np.roll(idx, 1, 0), np.roll(idx, -1, 0), np.roll(idx, 1, 1), np.roll(idx, -1, 1)])
        lone = (nb != idx).all(0) & ~(keep_top & (idx == k - 1))
        med = np.sort(nb, 0)[1]
        idx = np.where(lone, med, idx)
    return pal[np.clip(idx, 0, k - 1)], idx


def ancient_simple(top):
    pal = C((52, 34, 36), (82, 56, 54), (112, 80, 72), (150, 116, 100), (206, 184, 166))
    rgb, idx = simple_from_game("ancient_debris_top" if top else "ancient_debris_side", pal,
                                [18, 42, 66, 86] if top else [15, 40, 65, 88])
    return T(rgb, 0.3 + 0.12 * idx, rough=150, metal=np.where(idx >= 3, 90, 20))


def amethyst_simple(budding):
    pal = C((86, 50, 152), (118, 74, 196), (146, 102, 222), (182, 142, 240), (232, 204, 255))
    rgb, idx = simple_from_game("budding_amethyst" if budding else "amethyst_block", pal,
                                [15, 42, 70, 90], keep_top=True)
    return T(rgb, 0.4 + 0.1 * idx, rough=50, sss=60)


def build(out, flip, variations):
    out["ancient_debris_side"] = ancient_simple(False)
    out["ancient_debris_top"] = ancient_simple(True)
    out["magma"] = magma(STATS["magma"]["size"][1] // N)
    out["spore_blossom"] = spore_blossom()
    out["spore_blossom_base"] = spore_blossom_base()
    for face in ("front", "side", "top", "bottom"):
        out["smithing_table_" + face] = smithing(face)
    out["amethyst_block"] = amethyst_simple(False)
    out["budding_amethyst"] = amethyst_simple(True)
