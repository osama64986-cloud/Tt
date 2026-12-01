"""Second polish pass: the first one was too subtle to see.  Every texture here
is drawn so the improvement is obvious at a glance, in the house style: clean
readable shapes, light from the upper left (lit top/left rims, shaded
bottom/right rims), tidy dark joints, a little calm grain - never noise.

Deepslate tiles (and cracked), the whole quartz family, crafter (every face and
state), crafting table, and stronger versions of end stone, mud, pale moss,
mushroom inside, dirt path top, iron block, cauldron, hopper and anvil."""
import numpy as np

from .blocks_refresh6 import vanilla_alpha
from .core import N, STATS, Tex, fbm, make_ramp, rng_of, shift, vbase

yy, xx = np.mgrid[0:N, 0:N]


def ramp(base, n=7, contrast=0.45, **kw):
    base = vbase(base) if isinstance(base, str) else base
    return np.array(make_ramp(base, n, contrast, **kw), float)


def paint(idx, rp):
    return rp[np.clip(idx, 0, len(rp) - 1)]


def T(rgb, h=0.5, alpha=None, rough=180, metal=0, emis=None):
    rgb = np.clip(np.asarray(rgb, float), 0, 255).astype(np.uint8)
    h = np.full((N, N), h) if np.isscalar(h) else np.clip(h, 0, 1)
    t = Tex(rgb, h, alpha=alpha, rough=rough, metal=metal, bump=1.0)
    if emis is not None:
        t.emis = emis
    return t


def calm_grain(r, amt=0.1):
    w = r.random((N, N))
    return (w > 1 - amt).astype(int) - (w < amt).astype(int)


def bevel(idx, x0, y0, x1, y1, lit=2, dark=-2):
    idx[y0, x0:x1 + 1] += lit
    idx[y0:y1 + 1, x0] += lit
    idx[y1, x0 + 1:x1 + 1] += dark
    idx[y0 + 1:y1 + 1, x1] += dark
    return idx


# ------------------------------------------------------------------ deepslate tiles
def deepslate_tiles(cracked):
    """Rows of cut tiles four pixels tall, some square and some double-wide, laid
    with an offset like real tiling; each tile has its own tone, a lit top/left
    edge and a shaded bottom/right edge, in dark cool grout.  A few corners are
    chipped; the cracked version has clear cracks running across tiles."""
    r = rng_of("ds_tiles_p3")
    rp = ramp(shift(vbase("deepslate/deepslate_tiles"), dv=0.04), 8, 0.66, sat=1.0, warm=0.0)
    grout = np.array((20, 20, 28), float)
    idx = np.full((N, N), -9)
    for row in range(4):
        y0 = row * 4
        x = int(r.integers(0, 4)) + (2 if row % 2 else 0)
        start = x
        while x < start + N:
            w = int(r.choice([4, 4, 8]))
            w = min(w, start + N - x)
            tone = 4 + int(r.choice([-1, -1, 0, 0, 1]))
            for yy_ in range(y0, y0 + 3):
                for xx_ in range(x, x + w - 1):
                    t = tone
                    if yy_ == y0:
                        t += 2
                    elif yy_ == y0 + 2:
                        t -= 2
                    if xx_ == x:
                        t += 1
                    elif xx_ == x + w - 2:
                        t -= 1
                    idx[yy_, xx_ % N] = t
            if r.random() < 0.2:                               # a chipped corner
                idx[y0 + 2, (x + w - 2) % N] = -9
            x += w
    joint = idx < -1
    rgb = paint(np.clip(idx, 0, 7), rp)
    rgb[joint] = grout
    if cracked:
        for _ in range(4):
            x, y = int(r.integers(0, N)), int(r.integers(0, N))
            for _ in range(int(r.integers(4, 7))):
                if not joint[y % N, x % N]:
                    rgb[y % N, x % N] = grout + 8
                    if not joint[(y + 1) % N, x % N]:
                        rgb[(y + 1) % N, x % N] = rp[6]
                x += 1
                y += int(r.choice([0, 1]))
    return T(rgb, np.where(joint, 0.1, 0.4 + 0.07 * np.clip(idx, 0, 7)), rough=150)


# ------------------------------------------------------------------ quartz
CREAM = None


def qramp():
    return ramp((232, 224, 214), 7, 0.34, sat=1.0, warm=0.2)


