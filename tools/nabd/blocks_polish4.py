"""Fourth polish pass, drawn by hand in the house style: the trial spawner
(every face and state), the tuff family of the trial chambers, mud and clay,
the redstone repeater, comparator and dust, the observer, and the plain quartz
faces.

House style: bright, clean shapes, light from the upper left (lit top/left rim,
shaded bottom/right rim), calm surfaces with a little grain - never noisy.
Our own drawing; the game gives colours, sizes and, for the spawner cage, the
see-through map."""
import numpy as np

from .blocks_refresh6 import vanilla_alpha
from .core import N, STATS, Tex, fbm, make_ramp, rng_of, shift, vbase

yy, xx = np.mgrid[0:N, 0:N]


def ramp(base, n=6, contrast=0.4, **kw):
    return np.array(make_ramp(base, n, contrast, **kw), float)


def T(rgb, h=0.5, alpha=None, rough=180, metal=0, emis=None, bump=1.0):
    rgb = np.clip(np.asarray(rgb, float), 0, 255).astype(np.uint8)
    hgt = np.full((N, N), h) if np.isscalar(h) else np.clip(h, 0, 1)
    t = Tex(rgb, hgt, alpha=alpha, rough=rough, metal=metal, bump=bump)
    if emis is not None:
        t.emis = emis
    return t


def bevel(idx, x0=0, y0=0, x1=15, y1=15, lit=1, dark=-1):
    idx[y0, x0:x1 + 1] += lit
    idx[y0:y1 + 1, x0] += lit
    idx[y1, x0:x1 + 1] += dark
    idx[y0:y1 + 1, x1] += dark
    return idx


def disc(cx, cy, r):
    return np.hypot(xx - cx, yy - cy) <= r


# ------------------------------------------------------------------ quartz (smooth)
def quartz_smooth(name):
    """Polished white quartz: one calm panel, a soft light falling from the upper
    left, a crisp lit rim and a gentle shaded rim, a faint inner line - no veins,
    no cracks."""
    rp = ramp(vbase(name), 6, 0.26, sat=1.0, warm=0.0)
    idx = np.full((N, N), 3)
    idx[(xx + yy) < 9] = 4                                      # the light, upper-left
    idx[(xx + yy) > 23] = 2                                     # the far corner a shade down
    bevel(idx, 0, 0, 15, 15, 1, -1)
    idx[1, 1:15] = np.maximum(idx[1, 1:15], 4)
    inner = ((xx == 2) | (yy == 2)) & (xx >= 2) & (yy >= 2) & (xx <= 13) & (yy <= 13)
    inner2 = ((xx == 13) | (yy == 13)) & (xx >= 2) & (yy >= 2) & (xx <= 13) & (yy <= 13)
    idx[inner] -= 1                                             # a faint sunk line: shaded top-left...
    idx[inner2] += 1                                            # ...and lit bottom-right
    return T(rp[np.clip(idx, 0, 5)], 0.5 + 0.05 * idx, rough=60)


# ------------------------------------------------------------------ redstone
STONE = (200, 200, 198)
RED_OFF = [(70, 8, 8), (100, 14, 12), (128, 24, 20)]
RED_ON = [(180, 20, 16), (236, 44, 32), (255, 110, 80), (255, 190, 160)]


def slab_base(seed):
    """The smooth stone slab the repeater and comparator are built on."""
    r = rng_of(seed)
    rp = ramp(STONE, 6, 0.3, sat=1.0, warm=0.0)
    idx = np.full((N, N), 3) + (r.random((N, N)) > 0.9).astype(int) - (r.random((N, N)) < 0.08).astype(int)
    bevel(idx, 0, 0, 15, 15, 2, -2)
    bevel(idx, 1, 1, 14, 14, 1, -1)
    return rp, idx


