"""Agent fix pass (c): the remaining weak blocks after passes a and b.  Each entry
here overrides earlier modules; blocks_grass still runs after this.

Most of the game's textures here are drawn with a handful of exact colours, so
each one keeps the game's own layout (and see-through map) and every game colour
is given one clean, slightly brighter tone of our palette.  Lonely specks are
tidied into their neighbours so the surfaces read calm.  A few blocks (mycelium
side, copper ores, noteblock, anvil) are drawn over our own base textures."""
import numpy as np

from .blocks_agent_a import SOUL, grains, kq
from .blocks_agent_b import G, GREYT, IRON, wood
from .blocks_polish6 import T
from .blocks_polish7 import C
from .blocks_refresh6 import vanilla_image
from .core import N, Tex, dashes, fbm, rng_of, stack_frames

yy, xx = np.mgrid[0:N, 0:N]
LUM = np.array([0.3, 0.59, 0.11])


# ------------------------------------------------------------------ helpers
def game_full(name):
    """the game's texture as floats (RGBA), the whole strip"""
    return np.array(vanilla_image(name)).astype(float)


def tidy_set(idx, can, rounds=1):
    """a pixel whose tone is in `can` and unlike all four neighbours follows them"""
    for _ in range(rounds):
        nb = np.stack([np.roll(idx, 1, 0), np.roll(idx, -1, 0), np.roll(idx, 1, 1), np.roll(idx, -1, 1)])
        lone = (nb != idx).all(0) & np.isin(idx, can)
        med = np.sort(nb, 0)[1]
        idx = np.where(lone, med, idx)
    return idx


