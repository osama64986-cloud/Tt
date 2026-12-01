"""Eighth pass, from the audit: bubble columns, saplings, the lower half of the
lilac, and the vault from the trial chambers.

- Bubble columns keep their drawing in the game's watery blues.
- Saplings: small bushy plants - a thin stem forking into twigs with clusters
  of leaves - instead of a ball on a stick.  Each kind keeps its own leaf and
  bark colour; spruce grows in tiers, acacia flat-topped, birch with pale bark.
- Lilac: the lower half carries flower heads too.
- Vault: a stone frame round a steel body; the top is a closed steel lid or,
  while ejecting, an open dark mouth; the front has a key slot and a strip of
  light under it (orange, or blue on the ominous vault)."""
import numpy as np

from .blocks_refresh6 import recolour
from .core import N, STATS, Tex, make_ramp, rng_of, shift

yy, xx = np.mgrid[0:N, 0:N]


def tex(rgb, alpha=None, h=0.5, **kw):
    rgb = np.clip(np.asarray(rgb, float), 0, 255).astype(np.uint8)
    hgt = np.full(rgb.shape[:2], h) if np.isscalar(h) else h
    return Tex(rgb, hgt, alpha=alpha, **kw)


# ------------------------------------------------------------------ bubbles
def bubbles(t):
    """Redraw every bubble where it already sits (same see-through layout, so the
    animation lines up): a bright rim, a clear watery inside, a white glint at
    the upper left and a soft shade on the lower right."""
    rim, body, shade, glint = (150, 214, 255), (70, 150, 232), (40, 100, 190), (250, 254, 255)
    a = t.alpha > 0
    h, w = a.shape
    lab = np.zeros((h, w), int)
    n = 0
    for y in range(h):
        for x in range(w):
            if a[y, x] and lab[y, x] == 0:
                n += 1
                st = [(y, x)]
                while st:
                    cy, cx = st.pop()
                    if 0 <= cy < h and 0 <= cx < w and a[cy, cx] and lab[cy, cx] == 0:
                        lab[cy, cx] = n
                        st += [(cy + 1, cx), (cy - 1, cx), (cy, cx + 1), (cy, cx - 1)]
    rgb = t.rgb.astype(float)
    for k in range(1, n + 1):
        ys, xs = np.nonzero(lab == k)
        m = lab == k
        inner = m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1)
        rgb[m] = rim
        rgb[inner] = body
        y0, x0 = ys.min(), xs.min()
        y1, x1 = ys.max(), xs.max()
        for (y, x) in zip(ys, xs):
            if (y - y0) + (x - x0) > (y1 - y0) + (x1 - x0) - 1 and not inner[y, x]:
                rgb[y, x] = shade                               # shaded lower-right rim
        gy, gx = y0 + (1 if y1 - y0 >= 2 else 0), x0 + (1 if x1 - x0 >= 2 else 0)
        rgb[gy, gx] = glint
    t.rgb = np.clip(rgb, 0, 255).astype(np.uint8)
    return t


# ------------------------------------------------------------------ saplings
SAPLINGS = {
    "sapling_oak": ((72, 140, 40), (104, 78, 46), "round"),
    "sapling_birch": ((120, 160, 80), (214, 212, 200), "round"),
    "sapling_spruce": ((50, 90, 58), (84, 58, 34), "tiers"),
    "sapling_jungle": ((50, 124, 30), (96, 74, 42), "round"),
    "sapling_acacia": ((132, 132, 36), (104, 94, 84), "flat"),
    "sapling_roofed_oak": ((44, 104, 32), (74, 52, 30), "round"),
    "cherry_sapling": ((236, 160, 196), (64, 32, 42), "round"),
    "poplar_sapling": ((206, 120, 44), (94, 72, 50), "round"),
}