def groove(rgb, cells, on):
    """A carved channel holding redstone: a dark rim, and in it the dust - dull
    when off, bright and sparkling when on."""
    cells = set(cells)
    for (x, y) in cells:
        rgb[y, x] = (RED_ON[1] if on else RED_OFF[1])
    for (x, y) in cells:
        if (x - 1, y) not in cells or (x, y - 1) not in cells:
            rgb[y, x] = RED_ON[2] if on else RED_OFF[2]        # lit edge of the dust
        if (x + 1, y) not in cells or (x, y + 1) not in cells:
            rgb[y, x] = RED_ON[0] if on else RED_OFF[0]
    if on:
        for k, (x, y) in enumerate(sorted(cells)):
            if k % 4 == 1:
                rgb[y, x] = RED_ON[3]                           # glints
    return rgb


def socket(rgb, rp, cx, cy):
    """A round stone pad where a torch stands: a raised ring, lit on its upper-left
    and shaded on its lower-right; the channel runs on underneath it."""
    for y in range(N):
        for x in range(N):
            d = np.hypot(x - cx, y - cy)
            if 1.2 < d <= 2.3:
                rgb[y, x] = rp[5] if (x - cx) + (y - cy) < 0 else rp[1]


def repeater(on):
    rp, idx = slab_base("repeater4")
    rgb = rp[np.clip(idx, 0, 5)]
    socket(rgb, rp, 7.5, 4.5)
    socket(rgb, rp, 7.5, 10.5)
    for y in range(2, 14):                                       # channel walls: shaded left, lit right
        rgb[y, 6] = rp[1]
        rgb[y, 9] = rp[5]
    rgb[1, 6:10] = rp[1]
    rgb[14, 6:10] = rp[5]
    groove(rgb, [(x, y) for x in (7, 8) for y in range(2, 14)], on)
    for (x, y) in ((7, 0), (8, 0), (6, 1), (9, 1)):               # a little arrow at the front
        rgb[y, x] = rp[5]
    t = T(rgb, np.where((xx >= 6) & (xx <= 9) & (yy >= 2) & (yy <= 13), 0.3, 0.6), rough=150)
    t.emis = np.where((xx >= 7) & (xx <= 8) & (yy >= 2) & (yy <= 13), 200, 0) if on else 0
    return t


def comparator(on):
    rp, idx = slab_base("comparator4")
    # an engraved triangle plate in the middle, pointing to the front
    tri = (yy >= 5) & (yy <= 10) & (np.abs(xx - 7.5) <= (yy - 4) * 0.8)
    idx[tri] += 1
    idx[tri & ((yy == 10) | (np.abs(xx - 7.5) > (yy - 4) * 0.8 - 1))] -= 1
    rgb = rp[np.clip(idx, 0, 5)]
    cells = [(x, y) for x in (7, 8) for y in range(3, 12)] + [(x, y) for x in range(4, 12) for y in (11, 12)]
    socket(rgb, rp, 7.5, 3.0)
    socket(rgb, rp, 3.5, 11.5)
    socket(rgb, rp, 11.5, 11.5)
    groove(rgb, cells, on)
    lit = np.zeros((N, N), bool)
    for (x, y) in cells:
        lit[y, x] = True
    t = T(rgb, np.where(lit, 0.3, 0.6), rough=150)
    t.emis = np.where(lit, 200, 0) if on else 0
    return t


def dust_line(name):
    """Redstone dust as a trail of grains: a dense middle, looser grains towards the
    edges, gently wavy, in greys (the game tints it red by its power)."""
    r = rng_of(name + "4")
    a = vanilla_alpha(name)
    horizontal = a[:, :].sum(1).max() > a.sum(0).max()          # follow the game's direction
    rgb = np.zeros((N, N, 3))
    al = np.zeros((N, N), np.uint8)
    for i in range(N):
        c = 7.5 + 0.9 * np.sin(2 * np.pi * i / N * 2 + 0.6)
        for off in (-2, -1, 0, 1, 2):
            j = int(round(c + off))
            keep = 1.0 if abs(off) <= 0 else (0.75 if abs(off) == 1 else 0.25)
            if r.random() < keep:
                v = 255 if abs(off) == 0 and r.random() < 0.6 else (225 if abs(off) <= 1 else 190)
                y, x = (j, i) if horizontal else (i, j)
                rgb[y % N, x % N] = v
                al[y % N, x % N] = 255
    return T(rgb, np.where(al > 0, 0.55, 0), alpha=al, rough=200, bump=0.5)


