"""Sixth polish pass, by hand, on the player's second list: magma, ancient debris,
End stone (lightly), purpur and chorus, iron door, scaffolding top, every rail,
coral (blue more, pink lightly), jukebox, smithing table, amethyst, and the
spore blossom.  Quartz ore goes back to its earlier dotted look (the player
preferred it), so it is no longer overridden.

House style: clean shapes, light from the upper left, calm surfaces.  Our own
drawing; for textures that wrap a model (spore blossom petal, curved rail, doors)
the game's see-through map keeps them fitting the model."""
import numpy as np

from .blocks_refresh6 import vanilla_alpha, vanilla_image
from .core import N, STATS, Tex, make_ramp, rng_of, shift, stack_frames, vbase, voronoi

yy, xx = np.mgrid[0:N, 0:N]


def ramp(base, n=6, contrast=0.4, **kw):
    return np.array(make_ramp(base, n, contrast, **kw), float)


def T(rgb, h=0.5, alpha=None, rough=180, metal=0, emis=None, sss=0):
    rgb = np.clip(np.asarray(rgb, float), 0, 255).astype(np.uint8)
    hgt = np.full((N, N), float(h)) if np.isscalar(h) else np.clip(np.asarray(h, float), 0, 1)
    t = Tex(rgb, hgt, alpha=alpha, rough=rough, metal=metal, sss=sss)
    if emis is not None:
        t.emis = emis
    return t


def speck(r, hi=0.06, lo=0.05):
    return (r.random((N, N)) < hi).astype(int) - (r.random((N, N)) < lo).astype(int)


def bevel(idx, x0=0, y0=0, x1=15, y1=15, lit=1, dark=-1):
    idx[y0, x0:x1 + 1] += lit
    idx[y0:y1 + 1, x0] += lit
    idx[y1, x0:x1 + 1] += dark
    idx[y0:y1 + 1, x1] += dark
    return idx


def cells(r, count):
    """voronoi cells with the signed offset of every pixel from its cell centre"""
    ids, f1, f2, pts = voronoi(r, count)
    dx = np.zeros((N, N))
    dy = np.zeros((N, N))
    for i, (px, py) in enumerate(pts):
        m = ids == i
        ddx = ((xx + 0.5 - px + N / 2) % N) - N / 2
        ddy = ((yy + 0.5 - py + N / 2) % N) - N / 2
        dx[m], dy[m] = ddx[m], ddy[m]
    return ids, f2 - f1, dx, dy, pts


# ------------------------------------------------------------------ magma
def magma(frames):
    """Rounded plates of dark cooled rock, each one domed (lit upper-left, shaded
    lower-right); between them a network of molten cracks - orange, with a hot
    yellow core where the cracks are widest - that slowly breathes."""
    r = rng_of("magma6")
    rock = ramp((70, 30, 28), 6, 0.5)
    hot = [(160, 40, 10), (230, 96, 16), (255, 160, 36), (255, 220, 110)]
    ids, edge, dx, dy, pts = cells(r, 7)
    dome = np.clip(2 + ((dx + dy) < -1.5).astype(int) - ((dx + dy) > 2.0).astype(int) + speck(r, 0.05, 0.04), 0, 5)
    crack = edge < 1.1
    core = edge < 0.45
    rim = (edge >= 1.1) & (edge < 1.9)
    out = []
    for f in range(frames):
        p = 0.5 + 0.5 * np.cos(2 * np.pi * f / frames)
        rgb = rock[dome]
        rgb[rim] = rgb[rim] * (0.75 + 0.1 * p) + np.array(hot[0], float) * (0.25 - 0.1 * p)
        rgb[crack] = hot[1]
        rgb[core] = hot[2] if p < 0.6 else hot[3]
        emis = np.where(core, 255, np.where(crack, 200, np.where(rim, 50 + 40 * p, 0)))
        out.append(T(rgb, np.where(crack, 0.1, 0.4 + 0.1 * dome), rough=180, emis=emis))
    return stack_frames(out)


