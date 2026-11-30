"""Seventh pass: the textures the latest audit found furthest from the game.

Drawn anew (our own drawing, the game's colours and - where the texture wraps a
model - the game's transparency map so it fits): dried ghast (four drying
stages, every face and the tentacles), sculk shrieker side, crimson and warped
fungus, bamboo sapling, pale oak sapling, young beetroots, target side,
cartography table side, stonecutter blade, wildflowers.
Re-coloured to the game's palette, keeping our drawing: sculk sensor tendrils,
calibrated sensor crystal, eyeblossom stem, cake inside, the other cartography
table sides."""
import numpy as np

from .blocks_refresh6 import CYAN, SCULK, BONE, recolour, vanilla_alpha
from .core import N, STATS, Tex, fbm, make_ramp, rng_of, shift, stack_frames, vbase

yy, xx = np.mgrid[0:N, 0:N]


def tex(rgb, alpha=None, h=0.5, rough=200, **kw):
    rgb = np.clip(np.asarray(rgb, float), 0, 255).astype(np.uint8)
    hgt = np.full(rgb.shape[:2], h) if np.isscalar(h) else h
    return Tex(rgb, hgt, alpha=alpha, rough=rough, **kw)


# ------------------------------------------------------------------ dried ghast
def ghast_face(name, state, face):
    """Dried skin inside a slightly darker rim.  The drier the ghast (state 1) the
    more and deeper the vertical wrinkles; at state 4 the skin is smooth and pale.
    The front has closed eyes and a small mouth, which open into a soft smile as
    it comes back to life."""
    r = rng_of(name + "_7")
    base = vbase(name)
    ramp = make_ramp(base, 5, 0.32, sat=1.0, warm=0.0)
    idx = np.full((N, N), 2)
    idx[(xx < 2) | (yy < 2) | (xx > 13) | (yy > 13)] = 1          # rim
    idx[(xx == 0) | (yy == 0)] = 2
    wr = {1: 6, 2: 4, 3: 2, 4: 0}[state]
    if face in ("top", "back", "left", "right", "front"):
        cols = np.linspace(3, 12, max(1, wr)).astype(int) + r.integers(-1, 2, max(1, wr)) if wr else []
        for c in cols:
            y0, y1 = int(r.integers(2, 5)), int(r.integers(9, 14))
            if face == "front":
                y1 = min(y1, 6)                                     # wrinkles stop above the eyes
            for y in range(y0, y1):
                idx[y, int(c)] = 1
                if c + 1 < 14:
                    idx[y, int(c) + 1] = max(idx[y, int(c) + 1], 3)  # lit side of the fold
    if face == "bottom":
        d = np.maximum(np.abs(xx - 7.5), np.abs(yy - 7.5))
        idx[(d < 5)] = 1
        idx[(d < 4)] = 2
    if face == "front":
        dark = 0
        for ex in (4, 9):                                           # eyes
            if state < 4:
                idx[7, ex:ex + 3] = dark                            # closed: a lid line
                idx[6, ex + 1] = 1
            else:
                idx[6:8, ex + 1:ex + 3] = dark                      # open
                idx[6, ex + 1] = 4
        if state < 3:
            idx[11, 6:10] = dark                                    # flat mouth
        else:
            idx[10, 6] = idx[10, 9] = dark                          # a small smile
            idx[11, 7:9] = dark
    w = r.random((N, N))
    idx = idx + ((w > 0.93) & (idx >= 2)) - ((w < 0.06) & (idx >= 2))
    rgb = np.array(ramp, float)[np.clip(idx, 0, 4)]
    return tex(rgb, vanilla_alpha(name), 0.4 + 0.1 * idx, rough=210)


def ghast_tentacles(name):
    """The tentacle map: thin hanging strands, lighter along the top, with dry
    rings down their length."""
    a = vanilla_alpha_full(name)
    h, w = a.shape
    base = vbase(name)
    ramp = make_ramp(base, 5, 0.3, sat=1.0, warm=0.0)
    Y, X = np.mgrid[0:h, 0:w]
    idx = 2 + (X % 2 == 0) - (Y % 4 == 3)
    rgb = np.array(ramp, float)[np.clip(idx, 0, 4)]
    return tex(rgb, a, 0.5, rough=210)


def vanilla_alpha_full(name):
    from .blocks_refresh6 import vanilla_image
    im = vanilla_image(name)
    return np.array(im)[..., 3] if im is not None else None


