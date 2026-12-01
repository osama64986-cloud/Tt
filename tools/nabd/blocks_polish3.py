"""Third polish pass, asked for by the player after polish2: stronger, clearly
readable versions of the quartz family, end stone, moss, every redstone
component, the crafting table, and the trial chambers' tuff and copper blocks
and heavy core.

House style: bright cartoon, clean readable shapes, light from the upper left
(lit top/left rims, shaded bottom/right rims), tidy - never noisy.  Our own
drawing; the game supplies colours, sizes and - for textures that wrap a model -
the transparency map."""
import os

import numpy as np
from PIL import Image

from .core import N, STATS, Tex, fbm, make_ramp, rng_of, shift, vbase

VAN = "/home/user/mojang/bedrock-samples/resource_pack/textures/blocks/"
yy, xx = np.mgrid[0:N, 0:N]


# ------------------------------------------------------------------ helpers
def rp(base, n=7, contrast=0.45, **kw):
    if isinstance(base, str):
        base = vbase(base)
    return np.array(make_ramp(base, n, contrast, **kw), float)


def paint(idx, ramp):
    return ramp[np.clip(idx, 0, len(ramp) - 1)]


def T(rgb, h=0.5, alpha=None, rough=180, metal=0, emis=None, bump=1.0):
    rgb = np.clip(np.asarray(rgb, float), 0, 255).astype(np.uint8)
    hgt = np.full((N, N), h) if np.isscalar(h) else np.clip(h, 0, 1)
    t = Tex(rgb, hgt, alpha=alpha, rough=rough, metal=metal, bump=bump)
    if emis is not None:
        t.emis = emis
    return t


def valpha(name):
    for ext in (".png", ".tga"):
        if os.path.exists(VAN + name + ext):
            return np.array(Image.open(VAN + name + ext).convert("RGBA"))[..., 3][:N]
    return np.full((N, N), 255, np.uint8)


def bevel(idx, x0, y0, x1, y1, lit=2, dark=-2):
    """top/left rim lit, bottom/right rim shaded (in tone steps)"""
    idx[y0, x0:x1 + 1] += lit
    idx[y0:y1 + 1, x0] += lit
    idx[y1, x0 + 1:x1 + 1] += dark
    idx[y0 + 1:y1 + 1, x1] += dark
    return idx


def wrap_circle(cx, cy, r):
    dx = (xx + 0.5 - cx + N / 2) % N - N / 2
    dy = (yy + 0.5 - cy + N / 2) % N - N / 2
    return dx, dy, np.hypot(dx, dy)


# ------------------------------------------------------------------ quartz
def qr():
    # a hand-set cream ramp: the bright end of an automatic ramp clips to white
    return np.array([(150, 140, 130), (182, 172, 162), (206, 197, 187), (223, 215, 205),
                     (237, 229, 219), (247, 241, 233), (255, 252, 246)], float)


def marble(r, idx, count, mask=None, tone=-1):
    """soft wandering veins, one tone darker, never on the rims"""
    for _ in range(count):
        x, y = r.uniform(2, 14), r.uniform(2, 14)
        a = r.uniform(0, 2 * np.pi)
        for _ in range(int(r.integers(7, 13))):
            xi, yi = int(x), int(y)
            if 1 < xi < 14 and 1 < yi < 14 and (mask is None or mask[yi, xi]):
                idx[yi, xi] += tone
            a += r.uniform(-0.5, 0.5)
            x += np.cos(a)
            y += np.sin(a)
    return idx


def quartz_panel(name):
    r = rng_of(name + "_q3")
    idx = np.full((N, N), 4)
    idx = bevel(idx, 0, 0, 15, 15, lit=2, dark=-2)
    # a sunk inner panel: a shaded line top/left, a lit line bottom/right
    idx[2, 2:14] -= 1
    idx[2:14, 2] -= 1
    idx[13, 3:14] += 1
    idx[3:14, 13] += 1
    inner = (xx > 2) & (xx < 13) & (yy > 2) & (yy < 13)
    idx = marble(r, idx, 3, inner, tone=-1)
    idx[inner & (r.random((N, N)) < 0.05)] += 1                # a little sparkle
    return T(paint(idx, qr()), 0.4 + 0.08 * idx, rough=60)