# ------------------------------------------------------------------ ancient debris
def ancient_debris(top):
    """Battered old metal ore: chunky domed lumps of dark brown-violet ore packed
    together, each lit on its upper-left; pale netherite rings round a few of them."""
    r = rng_of("ancient6" + ("t" if top else "s"))
    rp = ramp(vbase("ancient_debris_side"), 6, 0.48)
    pale = [(170, 146, 136), (214, 196, 186), (240, 228, 220)]
    if top:
        d = np.maximum(np.abs(xx - 7.5), np.abs(yy - 7.5))
        idx = np.where(d.astype(int) % 2 == 0, 3, 2) + speck(r, 0.05, 0.05)
        idx[(xx + yy < 15) & (d.astype(int) % 2 == 0)] += 1
        rgb = rp[np.clip(idx, 0, 5)]
        ring = (d.astype(int) % 4 == 2)
        rgb[ring] = rgb[ring] * 0.5 + np.array(pale[1], float) * 0.5
        rgb[d < 1] = rp[1]
        return T(rgb, 0.5, rough=160, metal=40)
    ids, edge, dx, dy, pts = cells(r, 8)
    off = r.choice([-1, 0, 0, 1], size=len(pts))
    idx = 3 + off[ids] + ((dx + dy) < -1.4).astype(int) - ((dx + dy) > 1.8).astype(int)
    idx[edge < 0.55] = 0
    idx += speck(r, 0.04, 0.03) * (idx > 0)
    rgb = rp[np.clip(idx, 0, 5)]
    d = np.hypot(dx, dy)
    arc = (edge > 0.55) & (np.abs(d - 2.0) < 0.6) & (dx < 0.3) & (dy < 0.3)   # a pale glint on the lit shoulder
    rgb[arc] = pale[1]
    rgb[arc & (dx + dy < -1.8)] = pale[2]
    return T(rgb, np.where(idx == 0, 0.1, 0.5), rough=160, metal=40)


# ------------------------------------------------------------------ End
def end_stone_touch(t):
    """A very light touch: deepen the crater shadows a little and add a few pale grains."""
    r = rng_of("end_stone6")
    rgb = t.rgb.astype(float)
    lum = rgb.mean(-1)
    rgb[lum < np.percentile(lum, 15)] *= 0.92
    for _ in range(8):
        x, y = int(r.integers(N)), int(r.integers(N))
        rgb[y, x] = np.minimum(rgb[y, x] * 1.08 + 6, 255)
    t.rgb = np.clip(rgb, 0, 255).astype(np.uint8)
    return t


def purpur(face):
    rp = ramp(vbase("purpur_block"), 7, 0.4)
    r = rng_of("purpur6" + face)
    idx = np.full((N, N), 3) + speck(r, 0.05, 0.04)
    if face == "block":
        for (x0, y0) in ((0, 0), (8, 0), (0, 8), (8, 8)):         # four tiles, each with a sunk middle
            bevel(idx, x0, y0, x0 + 7, y0 + 7, 2, -2)
            bevel(idx, x0 + 2, y0 + 2, x0 + 5, y0 + 5, -1, 1)
    elif face == "pillar":
        for x in range(2, 14, 3):
            idx[:, x] = 5
            idx[:, x + 1] = 2
        idx[0:2, :] = 5
        idx[1, :] = 3
        idx[14:16, :] = 2
        idx[15, :] = 0
        bevel(idx, 0, 0, 15, 15, 1, -1)
    else:                                                         # pillar top
        d = np.maximum(np.abs(xx - 7.5), np.abs(yy - 7.5))
        idx = np.where(d.astype(int) % 2 == 0, 4, 2)
        idx[(xx + yy > 15) & (d.astype(int) % 2 == 0)] = 3
        idx[d < 1] = 1
        bevel(idx, 0, 0, 15, 15, 1, -1)
    return T(rp[np.clip(idx, 0, 6)], 0.5, rough=150)


