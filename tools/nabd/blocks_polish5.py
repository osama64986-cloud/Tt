"""Fifth polish pass, drawn by hand in the house style, on the blocks the player
picked: ancient debris, coral blocks, jukebox, rails, scaffolding, iron door and
trapdoor, spore blossom, smithing table, dripstone, amethyst, quartz and gold
ores in the nether, chorus flower, magma, nether bricks, and the End blocks.

House style: bright, clean shapes, light from the upper left (lit top/left rim,
shaded bottom/right rim), calm surfaces with a little grain.  Our own drawing;
the game gives colours, sizes, and - for textures that wrap a model (doors,
rails, pointed dripstone) - the see-through map so they fit."""
import numpy as np

from .blocks_refresh6 import vanilla_alpha
from .core import N, STATS, Tex, fbm, make_ramp, rng_of, shift, stack_frames, vbase, voronoi

yy, xx = np.mgrid[0:N, 0:N]


def ramp(base, n=6, contrast=0.4, **kw):
    return np.array(make_ramp(base, n, contrast, **kw), float)


def T(rgb, h=0.5, alpha=None, rough=180, metal=0, emis=None, bump=1.0, sss=0):
    rgb = np.clip(np.asarray(rgb, float), 0, 255).astype(np.uint8)
    hgt = np.full((N, N), float(h)) if np.isscalar(h) else np.clip(np.asarray(h, float), 0, 1)
    t = Tex(rgb, hgt, alpha=alpha, rough=rough, metal=metal, bump=bump, sss=sss)
    if emis is not None:
        t.emis = emis
    return t


def noise(r, p_hi=0.08, p_lo=0.06):
    return (r.random((N, N)) < p_hi).astype(int) - (r.random((N, N)) < p_lo).astype(int)


def bevel(idx, x0=0, y0=0, x1=15, y1=15, lit=1, dark=-1):
    idx[y0, x0:x1 + 1] += lit
    idx[y0:y1 + 1, x0] += lit
    idx[y1, x0:x1 + 1] += dark
    idx[y0:y1 + 1, x1] += dark
    return idx


def tdist(cx, cy):
    dx = ((xx + 0.5 - cx + N / 2) % N) - N / 2
    dy = ((yy + 0.5 - cy + N / 2) % N) - N / 2
    return dx, dy


# ------------------------------------------------------------------ bricks (nether, end)
def bricks(name, base, rows=4, mortar=None, contrast=0.42, seed="", cracked=False, lit=2):
    """Running-bond bricks: each brick its own tone, a lit top/left edge, a shaded
    bottom/right edge, dark mortar joints."""
    r = rng_of(name + seed + "5")
    rp = ramp(base, 7, contrast)
    idx = np.full((N, N), 3)
    h = N // rows
    for k in range(rows):
        y0 = k * h
        off = 0 if k % 2 == 0 else 4
        for j in range(2 + (1 if off else 0)):
            x0 = off + j * 8 - (8 if off else 0)
            tone = 3 + int(r.choice([-1, 0, 0, 1]))
            for y in range(y0, y0 + h):
                for x in range(x0, x0 + 8):
                    xi = x % N
                    t = tone + ((y == y0) or (x == x0)) * lit // 2 + ((y == y0) and (x == x0)) - ((y == y0 + h - 2) or (x == x0 + 6)) * 1
                    idx[y, xi] = t
            for y in range(y0, y0 + h):
                idx[y, (x0 + 7) % N] = 0
        idx[y0 + h - 1, :] = 0
    idx += noise(r) * (idx > 1)
    rgb = rp[np.clip(idx, 0, 6)]
    if mortar is not None:
        rgb[idx <= 0] = mortar
    if cracked:
        x, y = 3, 2
        for _ in range(14):
            rgb[y % N, x % N] = rp[0]
            rgb[(y + 1) % N, x % N] = rp[4]
            x += int(r.choice([0, 1]))
            y += 1
    return T(rgb, np.where(idx <= 0, 0.1, 0.6), rough=200)