def dust_cross(name):
    r = rng_of(name + "4")
    rgb = np.zeros((N, N, 3))
    al = np.zeros((N, N), np.uint8)

    def grain(x, y, v):
        if 0 <= x < N and 0 <= y < N:
            rgb[y, x] = v
            al[y, x] = 255
    for y in range(N):                                          # the central heap
        for x in range(N):
            d = np.hypot(x - 7.5, y - 7.5)
            if d < 2.6 or (d < 3.4 and r.random() < 0.5):
                grain(x, y, 255 if d < 1.6 else 225)
    for i in range(N):                                          # four arms of looser grains
        for off in (-1, 0, 1):
            k = 0.85 if off == 0 else 0.35
            if r.random() < k:
                grain(i, 7 + off + (1 if off == 0 and i % 2 else 0), 230 if off == 0 else 195)
            if r.random() < k:
                grain(7 + off + (1 if off == 0 and i % 2 else 0), i, 230 if off == 0 else 195)
    return T(rgb, np.where(al > 0, 0.55, 0), alpha=al, rough=200, bump=0.5)


# ------------------------------------------------------------------ observer (small touches)
def observer_touch(t, face):
    """Keep our observer, add a crisp bevel; on the face, deeper eye sockets with
    a glint, a nose ridge and a slotted mouth."""
    rgb = t.rgb.astype(float)
    lum = rgb.mean(-1)
    lo = rgb.reshape(-1, 3)[lum.reshape(-1).argmin()]
    hi = np.minimum(rgb.reshape(-1, 3).max(0) + 10, 255)
    rgb[0, :] = np.minimum(rgb[0, :] * 1.18, 255)
    rgb[:, 0] = np.minimum(rgb[:, 0] * 1.18, 255)
    rgb[15, :] = rgb[15, :] * 0.8
    rgb[:, 15] = rgb[:, 15] * 0.8
    if face == "front":
        eyes = lum < lum.mean() * 0.55
        ys, xs = np.nonzero(eyes[3:12, 2:14])
        for (y, x) in zip(ys + 3, xs + 2):
            if y > 0 and not eyes[y - 1, x]:
                rgb[y - 1, x] = lo * 1.2                        # a brow shadow over each eye
        for y in range(N):
            for x in range(N):
                if eyes[y, x] and not eyes[y - 1, x] and not eyes[y, x - 1]:
                    rgb[y, x] = (230, 240, 255)                 # glint in the eye
        rgb[9, 7:9] = hi * 0.8                                  # nose ridge
        rgb[10, 7:9] = lo * 1.3
        for x in range(5, 11, 2):                               # mouth slots
            rgb[12, x] = lo
    t.rgb = np.clip(rgb, 0, 255).astype(np.uint8)
    return t


# ------------------------------------------------------------------ mud and clay
def clods(name, base, contrast, wet=False, seed=""):
    """Soft rounded clods packed together, each lit on its upper-left and darker
    underneath; wet mud adds a few glossy highlights, clay a fine sprinkle."""
    r = rng_of(name + seed + "4")
    rp = ramp(base, 6, contrast, sat=1.0, warm=0.0)
    pts = r.random((9, 2)) * N
    dx = xx[..., None] + 0.5 - pts[:, 0]
    dy = yy[..., None] + 0.5 - pts[:, 1]
    dx = (dx + 8) % 16 - 8
    dy = (dy + 8) % 16 - 8
    d = np.hypot(dx, dy)
    ids = d.argmin(-1)
    ds = np.sort(d, -1)
    edge = ds[..., 1] - ds[..., 0]
    vy = np.take_along_axis(dy, ids[..., None], -1)[..., 0]
    vx = np.take_along_axis(dx, ids[..., None], -1)[..., 0]
    idx = np.full((N, N), 3) + ((vx + vy) < -1.5).astype(int) - ((vx + vy) > 2).astype(int)
    idx[edge < 0.6] = 1                                         # the soft joins between clods
    idx += (r.random((N, N)) > 0.92).astype(int) - (r.random((N, N)) < 0.06).astype(int)
    rgb = rp[np.clip(idx, 0, 5)]
    if wet:
        for k in range(len(pts)):
            hx, hy = int(pts[k][0] - 1) % N, int(pts[k][1] - 1) % N
            if edge[hy, hx] > 1.0 and r.random() < 0.6:
                rgb[hy, hx] = np.minimum(rp[5] + 30, 255)       # a glossy wet glint
    return T(rgb, 0.3 + 0.1 * np.clip(idx, 0, 5), rough=90 if wet else 200)