def chorus_plant():
    """Chorus stalk: soft fleshy segments, each domed and lit, with violet joins and
    a few pale pores."""
    r = rng_of("chorus_plant6")
    rp = ramp(vbase("chorus_plant"), 6, 0.5)
    ids, edge, dx, dy, pts = cells(r, 7)
    idx = 3 + ((dx + dy) < -1.2).astype(int) - ((dx + dy) > 1.6).astype(int)
    idx[edge < 0.55] = 1
    rgb = rp[np.clip(idx, 0, 5)]
    for (px, py) in pts:
        x, y = int(px) % N, int(py) % N
        rgb[y, x] = (214, 186, 214)
    return T(rgb, 0.4 + 0.1 * idx, rough=200)


# ------------------------------------------------------------------ iron door (upper)
def iron_door_upper():
    r = rng_of("iron_door6")
    ir = ramp((210, 208, 212), 7, 0.36, sat=1.0, warm=0.0)
    idx = np.full((N, N), 3) + speck(r, 0.04, 0.04)
    bevel(idx, 0, 0, 15, 15, 2, -2)
    bevel(idx, 1, 1, 14, 14, 1, -1)
    a = vanilla_alpha("door_iron_upper")
    holes = a == 0
    # a raised frame round every window, with a lit sill below it
    frame = ~holes & (np.roll(holes, 1, 0) | np.roll(holes, -1, 0) | np.roll(holes, 1, 1) | np.roll(holes, -1, 1))
    idx[frame] = 5
    sill = ~holes & np.roll(holes, 1, 0) & ~np.roll(holes, -1, 0)
    idx[sill] = 6
    for (x, y) in ((1, 1), (14, 1), (1, 14), (14, 14)):
        idx[y, x] = 6
    return T(ir[np.clip(idx, 0, 6)], 0.6, alpha=a, rough=90, metal=200)