# ------------------------------------------------------------------ ancient debris
def ancient_debris(top):
    """Old, hard, layered metal ore: rings of dark scaled metal around a heart, with
    pale streaks of netherite, on the side swirling around two centres."""
    r = rng_of("ancient_debris5" + ("t" if top else "s"))
    rp = ramp(vbase("ancient_debris_side"), 7, 0.5)
    pale = ramp((206, 186, 176), 3, 0.25)
    if not top:
        # the side: hard wavy layers with pale streaks of netherite running along them
        wave = 1.4 * np.sin(2 * np.pi * xx / N + 0.8) + 0.8 * np.sin(4 * np.pi * xx / N + 2.0)
        band = ((yy + wave) / 2).astype(int) % 4
        idx = np.array([2, 3, 1, 4])[band] + noise(r, 0.04, 0.04)
        rgb = rp[np.clip(idx, 0, 6)]
        seam = (band == 3) & (((xx + 3 * ((yy + wave) / 8).astype(int)) % 7) < 4)
        rgb[seam] = pale[1]
        rgb[seam & (np.roll(band, 1, 0) != 3)] = pale[2]
        return T(rgb, 0.4 + 0.08 * np.clip(idx, 0, 6), rough=160, metal=np.where(seam, 160, 40))
    idx = np.full((N, N), 2)
    centres = [(7.5, 7.5)] if top else [(4.0, 5.0), (12.0, 12.0)]
    d = np.full((N, N), 99.0)
    for (cx, cy) in centres:
        dx, dy = tdist(cx, cy)
        dd = np.maximum(np.abs(dx), np.abs(dy)) if top else np.hypot(dx, dy * 1.2)
        d = np.minimum(d, dd)
    ring = (d * (1.0 if top else 0.9)).astype(int)
    idx = np.where(ring % 2 == 0, 3, 1)
    tl = (xx + yy) < 15
    idx = np.where((ring % 2 == 0) & tl, idx + 1, idx)
    idx += noise(r, 0.05, 0.04)
    rgb = rp[np.clip(idx, 0, 6)]
    streak = (ring % 4 == 2)
    rgb[streak] = pale[1]
    rgb[streak & tl & (r.random((N, N)) < 0.5)] = pale[2]
    if top:
        rgb[d < 1] = rp[1]
    t = T(rgb, 0.4 + 0.08 * np.clip(idx, 0, 6), rough=160, metal=np.where(streak, 160, 40))
    return t


# ------------------------------------------------------------------ coral blocks
def coral(name):
    """Living coral: packed round polyps, each lit on its upper-left with a small
    dark mouth in its middle."""
    r = rng_of(name + "5")
    rp = ramp(shift(vbase(name), ds=-0.06), 6, 0.42)
    ids, f1, f2, pts = voronoi(r, 8)
    edge = f2 - f1
    k = len(pts)
    off = r.choice([-1, 0, 0, 1], size=k)
    dx = np.zeros((N, N))
    dy = np.zeros((N, N))
    for i in range(k):
        m = ids == i
        ddx, ddy = tdist(pts[i][0], pts[i][1])
        dx[m], dy[m] = ddx[m], ddy[m]
    idx = 3 + off[ids] + ((dx + dy) < -1.2).astype(int) - ((dx + dy) > 1.6).astype(int)
    idx[edge < 0.55] = 1
    mouth = (np.hypot(dx, dy) < 0.75) & (edge > 1.2)
    idx[mouth] = 0
    return T(rp[np.clip(idx, 0, 5)], 0.3 + 0.1 * np.clip(idx, 0, 5), rough=210)