def sapling(name, leaf, bark, style):
    """A young plant: a short trunk forking into two or three twigs, overlapping
    leaf clusters (a darker back layer, then lit front leaves), a few loose
    leaves.  Spruce grows in needle tiers, acacia in flat pads, cherry carries
    pale blossom in its pink, birch has pale bark with dark marks."""
    r = rng_of(name + "_9")
    lr = make_ramp(leaf, 5, 0.48)
    br = make_ramp(bark, 4, 0.4)
    rgb, a = np.zeros((N, N, 3)), np.zeros((N, N))

    def put(x, y, c):
        if 0 <= x < N and 0 <= y < N:
            rgb[y, x] = c
            a[y, x] = 255
    if style == "tiers":
        for y in range(10, 16):
            put(7, y, br[2])
            put(8, y, br[1])
        tiers = ((2, 1), (4, 2), (6, 3), (8, 4), (10, 5), (12, 6))
        for (y, hw) in tiers:
            for x in range(8 - hw, 8 + hw):
                put(x, y, lr[3] if x < 8 else lr[2])
            for x in range(8 - hw + 1, 8 + hw - 1):
                put(x, y + 1, lr[1] if (x + y) % 2 else lr[2])
            put(8 - hw, y + 1, lr[0])
            put(7 + hw, y + 1, lr[0])
        put(7, 1, lr[4])
        put(7, 0, lr[3])
        return tex(rgb, a.astype(np.uint8), np.where(a > 0, 0.6, 0), rough=200, sss=120)
    # trunk and forks
    for y in range(11, 16):
        put(7, y, br[3] if "birch" in name else br[2])
        put(8, y, br[2] if "birch" in name else br[1])
        if "birch" in name and y % 2 == 0:
            put(8, y, (60, 56, 50))
    forks = [(-1, 4), (1, 4), (0, 3)] if style != "flat" else [(-1, 5), (1, 5)]
    tips = []
    for dx, n in forks:
        x, y = 7.5, 11.0
        for k in range(n):
            x += dx * (0.8 if k else 0.5)
            y -= 1
            put(int(round(x)), int(y), br[2] if dx <= 0 else br[1])
        tips.append((int(round(x)), int(y)))
    # leaf clusters: back layer then front layer
    if style == "flat":
        pads = [(4, 4), (8, 3), (12, 4), (6, 6), (10, 6)]
    else:
        pads = tips + [(4, 5), (11, 5), (7, 2), (5, 8), (10, 8)]
    for (cx, cy) in pads:                                      # back: dark, wider
        for oy in range(-2, 2):
            for ox in range(-2, 3):
                if style == "flat" and oy > 0:
                    continue
                if abs(ox) + abs(oy) <= 3 and r.random() < 0.85:
                    put(cx + ox, cy + oy, lr[1])
    for (cx, cy) in pads:                                      # front: lit leaves
        for (ox, oy) in ((0, -1), (-1, -1), (0, 0), (-1, 0), (1, 0), (0, 1)):
            if style == "flat" and oy > 0:
                continue
            k = 4 if (ox < 0 and oy < 0) else (3 if ox + oy <= 0 else 2)
            put(cx + ox, cy + oy, lr[k])
    for _ in range(4):                                         # loose leaves
        put(int(r.integers(2, 14)), int(r.integers(1, 11)), lr[3])
    if "cherry" in name:                                       # pale blossom dots
        for (cx, cy) in pads[:5]:
            put(cx, cy - 1, (255, 236, 246))
    if style != "flat":
        for y in range(11, 16):                                # keep the trunk in front
            put(7, y, br[3] if "birch" in name else br[2])
    return tex(rgb, a.astype(np.uint8), np.where(a > 0, 0.6, 0), rough=200, sss=120)