# ------------------------------------------------------------------ tuff family
TUFF = (104, 110, 104)


def tuff_ramp(name, contrast=0.38):
    return ramp(shift(vbase(name), ds=0.04), 6, contrast, sat=1.0, warm=0.0)


def tuff_natural():
    """Tuff: volcanic ash stone, grey-green with small pale pumice flecks and a
    few darker pebbles, soft layering."""
    r = rng_of("tuff4")
    rp = tuff_ramp("tuff", 0.36)
    g = fbm(r, ((2, 1.0), (4, 0.6), (8, 0.3)), sx=2, sy=1)
    idx = np.full((N, N), 3) + (g > 0.62).astype(int) - (g < 0.34).astype(int)
    for _ in range(10):                                         # pumice flecks
        x, y = int(r.integers(N)), int(r.integers(N))
        idx[y, x] = 5
        idx[(y + 1) % N, x] = max(idx[(y + 1) % N, x], 4)
    for _ in range(5):                                          # dark pebbles
        x, y = int(r.integers(N)), int(r.integers(N))
        idx[y, x] = 1
        idx[y, (x + 1) % N] = 1
        idx[(y - 1) % N, x] = 4
    return T(rp[np.clip(idx, 0, 5)], 0.35 + 0.08 * idx, rough=210)


def tuff_bricks():
    r = rng_of("tuff_bricks4")
    rp = tuff_ramp("tuff_bricks", 0.42)
    idx = np.full((N, N), 3)
    rows = [(0, 7), (8, 15)]
    for k, (y0, y1) in enumerate(rows):
        joints = [0, 8] if k == 0 else [4, 12]
        for j, x0 in enumerate(joints):
            x1 = (x0 + 7)
            tone = 3 + int(r.choice([-1, 0, 0, 1]))
            for y in range(y0, y1 + 1):
                for x in range(x0, x1 + 1):
                    xi = x % N
                    t = tone
                    if y == y0 or x == x0:
                        t += 1
                    if y == y1 - 1 or x == x1 - 1:
                        t -= 1
                    idx[y, xi] = t
            for y in range(y0, y1 + 1):
                idx[y, (x0 + 7) % N] = 0                         # vertical joint
        idx[y1, :] = 0                                           # horizontal joint
    idx += ((r.random((N, N)) > 0.92) & (idx > 0)).astype(int) - ((r.random((N, N)) < 0.06) & (idx > 1)).astype(int)
    return T(rp[np.clip(idx, 0, 5)], np.where(idx == 0, 0.1, 0.6), rough=200)


def meander(idx, y0, h, tone_hi=5, tone_lo=1):
    """A carved key pattern band (our own motif): stepped hooks along the band."""
    for x in range(N):
        idx[y0, x] = tone_hi
        idx[y0 + h - 1, x] = tone_lo
    for x0 in range(0, N, 4):
        for y in range(y0 + 1, y0 + h - 1):
            idx[y, x0] = tone_lo
        idx[y0 + 1, (x0 + 1) % N] = tone_lo
        idx[y0 + 1, (x0 + 2) % N] = tone_lo
        idx[y0 + 2, (x0 + 2) % N] = tone_hi
    return idx