# ------------------------------------------------------------------ sculk shrieker side
def shrieker_side():
    r = rng_of("shrieker_side7")
    rgb = np.array(SCULK, float)[(r.random((N, N)) * 3).astype(int)]
    cy = r.random((N, N)) < 0.06
    rgb[cy] = CYAN[1]
    emis = np.where(cy, 180, 0).astype(float)
    # two bone horns rising from the sculk, curving outwards, lit on the inside edge
    for cx, lean in ((4, -1), (11, 1)):
        for y in range(1, 9):
            t = (8 - y) / 7.0
            x = int(round(cx + lean * t * 1.5))
            wdt = 3 if y > 3 else 2
            for k in range(wdt):
                xi = x - wdt // 2 + k
                if 0 <= xi < N:
                    tone = 2 + (k == (wdt - 1 if lean < 0 else 0)) - (y > 6)
                    rgb[y, xi] = BONE[max(0, min(4, tone + 1))]
                    emis[y, xi] = 0
    # the mouth: a dark ring with a cyan heart at the bottom middle
    for y in range(9, 15):
        for x in range(5, 11):
            d = np.hypot(x - 7.5, y - 11.5)
            if d < 3.2:
                rgb[y, x] = BONE[1] if d > 2.3 else (SCULK[0] if d > 1.0 else CYAN[2])
                emis[y, x] = 230 if d <= 1.0 else 0
    t = tex(rgb, vanilla_alpha("sculk_shrieker_side"), 0.5, rough=170)
    t.emis = emis
    return t


# ------------------------------------------------------------------ fungus
def fungus(kind):
    """A small nether fungus: a domed cap with bright spots and dark gills under
    the rim, on a dark, slightly bent stalk with little roots."""
    if kind == "crimson":
        cap = [(110, 18, 22), (150, 28, 30), (190, 46, 40), (224, 80, 60)]
        spot = [(255, 150, 40), (255, 214, 90)]
        stalk = [(60, 24, 32), (86, 36, 46), (110, 50, 60)]
    else:
        cap = [(14, 92, 84), (24, 130, 116), (40, 168, 146), (90, 206, 180)]
        spot = [(240, 120, 30), (255, 186, 70)]
        stalk = [(60, 30, 50), (86, 44, 70), (110, 60, 90)]
    rgb = np.zeros((N, N, 3), float)
    alpha = np.zeros((N, N), np.uint8)

    def put(x, y, c):
        rgb[y, x] = c
        alpha[y, x] = 255
    half = {3: 2, 4: 4, 5: 5, 6: 6, 7: 6, 8: 6}
    for y, hw in half.items():
        for x in range(8 - hw, 8 + hw):
            k = 3 if (y == 3 or (y == 4 and x < 8)) else (2 if x < 8 else 1)
            if y == 8:
                k = 0
            put(x, y, cap[k])
    for (x, y, big) in ((5, 5, True), (9, 4, False), (11, 6, True), (7, 7, False), (3, 7, False)):
        put(x, y, spot[1 if big else 0])
        if big:
            put(x + 1, y, spot[0])
    for x in range(4, 12, 2):                                      # gills under the rim
        put(x, 9, stalk[0])
    for y in range(9, 16):
        x = 7 + (1 if y < 12 else 0)
        put(x, y, stalk[2])
        put(x + 1, y, stalk[1])
    for (x, y) in ((6, 15), (10, 15), (9, 14)):
        put(x, y, stalk[0])
    return tex(rgb, alpha, np.where(alpha > 0, 0.6, 0), rough=180, sss=60)


# ------------------------------------------------------------------ saplings and crops
def sprite():
    return np.zeros((N, N, 3), float), np.zeros((N, N), np.uint8)


def bamboo_sapling():
    rgb, a = sprite()
    green = [(60, 110, 24), (86, 146, 34), (120, 180, 52)]
    husk = [(96, 74, 34), (130, 104, 50), (164, 136, 70)]

    def put(x, y, c):
        rgb[y, x] = c
        a[y, x] = 255
    for y in range(3, 16):                                         # the shoot
        put(7, y, green[2] if y % 4 else green[0])
        put(8, y, green[1] if y % 4 else green[0])
    for y in range(10, 16):                                        # papery husk wrapped round the foot
        wdt = (y - 9) // 2 + 1
        for x in range(7 - wdt, 9 + wdt):
            if x in (7, 8) and y < 13:
                continue
            put(x, y, husk[2] if x < 7 else (husk[1] if x > 8 else husk[0]))
    for k, (x, y) in enumerate(((6, 4), (5, 3), (4, 2), (9, 5), (10, 4), (11, 3), (12, 3))):
        put(x, y, green[2] if k % 2 else green[1])                 # two young leaves
    return tex(rgb, a, np.where(a > 0, 0.6, 0), rough=200, sss=120)


