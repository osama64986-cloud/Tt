"""Polish pass over blocks that were still flat or plain next to the rest of the
pack: the deepslate building family, the quartz family, polished and smooth
stones, end stone and end bricks, bone block, mud, powder snow, pale moss,
mushroom insides and stems, the metal blocks and fittings (netherite, iron,
cauldron, hopper, anvil), furnace top, the dirt path and the trial spawner.

House style: bright, clean readable shapes, light from the upper left, a lit
rim on the top/left edge and a shaded one on the bottom/right, a little
material grain inside.  Our own drawing; the game supplies colours, sizes and,
for model textures, the transparency map."""
import numpy as np

from .blocks_refresh6 import vanilla_alpha
from .core import N, STATS, Tex, fbm, make_ramp, rng_of, shift, vbase

yy, xx = np.mgrid[0:N, 0:N]


def R(name_or_col, n=6, contrast=0.4, **kw):
    base = vbase(name_or_col) if isinstance(name_or_col, str) else name_or_col
    return np.array(make_ramp(base, n, contrast, **kw), float)


def T(rgb, h, alpha=None, rough=180, metal=0, emis=None, bump=1.0):
    h = np.full((N, N), float(h)) if np.isscalar(h) else np.asarray(h, float)
    t = Tex(np.clip(rgb, 0, 255).astype(np.uint8), np.clip(h, 0, 1), alpha=alpha, rough=rough, metal=metal, bump=bump)
    if emis is not None:
        t.emis = emis
    return t


def grain(r, amount=0.18, sx=1, sy=1):
    g = fbm(r, ((4, 1.0), (8, 0.6), (16, 0.3)), sx=sx, sy=sy)
    w = r.random((N, N))
    return (g > 0.68).astype(int) - (g < 0.3).astype(int) + (w > 1 - amount / 2).astype(int) - (w < amount / 2).astype(int)


def bevel_idx(idx, x0, y0, x1, y1, lit=2, dark=-1, mid=None):
    """rim of a rectangle [x0..x1]x[y0..y1]: top/left lit, bottom/right shaded"""
    idx[y0, x0:x1 + 1] += lit
    idx[y0:y1 + 1, x0] += lit
    idx[y1, x0:x1 + 1] += dark
    idx[y0:y1 + 1, x1] += dark
    return idx