def chiseled_tuff(name, top):
    r = rng_of(name + "4")
    rp = tuff_ramp(name, 0.44)
    idx = np.full((N, N), 3) + (r.random((N, N)) > 0.93).astype(int) - (r.random((N, N)) < 0.06).astype(int)
    bevel(idx, 0, 0, 15, 15, 1, -2)
    if top:
        d = np.maximum(np.abs(xx - 7.5), np.abs(yy - 7.5))
        idx[(d > 4) & (d < 5)] = 1
        idx[(d > 3) & (d <= 4) & ((xx + yy) < 15)] = 5
        idx[(d > 1) & (d < 2)] = 1
        idx[d <= 1] = 5
    else:
        meander(idx, 2, 4)
        meander(idx, 10, 4)
        idx[7:9, 2:14] = 4                                       # a polished strip between the bands
        idx[8, 2:14] = 2
    return T(rp[np.clip(idx, 0, 5)], 0.3 + 0.1 * np.clip(idx, 0, 5), rough=190)


def chiseled_tuff_bricks(name, top):
    r = rng_of(name + "4")
    rp = tuff_ramp(name, 0.44)
    idx = np.full((N, N), 3) + (r.random((N, N)) > 0.93).astype(int) - (r.random((N, N)) < 0.06).astype(int)
    bevel(idx, 0, 0, 15, 15, 1, -2)
    if top:
        d = np.maximum(np.abs(xx - 7.5), np.abs(yy - 7.5))
        idx[(d > 5) & (d < 6)] = 1
        idx[(d > 2) & (d < 3)] = 5
        idx[d <= 1] = 1
    else:
        idx[0:3, :] = 4                                          # a carved lintel brick on top
        idx[3, :] = 0
        meander(idx, 4, 4)
        idx[8, :] = 0
        idx[9:16, 7] = 0                                         # two plain bricks below
        bevel(idx, 0, 9, 6, 15, 1, -1)
        bevel(idx, 8, 9, 15, 15, 1, -1)
    return T(rp[np.clip(idx, 0, 5)], 0.3 + 0.1 * np.clip(idx, 0, 5), rough=190)


def polished_tuff():
    rp = tuff_ramp("polished_tuff", 0.3)
    idx = np.full((N, N), 3)
    idx[(xx + yy) < 10] = 4
    bevel(idx, 0, 0, 15, 15, 1, -1)
    bevel(idx, 2, 2, 13, 13, -1, 1)
    return T(rp[np.clip(idx, 0, 5)], 0.5 + 0.05 * idx, rough=120)