# ------------------------------------------------------------------ lilac
def lilac_bottom(t):
    r = rng_of("lilac_bottom8")
    petal = [(124, 70, 150), (170, 104, 196), (210, 150, 228), (240, 206, 250)]
    rgb, a = t.rgb.astype(float), t.alpha.copy()
    stems = np.argwhere(a > 0)
    stems = stems[stems[:, 0] < 9]
    for k in range(min(6, len(stems))):
        y, x = stems[int(r.integers(len(stems)))]
        for (ox, oy, c) in ((0, -2, 3), (0, -1, 2), (-1, -1, 2), (1, -1, 1), (0, 0, 2), (-1, 0, 1),
                            (1, 0, 1), (0, 1, 0), (-1, 1, 0), (1, 1, 0)):
            xx_, yy_ = x + ox, y + oy
            if 0 <= xx_ < N and 0 <= yy_ < N:
                rgb[yy_, xx_] = petal[c]
                a[yy_, xx_] = 255
    t.rgb = np.clip(rgb, 0, 255).astype(np.uint8)
    t.alpha = a
    return t


# ------------------------------------------------------------------ vault
def vault(face, ominous, state):
    """face: top/front/side/bottom; state: off/on/ejecting"""
    stone = [(86, 90, 80), (112, 116, 104), (140, 144, 130)] if not ominous else [(78, 82, 60), (104, 108, 80), (132, 134, 100)]
    steel = [(26, 40, 52), (40, 60, 76), (60, 86, 104), (90, 120, 138)]
    glow = [(220, 110, 30), (255, 170, 60), (255, 220, 140)] if not ominous else [(30, 120, 200), (70, 180, 240), (170, 230, 255)]
    r = rng_of(f"vault_{face}_{ominous}")
    rgb = np.array(steel[1], float) * np.ones((N, N, 3))
    frame = (xx < 2) | (yy < 2) | (xx > 13) | (yy > 13)
    k = (r.random((N, N)) * 3).astype(int)
    rgb[frame] = np.array(stone, float)[k][frame]
    rgb[(xx == 0) | (yy == 0)] = stone[2]
    rgb[(xx == 15) | (yy == 15)] = stone[0]
    emis = np.zeros((N, N))
    inner = ~frame
    for (bx, by) in ((1, 1), (14, 1), (1, 14), (14, 14)):        # corner bolts
        rgb[by, bx] = (200, 204, 190) if not ominous else (190, 190, 150)
        if bx + 1 < N and by + 1 < N:
            rgb[min(15, by + 1), min(15, bx + 1)] = stone[0]
    if face == "top":
        if state == "ejecting":
            d = np.maximum(np.abs(xx - 7.5), np.abs(yy - 7.5))
            depth = np.clip((5.5 - d) / 3.0, 0, 1)
            rgb[inner] = (np.array(steel[0], float) * (1 - depth[..., None]) + np.array((8, 6, 14), float) * depth[..., None])[inner]
            lip = inner & (d > 4.5)
            rgb[lip] = steel[2]
            rgb[lip & ((xx + yy) >= 15)] = steel[0]                # the far lip in shadow
            rgb[lip & ((xx + yy) < 13)] = steel[3]                 # the near lip catching light
        else:
            rgb[inner] = steel[2]
            bars = inner & ((np.abs(xx - 7.5) < 1) | (np.abs(yy - 7.5) < 1))
            rgb[bars] = steel[3]
            rgb[inner & ((xx == 2) | (yy == 2))] = steel[3]
            rgb[inner & ((xx == 13) | (yy == 13))] = steel[0]
            rgb[7:9, 7:9] = steel[0]                            # the lid's lock
            rgb[7, 7] = (230, 200, 120) if not ominous else (150, 210, 240)
            for (rx, ry) in ((4, 4), (11, 4), (4, 11), (11, 11)):  # rivets on the lid
                rgb[ry, rx] = steel[3]
                rgb[ry + 1, rx + 1] = steel[0]
    elif face in ("front", "side"):
        for x in (3, 5, 10, 12):                                # vertical steel ribs
            rgb[2:12, x] = steel[3]
            rgb[2:12, x + 1] = steel[0]
        if face == "front":
            rgb[4:9, 7:9] = steel[0]                            # key slot
            rgb[4, 7:9] = steel[3]
            rgb[6, 7] = (10, 10, 14)
        lit = state in ("on", "ejecting")
        for y in (2, 11):                                       # panel seams with rivets
            rgb[y, 2:14] = steel[0]
            for x in (2, 7, 13):
                rgb[y, x] = steel[3]
        for x in range(2, 14):                                  # the light strip at the foot, brightest in the middle
            mid = 1 - abs(x - 7.5) / 6.5
            rgb[12, x] = (glow[1] if mid > 0.5 else glow[0]) if lit else steel[0]
            rgb[13, x] = (glow[2] if mid > 0.6 else glow[1]) if lit else steel[0]
            emis[12:14, x] = (150 + 90 * mid) if lit else 0
        if face == "front" and lit:
            rgb[5, 7] = glow[2] if state == "ejecting" else glow[1]
            emis[5, 7] = 220
    else:                                                       # bottom
        rgb[inner] = steel[1]
        rgb[inner & ((xx + yy) % 4 == 0)] = steel[0]
    t = tex(rgb, None, np.where(frame, 0.8, 0.5), rough=110, metal=np.where(frame, 0, 180))
    t.emis = emis
    return t