def pale_oak_sapling():
    rgb, a = sprite()
    bark = [(70, 62, 60), (96, 88, 84), (122, 114, 108)]
    leaf = [(120, 128, 112), (150, 158, 140), (184, 190, 172)]

    def put(x, y, c):
        if 0 <= x < N and 0 <= y < N:
            rgb[y, x] = c
            a[y, x] = 255
    for y in range(8, 16):
        put(7, y, bark[1])
        put(8, y, bark[0])
    for (x0, y0, dx) in ((7, 8, -1), (8, 7, 1), (7, 9, 1)):           # branches
        x, y = x0, y0
        for _ in range(4):
            x += dx
            y -= 1
            put(x, y, bark[2] if dx < 0 else bark[1])
    for (cx, cy) in ((3, 3), (12, 2), (11, 5), (6, 1), (4, 6)):        # grey-green leaf tufts
        for (ox, oy, k) in ((0, 0, 2), (1, 0, 1), (0, 1, 1), (1, 1, 0), (-1, 0, 1)):
            put(cx + ox, cy + oy, leaf[k])
    return tex(rgb, a, np.where(a > 0, 0.6, 0), rough=200, sss=100)


def beet_leaves(stage):
    """Young beetroot: broad green leaves with red ribs fanning from the soil,
    larger at each stage."""
    rgb, a = sprite()
    green = [(52, 110, 32), (74, 143, 40), (104, 176, 58)]
    rib = [(130, 30, 40), (170, 46, 56)]
    size = [0.45, 0.7, 1.0][stage]

    def put(x, y, c):
        if 0 <= x < N and 0 <= y < N:
            rgb[y, x] = c
            a[y, x] = 255
    for ang in (-50, -20, 15, 45):
        th = np.radians(ang)
        L = int(9 * size) + 2
        for k in range(L):
            cx = 7.5 + np.sin(th) * k
            cy = 15 - np.cos(th) * k
            wdt = int(1 + 2.2 * size * np.sin(np.pi * k / L))
            for j in range(-wdt, wdt + 1):
                x = int(round(cx + np.cos(th) * j))
                y = int(round(cy + np.sin(th) * j))
                put(x, y, green[2] if j < 0 else (green[1] if j > 0 else rib[1 if k < L // 2 else 0]))
    return tex(rgb, a, np.where(a > 0, 0.6, 0), rough=200, sss=120)


def wildflowers_mix(t):
    rgb = t.rgb.astype(float)
    a = t.alpha > 0
    yellow = a & (rgb[..., 0] > 180) & (rgb[..., 1] > 140) & (rgb[..., 2] < 140)
    lab = np.zeros((N, N), int)
    n = 0
    for y in range(N):
        for x in range(N):
            if yellow[y, x] and lab[y, x] == 0:
                n += 1
                stack = [(y, x)]
                while stack:
                    cy, cx = stack.pop()
                    if 0 <= cy < N and 0 <= cx < N and yellow[cy, cx] and lab[cy, cx] == 0:
                        lab[cy, cx] = n
                        stack += [(cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)]
    for k in range(2, n + 1, 2):
        m = lab == k
        lum = rgb[m].mean(-1, keepdims=True)
        rgb[m] = np.clip(np.concatenate([lum, lum, lum], -1) * 0.3 + np.array((236, 240, 236)) * 0.7, 0, 255)
    t.rgb = rgb.astype(np.uint8)
    return t


# ------------------------------------------------------------------ target, cartography, saw
def target_side():
    r = rng_of("target_side7")
    cream = make_ramp((236, 226, 208), 5, 0.14)
    red = [(150, 30, 30), (196, 44, 40), (226, 70, 58)]
    rgb = np.array(cream, float)[np.clip(2 + (r.random((N, N)) < 0.2) - (r.random((N, N)) < 0.2), 0, 4)]
    d = np.maximum(np.abs(xx - 7.5), np.abs(yy - 7.5))
    ring = (d > 6.5) | ((d > 3.5) & (d < 5.0)) | (d < 1.5)
    tl = (xx + yy) < 15
    rgb[ring] = np.where(tl[ring][:, None], np.array(red[2], float), np.array(red[1], float))
    rgb[(xx == 15) | (yy == 15)] = red[0]
    return tex(rgb, None, np.where(ring, 0.6, 0.5), rough=220)


def cartography_side(base_tex):
    """Dark wood with a small framed map pinned in the top-right corner."""
    t = dark_wood(base_tex.copy())
    rgb = t.rgb.astype(float)
    sea, land, frame = (52, 92, 196), (70, 150, 60), (40, 26, 14)
    for y in range(1, 7):
        for x in range(9, 15):
            edge = y in (1, 6) or x in (9, 14)
            if edge:
                rgb[y, x] = frame
            else:
                rgb[y, x] = land if ((x - 11) ** 2 + (y - 3.5) ** 2 < 2.2 or (x == 13 and y == 5)) else sea
    rgb[2, 10] = (230, 230, 240)                                   # the map's marker
    rgb[7, 11] = (200, 170, 60)                                    # a brass pin below it
    t.rgb = np.clip(rgb, 0, 255).astype(np.uint8)
    return t


def dark_wood(t, name="cartography_table_side3"):
    """Same drawing, painted in the game's dark wood tones only (by brightness)."""
    ramp = np.array(make_ramp(vbase(name), 5, 0.42, sat=1.0, warm=0.0), float)
    lum = t.rgb.astype(float) @ [0.3, 0.59, 0.11]
    m = t.alpha > 0
    lo, hi = np.percentile(lum[m], 3), np.percentile(lum[m], 97)
    k = np.clip(((lum - lo) / max(1, hi - lo) * 4.99).astype(int), 0, 4)
    t.rgb = ramp[k].astype(np.uint8)
    return t


def saw_frames(n):
    """The stonecutter blade: a bright half-disc with a darker hub and teeth round
    its rim that turn from frame to frame."""
    out = []
    steel = [(150, 150, 156), (190, 190, 196), (220, 220, 226), (244, 244, 248)]
    for f in range(n):
        rgb, a = sprite()
        for y in range(N):
            for x in range(N):
                d = np.hypot(x - 7.5, y - 15.5)
                ang = np.degrees(np.arctan2(15.5 - y, x - 7.5))
                tooth = ((ang + f * 10) % 30) < 12
                if d < 6.5 or (d < 7.6 and tooth):
                    k = 3 if d < 2 else (2 if d < 5 else (1 if d < 6.5 else 0))
                    if x < 7 and d >= 2 and d < 5:
                        k = 3
                    rgb[y, x] = steel[k]
                    a[y, x] = 255
        rgb[14:16, 6:10] = steel[0]                                # hub
        out.append(tex(rgb, a, np.where(a > 0, 0.7, 0), rough=60, metal=np.where(a > 0, 220, 0)))
    return stack_frames(out)


def build(out, flip, variations):
    for s in (1, 2, 3, 4):
        for face in ("front", "back", "left", "right", "top", "bottom"):
            nm = f"dried_ghast_state_{s}_{face}"
            if nm in STATS:
                out[nm] = ghast_face(nm, s, face)
        nm = f"dried_ghast_state_{s}_tentacles"
        if nm in STATS and vanilla_alpha_full(nm) is not None:
            out[nm] = ghast_tentacles(nm)
    out["sculk_shrieker_side"] = shrieker_side()
    out["crimson_fungus"] = fungus("crimson")
    out["warped_fungus"] = fungus("warped")
    out["bamboo_sapling"] = bamboo_sapling()
    out["pale_oak_sapling"] = pale_oak_sapling()
    for st in (0, 1, 2):
        out[f"beetroots_stage_{st}"] = beet_leaves(st)
    if "wildflowers" in out:
        out["wildflowers"] = wildflowers_mix(out["wildflowers"])
    out["target_side"] = target_side()
    if "cartography_table_side1" in out:
        out["cartography_table_side1"] = cartography_side(out["cartography_table_side1"])
    for nm in ("cartography_table_side2", "cartography_table_side3"):
        if nm in out:
            out[nm] = dark_wood(out[nm])
    for nm in ("cake_inner", "sculk_sensor_tendril_active",
               "sculk_sensor_tendril_inactive", "calibrated_sculk_sensor_amethyst", "eyeblossom_stem_blooming"):
        if nm in out:
            out[nm] = recolour(out[nm], nm)
    out["stonecutter2_saw"] = saw_frames(STATS["stonecutter2_saw"]["size"][1] // N)