def remap(name, src, dst, can=(), rounds=1, emis=None, rough=200, hgt=None, metal=0, sss=0, alpha_cut=0, post=None):
    """the game's layout, every game colour swapped for one of ours.
    src: game anchor colours; each pixel takes the nearest one.  dst: our tone for
    each anchor.  can: anchor indices that may be tidied away when lonely.
    Works per animation frame."""
    v = game_full(name)
    H, W = v.shape[:2]
    a = v[..., 3]
    src, dst = np.asarray(src, float), np.asarray(dst, float)
    d = ((v[..., None, :3] - src[None, None]) ** 2).sum(-1)
    idx = d.argmin(-1)
    frames = []
    for f in range(H // W):
        sl = slice(f * W, (f + 1) * W)
        fi = idx[sl]
        if can:
            fi = tidy_set(fi, list(can), rounds)
        if post is not None:
            fi = post(fi)
        fa = np.where(a[sl] > alpha_cut, 255, 0).astype(np.uint8)
        rgb = dst[fi]
        hh = np.where(fa > 0, 0.3 + 0.5 * (fi / max(1, len(src) - 1)), 0.0) if hgt is None else hgt(fi)
        t = Tex(np.clip(rgb, 0, 255).astype(np.uint8), np.clip(hh, 0, 1), alpha=fa, rough=rough, metal=metal, sss=sss)
        if emis is not None:
            t.emis = np.asarray(emis, float)[fi] * (fa > 0)
        frames.append(t)
    return frames[0] if len(frames) == 1 else stack_frames(frames)


def kremap(name, dst, can=(), rounds=1, rough=200, sss=0, metal=0):
    """for game textures with many colours: k-means them into len(dst) tones
    (dark to light) and paint each with our tone"""
    dst = np.asarray(dst, float)
    idx, _ = kq(name, len(dst))
    if can:
        idx = tidy_set(idx, list(can), rounds)
    a = np.where(game_full(name)[:N, :, 3] > 0, 255, 0).astype(np.uint8)
    return T(dst[idx], np.where(a > 0, 0.3 + 0.1 * idx, 0), alpha=a, rough=rough, sss=sss, metal=metal)


def lonely_free(mask):
    nb = np.roll(mask, 1, 0) | np.roll(mask, -1, 0) | np.roll(mask, 1, 1) | np.roll(mask, -1, 1)
    return mask & nb


# ------------------------------------------------------------------ 1. sculk
# the game's sculk colours (dark ground, teal ground, soul spots)
SK_SRC = C((13, 18, 23), (17, 27, 33), (11, 33, 42), (5, 42, 50), (6, 46, 55), (3, 65, 80), (7, 72, 87),
           (25, 70, 72), (5, 98, 93), (0, 146, 149), (41, 223, 235), (110, 117, 123))
SK_DST = C((12, 30, 42), (17, 40, 54), (16, 48, 62), (16, 60, 76), (16, 60, 76), (20, 86, 104), (24, 96, 114),
           (20, 86, 104), (30, 138, 150), (60, 200, 212), (150, 246, 248), (150, 168, 176))
SK_EMIS = [0, 0, 0, 0, 0, 0, 0, 0, 60, 150, 255, 0]
# extra anchors for the sensor / catalyst / shrieker: amethyst, bone, slate
SK_SRC = np.vstack([SK_SRC, C((84, 100, 155), (58, 45, 92), (76, 61, 113), (100, 71, 158), (118, 86, 178), (122, 91, 181),
                              (141, 106, 204), (179, 142, 243), (207, 160, 243), (254, 203, 230), (255, 253, 213),
                              (64, 87, 108), (129, 153, 136), (162, 175, 134), (187, 195, 155), (209, 214, 182))])
SK_DST = np.vstack([SK_DST, C((90, 104, 170), (70, 50, 120), (90, 64, 146), (112, 78, 184), (134, 96, 206), (134, 96, 206),
                              (156, 116, 226), (186, 146, 246), (214, 176, 250), (255, 214, 236), (255, 252, 220),
                              (70, 96, 120), (146, 170, 150), (184, 196, 150), (208, 216, 172), (230, 234, 204))])
SK_DST[11] = (132, 142, 150)
SK_EMIS = SK_EMIS + [0, 0, 0, 0, 0, 0, 40, 80, 120, 160, 160, 0, 0, 0, 0, 0]


def sculk(name, can=(0, 1, 2, 3, 4)):
    return remap(name, SK_SRC, SK_DST, can=can, rounds=1, emis=SK_EMIS, rough=110, sss=40)


TENDRIL_SRC = C((6, 38, 45), (7, 50, 59), (22, 74, 87), (29, 117, 137), (5, 42, 50), (3, 65, 80),
                (6, 90, 85), (8, 110, 104), (0, 146, 149), (26, 180, 190), (41, 223, 235))
TENDRIL_DST = C((14, 52, 66), (18, 66, 82), (26, 100, 118), (44, 150, 166), (14, 52, 66), (20, 86, 104),
                (26, 118, 124), (30, 138, 150), (52, 190, 202), (90, 222, 230), (160, 248, 250))
TENDRIL_EMIS = [0, 0, 0, 0, 0, 0, 40, 60, 140, 200, 255]


def tendril(name):
    return remap(name, TENDRIL_SRC, TENDRIL_DST, emis=TENDRIL_EMIS, rough=120, sss=60)


# ------------------------------------------------------------------ 2. melon
MELON_SRC = C((167, 172, 29), (111, 147, 35), (82, 129, 28), (52, 121, 30), (49, 115, 28), (50, 105, 28), (44, 93, 25))
MELON_DST = C((184, 204, 48), (132, 178, 46), (96, 156, 38), (66, 138, 36), (66, 138, 36), (54, 120, 32), (46, 104, 28))


def vmedian(fi):
    """straighten vertical stripes: each pixel takes the middle of itself and the pixels above and below"""
    return np.sort(np.stack([np.roll(fi, 1, 0), fi, np.roll(fi, -1, 0)]), 0)[1]


def melon(name):
    src = MELON_SRC
    if name == "melon_side":
        return remap(name, src, MELON_DST, can=(0, 1, 2, 3, 4, 5), rounds=1, rough=150,
                     post=lambda fi: tidy_set(vmedian(fi), [0, 1, 2, 3, 4, 5], 1))
    return remap(name, src, MELON_DST, can=(0, 1, 2, 3, 4, 5), rounds=2, rough=150)


# ------------------------------------------------------------------ 3. mycelium
MYC_SRC = C((90, 89, 82), (106, 93, 98), (106, 101, 106), (115, 97, 98), (123, 109, 115), (131, 105, 106), (139, 113, 115))
MYC = C((96, 84, 100), (118, 104, 122), (132, 118, 136), (156, 134, 158), (186, 160, 188))
MYC_DST = MYC[[0, 1, 1, 2, 2, 3, 4]]


def mycelium_idx():
    """calm purple-grey felt: two soft tones in broad patches, a few pale spore
    specks (each with a small shadow under it) and a few dark pits"""
    r = rng_of("mycelium_c")
    n = fbm(r, ((2, 1.0), (4, 0.45)))
    idx = np.where(n > 0.52, 2, 1)
    idx[n > 0.86] = 3
    idx = tidy_set(idx, [1, 2, 3], 2)
    taken = np.zeros((N, N), bool)
    placed, t = 0, 0
    while placed < 16 and t < 4000:
        t += 1
        x, y = int(r.integers(N)), int(r.integers(N))
        if taken[(y + np.arange(-2, 3))[:, None] % N, (x + np.arange(-2, 3))[None] % N].any():
            continue
        taken[y, x] = True
        if placed % 3 == 2:
            idx[y, x] = 0                                       # a dark pit
        else:
            idx[y, x] = 4                                       # a pale spore speck ...
            if placed % 2 == 0:
                idx[y, (x + 1) % N] = 3
            idx[(y + 1) % N, x] = 0 if idx[(y + 1) % N, x] == 1 else 1   # ... with its little shadow
        placed += 1
    return idx


def mycelium_top():
    idx = mycelium_idx()
    return T(MYC[idx], 0.35 + 0.1 * idx, rough=230)


def mycelium_side(dirt):
    """our dirt below, the game's mycelium fringe on top in the top face's tones"""
    v = game_full("mycelium_side")[:N, :, :3]
    vd = game_full("dirt")[:N, :, :3]
    band = (np.abs(v - vd).sum(-1) > 24) & (yy < 9)
    band = lonely_free(band) | (yy < 2)
    tone = mycelium_idx()
    rgb = dirt.rgb[:N].astype(float).copy()
    rgb[band] = MYC[tone][band]
    tip = band & ~np.roll(band, -1, 0)                       # fringe tips sit in shade
    rgb[tip] = MYC[0]
    rgb[0][tone[0] < 3] = MYC[2]                             # the top edge catches the light
    return T(rgb, np.where(band, 0.7, dirt.height[:N]), rough=230)


# ------------------------------------------------------------------ 4. fletching table
BIRCH = wood("birch")
SHAFT = C((70, 40, 20), (104, 64, 30), (140, 92, 44), (176, 124, 64))
TARGET = C((150, 20, 26), (196, 34, 38), (232, 62, 56))
FEATHER = C((150, 156, 164), (196, 202, 208), (232, 236, 240), (255, 255, 255))


def fletcher(name):
    """the game's paper, target, bow, arrows and feather on our birch planks"""
    mats = [(lambda h, s, v, r: ((h < 25) | (h > 330)) & (s > 0.6) & (v > 0.4), TARGET),
            (lambda h, s, v, r: (s < 0.08) & (v > 0.35), FEATHER),
            (lambda h, s, v, r: (v < 0.6) & ((s > 0.5) | (v < 0.3)), SHAFT),
            (None, BIRCH[1:])]
    return G(name, mats, rounds=1, soft=0.3, cuts="auto").tex(rough=200)


# ------------------------------------------------------------------ 5. anvil
ANVIL = C((34, 35, 42), (52, 54, 63), (64, 66, 77), (76, 79, 91), (92, 95, 108), (120, 124, 138), (156, 160, 174))


def anvil_metal(seed):
    """calm dark forged iron: one main tone with long soft brushed streaks"""
    r = rng_of(seed)
    idx = np.full((N, N), 2)
    hgt = np.zeros((N, N))
    dashes(r, idx, hgt, 9, 3, length=(3, 7), thick=0.2, wobble=0.0)
    dashes(r, idx, hgt, 7, 1, length=(2, 5), thick=0.0, wobble=0.0)
    return idx


def anvil_base():
    idx = anvil_metal("anvil_base_c")
    return T(ANVIL[np.clip(idx, 0, 6)], 0.4 + 0.05 * idx, rough=110, metal=200)


def anvil_top(stage):
    """the striking face: the same iron with a lit left rim and a shaded right
    rim, and the game's cracks for the damage stages (dark, lit lip below)"""
    name = "anvil_top_damaged_%d" % stage
    v = game_full(name)
    a = v[..., 3]
    g = v[..., 0]
    idx = anvil_metal("anvil_top_c") + 1
    idx[:, 3] = 4
    idx[0, 3:13] = 4
    idx[:, 12] = 1
    idx[15, 3:13] = 1
    if stage:
        crack = (g <= 57) & (xx > 3) & (xx < 12) & (yy < 15)
        idx[(g >= 100) & ~crack] = 5
        idx[(g == 90) & ~crack] = 4
        idx[crack] = 0
    alpha = np.where(a > 0, 255, 0).astype(np.uint8)
    return T(ANVIL[idx], np.where(idx == 0, 0.1, 0.4 + 0.05 * idx), alpha=alpha, rough=110, metal=200)


# ------------------------------------------------------------------ 6. cake
CAKE_SRC = C((255, 253, 254), (253, 244, 216), (246, 232, 203), (224, 211, 184),               # frosting, cream
             (211, 33, 45), (232, 53, 53), (176, 33, 50), (240, 115, 90),                      # cherries
             (199, 97, 36), (187, 88, 29), (167, 75, 36), (151, 73, 26), (141, 67, 36),         # sponge
             (127, 58, 29), (107, 52, 32), (99, 50, 32), (90, 44, 26), (89, 37, 16))
CAKE_DST = C((255, 252, 248), (252, 238, 214), (242, 224, 196), (222, 202, 174),
             (214, 34, 44), (246, 76, 68), (168, 24, 40), (255, 150, 120),
             (226, 128, 54), (212, 112, 46), (186, 92, 40), (176, 86, 36), (160, 76, 34),
             (142, 66, 30), (120, 56, 28), (112, 52, 26), (100, 46, 22), (100, 46, 22))


def cake(name):
    return remap(name, CAKE_SRC, CAKE_DST, can=(1, 2, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17), rounds=1, rough=220)


# ------------------------------------------------------------------ 7. cactus
CACTUS_SRC = C((57, 88, 26), (65, 100, 30), (66, 101, 32), (73, 113, 34), (82, 125, 38), (91, 140, 43), (100, 152, 50),
               (159, 167, 109), (186, 191, 149),
               (6, 66, 12), (9, 97, 21), (141, 176, 75), (160, 191, 99), (202, 204, 111), (209, 211, 122))
CACTUS_DST = C((40, 104, 28), (52, 124, 32), (52, 124, 32), (62, 138, 36), (70, 150, 40), (84, 166, 46), (102, 184, 56),
               (206, 214, 150), (246, 248, 210),
               (24, 90, 28), (34, 120, 38), (150, 192, 78), (178, 208, 102), (214, 222, 122), (226, 232, 142))


def cactus(name):
    return remap(name, CACTUS_SRC, CACTUS_DST, can=(1, 2, 3, 4, 5, 6, 13, 14), rounds=1, rough=170, sss=40)


# ------------------------------------------------------------------ 8. nether wart
WART_SRC = C((72, 0, 0), (82, 24, 16), (115, 4, 8), (131, 28, 32), (164, 36, 41), (197, 52, 57))
WART_DST = C((92, 12, 20), (112, 30, 28), (148, 22, 32), (178, 40, 46), (216, 64, 62), (248, 112, 102))


def wart(name):
    return remap(name, WART_SRC, WART_DST, rough=210, sss=60)


# ------------------------------------------------------------------ 10. lily pad (tinted grey)
LILY_SRC = C((92, 92, 92), (104, 104, 104), (127, 127, 127), (150, 150, 150), (163, 163, 163))
LILY_DST = C((96, 98, 96), (118, 120, 118), (136, 138, 136), (154, 156, 154), (178, 180, 178))


def waterlily(name):
    return remap(name, LILY_SRC, LILY_DST, can=(1, 2, 3, 4), rounds=2, rough=150, sss=60)


# ------------------------------------------------------------------ 11. note block
NOTE_SRC = C((41, 40, 32), (65, 40, 24), (90, 52, 32), (90, 60, 41), (123, 80, 57), (148, 93, 65))
NOTE_DST = C((46, 30, 22), (76, 46, 26), (118, 70, 36), (130, 80, 42), (158, 100, 54), (186, 124, 70))


def noteblock():
    """the game's speaker: a dark outer seam, a wooden rim lit on its upper-left,
    and a clean checker grille of holes and wood"""
    idx = np.full((N, N), 4)
    inner = (xx >= 2) & (xx <= 13) & (yy >= 2) & (yy <= 13)
    idx[inner & ((xx + yy) % 2 == 1)] = 1
    idx[inner & ((xx + yy) % 2 == 0)] = 3
    idx[inner & ((xx + yy) % 2 == 0) & (xx + yy < 14)] = 4
    idx[1, 1:15] = 5
    idx[1:15, 1] = 5
    idx[14, 1:15] = 2
    idx[1:15, 14] = 2
    idx[0, :] = idx[15, :] = idx[:, 0] = idx[:, 15] = 0
    return T(NOTE_DST[idx], 0.2 + 0.12 * idx, rough=210)


# ------------------------------------------------------------------ 9. copper ores: green patina
def components(mask):
    """4-connected groups of a mask on the wrapped tile, as a list of pixel lists"""
    seen = np.zeros(mask.shape, bool)
    groups = []
    for y0, x0 in zip(*np.nonzero(mask)):
        if seen[y0, x0]:
            continue
        stack, g = [(y0, x0)], []
        seen[y0, x0] = True
        while stack:
            y, x = stack.pop()
            g.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                q = ((y + dy) % N, (x + dx) % N)
                if mask[q] and not seen[q]:
                    seen[q] = True
                    stack.append(q)
        groups.append(g)
    return groups


PATINA = C((34, 112, 92), (52, 150, 120), (84, 190, 152), (140, 226, 190))


def copper_patina(t):
    """our copper ore with the game's green patina: half of the nuggets
    stay orange, a quarter turn green on their shaded lower-right side and a
    quarter are green all over"""
    t = t.copy()
    rgb = t.rgb[:N].astype(float)
    r_, g_, b_ = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    ore = (r_ - b_ > 60) & (r_ > 150)
    lum = rgb @ LUM
    groups = sorted(components(ore), key=lambda g: (g[0][0] * N + g[0][1]))
    for k, g in enumerate(groups):
        if k % 2 == 1:
            continue
        ys = np.array([p[0] for p in g], float)
        xs = np.array([p[1] for p in g], float)
        cy, cx = ys.mean(), xs.mean()
        lv = np.array([lum[p] for p in g])
        ranks = np.argsort(np.argsort(lv)) / max(1, len(g) - 1)
        whole = k % 4 == 0
        for (y, x), rk in zip(g, ranks):
            if whole or (y - cy) + (x - cx) > -0.2:
                rgb[y, x] = PATINA[min(3, int(rk * 3.99))] if whole else PATINA[min(2, int(rk * 2.99))]
    t.rgb = np.vstack([np.clip(rgb, 0, 255).astype(np.uint8), t.rgb[N:]]) if t.rgb.shape[0] > N else np.clip(rgb, 0, 255).astype(np.uint8)
    return t


# ------------------------------------------------------------------ 12. leftovers
def soul_sand():
    """dark soul sand with two faint ghost faces: the head only one tone lighter
    than the sand, soft two-tone eyes and a small mouth"""
    r = rng_of("soul_sand_a")
    _, idx = grains(r, SOUL, 0.05, 0.05)
    idx = idx.copy()
    for (cx, cy) in ((4.5, 5.0), (12.0, 12.5)):
        dx = ((xx + 0.5 - cx + 8) % 16) - 8
        dy = ((yy + 0.5 - cy + 8) % 16) - 8
        head = (dx / 3.4) ** 2 + (dy / 3.9) ** 2 < 1
        idx[head] = 3
        idx[head & ((dx + dy) > 3.0)] = 2                      # the lower-right of the head in soft shade
        x0, y0 = int(np.floor(cx)), int(np.floor(cy))
        for ex in (-2, 1):                                      # eyes
            idx[(y0 - 2) % N, (x0 + ex) % N] = 1
            idx[(y0 - 1) % N, (x0 + ex) % N] = 0
        for mx in (-1, 0):                                      # mouth
            idx[(y0 + 1) % N, (x0 + mx) % N] = 1
            idx[(y0 + 2) % N, (x0 + mx) % N] = 1
    return T(SOUL[idx], 0.3 + 0.1 * idx, rough=240)


def round_spot(rgb, cx, cy, size, white, red):
    """a round white spot of 4x4 or 5x5 pixels (corners cut), lit upper-left,
    shaded lower-right, with a dark red rim below-right"""
    d = np.arange(size)
    sp = np.ones((size, size), bool)
    sp[0, 0] = sp[0, -1] = sp[-1, 0] = sp[-1, -1] = False
    for j in range(size):
        for i in range(size):
            if not sp[j, i]:
                continue
            y, x = (cy + j) % N, (cx + i) % N
            k = i + j
            rgb[y, x] = white[2] if k <= 2 else (white[0] if k >= 2 * size - 4 else white[1])
    for j in range(size + 1):
        for i in range(size + 1):
            inside = j < size and i < size and sp[j, i]
            if inside:
                continue
            nb = (j - 1 >= 0 and i < size and j - 1 < size and sp[j - 1, i]) or (i - 1 >= 0 and j < size and i - 1 < size and sp[j, i - 1])
            if nb and (i + j) >= size - 1:
                rgb[(cy + j) % N, (cx + i) % N] = red[0]
    return rgb


def mushroom_red():
    red = C((150, 20, 22), (184, 30, 30), (212, 44, 40), (232, 70, 60))
    white = C((214, 204, 204), (240, 234, 232), (255, 252, 248))
    n = fbm(rng_of("mush_red_a"), ((2, 1.0), (4, 0.4)))
    idx = np.where(n > 0.72, 3, np.where(n < 0.26, 1, 2))
    rgb = red[idx]
    for (cx, cy, sz) in ((1, 2, 5), (10, 1, 4), (9, 9, 5), (2, 11, 4)):
        rgb = round_spot(rgb, cx, cy, sz, white, red)
    return T(rgb, 0.5, rough=200)


CRIMSON_NY = C((140, 12, 22), (178, 20, 30), (208, 36, 38), (238, 70, 58))
WARPED_NY = C((14, 92, 88), (20, 120, 112), (32, 146, 134), (66, 180, 158))


def nylium_top(pal, seed, accent=None):
    """calm fungal felt: broad soft patches, a few small lighter tufts and darker pits"""
    r = rng_of(seed)
    n = fbm(r, ((2, 1.0), (4, 0.5)))
    idx = np.where(n > 0.5, 2, 1)
    idx[n > 0.93] = 3
    idx = tidy_set(idx, [1, 2, 3], 2)
    taken = np.zeros((N, N), bool)
    placed, t = 0, 0
    while placed < 12 and t < 4000:
        t += 1
        x, y = int(r.integers(N)), int(r.integers(N))
        if taken[(y + np.arange(-2, 3))[:, None] % N, (x + np.arange(-2, 3))[None] % N].any():
            continue
        taken[y, x] = True
        if placed % 3 == 2:
            idx[y, x] = 0
        else:
            idx[y, x] = 3
            idx[y, (x + 1) % N] = 3 if placed % 2 else idx[y, (x + 1) % N]
            idx[(y + 1) % N, x] = 0
        placed += 1
    rgb = pal[idx]
    if accent is not None:                                      # warped nylium's few yellow-green sprouts
        for _ in range(4):
            for t in range(200):
                x, y = int(r.integers(N)), int(r.integers(N))
                if not taken[y, x] and idx[y, x] in (1, 2):
                    rgb[y, x] = accent
                    taken[y, x] = True
                    break
    return T(rgb, 0.4 + 0.08 * idx, rough=210)


def nylium_side(name, pal, rack):
    """our netherrack below, the game's drippy fungal fringe on top in the top's tones"""
    v = game_full(name)[:N, :, :3]
    vr = game_full("netherrack")[:N, :, :3]
    band = (np.abs(v - vr).sum(-1) > 20) & (yy < 9)
    band = lonely_free(band) | (yy < 2)
    l = v @ LUM
    tone = np.clip(((l - l[band].min()) / max(1, np.ptp(l[band])) * 4).astype(int), 1, 3)
    tone = tidy_set(tone, [1, 2, 3], 2)
    rgb = rack.rgb[:N].astype(float).copy()
    rgb[band] = pal[tone][band]
    rgb[0] = pal[3]
    tip = band & ~np.roll(band, -1, 0)                          # drip tips sit in shade
    rgb[tip] = pal[0]
    return T(rgb, np.where(band, 0.7, rack.height[:N]), rough=200)


def calm_wood(name, kind, pal=None):
    """door / trapdoor with the game's panel layout, the grain calmed right down"""
    mats = [(lambda h, s, v, r: (s < 0.12) & (kind != "pale_oak") | ((s < 0.03) & (v < 0.5)), IRON[:3] if kind == "pale_oak" else IRON[:4]),
            (None, wood(kind)[1:] if pal is None else pal)]
    if pal is None:
        return G(name, mats, rounds=3, soft=1.0, cuts="auto").tex(rough=200)
    return G(name, mats, rounds=3, soft=0.8, cuts=[6, 20, 42, 86, 96]).tex(rough=200)


OAK = wood("oak")


def lectern(name):
    """the game's lectern in our oak, grain calmed; the book row keeps its colours"""
    mats = []
    if name == "lectern_front":
        mats.append((lambda h, s, v, r: (yy >= 8) & (yy <= 11) & (xx >= 1) & (xx <= 6), "keep"))
    mats.append((lambda h, s, v, r: ((h < 15) | (h > 330)) & (s > 0.45) & (v > 0.4), C((140, 24, 30), (184, 40, 40), (220, 64, 56))))
    mats.append((None, OAK[1:]))
    return G(name, mats, rounds=3, soft=1.0, cuts="auto").tex(rough=200)


def bush():
    return G("bush", [(None, GREYT[:4])], rounds=3, soft=0.6, cuts="auto").tex(rough=210, sss=120)


WARPED_WOOD = C((12, 70, 66), (20, 98, 88), (30, 118, 104), (40, 134, 118), (52, 154, 136), (84, 188, 164))


# ------------------------------------------------------------------ 13. more weak blocks
BARREL_SRC = C((47, 31, 9), (56, 38, 12), (70, 49, 18), (85, 58, 31), (90, 68, 36), (97, 75, 46), (102, 77, 40), (107, 83, 50),
               (112, 82, 46), (122, 90, 52), (128, 94, 54), (130, 97, 58), (136, 101, 57), (139, 103, 60), (153, 113, 64),
               (91, 91, 91), (122, 122, 122))
BARREL_DST = C((40, 24, 10), (52, 32, 12), (72, 42, 14), (92, 52, 14), (92, 52, 14), (111, 64, 16), (100, 58, 15), (111, 64, 16),
               (121, 75, 25), (130, 87, 34), (130, 87, 34), (130, 87, 34), (138, 96, 43), (138, 96, 43), (150, 108, 54),
               (64, 67, 80), (120, 124, 138))


def barrel(name):
    """the game's barrel lid / base in the same spruce and iron as our barrel side"""
    return remap(name, BARREL_SRC, BARREL_DST, can=tuple(range(3, 15)), rounds=1, rough=200)


BELL_SRC = C((254, 255, 189), (255, 246, 141), (255, 236, 79), (254, 214, 57), (249, 189, 35), (245, 204, 39), (211, 150, 50),
             (123, 94, 13), (140, 107, 13), (170, 134, 35), (233, 177, 21), (242, 187, 74), (255, 221, 90))
BELL_DST = C((255, 252, 210), (255, 238, 136), (254, 216, 64), (240, 186, 40), (224, 160, 26), (224, 160, 26), (184, 118, 20),
             (118, 78, 10), (146, 102, 14), (178, 128, 24), (230, 166, 26), (246, 196, 70), (255, 226, 104))


def bell(name):
    return remap(name, BELL_SRC, BELL_DST, can=(1, 2, 3), rounds=1, rough=70, metal=230)


FLOWER_SRC = C((161, 87, 121), (210, 112, 136), (248, 133, 132), (255, 176, 171), (82, 125, 38), (100, 152, 50))
FLOWER_DST = C((178, 80, 134), (226, 110, 152), (250, 142, 156), (255, 192, 198), (62, 138, 36), (84, 166, 46))


def cactus_flower():
    return remap("cactus_flower", FLOWER_SRC, FLOWER_DST, rough=200, sss=110)


CRAFTER_STONE = C((52, 52, 58), (78, 78, 84), (104, 104, 110), (128, 128, 134), (150, 150, 156), (178, 178, 184))
CRAFTER_RED = C((88, 10, 14), (130, 18, 22), (186, 30, 30), (236, 62, 52), (255, 130, 110))
CRAFTER_NAMES = ("crafter_top", "crafter_top_crafting", "crafter_top_triggered", "crafter_bottom",
                 "crafter_north", "crafter_north_crafting", "crafter_south", "crafter_south_triggered",
                 "crafter_east", "crafter_east_crafting", "crafter_east_triggered",
                 "crafter_west", "crafter_west_crafting", "crafter_west_triggered")


def crafter(name):
    """the game's crafter: stone casing, oak panels, red redstone grid and lamps"""
    mats = [(lambda h, s, v, r: ((h < 20) | (h > 330)) & (s > 0.4), CRAFTER_RED),
            (lambda h, s, v, r: (h > 20) & (h < 60) & (s > 0.3) & (v > 0.35), OAK[1:]),
            (lambda h, s, v, r: (h > 20) & (h < 60) & (s > 0.3), C((44, 30, 16), (66, 44, 22))),
            (None, CRAFTER_STONE)]
    g = G(name, mats, rounds=2, soft=0.5, cuts="auto")
    m = g.lab == 0                                               # red by its real brightness: dark when off, bright when lit
    lumv = g.src[..., :3] @ LUM
    tone = np.digitize(lumv, [38, 58, 84, 120])
    g.rgb[m] = CRAFTER_RED[tone[m]]
    return g.tex(rough=190)


KELP_SRC = C((71, 87, 25), (77, 94, 27), (85, 103, 30), (94, 112, 37), (80, 113, 45), (92, 131, 50), (89, 171, 48))
KELP_DST = C((60, 84, 24), (76, 100, 28), (92, 116, 34), (108, 132, 40), (60, 126, 40), (76, 148, 48), (100, 190, 58))

PICKLE_SRC = C((46, 48, 18), (63, 67, 22), (66, 70, 24), (75, 79, 25), (87, 92, 29), (98, 104, 36), (108, 114, 42),
               (180, 227, 177), (197, 244, 194), (216, 255, 214))
PICKLE_DST = C((52, 60, 20), (74, 88, 28), (74, 88, 28), (92, 106, 32), (106, 122, 38), (120, 138, 44), (136, 154, 52),
               (170, 234, 176), (204, 250, 208), (236, 255, 236))

ROOTS_SRC = C((121, 85, 58), (144, 87, 64), (150, 108, 74), (173, 125, 101), (185, 133, 92), (187, 151, 137))
ROOTS_DST = C((122, 76, 46), (152, 88, 58), (168, 114, 74), (190, 134, 104), (204, 146, 98), (214, 174, 154))


def build(out, flip, variations):
    for n in ("sculk", "sculk_vein", "sculk_sensor_top", "sculk_sensor_side", "sculk_sensor_bottom",
              "calibrated_sculk_sensor_top", "calibrated_sculk_sensor_input_side", "sculk_shrieker_bottom"):
        out[n] = sculk(n)
    for n in ("sculk_sensor_tendril_inactive", "sculk_sensor_tendril_active"):
        out[n] = tendril(n)
    for n in ("melon_side", "melon_top"):
        out[n] = melon(n)
    for n in ("fletcher_table_top", "fletcher_table_side1", "fletcher_table_side2"):
        out[n] = fletcher(n)
    out["anvil_base"] = anvil_base()
    for i in range(3):
        out["anvil_top_damaged_%d" % i] = anvil_top(i)
    for n in ("cake_top", "cake_side", "cake_bottom", "cake_inner"):
        out[n] = cake(n)
    for n in ("cactus_side", "cactus_top", "cactus_bottom"):
        out[n] = cactus(n)
    for i in range(3):
        out["nether_wart_stage_%d" % i] = wart("nether_wart_stage_%d" % i)
    out["waterlily"] = waterlily("waterlily")
    out["carried_waterlily"] = kremap("carried_waterlily", C((34, 96, 26), (44, 114, 30), (56, 130, 34), (70, 148, 40), (88, 166, 50)),
                                      can=(1, 2, 3, 4), rounds=2, rough=150, sss=60)
    out["noteblock"] = noteblock()
    for n in ("copper_ore", "deepslate/deepslate_copper_ore"):
        out[n] = copper_patina(out[n])
    out["soul_sand"] = soul_sand()
    out["mushroom_block_skin_red"] = mushroom_red()
    out["crimson_nylium_top"] = nylium_top(CRIMSON_NY, "crimson_nylium_c")
    out["warped_nylium_top"] = nylium_top(WARPED_NY, "warped_nylium_c2", accent=(196, 176, 64))
    out["crimson_nylium_side"] = nylium_side("crimson_nylium_side", CRIMSON_NY, out["netherrack"])
    out["warped_nylium_side"] = nylium_side("warped_nylium_side", WARPED_NY, out["netherrack"])
    for n in ("pale_oak_door_bottom", "pale_oak_door_top", "pale_oak_trapdoor"):
        out[n] = calm_wood(n, "pale_oak")
    for n in ("huge_fungus/warped_door_lower", "huge_fungus/warped_door_top", "huge_fungus/warped_trapdoor"):
        out[n] = calm_wood(n, "warped", WARPED_WOOD)
    for n in ("lectern_sides", "lectern_front", "lectern_base", "lectern_top"):
        out[n] = lectern(n)
    out["bush"] = bush()
    for n in ("barrel_top", "barrel_top_open", "barrel_bottom"):
        out[n] = barrel(n)
    for n in ("bell_top", "bell_side", "bell_bottom"):
        out[n] = bell(n)
    out["cactus_flower"] = cactus_flower()
    for n in CRAFTER_NAMES:
        if vanilla_image(n) is not None:
            out[n] = crafter(n)
    for n in ("kelp_top", "kelp_top_bulb", "kelp_a", "kelp_b", "kelp_c", "kelp_d"):
        out[n] = remap(n, KELP_SRC, KELP_DST, rough=170, sss=110)
    out["sea_pickle"] = remap("sea_pickle", PICKLE_SRC, PICKLE_DST, can=(1, 2, 3, 4, 5, 6), rounds=1, rough=170, sss=80,
                              emis=[0, 0, 0, 0, 0, 0, 0, 180, 220, 255])
    out["hanging_roots"] = remap("hanging_roots", ROOTS_SRC, ROOTS_DST, rough=220)
    out["mycelium_top"] = mycelium_top()
    out["mycelium_side"] = mycelium_side(out["dirt"])