# ------------------------------------------------------------------ trial spawner
def spawner(face, state, ominous):
    """A steel cage with tuff corner caps.  Sides: bars and rails with the dark
    space inside; when active a glow rises from the middle.  Top: square steps
    going down to a mouth that glows when active and opens wide to eject a reward."""
    steel = [(22, 32, 44), (36, 52, 68), (54, 76, 96), (80, 108, 130), (120, 150, 170)]
    cap = [(86, 92, 84), (116, 122, 110), (150, 156, 140)]
    glow = ([(120, 40, 10), (220, 100, 20), (255, 170, 60), (255, 236, 170)] if not ominous else
            [(20, 50, 120), (40, 120, 220), (110, 190, 255), (220, 245, 255)])
    active = state in ("active", "ejecting")
    rgb = np.zeros((N, N, 3)) + steel[1]
    emis = np.zeros((N, N))
    if face in ("side", "bottom"):
        inside = np.array((10, 14, 22), float)
        rgb[:] = inside
        if active and face == "side":
            d = np.hypot(xx - 7.5, yy - 8.5)
            k = np.clip((1 - d / 7) * 4, 0, 3.99).astype(int)
            g = np.array(glow, float)[k]
            m = d < 7
            rgb[m] = g[m]
            emis[m] = (60 + 50 * k)[m]
        bars = (xx % 5 == 0) | (yy % 5 == 0) | (xx == 15) | (yy == 15)
        rgb[bars] = steel[2]
        rgb[bars & ((xx % 5 == 0) | (xx == 15)) & (yy % 2 == 0)] = steel[3]   # lit studs along the bars
        rgb[(yy == 0) | (xx == 0)] = steel[3]
        rgb[(yy == 15) | (xx == 15)] = steel[1]
        emis[bars] = 0
    else:                                                       # top
        d = np.maximum(np.abs(xx - 7.5), np.abs(yy - 7.5))
        step = np.clip(d.astype(int), 0, 7)
        tone = np.array([0, 0, 1, 1, 2, 2, 3, 3])[step]
        rgb[:] = np.array(steel, float)[tone]
        tl = (xx + yy) < 15
        ring = (d % 2) > 1.4
        rgb[ring & tl] = np.minimum(rgb[ring & tl] + 22, 255)  # lit edges of the steps
        hole = d < (4.5 if state in ("ejecting", "open") else 2.0)
        if active or state == "ejecting":
            hd = np.clip(1 - d / (4.5 if state == "ejecting" else 2.0), 0, 0.999)
            g = np.array(glow, float)[(hd * 4).astype(int)]
            rgb[hole] = g[hole]
            emis[hole] = 220
        else:
            rgb[hole] = (8, 10, 16)
    corners = ((xx < 2) | (xx > 13)) & ((yy < 2) | (yy > 13))
    rgb[corners] = cap[1]
    rgb[corners & ((xx == 0) | (yy == 0))] = cap[2]
    if active:
        for (x, y) in ((0, 0), (15, 0), (0, 15), (15, 15)):
            rgb[y, x] = glow[2]
            emis[y, x] = 230
    return rgb, emis


def build(out, flip, variations):
    for nm in ("quartz_block_side", "quartz_block_top", "quartz_block_bottom"):
        if nm in STATS:
            out[nm] = quartz_smooth(nm)
    out["repeater_off"], out["repeater_on"] = repeater(False), repeater(True)
    out["comparator_off"], out["comparator_on"] = comparator(False), comparator(True)
    if "redstone_dust_line" in STATS:
        out["redstone_dust_line"] = dust_line("redstone_dust_line")
    if "redstone_dust_cross" in STATS:
        out["redstone_dust_cross"] = dust_cross("redstone_dust_cross")
    for face in ("front", "side", "top", "back"):
        nm = "observer_" + face
        if nm in out:
            out[nm] = observer_touch(out[nm], face)
    out["mud"] = clods("mud", shift(vbase("mud"), dv=0.03), 0.42, wet=True)
    out["clay"] = clods("clay", vbase("clay"), 0.26)
    out["tuff"] = tuff_natural()
    out["tuff_bricks"] = tuff_bricks()
    out["chiseled_tuff"] = chiseled_tuff("chiseled_tuff", False)
    out["chiseled_tuff_top"] = chiseled_tuff("chiseled_tuff_top", True)
    out["chiseled_tuff_bricks"] = chiseled_tuff_bricks("chiseled_tuff_bricks", False)
    out["chiseled_tuff_bricks_top"] = chiseled_tuff_bricks("chiseled_tuff_bricks_top", True)
    out["polished_tuff"] = polished_tuff()
    names = {"trial_spawner_side": ("side", "inactive"), "trial_spawner_side_inactive": ("side", "inactive"),
             "trial_spawner_side_active": ("side", "active"), "trial_spawner_top": ("top", "inactive"),
             "trial_spawner_top_inactive": ("top", "inactive"), "trial_spawner_top_active": ("top", "active"),
             "trial_spawner_top_ejecting_reward": ("top", "ejecting"), "trial_spawner_top_open": ("top", "open"),
             "trial_spawner_bottom": ("bottom", "inactive")}
    for base_nm, (face, state) in names.items():
        for om in (False, True):
            nm = base_nm + ("_ominous" if om else "")
            if nm not in STATS:
                continue
            rgb, emis = spawner(face, state, om)
            alpha = vanilla_alpha(nm) if face in ("side", "bottom") else None
            out[nm] = T(rgb, 0.6, alpha=alpha, rough=120, metal=160, emis=emis)