def quartz_bricks():
    r = rng_of("quartz_bricks_q3")
    idx = np.full((N, N), 4)
    mortar = np.zeros((N, N), bool)
    for row, y0 in enumerate((0, 4, 8, 12)):
        off = 0 if row % 2 == 0 else 4
        mortar[(y0 + 3) % N, :] = True
        for x0 in range(off, off + 16, 8):
            xa, xb = x0 % N, (x0 + 7) % N
            mortar[y0:y0 + 3, (x0 + 7) % N] = True
            for x in range(8):
                cx = (x0 + x) % N
                idx[y0, cx] += 2 if x < 7 else 0                # lit top edge
                idx[y0 + 2, cx] -= 1 if x < 7 else 0            # shaded lower edge
            idx[y0:y0 + 3, x0 % N] += 1                         # lit left edge
            idx[y0 + r.integers(0, 3), (x0 + r.integers(1, 6)) % N] -= 1
    idx[mortar] = 1
    return T(paint(idx, qr()), np.where(mortar, 0.2, 0.6), rough=70)


def quartz_pillar():
    idx = np.full((N, N), 4)
    for x in range(N):                                         # bold flutes: lit edge, groove, shade
        k = x % 4
        idx[:, x] = [5, 4, 2, 3][k]
    for y0 in (0, 13):                                         # capitals at both ends
        idx[y0:y0 + 3, :] = 4
        idx[y0, :] = 6 if y0 == 0 else 5
        idx[y0 + 2, :] = 2
    idx[:, 0] += 1
    idx[:, 15] -= 1
    return T(paint(idx, qr()), 0.35 + 0.08 * idx, rough=60)


def quartz_pillar_top():
    idx = np.full((N, N), 4)
    d = np.maximum(np.abs(xx - 7.5), np.abs(yy - 7.5))
    ring = d.astype(int)
    idx = np.where(ring % 3 == 0, 2, np.where(ring % 3 == 1, 5, 4))
    tl = (xx + yy) < 15
    idx = np.where((ring % 3 == 1) & ~tl, 3, idx)
    idx[(d < 1)] = 6
    idx = bevel(idx, 0, 0, 15, 15, 1, -1)
    return T(paint(idx, qr()), 0.35 + 0.08 * idx, rough=60)


def quartz_chiseled(top):
    idx = np.full((N, N), 4)
    idx = bevel(idx, 0, 0, 15, 15, 2, -2)
    if not top:
        for y0 in (1, 12):                                     # carved bands with a key pattern
            idx[y0, 1:15] = 2
            idx[y0 + 2, 1:15] = 5
            for x in range(2, 14, 3):
                idx[y0 + 1, x] = 2
    # a carved diamond with a raised gem in the middle
    dd = np.abs(xx - 7.5) + np.abs(yy - 7.5)
    lo, hi = (3.5, 5.5) if not top else (4.5, 7.0)
    groove = (dd > lo) & (dd < hi - 1)
    idx[groove & ((xx + yy) < 15)] = 2
    idx[groove & ((xx + yy) >= 15)] = 5
    gem = dd < 2.2
    idx[gem] = 5
    idx[gem & ((xx + yy) > 15)] = 3
    idx[7, 7] = 6
    if top:
        ring = (np.maximum(np.abs(xx - 7.5), np.abs(yy - 7.5)) > 6) & (np.maximum(np.abs(xx - 7.5), np.abs(yy - 7.5)) < 7)
        idx[ring] = 3
    return T(paint(idx, qr()), 0.35 + 0.08 * idx, rough=60)


# ------------------------------------------------------------------ end stone
def end_stone():
    r = rng_of("end_stone_q3")
    ramp = rp((216, 222, 154), 7, 0.46)
    g = fbm(r, ((4, 1.0), (8, 0.5), (16, 0.25)))
    idx = 3 + (g > 0.65).astype(int) - (g < 0.3).astype(int)
    w = r.random((N, N))
    idx = idx + (w > 0.93) - (w < 0.05)                         # fine porous grain
    hgt = 0.5 + 0.1 * (g - 0.5)
    pits = [(r.uniform(0, N), r.uniform(0, N), rad) for rad in (2.6, 2.1, 1.7, 1.4, 1.2, 1.0, 0.9)]
    for (cx, cy, rad) in pits:
        dx, dy, d = wrap_circle(cx, cy, rad)
        inside = d < rad
        lip = (d >= rad) & (d < rad + 0.9)
        ul = (dx + dy) < 0
        idx[inside & ul] = 1                                   # the wall facing away from the light
        idx[inside & ~ul] = 2
        idx[inside & (d < rad * 0.45)] = 1
        idx[lip & ul] = np.maximum(idx[lip & ul], 5)           # the lit rim
        idx[lip & ~ul & (d < rad + 0.5)] = np.minimum(idx[lip & ~ul & (d < rad + 0.5)], 3)
        hgt[inside] = 0.15
        hgt[lip] = 0.75
    return T(paint(idx, ramp), hgt, rough=210)