def veins(r, rgb, count, rp):
    vein, lit = rp[2], rp[6]
    for _ in range(count):
        x, y = float(r.uniform(2, 13)), float(r.uniform(2, 13))
        dx = r.choice([-1, 1]) * r.uniform(0.4, 1.0)
        for _ in range(int(r.integers(5, 9))):
            xi, yi = int(round(x)) % N, int(round(y)) % N
            if 1 < xi < 14 and 1 < yi < 14:
                rgb[yi, xi] = vein * 0.45 + rgb[yi, xi] * 0.55
                if xi + 1 < 14:
                    rgb[yi, xi + 1] = lit
            x += dx
            y += 1


def quartz_panel(name, inset=True, nveins=2):
    r = rng_of(name + "_p2")
    rp = qramp()
    idx = np.full((N, N), 4) + calm_grain(r, 0.06)
    bevel(idx, 0, 0, 15, 15, 2, -3)
    if inset:
        bevel(idx, 2, 2, 13, 13, -2, 1)                       # a sunk line: shaded top-left, lit bottom-right
    rgb = paint(idx, rp)
    veins(r, rgb, nveins, rp)
    return T(rgb, 0.5 + 0.04 * (idx - 4), rough=70)


def quartz_bricks():
    r = rng_of("quartz_bricks_p2")
    rp = qramp()
    idx = np.full((N, N), 4) + calm_grain(r, 0.05)
    mortar = np.zeros((N, N), bool)
    for row in range(4):
        y0 = row * 4
        off = 0 if row % 2 == 0 else 4
        mortar[y0 + 3, :] = True
        for x0 in range(-8, N, 8):
            xa = x0 + off
            for x in (xa + 7,):
                if 0 <= x < N:
                    mortar[y0:y0 + 3, x] = True
            for x in range(max(0, xa), min(N, xa + 7)):
                idx[y0, x] += 2
                idx[y0 + 2, x] -= 2
            if 0 <= xa < N:
                idx[y0:y0 + 3, xa] += 1
    rgb = paint(idx, rp)
    rgb[mortar] = rp[1]
    return T(rgb, np.where(mortar, 0.2, 0.6), rough=80)


def quartz_pillar():
    rp = qramp()
    idx = np.full((N, N), 4)
    for x in range(N):
        k = x % 4
        idx[:, x] += {0: 2, 1: 1, 2: -1, 3: -2}[k]            # bold fluting, lit left side of each flute
    for y in (0, 1, 14, 15):                                   # capitals
        idx[y, :] = 5 if y in (0, 14) else 2
    idx[2, :] = 1
    idx[13, :] = 6
    idx[:, 0] += 1
    idx[:, 15] -= 2
    rgb = paint(idx, rp)
    return T(rgb, 0.45 + 0.05 * (idx - 4), rough=70)


def quartz_pillar_top():
    rp = qramp()
    d = np.maximum(np.abs(xx - 7.5), np.abs(yy - 7.5))
    ring = d.astype(int)
    idx = np.where(ring % 2 == 0, 5, 3)
    tl = (xx + yy) < 15
    idx = np.where(tl & (ring % 2 == 0), idx + 1, idx)
    idx[d < 1] = 2
    bevel(idx, 0, 0, 15, 15, 1, -2)
    return T(paint(idx, rp), 0.5, rough=70)


def quartz_chiseled(top):
    """A frame with a carved motif: a bold diamond whose cut walls catch light on
    the lower-right and fall into shadow on the upper-left, with bands top and
    bottom (side) or a ring round it (top)."""
    rp = qramp()
    idx = np.full((N, N), 4)
    bevel(idx, 0, 0, 15, 15, 2, -3)
    d = np.abs(xx - 7.5) + np.abs(yy - 7.5)
    carve = (d > 2.5) & (d < 5.5)
    idx[carve] = 2
    wall_dark = carve & (((xx + yy) < 15))
    idx[wall_dark & (d > 4.5)] = 1
    wall_lit = carve & ((xx + yy) > 15) & (d > 4.5)
    idx[wall_lit] = 6
    idx[d <= 1.5] = 6                                         # a raised gem in the middle
    idx[(d <= 1.5) & ((xx + yy) > 15)] = 3
    if top:
        ring = (np.maximum(np.abs(xx - 7.5), np.abs(yy - 7.5)) > 5.5) & (np.maximum(np.abs(xx - 7.5), np.abs(yy - 7.5)) < 6.5)
        idx[ring] = 2
    else:
        for y in (2, 13):
            idx[y, 2:14] = 2
            idx[y + (1 if y == 2 else -1), 2:14] = 6
    return T(paint(idx, rp), 0.5 + 0.05 * (idx - 4), rough=70)