# ------------------------------------------------------------------ jukebox
def jukebox(face):
    r = rng_of("jukebox5" + face)
    wood = ramp(vbase("jukebox_side"), 6, 0.45)
    idx = np.full((N, N), 2) + noise(r)
    bevel(idx, 0, 0, 15, 15, 2, -2)
    if face == "side":
        # a lattice inlay of lighter wood: diamonds framed by darker grooves
        lat = ((xx + yy) % 6 == 0) | ((xx - yy) % 6 == 0)
        inner = (xx > 1) & (xx < 14) & (yy > 1) & (yy < 14)
        idx[inner & lat] = 4
        idx[inner & ~lat & (((xx + yy) % 6 == 1) | ((xx - yy) % 6 == 1))] = 1
        bevel(idx, 1, 1, 14, 14, -1, 1)
    else:
        idx[2:14, 2:14] += 1
        bevel(idx, 2, 2, 13, 13, 1, -1)
        idx[7:9, 3:13] = 0                                     # the record slot
    rgb = wood[np.clip(idx, 0, 5)]
    if face == "top":
        rgb[6, 3:13] = (150, 150, 158)                          # metal lip above the slot
        rgb[9, 3:13] = (90, 90, 98)
    return T(rgb, 0.4 + 0.08 * np.clip(idx, 0, 5), rough=170)


# ------------------------------------------------------------------ rails
def rail(name):
    """Keep our rails; on powered/detector/activator rails make the redstone a
    slim line of glowing segments between the ties instead of a thick red bar."""
    return None


# ------------------------------------------------------------------ scaffolding
BAMBOO = [(120, 104, 40), (164, 146, 60), (200, 182, 84), (228, 214, 120)]