# ------------------------------------------------------------------ moss
def moss(name, base, light_shift=0.08):
    r = rng_of(name + "_q3")
    ramp = rp(base, 7, 0.46)
    idx = np.full((N, N), 1)                                    # shadowed gaps between tufts
    hgt = np.full((N, N), 0.2)
    # rounded tufts on a jittered grid, drawn back to front
    pts = []
    for gy in range(0, N, 4):
        for gx in range(0, N, 4):
            pts.append((gx + r.uniform(0, 4), gy + r.uniform(0, 4), r.uniform(1.6, 2.4), int(r.integers(0, 2))))
    pts.sort(key=lambda p: p[1])
    for (cx, cy, rad, k) in pts:
        dx, dy, d = wrap_circle(cx, cy, rad)
        m = d < rad
        rel = (dx + dy) / (rad * 1.6)                           # -1 upper-left .. 1 lower-right
        tone = np.where(rel < -0.35, 5, np.where(rel < 0.2, 4, 3)) - k
        tone = np.where(d < rad * 0.4, tone + (rel < 0), tone)
        idx[m] = tone[m]
        hgt[m] = (0.5 + 0.3 * (1 - d / rad))[m]
    w = r.random((N, N))
    idx[(w > 0.95) & (idx >= 3)] += 1                           # a few bright fibre tips
    return T(paint(idx, ramp), hgt, rough=230)


# ------------------------------------------------------------------ crafting table
def oak():
    return rp((168, 124, 70), 7, 0.42)