# ------------------------------------------------------------------ crafter
def stone_rp():
    return ramp((130, 130, 128), 7, 0.45, sat=1.0, warm=0.0)


def wood_rp():
    return ramp(vbase("crafter_east"), 7, 0.45)


def planks(idx, x0, x1, y0, y1, r, vertical=False):
    for y in range(y0, y1):
        for x in range(x0, x1):
            k = (x - x0) if vertical else (y - y0)
            idx[y, x] = 3 + (1 if k % 4 == 0 else 0) - (1 if k % 4 == 3 else 0)
    g = fbm(r, ((2, 1.0), (16, 0.5)), sx=1 if vertical else 6, sy=6 if vertical else 1)
    idx[y0:y1, x0:x1] += ((g > 0.75).astype(int) - (g < 0.2).astype(int))[y0:y1, x0:x1]


def crafter(face, state):
    r = rng_of(f"crafter_{face}_p2")
    st, wd = stone_rp(), wood_rp()
    red = [np.array(c, float) for c in ((90, 16, 16), (170, 30, 30), (240, 70, 60), (255, 150, 120))]
    rgb = paint(np.full((N, N), 3) + calm_grain(r, 0.1), st)
    emis = np.zeros((N, N))
    frame = (xx < 2) | (yy < 2) | (xx > 13) | (yy > 13)
    sidx = np.full((N, N), 3) + calm_grain(r, 0.12)
    bevel(sidx, 0, 0, 15, 15, 2, -2)
    rgb[frame] = paint(sidx, st)[frame]
    lit = state in ("crafting", "triggered")
    if face == "top":
        inner = ~frame
        rgb[inner] = st[1]
        for cy in (3, 7, 11):
            for cx in (3, 7, 11):
                rgb[cy:cy + 2, cx:cx + 2] = st[0] * 0.6
                rgb[cy - 1, cx - 1:cx + 3] = st[2]
                rgb[cy - 1:cy + 3, cx - 1] = st[2]
                rgb[cy + 2, cx - 1:cx + 3] = st[4]
                rgb[cy - 1:cy + 3, cx + 2] = st[4]
                if lit:
                    rgb[cy:cy + 2, cx:cx + 2] = red[2] if state == "crafting" else red[3]
                    emis[cy:cy + 2, cx:cx + 2] = 200
        for (x, y) in ((0, 0), (15, 0), (0, 15), (15, 15)):
            rgb[y, x] = red[1]
    elif face == "bottom":
        idx = np.full((N, N), 3) + calm_grain(r, 0.12)
        bevel(idx, 0, 0, 15, 15, 2, -2)
        bevel(idx, 3, 3, 12, 12, -1, 1)
        rgb = paint(idx, st)
    else:
        idx = np.zeros((N, N), int)
        planks(idx, 2, 14, 2, 14, r, vertical=(face in ("east", "west")))
        rgb[~frame] = paint(idx, wd)[~frame]
        rgb[2, 2:14] = wd[6]
        rgb[2:14, 2] = wd[5]
        rgb[13, 2:14] = wd[1]
        if face == "north":                                   # the mouth that drops the item
            rgb[7:12, 4:12] = (20, 16, 14)
            rgb[7, 4:12] = st[1]
            rgb[11, 4:12] = st[5]
            rgb[6, 3:13] = st[4]
            if lit:
                rgb[8:11, 5:11] = (255, 170, 70) if state == "crafting" else (255, 210, 120)
                emis[8:11, 5:11] = 210
        else:                                                 # an iron bracket and a red lamp
            rgb[4:6, 4:12] = st[2]
            rgb[4, 4:12] = st[5]
            rgb[9:11, 4:12] = st[2]
            rgb[9, 4:12] = st[5]
            rgb[1, 7:9] = red[2] if lit else red[0]
            emis[1, 7:9] = 220 if lit else 0
    return T(rgb, np.where(frame, 0.8, 0.5), rough=170, emis=emis)