def scaffolding(face):
    rgb = np.zeros((N, N, 3))
    a = np.zeros((N, N), np.uint8)

    def pole(x0, y0, x1, y1, vertical):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                lit = (x == x0) if vertical else (y == y0)
                node = ((y % 5 == 2) if vertical else (x % 5 == 2))
                rgb[y, x] = BAMBOO[1] if node else (BAMBOO[3] if lit else BAMBOO[2])
                a[y, x] = 255
    pole(0, 0, 15, 1, False)
    pole(0, 14, 15, 15, False)
    pole(0, 0, 1, 15, True)
    pole(14, 0, 15, 15, True)
    if face == "top":
        for k in (5, 10):                                       # woven slats
            pole(2, k, 13, k, False)
            pole(k, 2, k, 13, True)
        for k in (5, 10):
            for j in range(2, 14):
                if (j // 2) % 2:
                    rgb[k, j] = BAMBOO[0]                       # under/over weave shadow
    elif face == "side":
        pole(2, 7, 13, 8, False)                                # a middle rail
        for i in range(2, 14):                                  # and a brace
            rgb[i, i] = BAMBOO[1]
            a[i, i] = 255
    rgb[a > 0] = np.where((xx + yy)[a > 0, None] > 22, rgb[a > 0] * 0.85, rgb[a > 0])
    return T(rgb, np.where(a > 0, 0.6, 0), alpha=a, rough=200)


# ------------------------------------------------------------------ iron door / trapdoor
def iron_plate(name):
    """Light iron plate: a bevelled frame, two sunk panels, rivets in the corners;
    the window holes stay exactly where the game cuts them."""
    r = rng_of(name + "5")
    ir = ramp((204, 202, 204), 6, 0.36, sat=1.0, warm=0.0)
    idx = np.full((N, N), 3) + noise(r, 0.06, 0.05)
    bevel(idx, 0, 0, 15, 15, 2, -2)
    bevel(idx, 2, 2, 13, 13, -1, 1)
    idx[7:9, 2:14] = 4
    idx[8, 2:14] = 2
    for (x, y) in ((1, 1), (14, 1), (1, 14), (14, 14)):
        idx[y, x] = 5
    a = vanilla_alpha(name)
    rgb = ir[np.clip(idx, 0, 5)]
    holes = a == 0
    rim = ~holes & (np.roll(holes, -1, 0) | np.roll(holes, -1, 1))
    rgb[rim] = ir[1]
    return T(rgb, 0.6, alpha=a, rough=90, metal=200)


# ------------------------------------------------------------------ spore blossom
def spore_blossom():
    """A hanging blossom seen from below: five pink petals around a dark heart, each
    petal lit on one side with a deeper vein."""
    rgb = np.zeros((N, N, 3))
    a = np.zeros((N, N), np.uint8)
    pink = ramp((226, 102, 159), 5, 0.45)
    ang = np.degrees(np.arctan2(yy - 7.5, xx - 7.5)) % 360
    rad = np.hypot(xx - 7.5, yy - 7.5)
    lobe = np.cos(np.radians((ang * 5) % 360)) * 0.5 + 0.5           # five petals
    petal = rad < (3.5 + 3.5 * lobe)
    a[petal] = 255
    k = np.clip((2 + 2 * lobe - rad / 6).astype(int), 0, 4)
    rgb[petal] = pink[k][petal]
    vein = petal & (lobe > 0.97) & (rad > 1.5)
    rgb[vein] = pink[1]
    heart = rad < 1.6
    rgb[heart] = (70, 110, 40)
    rgb[rad < 0.8] = (240, 220, 120)
    return T(rgb, np.where(a > 0, 0.6, 0), alpha=a, rough=200, sss=120)


# ------------------------------------------------------------------ smithing table
def smithing(face):
    r = rng_of("smithing5" + face)
    dark = ramp((62, 36, 34), 6, 0.45)
    iron = ramp((78, 82, 96), 6, 0.45, sat=1.0, warm=0.0)
    if face == "top":
        idx = np.full((N, N), 3) + noise(r)
        bevel(idx, 0, 0, 15, 15, 2, -2)
        bevel(idx, 2, 2, 13, 13, 1, -1)
        rgb = iron[np.clip(idx, 0, 5)]
        for (x, y) in ((1, 1), (14, 1), (1, 14), (14, 14)):
            rgb[y, x] = iron[5]
        return T(rgb, 0.6, rough=110, metal=200)
    # dark wooden body with an iron band along the top
    idx = np.full((N, N), 2) + noise(r)
    for y in range(N):
        if y % 4 == 3:
            idx[y, :] -= 1                                       # plank joints
    bevel(idx, 0, 0, 15, 15, 1, -1)
    rgb = dark[np.clip(idx, 0, 5)]
    rgb[0:3, :] = iron[3]
    rgb[0, :] = iron[5]
    rgb[2, :] = iron[1]
    if face == "front":
        # tongs and a hammer hanging on the front
        for y in range(4, 13):
            rgb[y, 4] = iron[4]
            rgb[y, 6] = iron[3]
        rgb[12, 3:5] = iron[4]
        rgb[12, 6:8] = iron[3]
        for y in range(4, 13):
            rgb[y, 11] = (130, 90, 56)
        rgb[4:7, 9:14] = iron[4]
        rgb[6, 9:14] = iron[2]
    elif face == "side":
        rgb[8, 1:15] = iron[3]                                   # an iron strap
        rgb[9, 1:15] = iron[1]
    return T(rgb, 0.5, rough=180)


# ------------------------------------------------------------------ dripstone
DRIP = [(92, 66, 54), (118, 88, 74), (140, 110, 92), (166, 136, 114), (192, 164, 140)]


def dripstone_block():
    """Layered cave stone: wavy bands of tan and brown with a few drip streaks."""
    r = rng_of("dripstone5")
    rp = np.array(DRIP, float)
    band = ((yy + 1.2 * np.sin(xx / 16 * 2 * np.pi * 2 + 0.7)) / 2).astype(int) % 5
    idx = np.array([2, 3, 2, 1, 3])[band] + noise(r, 0.04, 0.03)
    for _ in range(4):
        x = int(r.integers(N))
        y0 = int(r.integers(N))
        for k in range(int(r.integers(3, 7))):
            idx[(y0 + k) % N, x] = 4 if k == 0 else 1
    return T(rp[np.clip(idx, 0, 4)], 0.4 + 0.1 * np.clip(idx, 0, 4), rough=210)


def pointed(name):
    a = vanilla_alpha(name)
    rp = np.array(DRIP, float)
    down = "down" in name
    yv = (N - 1 - yy) if down else yy
    band = (yv // 2) % 3
    idx = np.array([2, 3, 1])[band]
    cols = np.nonzero(a.any(0))[0]
    if len(cols):
        cx = (cols.min() + cols.max()) / 2
        idx = idx + (xx < cx).astype(int) - (xx > cx + 1).astype(int)
    return T(rp[np.clip(idx, 0, 4)], np.where(a > 0, 0.6, 0), alpha=a, rough=210)


# ------------------------------------------------------------------ amethyst
def amethyst(budding):
    """Faceted crystal: each facet a flat plane - lit, mid or shadowed by the way it
    faces - with a few bright glints; budding amethyst carries small pale buds."""
    r = rng_of("amethyst5" + ("b" if budding else ""))
    rp = ramp(vbase("amethyst_block"), 7, 0.55)
    ids, f1, f2, pts = voronoi(r, 7)
    edge = f2 - f1
    k = len(pts)
    face = r.choice([2, 3, 3, 4, 5], size=k)
    idx = face[ids].copy()
    idx[edge < 0.5] = 1
    up = (np.roll(ids, 1, 0) != ids) | (np.roll(ids, 1, 1) != ids)
    idx[up & (edge >= 0.5)] = np.minimum(idx[up & (edge >= 0.5)] + 1, 6)
    rgb = rp[np.clip(idx, 0, 6)]
    for _ in range(3):
        x, y = int(r.integers(N)), int(r.integers(N))
        rgb[y, x] = (244, 222, 255)
    if budding:
        for _ in range(5):
            x, y = int(r.integers(1, 14)), int(r.integers(1, 14))
            rgb[y, x] = (230, 200, 255)
            rgb[y + 1, x] = rp[2]
            rgb[y, x + 1] = rp[5]
    return T(rgb, 0.4 + 0.08 * np.clip(idx, 0, 6), rough=60, sss=60)


# ------------------------------------------------------------------ nether ores
def nether_ore(kind, base_tex):
    """Our netherrack with the ore set into it: quartz as small pale crystal
    shards, gold as clusters of round nuggets - each with a lit pixel and a shadow."""
    t = base_tex.copy()
    rgb = t.rgb.astype(float)
    r = rng_of("nether_ore5" + kind)
    if kind == "quartz":
        pale = [(170, 160, 150), (222, 214, 204), (250, 246, 240)]
        for (x, y, d) in ((3, 3, 1), (10, 2, -1), (6, 8, 1), (12, 10, 1), (3, 12, -1), (9, 13, 1)):
            for k in range(3):
                px, py = (x + k * d) % N, (y - k) % N
                rgb[py, px] = pale[2] if k == 2 else pale[1]
                rgb[(py + 1) % N, px] = pale[0]
    else:
        gold = [(150, 96, 20), (228, 170, 40), (255, 216, 90), (255, 244, 180)]
        for (x, y) in ((3, 3), (11, 2), (6, 7), (12, 9), (2, 11), (8, 13), (13, 13)):
            for (ox, oy, c) in ((0, 0, 2), (1, 0, 1), (0, 1, 1), (1, 1, 0)):
                rgb[(y + oy) % N, (x + ox) % N] = gold[c]
            rgb[y % N, x % N] = gold[3]
    t.rgb = np.clip(rgb, 0, 255).astype(np.uint8)
    return t


# ------------------------------------------------------------------ chorus flower
def chorus_flower(dead):
    r = rng_of("chorus_flower5" + ("d" if dead else ""))
    base = ramp((90, 50, 90) if dead else (126, 92, 126), 6, 0.45)
    petal = ramp((150, 120, 140) if dead else (236, 222, 236), 4, 0.3)
    idx = np.full((N, N), 2) + noise(r)
    bevel(idx, 0, 0, 15, 15, 1, -2)
    rgb = base[np.clip(idx, 0, 5)]
    d = np.hypot(xx - 7.5, yy - 7.5)
    ang = np.degrees(np.arctan2(yy - 7.5, xx - 7.5)) % 360
    lobe = np.cos(np.radians((ang * 4 + 45) % 360)) * 0.5 + 0.5
    pm = d < (3.0 + 3.0 * lobe)
    k = np.clip((3 - d / 2.5 + lobe).astype(int), 0, 3)
    rgb[pm] = petal[k][pm]
    rgb[d < 1.2] = base[4] if not dead else base[1]
    return T(rgb, np.where(pm, 0.7, 0.5), rough=200)


# ------------------------------------------------------------------ magma
def magma(frames):
    """Dark cooled rock in plates, split by glowing cracks; the cracks are white-hot
    in the middle and the glow spills a pixel onto the plate edges, pulsing."""
    r = rng_of("magma5")
    rock = ramp((64, 30, 30), 6, 0.45)
    glow = [(150, 44, 10), (226, 96, 18), (255, 160, 40), (255, 226, 130)]
    ids, f1, f2, pts = voronoi(r, 9)
    edge = f2 - f1
    k = len(pts)
    off = r.choice([-1, 0, 1], size=k)
    idx = 2 + off[ids] + noise(r)
    up = (np.roll(ids, 1, 0) != ids) | (np.roll(ids, 1, 1) != ids)
    idx[up] += 1
    crack = edge < 0.75
    near = (edge >= 0.75) & (edge < 1.4)
    out = []
    for f in range(frames):
        p = 0.5 + 0.5 * np.cos(2 * np.pi * f / frames)
        rgb = rock[np.clip(idx, 0, 5)]
        g = np.where(edge < 0.35, 3, 2)
        rgb[crack] = np.array(glow, float)[np.clip(g + (p > 0.5), 0, 3)][crack]
        rgb[near] = rgb[near] * 0.6 + np.array(glow[0], float) * 0.4 * (0.6 + 0.4 * p)
        for (cx, cy) in pts[:4]:                                 # a few pores glowing too
            x, y = int(cx) % N, int(cy) % N
            if not crack[y, x]:
                rgb[y, x] = glow[1]
        emis = np.where(crack, 200 + 55 * p, np.where(near, 60, 0))
        out.append(T(rgb, np.where(crack, 0.1, 0.6), rough=180, emis=emis))
    return stack_frames(out)


# ------------------------------------------------------------------ the End
def end_stone():
    """Pale yellow porous stone with round craters of mixed size, each with a
    shaded inner wall and a lit lip."""
    r = rng_of("end_stone5")
    rp = ramp(vbase("end_stone"), 6, 0.3)
    idx = np.full((N, N), 3) + noise(r, 0.1, 0.08)
    for (cx, cy, rad) in ((4, 4, 2.2), (11, 6, 1.6), (6, 11, 1.4), (12, 12, 2.0), (2, 9, 1.0), (9, 2, 1.0)):
        dx, dy = tdist(cx, cy)
        d = np.hypot(dx, dy)
        inside = d < rad
        idx[inside] = 2
        idx[inside & ((dx + dy) < 0) & (d > rad * 0.4)] = 1      # shaded wall towards the light
        lip = (d >= rad) & (d < rad + 0.9)
        idx[lip & ((dx + dy) > 0)] = 4                           # lit lip on the far side
    return T(rp[np.clip(idx, 0, 5)], 0.4 + 0.08 * np.clip(idx, 0, 5), rough=210)


def purpur_block():
    rp = ramp(vbase("purpur_block"), 6, 0.36)
    r = rng_of("purpur5")
    idx = np.full((N, N), 3) + noise(r, 0.06, 0.05)
    for (x0, y0) in ((0, 0), (8, 0), (0, 8), (8, 8)):
        bevel(idx, x0, y0, x0 + 7, y0 + 7, 2, -2)
    return T(rp[np.clip(idx, 0, 5)], 0.5, rough=150)


def purpur_pillar(top):
    rp = ramp(vbase("purpur_pillar"), 6, 0.4)
    idx = np.full((N, N), 3)
    if top:
        d = np.maximum(np.abs(xx - 7.5), np.abs(yy - 7.5))
        idx = np.where(d.astype(int) % 2 == 0, 3, 2)
        bevel(idx, 0, 0, 15, 15, 1, -1)
    else:
        for x in range(1, 15, 3):                                # fluting
            idx[:, x] = 4
            idx[:, x + 1] = 2
        idx[0:2, :] = 4                                          # caps
        idx[1, :] = 2
        idx[14:16, :] = 3
        idx[15, :] = 1
        idx[:, 0] = 4
        idx[:, 15] = 1
    return T(rp[np.clip(idx, 0, 5)], 0.5, rough=150)


def chorus_plant():
    r = rng_of("chorus_plant5")
    rp = ramp(vbase("chorus_plant"), 6, 0.45)
    ids, f1, f2, pts = voronoi(r, 8)
    edge = f2 - f1
    idx = 3 + r.choice([-1, 0, 1], size=len(pts))[ids]
    idx[edge < 0.6] = 1
    up = (np.roll(ids, 1, 0) != ids) | (np.roll(ids, 1, 1) != ids)
    idx[up & (edge >= 0.6)] += 1
    return T(rp[np.clip(idx, 0, 5)], 0.5, rough=200)


def build(out, flip, variations):
    out["ancient_debris_side"] = ancient_debris(False)
    out["ancient_debris_top"] = ancient_debris(True)
    for c in ("blue", "pink", "purple", "red", "yellow"):
        nm = f"coral_{c}"
        if nm in STATS:
            out[nm] = coral(nm)
    out["jukebox_side"] = jukebox("side")
    out["jukebox_top"] = jukebox("top")
    # rails: slim the redstone line on powered/detector/activator rails
    for nm in ("rail_golden_powered", "rail_detector_powered", "rail_activator_powered", "rail_golden", "rail_detector",
               "rail_activator"):
        if nm in out:
            t = out[nm]
            rgb = t.rgb.astype(float)
            red = (rgb[..., 0] > 150) & (rgb[..., 1] < 110) & (t.alpha > 0)
            cols = np.nonzero(red.any(0))[0]
            if len(cols):
                keep = red & (xx == int(np.median(cols)))        # one pixel wide
                on = "powered" in nm
                rgb[red & ~keep] = (120, 112, 100)              # back to the bed of the track
                rgb[keep & (yy % 4 != 3)] = (236, 40, 30) if on else (110, 24, 20)
                t.rgb = np.clip(rgb, 0, 255).astype(np.uint8)
    for face in ("top", "side", "bottom"):
        nm = "scaffolding_" + face
        if nm in STATS:
            out[nm] = scaffolding(face)
    for nm in ("door_iron_upper", "door_iron_lower", "iron_trapdoor"):
        if nm in STATS:
            out[nm] = iron_plate(nm)
    out["spore_blossom"] = spore_blossom()
    for face in ("front", "side", "top", "bottom"):
        out["smithing_table_" + face] = smithing(face if face != "bottom" else "side")
    out["dripstone_block"] = dripstone_block()
    for nm in [k for k in STATS if k.startswith("pointed_dripstone_")]:
        out[nm] = pointed(nm)
    out["amethyst_block"] = amethyst(False)
    out["budding_amethyst"] = amethyst(True)
    rack = out["netherrack"]
    # quartz ore keeps its earlier dotted look (the player preferred it)
    out["nether_gold_ore"] = nether_ore("gold", rack)
    out["chorus_flower"] = chorus_flower(False)
    out["chorus_flower_dead"] = chorus_flower(True)
    out["magma"] = magma(STATS["magma"]["size"][1] // N)
    out["nether_brick"] = bricks("nether_brick", shift(vbase("nether_brick"), dv=0.04), mortar=(22, 10, 14))
    out["cracked_nether_bricks"] = bricks("nether_brick", shift(vbase("nether_brick"), dv=0.02), mortar=(22, 10, 14),
                                          cracked=True)
    out["red_nether_brick"] = bricks("red_nether_brick", shift(vbase("red_nether_brick"), dv=0.08, ds=-0.05),
                                     mortar=(40, 4, 8))
    out["end_stone"] = end_stone()
    out["end_bricks"] = bricks("end_bricks", vbase("end_bricks"), rows=4, mortar=(176, 180, 120), contrast=0.3)
    out["purpur_block"] = purpur_block()
    out["purpur_pillar"] = purpur_pillar(False)
    out["purpur_pillar_top"] = purpur_pillar(True)
    out["chorus_plant"] = chorus_plant()