# ------------------------------------------------------------------ panels (polished / smooth)
def panel(name, base=None, *, speck=None, contrast=0.36, inner=True, amount=0.12, veins=0, n=6):
    """A polished face: a bevelled frame, a second soft inner bevel, a calm
    surface with a little grain, optional mineral specks or marble veins."""
    r = rng_of(name + "_polish")
    ramp = R(base if base is not None else name, n, contrast)
    mid = n // 2
    idx = np.full((N, N), mid) + (grain(r, amount) * (r.random((N, N)) < 0.22))   # a calm, polished surface
    bevel_idx(idx, 0, 0, 15, 15, lit=2, dark=-2)
    if inner:
        bevel_idx(idx, 2, 2, 13, 13, lit=-1, dark=1)            # a sunk inner line: shaded top-left, lit bottom-right
    for _ in range(veins):                                      # soft marble veins
        x, y = int(r.integers(3, 13)), int(r.integers(3, 13))
        d = (1, 1) if r.random() < 0.5 else (1, -1)
        for k in range(int(r.integers(4, 8))):
            if 2 < x < 13 and 2 < y < 13:
                idx[y, x] -= 1
            x += d[0]
            y += d[1] if r.random() < 0.6 else 0
    rgb = ramp[np.clip(idx, 0, n - 1)]
    if speck is not None:
        for col, count in speck:
            for _ in range(max(2, count // 2)):
                x, y = int(r.integers(3, 13)), int(r.integers(3, 13))
                rgb[y, x] = rgb[y, x] * 0.4 + np.array(col, float) * 0.6
    return T(rgb, 0.5 + 0.06 * (idx - mid), rough=120)


# ------------------------------------------------------------------ bricks and tiles
def bricks(name, base, *, rows=4, width=8, mortar_dv=-0.18, cracked=0, contrast=0.42, mortar=None):
    r = rng_of(name + "_bricks")
    ramp = R(base, 6, contrast)
    h = N // rows
    idx = np.full((N, N), 3)
    g = grain(r, 0.16)
    hgt = np.full((N, N), 0.6)
    mortar_m = np.zeros((N, N), bool)
    for row in range(rows):
        y0 = row * h
        off = (width // 2) * (row % 2)
        mortar_m[y0 + h - 1, :] = True
        for x in range(off, N + off, width):
            mortar_m[y0:y0 + h, (x - 1) % N] = True
            tone = int(r.choice([-1, 0, 0, 1]))
            for y in range(y0, y0 + h - 1):
                for k in range(width - 1):
                    cx = (x + k) % N
                    t = 3 + tone + g[y, cx] * (r.random() < 0.6)
                    if y == y0 or k == 0:
                        t += 1
                    if y == y0 + h - 2 or k == width - 2:
                        t -= 1
                    idx[y, cx] = t
    rgb = ramp[np.clip(idx, 0, 5)]
    mc = np.array(mortar if mortar is not None else shift(base if isinstance(base, tuple) else vbase(base), dv=mortar_dv), float)
    rgb[mortar_m] = mc
    hgt[mortar_m] = 0.1
    for _ in range(cracked):                                    # cracks: a dark zig-zag with a lit lower lip
        x, y = int(r.integers(1, 15)), int(r.integers(1, 15))
        dx = int(r.choice([-1, 1]))
        for _ in range(int(r.integers(4, 8))):
            rgb[y % N, x % N] = mc * 0.8
            rgb[(y + 1) % N, x % N] = ramp[4]
            hgt[y % N, x % N] = 0.05
            if r.random() < 0.6:
                x += dx
            else:
                y += 1
    return T(rgb, hgt, rough=200)


def tiles(name, base, *, size=4, cracked=0, contrast=0.42):
    r = rng_of(name + "_tiles")
    ramp = R(base, 6, contrast)
    idx = np.full((N, N), 3)
    hgt = np.full((N, N), 0.6)
    gap = np.zeros((N, N), bool)
    for ty in range(0, N, size):
        for tx in range(0, N, size):
            tone = int(r.choice([-1, 0, 0, 1]))
            idx[ty:ty + size - 1, tx:tx + size - 1] = 3 + tone
            idx[ty, tx:tx + size - 1] += 1
            idx[ty:ty + size - 1, tx] += 1
            idx[ty + size - 2, tx + 1:tx + size - 1] -= 1
            idx[ty + 1:ty + size - 1, tx + size - 2] -= 1
            gap[ty + size - 1, tx:tx + size] = True
            gap[ty:ty + size, tx + size - 1] = True
    rgb = ramp[np.clip(idx, 0, 5)]
    rgb[gap] = np.array(shift(vbase(base) if isinstance(base, str) else base, dv=-0.1), float)
    hgt[gap] = 0.1
    for _ in range(cracked):
        x, y = int(r.integers(0, N)), int(r.integers(0, N))
        for _ in range(int(r.integers(4, 7))):
            rgb[y % N, x % N] = rgb[y % N, x % N] * 0.55
            hgt[y % N, x % N] = 0.05
            x += int(r.choice([-1, 0, 1]))
            y += 1
    return T(rgb, hgt, rough=190)


def chiseled(name, base, contrast=0.42):
    """A carved face: a frame, then nested square rings stepping inwards."""
    ramp = R(base, 6, contrast)
    d = np.maximum(np.abs(xx - 7.5), np.abs(yy - 7.5))
    ri = d.astype(int)
    idx = np.where(ri % 2 == 0, 3, 2)
    tl = ((yy < 7.5) & (np.abs(yy - 7.5) >= np.abs(xx - 7.5))) | ((xx < 7.5) & (np.abs(xx - 7.5) > np.abs(yy - 7.5)))
    idx = np.where((ri % 2 == 1) & tl, idx - 1, idx)            # each groove shaded on its upper/left wall
    idx = np.where((ri % 2 == 0) & tl, idx + 1, idx)
    idx = np.where(ri >= 7, np.where(tl, 5, 1), idx)
    idx[(d < 1)] = 4
    return T(ramp[np.clip(idx, 0, 5)], 0.4 + 0.08 * idx, rough=180)


# ------------------------------------------------------------------ quartz
def quartz_face(name, kind):
    ramp = R(name, 6, 0.22)
    r = rng_of(name + "_q")
    idx = np.full((N, N), 3) + ((r.random((N, N)) > 0.93).astype(int))
    if kind == "flat":
        bevel_idx(idx, 0, 0, 15, 15, lit=2, dark=-2)
        for _ in range(2):                                      # faint veins in the stone
            x, y = int(r.integers(2, 12)), int(r.integers(2, 12))
            for k in range(6):
                if 0 < x < 15 and 0 < y < 15:
                    idx[y, x] = 2
                x += 1
                y += 1 if k % 2 else 0
    elif kind == "lines":                                       # pillar: fluted columns
        for x in range(N):
            idx[:, x] = [4, 3, 3, 2][x % 4]
        bevel_idx(idx, 0, 0, 15, 15, lit=1, dark=-2)
    elif kind == "lines_top":                                   # pillar end: rings
        d = np.hypot(xx - 7.5, yy - 7.5)
        idx = np.where(d.astype(int) % 3 == 0, 2, 3) + (xx + yy < 15)
        bevel_idx(idx, 0, 0, 15, 15, lit=1, dark=-2)
    elif kind == "chiseled":
        return chiseled(name, vbase(name), 0.24)
    return T(ramp[np.clip(idx, 0, 5)], 0.5 + 0.05 * idx, rough=90)


# ------------------------------------------------------------------ natural materials
def end_stone(name):
    r = rng_of(name + "_end")
    ramp = R(name, 6, 0.32)
    idx = np.full((N, N), 3) + grain(r, 0.2) * (r.random((N, N)) < 0.6)
    hgt = np.full((N, N), 0.6)
    for _ in range(7):                                          # little craters: dark upper-left wall, lit lower-right rim
        cx, cy, rad = r.uniform(0, N), r.uniform(0, N), r.uniform(0.9, 1.8)
        dx = (xx + 0.5 - cx + N / 2) % N - N / 2
        dy = (yy + 0.5 - cy + N / 2) % N - N / 2
        d = np.hypot(dx, dy)
        pit = d < rad
        rim = (d >= rad) & (d < rad + 1)
        idx[pit] = 1
        idx[pit & ((dx + dy) > 0)] = 2
        idx[rim & ((dx + dy) > 0)] = 5
        hgt[pit] = 0.2
    return T(ramp[np.clip(idx, 0, 5)], hgt, rough=200)


def bone_side(name):
    ramp = R(name, 6, 0.3)
    r = rng_of(name)
    idx = np.full((N, N), 3)
    for x in range(N):                                          # long bony ridges with grooves between them
        idx[:, x] = [4, 3, 3, 2, 1][x % 5] if x % 5 != 4 else 1
    idx = idx + ((r.random((N, N)) > 0.92) & (idx > 1))
    for y in (0, 15):
        idx[y, :] = 5 if y == 0 else 1
    return T(ramp[np.clip(idx, 0, 5)], 0.4 + 0.1 * idx, rough=170)


def bone_top(name):
    ramp = R(name, 6, 0.36)
    d = np.maximum(np.abs(xx - 7.5), np.abs(yy - 7.5))
    idx = np.where(d > 6.5, 4, 3)
    idx = np.where((d > 5.5) & (d <= 6.5), 2, idx)
    for (cx, cy) in ((5, 5), (10, 5), (5, 10), (10, 10), (7.5, 7.5)):    # marrow holes
        dd = np.hypot(xx - cx, yy - cy)
        idx = np.where(dd < 1.3, 1, idx)
        idx = np.where((dd >= 1.3) & (dd < 2.0) & ((xx - cx) + (yy - cy) > 0), 5, idx)
    bevel_idx(idx, 0, 0, 15, 15, lit=1, dark=-2)
    return T(ramp[np.clip(idx, 0, 5)], 0.5, rough=170)


def mud(name):
    r = rng_of(name + "_mud")
    ramp = R(name, 6, 0.42)
    m = fbm(r, ((2, 1.0), (4, 0.6), (8, 0.3)))
    idx = 2 + (m > 0.5) + (m > 0.72) - (m < 0.25)
    hgt = 0.3 + 0.4 * m
    wet = (m > 0.78)                                            # glossy wet spots catching light
    idx[wet] = 4
    for _ in range(5):
        x, y = int(r.integers(0, N)), int(r.integers(0, N))
        idx[y, x] = 5
    return T(ramp[np.clip(idx, 0, 5)], hgt, rough=np.where(wet, 40, 160).astype(float))


def powder_snow(name):
    r = rng_of(name + "_ps")
    ramp = np.array([(214, 228, 238), (226, 236, 244), (236, 243, 248), (244, 248, 252), (250, 253, 255), (255, 255, 255)], float)
    m = fbm(r, ((2, 1.0), (4, 0.6)))
    idx = 3 + (m > 0.6) - (m < 0.32) - (m < 0.15)
    for _ in range(10):                                         # sparkles
        x, y = int(r.integers(0, N)), int(r.integers(0, N))
        idx[y, x] = 5
    return T(ramp[np.clip(idx, 0, 5)], 0.3 + 0.4 * m, rough=230)


def moss(name):
    r = rng_of(name + "_moss")
    ramp = R(name, 6, 0.44)
    idx = np.full((N, N), 2)
    for _ in range(26):                                         # soft tufts, lit on their upper-left
        cx, cy = int(r.integers(0, N)), int(r.integers(0, N))
        for (ox, oy, k) in ((0, 0, 3), (1, 0, 2), (0, 1, 2), (-1, 0, 3), (0, -1, 4), (1, 1, 1)):
            idx[(cy + oy) % N, (cx + ox) % N] = max(idx[(cy + oy) % N, (cx + ox) % N], k)
    return T(ramp[np.clip(idx, 0, 5)], 0.3 + 0.1 * idx, rough=230, )


def mushroom_inside(name):
    r = rng_of(name + "_mi")
    ramp = R(name, 6, 0.3)
    idx = np.full((N, N), 3) + grain(r, 0.2) * (r.random((N, N)) < 0.5)
    for _ in range(14):                                         # spongy pores
        x, y = int(r.integers(0, N)), int(r.integers(0, N))
        idx[y, x] = 1
        idx[(y + 1) % N, x] = 4
    return T(ramp[np.clip(idx, 0, 5)], 0.5, rough=210)


def mushroom_stem(name):
    r = rng_of(name + "_ms")
    ramp = R(name, 6, 0.28)
    g = fbm(r, ((2, 1.0), (16, 0.6)), sx=1, sy=6)
    idx = 3 + (g > 0.62) - (g < 0.3)
    for x in range(0, N, 4):
        idx[::2, x] -= 1                                        # soft, broken vertical fibres
    return T(ramp[np.clip(idx, 0, 5)], 0.5, rough=210)


def path_top(name):
    r = rng_of(name + "_path")
    ramp = R(name, 6, 0.36)
    m = fbm(r, ((4, 1.0), (8, 0.5)))
    idx = 3 + (m > 0.65) - (m < 0.3)
    for _ in range(9):                                          # pressed pebbles
        x, y = int(r.integers(0, N)), int(r.integers(0, N))
        idx[y, x] = 5
        idx[y, (x + 1) % N] = 4
        idx[(y + 1) % N, x] = 1
    return T(ramp[np.clip(idx, 0, 5)], 0.4 + 0.2 * m, rough=220)


# ------------------------------------------------------------------ metal
def metal_plates(name, base, *, plates=2, rivets=True, contrast=0.42, tint=None, alpha=None):
    ramp = R(base, 6, contrast)
    r = rng_of(name + "_metal")
    idx = np.full((N, N), 3)
    size = N // plates
    for py in range(plates):
        for px in range(plates):
            x0, y0 = px * size, py * size
            bevel_idx(idx, x0, y0, x0 + size - 1, y0 + size - 1, lit=1, dark=-2)
            idx[y0 + 2:y0 + size - 2, x0 + 2:x0 + size - 2] += int(r.choice([0, 0, 1]))
            if rivets:
                for (rx, ry) in ((x0 + 1, y0 + 1), (x0 + size - 2, y0 + 1), (x0 + 1, y0 + size - 2), (x0 + size - 2, y0 + size - 2)):
                    idx[ry, rx] = 5
    for y in range(N):                                          # a soft sheen streak
        x = (y + 3) % N
        if 0 < x < 15 and idx[y, x] < 5:
            idx[y, x] += 1
    rgb = ramp[np.clip(idx, 0, 5)]
    if tint is not None:
        rgb = rgb * 0.85 + np.array(tint, float) * 0.15
    return T(rgb, 0.4 + 0.08 * idx, alpha=alpha, rough=70, metal=200)


def cast_iron(name, base, alpha=None, rim=True):
    """Cauldron / hopper / anvil: dark cast iron with a lit top rim, a shaded
    foot, faint hammer marks."""
    ramp = R(base, 6, 0.48)
    r = rng_of(name + "_cast")
    idx = np.full((N, N), 3) + grain(r, 0.2) * (r.random((N, N)) < 0.15)
    if rim:
        bevel_idx(idx, 0, 0, 15, 15, lit=2, dark=-2)
    for _ in range(6):
        x, y = int(r.integers(2, 14)), int(r.integers(2, 14))
        idx[y, x] = 1
        idx[y, x + 1] = 4
    return T(ramp[np.clip(idx, 0, 5)], 0.5, alpha=alpha, rough=110, metal=150)


# ------------------------------------------------------------------ trial spawner
def trial_spawner(name, face, state, ominous):
    """A steel cage like the vault: stone corners, dark bars, and inside it a
    glow (orange, or blue when ominous) while active."""
    stone = [(86, 90, 80), (112, 116, 104), (140, 144, 130)]
    steel = [(22, 32, 44), (36, 54, 70), (56, 82, 100), (88, 118, 136)]
    glow = [(220, 110, 30), (255, 170, 60), (255, 222, 150)] if not ominous else [(30, 120, 200), (70, 180, 240), (170, 230, 255)]
    rgb = np.array(steel[0], float) * np.ones((N, N, 3))
    emis = np.zeros((N, N))
    frame = (xx < 2) | (yy < 2) | (xx > 13) | (yy > 13)
    rgb[frame] = steel[2]
    rgb[(xx == 0) | (yy == 0)] = steel[3]
    rgb[(xx == 15) | (yy == 15)] = steel[1]
    for (x0, y0) in ((0, 0), (14, 0), (0, 14), (14, 14)):         # stone corner blocks
        rgb[y0:y0 + 2, x0:x0 + 2] = stone[1]
        rgb[y0, x0] = stone[2]
    bars = ~frame & ((xx % 4 == 1) | (yy % 4 == 1))
    rgb[bars] = steel[2]
    rgb[bars & ((xx % 4 == 1) & (yy % 4 == 1))] = steel[3]
    inside = ~frame & ~bars
    lit = state in ("active", "ejecting_reward")
    if face == "top" and state in ("ejecting_reward", "open"):
        d = np.maximum(np.abs(xx - 7.5), np.abs(yy - 7.5))
        mouth = d < 5
        rgb[mouth] = (10, 10, 16)
        if state == "ejecting_reward":
            rgb[mouth & (d < 2)] = glow[2]
            emis[mouth & (d < 2)] = 230
    elif lit:
        d = np.hypot(xx - 7.5, yy - 7.5)
        k = np.clip((3 - d / 2.4).astype(int), 0, 2)
        rgb[inside] = np.array(glow, float)[k][inside]
        emis[inside] = (140 + 40 * k)[inside]
    else:
        rgb[inside] = steel[0]
    alpha = vanilla_alpha(name)
    return T(rgb, np.where(frame | bars, 0.8, 0.3), alpha=alpha, rough=100, metal=np.where(frame | bars, 180, 0), emis=emis)


def build(out, flip, variations):
    # deepslate building family (the plain deepslate side/top stay as approved)
    ds = "deepslate/deepslate"
    out["deepslate/polished_deepslate"] = panel("deepslate/polished_deepslate", shift(vbase(ds), dv=0.02), contrast=0.44)
    out["deepslate/deepslate_bricks"] = bricks("deepslate_bricks", vbase("deepslate/deepslate_bricks"), rows=4, width=8,
                                               mortar=(34, 34, 46))
    out["deepslate/cracked_deepslate_bricks"] = bricks("deepslate_bricks", vbase("deepslate/deepslate_bricks"), rows=4,
                                                       width=8, mortar=(34, 34, 46), cracked=4)
    out["deepslate/deepslate_tiles"] = tiles("deepslate_tiles", vbase("deepslate/deepslate_tiles"), size=4)
    out["deepslate/cracked_deepslate_tiles"] = tiles("deepslate_tiles", vbase("deepslate/deepslate_tiles"), size=4, cracked=4)
    out["deepslate/chiseled_deepslate"] = chiseled("chiseled_deepslate", vbase("deepslate/chiseled_deepslate"))
    # quartz
    for nm in ("quartz_block_side", "quartz_block_top", "quartz_block_bottom"):
        out[nm] = quartz_face(nm, "flat")
    out["quartz_block_lines"] = quartz_face("quartz_block_lines", "lines")
    out["quartz_block_lines_top"] = quartz_face("quartz_block_lines_top", "lines_top")
    out["quartz_block_chiseled"] = quartz_face("quartz_block_chiseled", "chiseled")
    out["quartz_block_chiseled_top"] = quartz_face("quartz_block_chiseled_top", "chiseled")
    # polished and smooth stones
    out["stone_andesite_smooth"] = panel("stone_andesite_smooth", speck=[((104, 106, 106), 6), ((170, 172, 170), 5)])
    out["stone_diorite_smooth"] = panel("stone_diorite_smooth", speck=[((120, 122, 122), 8)], contrast=0.26)
    out["stone_granite_smooth"] = panel("stone_granite_smooth", speck=[((120, 70, 56), 7), ((210, 160, 140), 6)])
    out["polished_blackstone"] = panel("polished_blackstone", contrast=0.48, veins=1)
    out["polished_tuff"] = panel("polished_tuff", contrast=0.38)
    if "polished_cinnabar" in STATS:
        out["polished_cinnabar"] = panel("polished_cinnabar", contrast=0.36, veins=1)
    if "polished_sulfur" in STATS:
        out["polished_sulfur"] = panel("polished_sulfur", contrast=0.32)
    out["stone_slab_top"] = panel("stone_slab_top", contrast=0.28, inner=True)
    side = panel("stone_slab_side", contrast=0.28, inner=False).rgb.astype(float)
    ramp = R("stone_slab_side", 6, 0.28)
    side[7, :] = ramp[1]                                         # the line between the two slabs
    side[8, :] = ramp[5]
    out["stone_slab_side"] = T(side, 0.5, rough=120)
    # natural materials
    out["end_stone"] = end_stone("end_stone")
    out["end_bricks"] = bricks("end_bricks", vbase("end_bricks"), rows=4, width=8, contrast=0.3, mortar_dv=-0.16)
    out["bone_block_side"] = bone_side("bone_block_side")
    out["bone_block_top"] = bone_top("bone_block_top")
    out["mud"] = mud("mud")
    out["powder_snow"] = powder_snow("powder_snow")
    out["pale_moss_block"] = moss("pale_moss_block")
    out["mushroom_block_inside"] = mushroom_inside("mushroom_block_inside")
    out["mushroom_block_skin_stem"] = mushroom_stem("mushroom_block_skin_stem")
    out["grass_path_top"] = path_top("grass_path_top")
    # metal
    out["netherite_block"] = metal_plates("netherite_block", vbase("netherite_block"), plates=2, tint=(70, 50, 80))
    out["iron_block"] = metal_plates("iron_block", vbase("iron_block"), plates=2, contrast=0.3)
    for nm in ("cauldron_side", "cauldron_inner", "cauldron_bottom", "cauldron_top", "hopper_inside", "hopper_outside",
               "hopper_top", "anvil_base"):
        if nm in STATS:
            out[nm] = cast_iron(nm, vbase(nm), alpha=vanilla_alpha(nm))
    out["furnace_top"] = panel("furnace_top", contrast=0.38, speck=[((92, 92, 92), 6)])
    # trial spawner, to match the redrawn vault
    for nm in [k for k in STATS if k.startswith("trial_spawner")]:
        parts = nm[len("trial_spawner_"):]
        ominous = parts.endswith("_ominous")
        parts = parts.replace("_ominous", "")
        face = "top" if parts.startswith("top") else ("side" if parts.startswith("side") else "bottom")
        state = parts[len(face) + 1:] if len(parts) > len(face) else "idle"
        out[nm] = trial_spawner(nm, face, state, ominous)