# ------------------------------------------------------------------ crafting table
def crafting_table(face):
    r = rng_of(f"ctable_{face}_p2")
    wd = ramp(vbase("crafting_table_front"), 7, 0.48)
    dark = ramp(vbase("crafting_table_top"), 7, 0.48)
    idx = np.zeros((N, N), int)
    if face == "top":
        planks(idx, 0, N, 0, N, r)
        rgb = paint(idx, wd)
        for k in (0, 5, 10, 15):                              # a 3x3 grid of oak frames
            rgb[k, :] = dark[2]
            rgb[:, k] = dark[2]
        for k in (1, 6, 11):
            rgb[k, :] = np.minimum(rgb[k, :] + 18, 255)
            rgb[:, k] = np.minimum(rgb[:, k] + 12, 255)
        for (x, y) in ((0, 0), (15, 0), (0, 15), (15, 15)):
            rgb[y, x] = dark[0]
        return T(rgb, 0.5, rough=200)
    planks(idx, 0, N, 3, N, r, vertical=True)
    rgb = paint(idx, wd)
    rgb[0:3, :] = dark[3]
    rgb[0, :] = dark[5]
    rgb[2, :] = dark[1]
    iron, handle = np.array((200, 200, 206), float), np.array((120, 80, 44), float)
    if face == "front":                                       # a saw and a hammer hanging on pegs
        for y in range(5, 12):
            rgb[y, 4] = iron
            rgb[y, 5] = iron * 0.8 if y % 2 else iron
        rgb[4, 3:6] = handle
        rgb[4:13, 11] = handle
        rgb[4, 9:14] = iron
        rgb[5, 9:14] = iron * 0.75
    else:                                                     # crossed tools on the side
        for k in range(8):
            rgb[5 + k, 4 + k] = handle
            rgb[5 + k, 11 - k] = handle
        rgb[4:6, 3:6] = iron
        rgb[4:6, 10:13] = iron
    rgb[3:, 0] = dark[2]
    rgb[3:, 15] = dark[1]
    return T(rgb, 0.5, rough=200)


# ------------------------------------------------------------------ stronger natural ones
def end_stone():
    r = rng_of("end_stone_p2")
    rp = ramp(vbase("end_stone"), 7, 0.62)
    idx = np.full((N, N), 4) + calm_grain(r, 0.12)
    for (cx, cy) in ((2, 2), (10, 3), (5, 9), (12, 11), (1, 13)):
        for oy in range(3):
            for ox in range(3):
                idx[(cy + oy) % N, (cx + ox) % N] = 2          # crater floor
        for k in range(3):
            idx[(cy - 1) % N, (cx + k) % N] = 1                # shaded upper wall
            idx[(cy + k) % N, (cx - 1) % N] = 1                # shaded left wall
            idx[(cy + 3) % N, (cx + k) % N] = 6                # lit lower lip
            idx[(cy + k) % N, (cx + 3) % N] = 5                # lit right lip
    return T(paint(idx, rp), 0.3 + 0.08 * idx, rough=210)


def mud():
    r = rng_of("mud_p2")
    rp = ramp(vbase("mud"), 7, 0.45)
    g = fbm(r, ((4, 1.0), (8, 0.5)))
    idx = 3 + (g > 0.62).astype(int) - (g < 0.3).astype(int) + calm_grain(r, 0.08)
    rgb = paint(idx, rp)
    for _ in range(4):                                        # wet glossy puddles
        cx, cy = int(r.integers(0, N)), int(r.integers(0, N))
        for (ox, oy) in ((0, 0), (1, 0), (2, 0), (3, 0), (0, 1), (1, 1), (2, 1), (3, 1), (1, -1), (2, -1)):
            rgb[(cy + oy) % N, (cx + ox) % N] = rp[0]          # a dark wet puddle
        for (ox, oy) in ((0, 2), (1, 2), (2, 2), (3, 2)):
            rgb[(cy + oy) % N, (cx + ox) % N] = rp[5]          # its lit far rim
        rgb[cy % N, (cx + 1) % N] = rp[4]                      # a soft shine on the water
    return T(rgb, 0.4, rough=90)


def pale_moss():
    r = rng_of("pale_moss_p2")
    rp = ramp(vbase("pale_moss_block"), 7, 0.48)
    idx = np.full((N, N), 2) + calm_grain(r, 0.1)
    for cy in range(0, N, 4):
        for cx in range(0, N, 4):
            x, y = (cx + int(r.integers(0, 3))) % N, (cy + int(r.integers(0, 3))) % N
            for (ox, oy, k) in ((0, 0, 5), (1, 0, 4), (-1, 1, 4), (0, 1, 3), (1, 1, 2), (0, 2, 1)):
                idx[(y + oy) % N, (x + ox) % N] = k             # a tuft: lit tips over a shaded base
    return T(paint(idx, rp), 0.3 + 0.08 * idx, rough=230)