# ------------------------------------------------------------------ scaffolding top
def scaffolding_top():
    """Bamboo frame with green-tinged nodes and rope-bound corners; inside it a
    woven bamboo lattice, strips passing over and under one another."""
    light = [(150, 126, 56), (196, 174, 82), (226, 208, 116), (244, 232, 160)]
    node = (128, 140, 60)
    rope = (150, 104, 60)
    rgb = np.zeros((N, N, 3))
    a = np.zeros((N, N), np.uint8)

    def put(x, y, c):
        rgb[y, x] = c
        a[y, x] = 255
    for i in range(N):                                           # the frame
        for (x, y, lit) in ((i, 0, True), (i, 1, False), (i, 14, True), (i, 15, False),
                            (0, i, True), (1, i, False), (14, i, True), (15, i, False)):
            put(x, y, light[3] if lit else light[2])
        for (x, y) in ((i, 1), (1, i), (i, 15), (15, i)):
            if i % 5 == 2:
                put(x, y, node)
    for (x, y) in ((0, 0), (1, 1), (14, 0), (15, 1), (0, 14), (1, 15), (14, 14), (15, 15)):
        put(x, y, rope)
    for k in (4, 7, 10):                                         # the weave
        for j in range(2, 14):
            over_h = ((j // 3) + k) % 2 == 0
            put(j, k, light[2] if over_h else light[0])
            put(k, j, light[0] if over_h else light[2])
    return T(rgb, np.where(a > 0, 0.6, 0), alpha=a, rough=200)


# ------------------------------------------------------------------ rails
WOOD = [(86, 60, 36), (118, 84, 50), (150, 112, 70), (176, 138, 90)]
IRON = [(96, 98, 104), (150, 152, 158), (200, 202, 208), (232, 234, 240)]
GOLD = [(150, 100, 20), (216, 166, 40), (250, 210, 80), (255, 240, 170)]
RS_ON, RS_OFF = [(150, 20, 16), (236, 40, 30), (255, 140, 110)], [(70, 14, 14), (110, 24, 20), (140, 40, 34)]


def straight_rail(kind):
    """Four wooden sleepers across, each lit on its top edge with a grain line;
    two rails along the sides, lit on the inner edge; powered kinds carry a slim
    redstone line between the sleepers; the detector a pressure plate."""
    powered = kind.endswith("_powered")
    base = kind.replace("_powered", "")
    rail = GOLD if base == "rail_golden" else IRON
    rgb = np.zeros((N, N, 3))
    a = np.zeros((N, N), np.uint8)
    for y0 in (1, 5, 9, 13):                                     # sleepers
        for y in (y0, y0 + 1):
            for x in range(N):
                rgb[y, x] = WOOD[3] if y == y0 else WOOD[1]
                if y == y0 + 1 and x % 5 == 2:
                    rgb[y, x] = WOOD[0]
                a[y, x] = 255
        rgb[y0:y0 + 2, 0] = WOOD[2]
        rgb[y0:y0 + 2, 15] = WOOD[0]
    if base in ("rail_golden", "rail_activator"):                 # redstone line down the middle
        rs = RS_ON if powered else RS_OFF
        for y in range(N):
            rgb[y, 7] = rs[1]
            rgb[y, 8] = rs[0]
            a[y, 7] = a[y, 8] = 255
        for y in (0, 4, 8, 12):
            rgb[y, 7] = rs[2]
    if base == "rail_detector":                                  # a pressure plate
        for y in range(5, 11):
            for x in range(5, 11):
                rgb[y, x] = IRON[3] if (x == 5 or y == 5) else (IRON[1] if (x == 10 or y == 10) else IRON[2])
                a[y, x] = 255
        rs = RS_ON if powered else RS_OFF
        rgb[7:9, 7:9] = rs[1]
    for x, lit in ((2, False), (3, True), (12, True), (13, False)):  # rails
        for y in range(N):
            rgb[y, x] = rail[2] if lit else rail[1]
            if y % 4 == 0:
                rgb[y, x] = rail[3] if lit else rail[2]
            a[y, x] = 255
    return T(rgb, np.where(a > 0, 0.6, 0), alpha=a, rough=120, metal=np.where(a > 0, 140, 0))


def turned_rail():
    """The curve keeps the game's layout (it has to meet the straight pieces) and is
    painted in our sleeper wood and rail iron, by what each pixel is."""
    im = vanilla_image("rail_normal_turned")
    v = np.array(im).astype(float)
    a = (v[..., 3] > 0).astype(np.uint8) * 255
    sat = v[..., :3].max(-1) - v[..., :3].min(-1)
    lum = v[..., :3] @ [0.3, 0.59, 0.11]
    rail = (sat < 24) & (a > 0)
    rgb = np.zeros((N, N, 3))
    k = np.clip(((lum - 60) / 50).astype(int), 0, 3)
    rgb[rail] = np.array(IRON, float)[k][rail]
    wood = (a > 0) & ~rail
    rgb[wood] = np.array(WOOD, float)[np.clip(k + 1, 0, 3)][wood]
    return T(rgb, np.where(a > 0, 0.6, 0), alpha=a, rough=120)


# ------------------------------------------------------------------ coral
def coral_touch(t, strength):
    """Pink: a light touch - a brighter rim on the upper-left of each polyp."""
    rgb = t.rgb.astype(float)
    lum = rgb.mean(-1)
    rim = (lum - np.roll(lum, 1, 0)) > 18
    rgb[rim] = np.minimum(rgb[rim] * (1 + 0.18 * strength) + 10 * strength, 255)
    t.rgb = np.clip(rgb, 0, 255).astype(np.uint8)
    return t


def coral_blue():
    """Round polyps packed together, each a domed bead of blue lit on its
    upper-left with a small dark mouth in the middle; deep blue gaps between."""
    r = rng_of("coral_blue6")
    rp = ramp(vbase("coral_blue"), 7, 0.5)
    ids, edge, dx, dy, pts = cells(r, 11)
    d = np.hypot(dx, dy)
    idx = 4 + ((dx + dy) < -1.0).astype(int) + ((dx + dy) < -2.2).astype(int) - ((dx + dy) > 1.6).astype(int)
    idx[edge < 0.6] = 1
    idx[d < 0.75] = 2
    return T(rp[np.clip(idx, 0, 6)], 0.3 + 0.1 * np.clip(idx, 0, 6), rough=200)


# ------------------------------------------------------------------ jukebox
def jukebox(face):
    r = rng_of("jukebox6" + face)
    wood = ramp(vbase("jukebox_side"), 7, 0.45)
    idx = np.full((N, N), 2) + speck(r, 0.05, 0.04)
    bevel(idx, 0, 0, 15, 15, 2, -2)
    if face == "side":
        inner = (xx >= 2) & (xx <= 13) & (yy >= 2) & (yy <= 13)
        # a speaker grille: rows of small round holes, each lit below-right (sunk in)
        idx[inner] = 3
        hole = inner & (xx % 3 == 0) & (yy % 3 == 0)
        idx[hole] = 0
        idx[inner & np.roll(hole, 1, 1)] = 5
        idx[inner & np.roll(hole, 1, 0)] = 5
        bevel(idx, 2, 2, 13, 13, -2, 2)
    else:
        for (x0, x1) in ((2, 6), (9, 13)):                         # two raised lid halves
            idx[2:14, x0:x1 + 1] = 3
            bevel(idx, x0, 2, x1, 13, 2, -2)
        idx[2:14, 7:9] = 0                                         # the record slot
    rgb = wood[np.clip(idx, 0, 6)]
    if face == "top":
        rgb[2:14, 7] = (90, 90, 98)
        rgb[2:14, 8] = (40, 36, 40)
        rgb[2, 7:9] = (170, 170, 178)
    return T(rgb, 0.4 + 0.06 * np.clip(idx, 0, 6), rough=170)


# ------------------------------------------------------------------ smithing table
def smithing(face):
    r = rng_of("smithing6" + face)
    iron = ramp((70, 74, 86), 6, 0.5, sat=1.0, warm=0.0)
    plank = ramp((96, 42, 36), 6, 0.45)
    if face == "top":
        idx = np.full((N, N), 2) + speck(r, 0.06, 0.05)
        bevel(idx, 0, 0, 15, 15, 2, -2)
        for (x0, y0) in ((2, 2), (9, 2), (2, 9), (9, 9)):        # four worn anvil plates
            bevel(idx, x0, y0, x0 + 4, y0 + 4, 2, -2)
            idx[y0 + 2, x0 + 2] += 1
        return T(iron[np.clip(idx, 0, 5)], 0.6, rough=120, metal=200)
    # an iron frame round a panel of dark red planks
    idx = np.full((N, N), 2) + speck(r, 0.05, 0.04)
    for y in range(3, 15):
        if y % 4 == 2:
            idx[y, :] -= 1
    rgb = plank[np.clip(idx, 0, 5)]
    frame = (yy < 3) | (xx < 2) | (xx > 13) | (yy > 14)
    rgb[frame] = iron[2]
    rgb[yy == 0] = iron[4]
    rgb[(xx == 0) & (yy > 0)] = iron[3]
    rgb[(xx == 15) | (yy == 15)] = iron[0]
    rgb[2, 2:14] = iron[1]
    for (x, y) in ((1, 1), (14, 1), (1, 14), (14, 14)):
        rgb[y, x] = iron[5]
    if face == "front":
        silver = [(150, 152, 160), (200, 202, 210), (234, 236, 242)]
        for y in range(4, 13):                                    # tongs
            rgb[y, 4] = silver[2]
            rgb[y, 6] = silver[1]
        rgb[12, 3] = silver[1]
        rgb[12, 7] = silver[1]
        rgb[4, 4:7] = silver[0]
        for y in range(6, 13):                                    # hammer
            rgb[y, 11] = (150, 104, 62)
        rgb[4:6, 9:14] = silver[1]
        rgb[4, 9:14] = silver[2]
    return T(rgb, np.where(frame, 0.8, 0.5), rough=170, metal=np.where(frame, 180, 0))


# ------------------------------------------------------------------ amethyst
def amethyst(budding):
    """Big crystal facets, each one flat and in its own light (by which way it
    faces): lit edges on the upper-left of every facet, shadowed lower-right
    edges, and a few sharp sparkles."""
    r = rng_of("amethyst6" + ("b" if budding else ""))
    rp = ramp(vbase("amethyst_block"), 7, 0.62)
    ids, edge, dx, dy, pts = cells(r, 6)
    tone = r.choice([2, 3, 3, 4, 4, 5], size=len(pts), replace=False)
    idx = tone[ids].copy()
    border = edge < 0.7
    up = np.roll(ids, 1, 0) != ids
    lf = np.roll(ids, 1, 1) != ids
    idx[border] = 1
    idx[(up | lf) & border] = 6
    rgb = rp[np.clip(idx, 0, 6)]
    for (px, py) in pts:                                       # a sparkle near each facet's lit corner
        x, y = int(px - 1.5) % N, int(py - 1.5) % N
        rgb[y, x] = (252, 240, 255)
    if budding:
        for (px, py) in pts[::2]:
            x, y = int(px) % N, int(py + 1) % N
            rgb[y, x] = (236, 210, 255)
            rgb[(y + 1) % N, x] = rp[0]
    return T(rgb, 0.4 + 0.08 * np.clip(idx, 0, 6), rough=50, sss=60)


# ------------------------------------------------------------------ spore blossom
def spore_blossom():
    """One petal of the hanging blossom, in the game's petal shape (it fits the
    model): rose pink, deepening towards the base, a lit left edge, a pale
    centre vein and a soft pale tip; a little orange-green nub at the base."""
    a = vanilla_alpha("spore_blossom")
    m = a > 0
    rows = np.nonzero(m.any(1))[0]
    y0, y1 = rows.min(), rows.max()
    pink = ramp((226, 102, 159), 6, 0.5)
    t = (yy - y0) / max(1, y1 - y0)                              # 0 at the tip .. 1 at the base
    idx = np.clip((4.6 - t * 3.2).astype(int), 0, 5)
    cols = np.nonzero(m.any(0))[0]
    cx = (cols.min() + cols.max()) / 2
    idx = idx + (xx < cx - 1).astype(int) - (xx > cx + 1).astype(int)
    left = m & ~np.roll(m, 1, 1)
    right = m & ~np.roll(m, -1, 1)
    idx[left] += 1
    idx[right] -= 1
    rgb = pink[np.clip(idx, 0, 5)]
    vein = m & (np.abs(xx - cx) < 0.6) & (t > 0.25) & (t < 0.85)
    rgb[vein] = (250, 196, 222)
    base = m & (t > 0.88)
    rgb[base & (np.abs(xx - cx) < 1.6)] = (220, 150, 60)
    rgb[base & (np.abs(xx - cx) >= 1.6)] = pink[0]
    return T(rgb, np.where(m, 0.6, 0), alpha=a, rough=200, sss=140)


def build(out, flip, variations):
    out["magma"] = magma(STATS["magma"]["size"][1] // N)
    out["ancient_debris_side"] = ancient_debris(False)
    out["ancient_debris_top"] = ancient_debris(True)
    out["end_stone"] = end_stone_touch(out["end_stone"])
    out["purpur_block"] = purpur("block")
    out["purpur_pillar"] = purpur("pillar")
    out["purpur_pillar_top"] = purpur("top")
    out["chorus_plant"] = chorus_plant()
    out["door_iron_upper"] = iron_door_upper()
    out["scaffolding_top"] = scaffolding_top()
    for nm in ("rail_normal", "rail_golden", "rail_golden_powered", "rail_detector", "rail_detector_powered",
               "rail_activator", "rail_activator_powered"):
        if nm in STATS:
            out[nm] = straight_rail(nm)
    if "rail_normal_turned" in STATS:
        out["rail_normal_turned"] = turned_rail()
    out["coral_blue"] = coral_blue()
    out["coral_pink"] = coral_touch(out["coral_pink"], 0.5)
    out["jukebox_side"] = jukebox("side")
    out["jukebox_top"] = jukebox("top")
    for face in ("front", "side", "top", "bottom"):
        out["smithing_table_" + face] = smithing(face if face != "bottom" else "side")
    out["amethyst_block"] = amethyst(False)
    out["budding_amethyst"] = amethyst(True)
    out["spore_blossom"] = spore_blossom()