def plank_rows(idx, y0, y1, r, rows=4, vertical=False):
    """oak boards with lit top edges, dark joints and a grain line"""
    span = y1 - y0
    h = max(2, span // rows)
    for k in range(rows):
        a, b = y0 + k * h, min(y1, y0 + (k + 1) * h)
        if a >= y1:
            break
        idx[a, :] += 1
        idx[b - 1, :] -= 1
        j = int(r.integers(2, 13))
        idx[a + (b - a) // 2, j:j + 3] -= 1
    return idx


def crafting_table(face):
    r = rng_of("crafting_" + face + "_q3")
    wood = oak()
    dark = rp((96, 64, 34), 5, 0.4)
    idx = np.full((N, N), 3)
    if face == "top":
        idx = plank_rows(idx, 0, 16, r, rows=4)
        frame = (xx < 2) | (yy < 2) | (xx > 13) | (yy > 13)
        idx[frame] = 4
        idx[0, :] = 6
        idx[:, 0] = 6
        idx[15, :] = 2
        idx[:, 15] = 2
        rgb = paint(idx, wood)
        # 3x3 inset grid: dark grooves, each cell with a lit bottom/right lip
        for k in (2, 6, 10):
            pass
        grid = np.zeros((N, N), bool)
        for g in (2, 6, 9, 13):
            grid[2:14, g] = True
            grid[g, 2:14] = True
        rgb[grid] = dark[1]
        for cy in (3, 7, 10):
            for cx in (3, 7, 10):
                h = 3 if cy < 10 else 3
                w = 3 if cx < 10 else 3
                rgb[cy, cx:cx + w] = wood[2]                       # shaded top inside the inset
                rgb[cy:cy + h, cx] = wood[2]
        return T(rgb, np.where(grid, 0.2, 0.6), rough=200)
    # front / side: a thick top board, oak boards below
    idx = plank_rows(idx, 3, 16, r, rows=3)
    idx[0:3, :] = 4
    idx[0, :] = 6
    idx[2, :] = 2
    idx[:, 0] += 1
    idx[:, 15] -= 1
    rgb = paint(idx, wood)
    steel = [(120, 124, 132), (170, 176, 184), (214, 220, 228)]
    handle = [(70, 44, 24), (110, 72, 40)]
    if face == "front":
        # a hanging saw (left) and hammer (right) on pegs
        rgb[4, 4] = dark[0]
        for y in range(5, 13):
            rgb[y, 3] = steel[2]
            rgb[y, 4] = steel[1]
            if y % 2:
                rgb[y, 5] = steel[0]                            # teeth
        rgb[4:6, 2:6] = handle[1]
        rgb[4, 11] = dark[0]
        for y in range(5, 13):
            rgb[y, 11] = handle[1]
            rgb[y, 12] = handle[0]
        rgb[5:8, 9:15] = steel[1]
        rgb[5, 9:15] = steel[2]
        rgb[7, 9:15] = steel[0]
    else:
        # crossed pickaxe and axe on the side
        for k in range(9):
            rgb[5 + k, 3 + k] = handle[1]
            rgb[5 + k, 12 - k] = handle[0]
        rgb[4, 2:6] = steel[2]
        rgb[5, 1:3] = steel[1]
        rgb[5, 5:7] = steel[1]                                  # pick head
        rgb[4:7, 11:14] = steel[1]
        rgb[4, 11:14] = steel[2]                                # axe head
        rgb[6, 13] = steel[0]
    return T(rgb, 0.55, rough=200)


# ------------------------------------------------------------------ redstone
RED_OFF = [(70, 8, 8), (104, 14, 12), (130, 22, 18)]
RED_ON = [(200, 20, 14), (255, 60, 40), (255, 150, 120)]
SLAB = (176, 174, 176)


def slab_top(name):
    r = rng_of(name + "_slab_q3")
    ramp = rp(SLAB, 7, 0.3)
    idx = np.full((N, N), 4) + (r.random((N, N)) < 0.08) - (r.random((N, N)) < 0.08)
    idx = bevel(idx, 0, 0, 15, 15, 2, -2)
    idx[2, 2:14] -= 1
    idx[2:14, 2] -= 1
    idx[13, 3:14] += 1
    idx[3:14, 13] += 1
    return paint(idx, ramp), ramp


def red_groove(rgb, ramp, cells, on):
    red = RED_ON if on else RED_OFF
    emis = np.zeros((N, N))
    for (y, x) in cells:
        rgb[y, x] = red[1]
        emis[y, x] = 200 if on else 0
    for (y, x) in cells:                                       # a shaded groove wall above/left
        for (dy, dx) in ((-1, 0), (0, -1)):
            yy_, xx_ = y + dy, x + dx
            if (yy_, xx_) not in cells and 0 <= yy_ < N and 0 <= xx_ < N:
                rgb[yy_, xx_] = ramp[1]
    if on:
        for (y, x) in cells[::3]:
            rgb[y, x] = red[2]
    return emis


def repeater(on):
    rgb, ramp = slab_top("repeater")
    cells = [(y, x) for y in range(3, 14) for x in (7, 8)]
    emis = red_groove(rgb, ramp, cells, on)
    for y in (5, 9):                                           # the two delay marks
        rgb[y, 5] = ramp[1]
        rgb[y, 10] = ramp[1]
    return T(rgb, 0.5, rough=120, emis=emis)


def comparator(on):
    rgb, ramp = slab_top("comparator")
    cells = [(y, x) for y in range(3, 12) for x in (7, 8)] + [(y, x) for y in (11, 12) for x in range(3, 13)]
    emis = red_groove(rgb, ramp, list(dict.fromkeys(cells)), on)
    # the sensing plate at the front
    rgb[3:5, 5:11] = ramp[5]
    rgb[3, 5:11] = ramp[6]
    return T(rgb, 0.5, rough=120, emis=emis)


def dust(name):
    """keep the game's dust shape; grey so the game can tint it: a bright core
    softening to the edges"""
    a = valpha(name) > 0
    rgb = np.zeros((N, N, 3))
    core = a & np.roll(a, 1, 0) & np.roll(a, -1, 0) & np.roll(a, 1, 1) & np.roll(a, -1, 1)
    rgb[a] = 205
    rgb[core] = 250
    return T(rgb, np.where(a, 0.3, 0), alpha=np.where(a, 255, 0).astype(np.uint8), rough=200)


def torch(on):
    a = valpha("redstone_torch_on") > 0
    rgb = np.zeros((N, N, 3))
    wood = [(84, 60, 34), (120, 88, 50), (150, 114, 66)]
    for y in range(N):
        for x in range(N):
            if not a[y, x]:
                continue
            if y >= 8:
                rgb[y, x] = wood[2] if x == 7 else wood[1]
                if y == 15:
                    rgb[y, x] = wood[0]
            else:
                rgb[y, x] = (RED_ON if on else RED_OFF)[1]
    emis = np.zeros((N, N))
    if on:
        rgb[5, 7:9] = RED_ON[2]
        rgb[6, 7:9] = (255, 230, 140)                          # hot white-yellow core
        rgb[6, 6] = rgb[6, 9] = RED_ON[1]
        rgb[7, 6:10] = RED_ON[0]
        emis[a & (yy < 8)] = 240
    else:
        rgb[5, 7] = RED_OFF[2]
    return T(rgb, np.where(a, 0.6, 0), alpha=np.where(a, 255, 0).astype(np.uint8), rough=180, emis=emis)


def lever():
    a = valpha("lever") > 0
    rgb = np.zeros((N, N, 3))
    wood = [(84, 60, 34), (130, 96, 56), (164, 126, 76)]
    knob = [(96, 96, 100), (140, 140, 146)]
    for y in range(N):
        for x in range(N):
            if a[y, x]:
                rgb[y, x] = wood[2] if x == 7 else wood[1]
    rgb[6:8, 7:9] = knob[1]                                    # a rounded grip at the top
    rgb[7, 8] = knob[0]
    rgb[15, 7:9] = wood[0]
    return T(rgb, np.where(a, 0.6, 0), alpha=np.where(a, 255, 0).astype(np.uint8), rough=190)


def redstone_block():
    ramp = rp((172, 27, 8), 7, 0.5)
    idx = np.full((N, N), 3)
    for (x0, y0) in ((0, 0), (8, 0), (0, 8), (8, 8)):          # four faceted crystals
        idx[y0:y0 + 8, x0:x0 + 8] = 3
        idx = bevel(idx, x0, y0, x0 + 7, y0 + 7, 2, -2)
        dd = np.abs(xx - (x0 + 3.5)) + np.abs(yy - (y0 + 3.5))
        facet = (dd < 2.5) & (xx >= x0) & (xx < x0 + 8) & (yy >= y0) & (yy < y0 + 8)
        idx[facet] = 5
        idx[facet & ((xx - x0) + (yy - y0) > 7)] = 4
    emis = np.where(idx >= 5, 140, 40)
    return T(paint(idx, ramp), 0.4 + 0.08 * idx, rough=90, emis=emis)


# machines: one stone ramp for all of them
def machine_stone(out, name):
    """our cobblestone as the base, a crisp bevelled frame round it"""
    base = out["cobblestone"].rgb.astype(float).copy() if "cobblestone" in out else np.full((N, N, 3), 120.0)
    ramp = rp((122, 122, 124), 7, 0.4)
    frame = (xx == 0) | (yy == 0) | (xx == 15) | (yy == 15)
    base[(xx == 0) | (yy == 0)] = ramp[6]
    base[(xx == 15) | (yy == 15)] = ramp[1]
    return base, ramp


def hole(rgb, ramp, cx, cy, rad, slot=False):
    dx, dy = xx + 0.5 - cx, yy + 0.5 - cy
    d = np.maximum(np.abs(dx) / 2.6, np.abs(dy)) if slot else np.hypot(dx, dy)
    ring = (d >= rad) & (d < rad + 1.0)
    inside = d < rad
    ul = (dx + dy) < 0
    rgb[ring & ul] = ramp[5]
    rgb[ring & ~ul] = ramp[2]
    rgb[inside] = (16, 16, 18)
    rgb[inside & ~ul & (d > rad - 1)] = (40, 40, 44)
    return rgb


def piston(out, face, sticky=False):
    r = rng_of("piston_" + face + "_q3")
    wood = oak()
    if face == "top":
        idx = plank_rows(np.full((N, N), 3), 0, 16, r, rows=4)
        idx = bevel(idx, 0, 0, 15, 15, 2, -2)
        rgb = paint(idx, wood)
        iron = [(110, 112, 118), (170, 172, 180), (214, 216, 224)]
        for (x0, y0) in ((0, 0), (13, 0), (0, 13), (13, 13)):   # iron corner plates
            rgb[y0:y0 + 3, x0:x0 + 3] = iron[1]
            rgb[y0, x0:x0 + 3] = iron[2]
            rgb[y0 + 1, x0 + 1] = iron[0]
        if sticky:
            sl = [(70, 130, 50), (110, 176, 70), (160, 214, 110), (220, 250, 190)]
            dx, dy, d = wrap_circle(8, 8, 5)
            m = (d < 5.5)
            rel = (dx + dy) / 8
            k = np.where(rel < -0.3, 2, np.where(rel < 0.3, 1, 0))
            rgb[m] = np.array(sl, float)[k][m]
            rgb[5, 5:7] = sl[3]                                   # glossy highlight
            rgb[6, 5] = sl[3]
        return T(rgb, 0.55, rough=160 if not sticky else 60)
    base, ramp = machine_stone(out, "piston_" + face)
    if face == "side":
        idx = plank_rows(np.full((N, N), 3), 0, 4, r, rows=1)
        top = paint(idx, wood)
        base[0:4] = top[0:4]
        base[0, :] = wood[6]
        base[4, :] = (40, 30, 20)                                 # shadow under the head
        base[5:, 7:9] = base[5:, 7:9] * 0.8                       # the rod's groove
        return T(base, 0.55, rough=200)
    if face == "inner":
        base[5:11, 5:11] = ramp[1]
        base[5, 5:11] = ramp[0]
        base[5:11, 5] = ramp[0]
        base[10, 6:11] = ramp[4]
        base[6:10, 10] = ramp[4]
        base[7:9, 7:9] = (20, 20, 22)                             # the rod hole
        return T(base, 0.5, rough=200)
    # bottom
    base = hole(base, ramp, 8, 8, 1.5)
    return T(base, 0.5, rough=200)


def observer(out, face, lit=False):
    ramp = rp((70, 68, 70), 7, 0.46)
    idx = np.full((N, N), 3)
    idx = bevel(idx, 0, 0, 15, 15, 2, -2)
    emis = np.zeros((N, N))
    if face == "front":
        idx[2:7, 2:14] = 5                                        # a pale stone brow
        idx[2, 2:14] = 6
        idx[6, 2:14] = 2
        rgb = paint(idx, ramp)
        for x0 in (3, 9):                                         # the two eyes
            rgb[8:11, x0:x0 + 4] = (20, 20, 22)
            rgb[8, x0:x0 + 4] = ramp[1]
            rgb[9, x0 + 1] = (220, 220, 226)
        rgb[13, 6:10] = ramp[1]                                   # mouth line
        return T(rgb, 0.5, rough=180)
    if face == "side":
        for y in (4, 8, 12):                                      # grills
            idx[y, 2:14] = 1
            idx[y + 1, 2:14] = 4
        return T(paint(idx, ramp), 0.5, rough=180)
    if face == "top":
        idx[2:14, 2:14] = 3
        rgb = paint(idx, ramp)
        pale = np.array((196, 196, 202), float)
        for k in range(5):                                        # an arrow pointing the way it watches
            rgb[3 + k, 7 - k:9 + k] = pale
            rgb[4 + k, 7 - k:9 + k] = pale
            rgb[4 + k, 9 + k] = ramp[1]
        rgb[8:13, 6:10] = pale
        rgb[8:13, 10] = ramp[1]
        rgb[13, 6:11] = ramp[1]
        return T(rgb, 0.5, rough=180)
    # back: a redstone lamp dot on a line
    rgb = paint(idx, ramp)
    rgb[3:13, 7:9] = ramp[1]
    red = RED_ON if lit else RED_OFF
    rgb[6:10, 6:10] = red[0]
    rgb[7:9, 7:9] = red[1]
    rgb[7, 7] = red[2]
    if lit:
        emis[6:10, 6:10] = 220
    return T(rgb, 0.5, rough=180, emis=emis)


def dispenser_front(out, kind, vertical):
    base, ramp = machine_stone(out, kind)
    if vertical:
        base = hole(base, ramp, 8, 8, 3.0, slot=(kind == "dropper"))
    elif kind == "dispenser":
        base = hole(base, ramp, 8, 8.5, 2.6)
        base[3, 5:11] = ramp[6]                                    # a lit brow above the mouth
    else:
        base = hole(base, ramp, 8, 8.5, 1.4, slot=True)
        base[3, 4:12] = ramp[6]
    return T(base, 0.5, rough=200)


# ------------------------------------------------------------------ trial chambers: tuff
def tr():
    return rp("tuff", 7, 0.42)


def tuff_bricks():
    r = rng_of("tuff_bricks_q3")
    idx = np.full((N, N), 3)
    mortar = np.zeros((N, N), bool)
    for row, (y0, h) in enumerate(((0, 8), (8, 8))):
        off = 0 if row == 0 else 4
        mortar[(y0 + h - 1) % N, :] = True
        for x0 in range(off, off + 16, 8):
            mortar[y0:y0 + h, (x0 + 7) % N] = True
            for x in range(7):
                cx = (x0 + x) % N
                idx[y0, cx] += 2
                idx[y0 + h - 2, cx] -= 1
            for y in range(y0, y0 + h - 1):
                idx[y, x0 % N] += 1
            idx[y0 + int(r.integers(2, 5)), (x0 + int(r.integers(1, 6))) % N] -= 1
    idx[mortar] = 0
    return T(paint(idx, tr()), np.where(mortar, 0.2, 0.6), rough=200)


def key_band(idx, y0, tone_dark=1, tone_lit=5):
    """a carved meander band, 3 rows tall"""
    idx[y0, 1:15] = tone_lit
    idx[y0 + 2, 1:15] = tone_dark
    for x in range(1, 15):
        if x % 4 in (1, 2):
            idx[y0 + 1, x] = tone_dark
    return idx


def chiseled_tuff(top):
    idx = np.full((N, N), 3)
    idx = bevel(idx, 0, 0, 15, 15, 2, -2)
    if top:
        # a carved square spiral
        for k, (a, b) in enumerate(((2, 13), (4, 11), (6, 9))):
            idx[a, a:b + 1] = 1
            idx[a:b + 1, a] = 1
            idx[b, a:b + 1] = 5
            idx[a:b + 1, b] = 5
        idx[7:9, 7:9] = 5
    else:
        idx = key_band(idx, 1)
        idx = key_band(idx, 12)
        idx[5:11, 2:14] = 4
        idx[5, 2:14] = 5
        idx[10, 2:14] = 2
    return T(paint(idx, tr()), 0.4 + 0.08 * idx, rough=200)


def chiseled_tuff_bricks(top):
    idx = np.full((N, N), 3)
    idx = bevel(idx, 0, 0, 15, 15, 2, -2)
    if top:
        idx = bevel(idx, 3, 3, 12, 12, -1, 2)                   # a sunk square
        idx[6:10, 6:10] = 5
        idx[6, 6:10] = 6
    else:
        idx = key_band(idx, 1)
        idx = key_band(idx, 12)
        for x0 in (2, 8):                                      # two bricks in the middle band
            idx[5:11, x0:x0 + 6] = 4
            idx = bevel(idx, x0, 5, x0 + 5, 10, 1, -1)
    return T(paint(idx, tr()), 0.4 + 0.08 * idx, rough=200)


def polished_tuff():
    r = rng_of("polished_tuff_q3")
    idx = np.full((N, N), 4) + (r.random((N, N)) < 0.06) - (r.random((N, N)) < 0.06)
    idx = bevel(idx, 0, 0, 15, 15, 2, -2)
    idx = bevel(idx, 2, 2, 13, 13, -1, 1)
    return T(paint(idx, tr()), 0.4 + 0.08 * idx, rough=150)


# ------------------------------------------------------------------ trial chambers: copper
STAGES = {"": "copper_block", "exposed_": "exposed_copper", "weathered_": "weathered_copper", "oxidized_": "oxidized_copper"}


def patina(r, rgb, stage):
    """green-blue patina creeping in from the edges on the middle stages"""
    if stage not in ("exposed_", "weathered_"):
        return rgb
    col = np.array(vbase("oxidized_copper"), float)
    g = fbm(r, ((4, 1.0), (8, 0.5)))
    edge = np.minimum(np.minimum(xx, 15 - xx), np.minimum(yy, 15 - yy))
    amount = 0.25 if stage == "exposed_" else 0.55
    m = (g + (3 - np.minimum(edge, 3)) * 0.1) > (1 - amount)
    rgb[m] = rgb[m] * 0.45 + col * 0.55
    return rgb


def copper_plate(stage, kind):
    r = rng_of(stage + kind + "_q3")
    ramp = rp(STAGES[stage], 7, 0.42)
    idx = np.full((N, N), 3)
    if kind == "block":
        idx = bevel(idx, 0, 0, 15, 15, 2, -2)
        sheen = np.abs((xx + yy) - 12) < 3                     # a soft broad sheen across the plate
        idx[sheen & (xx > 0) & (yy > 0) & (xx < 15) & (yy < 15)] += 1
        for (x, y) in ((2, 2), (13, 2), (2, 13), (13, 13)):
            idx[y, x] = 6                                        # rivets
            idx[min(15, y + 1), min(15, x + 1)] = 1
    elif kind == "cut":
        for (x0, y0) in ((0, 0), (8, 0), (0, 8), (8, 8)):
            idx = bevel(idx, x0, y0, x0 + 7, y0 + 7, 2, -2)
            idx[y0 + 2:y0 + 6, x0 + 2] += 1
    elif kind == "chiseled":
        idx = bevel(idx, 0, 0, 15, 15, 2, -2)
        idx = bevel(idx, 2, 2, 13, 13, -1, 2)
        dd = np.abs(xx - 7.5) + np.abs(yy - 7.5)
        idx[(dd > 3) & (dd < 4.2) & ((xx + yy) < 15)] = 1     # carved diamond
        idx[(dd > 3) & (dd < 4.2) & ((xx + yy) >= 15)] = 5
        idx[dd < 1.6] = 5
    elif kind == "grate":
        a = valpha(stage + "copper_grate") > 0
        idx = bevel(idx, 0, 0, 15, 15, 2, -2)
        holes = ~a
        # every hole gets a shaded upper-left edge and a lit lower-right one
        idx[a & np.roll(holes, 1, 0)] -= 1
        idx[a & np.roll(holes, 1, 1)] -= 1
        idx[a & np.roll(holes, -1, 0)] += 1
        idx[a & np.roll(holes, -1, 1)] += 1
        rgb = paint(idx, ramp)
        rgb = patina(r, rgb, stage)
        return T(rgb, np.where(a, 0.6, 0), alpha=np.where(a, 255, 0).astype(np.uint8), rough=90, metal=200)
    rgb = paint(idx, ramp)
    rgb = patina(r, rgb, stage)
    return T(rgb, 0.4 + 0.08 * idx, rough=90, metal=200)


def heavy_core():
    a = valpha("heavy_core") > 0
    ramp = rp((70, 74, 84), 7, 0.5)
    idx = np.full((N, N), 3)
    # the map holds two 8x8 faces above and one 8x8 below: bevel each square
    for (x0, y0) in ((0, 0), (8, 0), (0, 8)):
        idx = bevel(idx, x0, y0, x0 + 7, y0 + 7, 2, -2)
        idx[y0 + 3:y0 + 5, x0 + 3:x0 + 5] = 1                    # a dark bolt hole
        idx[y0 + 3, x0 + 3] = 0
    return T(paint(idx, ramp), np.where(a, 0.6, 0), alpha=np.where(a, 255, 0).astype(np.uint8), rough=80, metal=220)


# ------------------------------------------------------------------ build
def build(out, flip, variations):
    before = set(out)
    _build(out)
    for k in set(out) - before:                                # never add textures the game does not have
        if k not in STATS:
            del out[k]


def _build(out):
    from .blocks_fixes7 import target_side
    for nm in ("quartz_block_side", "quartz_block_top", "quartz_block_bottom"):
        out[nm] = quartz_panel(nm)
    out["quartz_bricks"] = quartz_bricks()
    out["quartz_block_lines"] = quartz_pillar()
    out["quartz_block_lines_top"] = quartz_pillar_top()
    out["quartz_block_chiseled"] = quartz_chiseled(False)
    out["quartz_block_chiseled_top"] = quartz_chiseled(True)
    out["end_stone"] = end_stone()
    out["moss_block"] = moss("moss_block", vbase("moss_block"))
    out["pale_moss_block"] = moss("pale_moss_block", vbase("pale_moss_block"))
    for face in ("top", "front", "side"):
        out["crafting_table_" + face] = crafting_table(face)
    out["repeater_off"], out["repeater_on"] = repeater(False), repeater(True)
    out["comparator_off"], out["comparator_on"] = comparator(False), comparator(True)
    for nm in ("redstone_dust_line", "redstone_dust_cross"):
        out[nm] = dust(nm)
    out["redstone_torch_on"], out["redstone_torch_off"] = torch(True), torch(False)
    out["lever"] = lever()
    out["redstone_block"] = redstone_block()
    out["target_top"] = target_side()
    out["piston_top_normal"] = piston(out, "top")
    out["piston_top_sticky"] = piston(out, "top", sticky=True)
    for face in ("side", "bottom", "inner"):
        out["piston_" + face] = piston(out, face)
    out["observer_front"] = observer(out, "front")
    out["observer_side"] = observer(out, "side")
    out["observer_top"] = observer(out, "top")
    out["observer_back"] = observer(out, "back")
    out["observer_back_lit"] = observer(out, "back", lit=True)
    for kind in ("dispenser", "dropper"):
        out[f"{kind}_front_horizontal"] = dispenser_front(out, kind, False)
        out[f"{kind}_front_vertical"] = dispenser_front(out, kind, True)
    # trial chambers
    out["tuff_bricks"] = tuff_bricks()
    out["chiseled_tuff"] = chiseled_tuff(False)
    out["chiseled_tuff_top"] = chiseled_tuff(True)
    out["chiseled_tuff_bricks"] = chiseled_tuff_bricks(False)
    out["chiseled_tuff_bricks_top"] = chiseled_tuff_bricks(True)
    out["polished_tuff"] = polished_tuff()
    for stage, block in STAGES.items():
        out[block] = copper_plate(stage, "block")
        out[stage + "cut_copper"] = copper_plate(stage, "cut")
        out[stage + "chiseled_copper"] = copper_plate(stage, "chiseled")
        out[stage + "copper_grate"] = copper_plate(stage, "grate")
    out["heavy_core"] = heavy_core()