def mushroom_inside():
    r = rng_of("mush_in_p2")
    rp = ramp(vbase("mushroom_block_inside"), 7, 0.4)
    idx = np.full((N, N), 4) + calm_grain(r, 0.08)
    for cy in range(1, N, 4):
        for cx in range(1, N, 4):
            x, y = (cx + int(r.integers(0, 2))) % N, (cy + int(r.integers(0, 2))) % N
            idx[y, x] = 1                                      # a pore
            idx[(y - 1) % N, x] = 2
            idx[(y + 1) % N, x] = 6                            # lit lower lip
            idx[y, (x + 1) % N] = 5
    return T(paint(idx, rp), 0.3 + 0.08 * idx, rough=220)


def path_top():
    r = rng_of("path_p2")
    rp = ramp(vbase("grass_path_top"), 7, 0.42)
    idx = np.full((N, N), 3) + calm_grain(r, 0.12)
    for _ in range(7):                                        # pressed pebbles, lit top-left
        x, y = int(r.integers(0, N)), int(r.integers(0, N))
        idx[y, x] = 6
        idx[y, (x + 1) % N] = 5
        idx[(y + 1) % N, x] = 4
        idx[(y + 1) % N, (x + 1) % N] = 1
    for y in (5, 11):                                         # two faint ruts
        for x in range(N):
            if r.random() < 0.7:
                idx[y, x] -= 1
    return T(paint(idx, rp), 0.3 + 0.08 * idx, rough=220)


def iron_block():
    rp = ramp(vbase("iron_block"), 7, 0.36, sat=1.0, warm=0.0)
    idx = np.full((N, N), 4)
    for (x0, y0) in ((0, 0), (8, 0), (0, 8), (8, 8)):
        bevel(idx, x0, y0, x0 + 7, y0 + 7, 2, -3)
        idx[y0 + 2, x0 + 2] = 6
        idx[y0 + 5, x0 + 5] = 6                                # rivets
        idx[y0 + 2, x0 + 5] = 6
        idx[y0 + 5, x0 + 2] = 6
        for k in range(3):                                     # a diagonal sheen across each plate
            idx[y0 + 1 + k, x0 + 4 - k] += 1
    return T(paint(idx, rp), 0.5 + 0.05 * (idx - 4), rough=60, metal=220)


def cast_iron(name):
    r = rng_of(name + "_p2")
    rp = ramp((70, 70, 76), 7, 0.55, sat=1.0, warm=0.0)
    idx = np.full((N, N), 3) + calm_grain(r, 0.12)
    bevel(idx, 0, 0, 15, 15, 3, -2)
    bevel(idx, 2, 2, 13, 13, 1, -1)
    for (x, y) in ((1, 1), (14, 1), (1, 14), (14, 14), (7, 1), (7, 14)):
        idx[y, x] = 6
    return T(paint(idx, rp), 0.5, alpha=vanilla_alpha(name), rough=140, metal=160)


def build(out, flip, variations):
    out["deepslate/deepslate_tiles"] = deepslate_tiles(False)
    out["deepslate/cracked_deepslate_tiles"] = deepslate_tiles(True)
    for nm, inset, nv in (("quartz_block_side", True, 2), ("quartz_block_top", True, 2), ("quartz_block_bottom", False, 1)):
        if nm in STATS:
            out[nm] = quartz_panel(nm, inset, nv)
    if "quartz_bricks" in STATS:
        out["quartz_bricks"] = quartz_bricks()
    out["quartz_block_lines"] = quartz_pillar()
    out["quartz_block_lines_top"] = quartz_pillar_top()
    out["quartz_block_chiseled"] = quartz_chiseled(False)
    out["quartz_block_chiseled_top"] = quartz_chiseled(True)
    for nm in [k for k in STATS if k.startswith("crafter_")]:
        parts = nm.split("_")
        face = parts[1]
        state = parts[2] if len(parts) > 2 else "off"
        out[nm] = crafter(face, state)
    for face, nm in (("top", "crafting_table_top"), ("front", "crafting_table_front"), ("side", "crafting_table_side")):
        out[nm] = crafting_table(face)
    out["end_stone"] = end_stone()
    out["mud"] = mud()
    out["pale_moss_block"] = pale_moss()
    out["mushroom_block_inside"] = mushroom_inside()
    out["grass_path_top"] = path_top()
    out["iron_block"] = iron_block()
    for nm in ("cauldron_side", "cauldron_inner", "cauldron_bottom", "cauldron_top", "hopper_inside", "hopper_outside",
               "hopper_top", "anvil_base"):
        if nm in STATS and nm in out:
            out[nm] = cast_iron(nm)