def fill_gaps(t):
    """Close holes inside a crown: any empty pixel that cannot reach the edge of
    the picture through empty pixels is enclosed by leaves, so it is filled with
    a shaded leaf tone."""
    a = t.alpha > 0
    outside = np.zeros((N, N), bool)
    stack = [(y, x) for y in range(N) for x in (0, N - 1)] + [(y, x) for x in range(N) for y in (0, N - 1)]
    while stack:
        y, x = stack.pop()
        if 0 <= y < N and 0 <= x < N and not a[y, x] and not outside[y, x]:
            outside[y, x] = True
            stack += [(y + 1, x), (y - 1, x), (y, x + 1), (y, x - 1)]
    hole = ~a & ~outside
    rgb = t.rgb.astype(float)
    for y, x in zip(*np.nonzero(hole)):
        cs = [rgb[y + dy, x + dx] for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1))
              if 0 <= y + dy < N and 0 <= x + dx < N and a[y + dy, x + dx]]
        rgb[y, x] = (min(cs, key=lambda c: c.sum()) if cs else rgb[y, x]) * 0.9
    a = a | hole
    t.rgb = np.clip(rgb, 0, 255).astype(np.uint8)
    t.alpha = np.where(a, 255, 0).astype(np.uint8)
    t.height = np.where(a, np.maximum(t.height, 0.5), 0)
    return t


def build(out, flip, variations):
    for nm in [k for k in out if k.startswith("bubble_column")]:
        out[nm] = recolour(bubbles(recolour(out[nm], nm)), nm)   # keep the new bubbles, in the game's blues
    for nm, (leaf, bark, style) in SAPLINGS.items():
        if nm in STATS:
            out[nm] = fill_gaps(sapling(nm, leaf, bark, style))
    if "double_plant_syringa_bottom" in out:
        out["double_plant_syringa_bottom"] = lilac_bottom(out["double_plant_syringa_bottom"])
    for om in (False, True):
        sfx = "_ominous" if om else ""
        pairs = {f"vault_top{sfx}": ("top", "off"), f"vault_top_ejecting{sfx}": ("top", "ejecting"),
                 f"vault_front_off{sfx}": ("front", "off"), f"vault_front_on{sfx}": ("front", "on"),
                 f"vault_front_ejecting{sfx}": ("front", "ejecting"), f"vault_side_off{sfx}": ("side", "off"),
                 f"vault_side_on{sfx}": ("side", "on"), f"vault_bottom{sfx}": ("bottom", "off")}
        for nm, (face, state) in pairs.items():
            if nm in STATS:
                out[nm] = vault(face, om, state)
