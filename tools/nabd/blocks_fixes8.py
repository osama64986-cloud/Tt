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
    r = rng_of(name + "_8")
    lr = make_ramp(leaf, 4, 0.42)
    br = make_ramp(bark, 3, 0.35)
    rgb, a = np.zeros((N, N, 3)), np.zeros((N, N))

    def put(x, y, c):
        if 0 <= x < N and 0 <= y < N:
            rgb[y, x] = c
            a[y, x] = 255
    top = 9 if style != "tiers" else 4
    for y in range(top, 16):                                  # stem, two pixels
        put(7, y, br[2])
        put(8, y, br[1])
        if "birch" in name and y % 3 == 0:
            put(8, y, (50, 48, 44))                            # birch marks
    tips = []
    if style == "tiers":
        for k, (y, hw) in enumerate(((4, 2), (7, 4), (10, 5), (12, 6))):
            for x in range(8 - hw, 8 + hw):
                put(x, y, lr[3] if x < 8 else lr[2])
                if y + 1 < 16 and abs(x - 7.5) < hw - 1:
                    put(x, y + 1, lr[1])
        put(7, 2, lr[3])
        put(8, 3, lr[2])
        put(7, 3, lr[3])
    else:
        # twigs fork from the top of the stem
        for dx, dy, n in ((-1, -1, 4), (1, -1, 4), (0, -1, 3)):
            x, y = 7.5, float(top)
            for _ in range(n):
                x += dx * r.uniform(0.6, 1.0)
                y += dy
                put(int(round(x)), int(y), br[1])
            tips.append((int(round(x)), int(y)))
        clusters = tips + [(int(r.integers(3, 13)), int(r.integers(2, 9))) for _ in range(6)]
        clusters += [(5, 11), (10, 12)]                      # a few leaves low on the stem
        if style == "flat":
            clusters = [(x, min(y, 5)) for (x, y) in clusters]
        for (cx, cy) in clusters:                            # leaf clusters, lit upper-left
            for (ox, oy) in ((0, 0), (1, 0), (-1, 0), (0, -1), (1, -1), (0, 1), (-1, 1), (1, 1)):
                if style == "flat" and oy > 0:
                    continue
                k = 3 if (ox <= 0 and oy <= 0) else (2 if ox + oy <= 0 else 1)
                put(cx + ox, cy + oy, lr[k])
    return tex(rgb, a.astype(np.uint8), np.where(a > 0, 0.6, 0), rough=200, sss=120)


# ------------------------------------------------------------------ lilac
def lilac_bottom(t):
    r = rng_of("lilac_bottom8")
    petal = [(150, 90, 170), (196, 130, 210), (228, 176, 236)]
    rgb, a = t.rgb.astype(float), t.alpha.copy()
    stems = np.argwhere(a > 0)
    stems = stems[stems[:, 0] < 9]
    for k in range(min(5, len(stems))):
        y, x = stems[int(r.integers(len(stems)))]
        for (ox, oy, c) in ((0, 0, 1), (1, 0, 2), (0, -1, 2), (-1, 0, 1), (0, 1, 0), (1, 1, 0)):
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
    if face == "top":
        if state == "ejecting":
            d = np.maximum(np.abs(xx - 7.5), np.abs(yy - 7.5))
            rgb[inner] = (12, 10, 18)                           # open mouth
            rgb[inner & (d > 4.5)] = steel[0]
            rgb[inner & (d > 4.5) & ((xx + yy) < 15)] = steel[2]
        else:
            rgb[inner] = steel[2]
            bars = inner & ((np.abs(xx - 7.5) < 1) | (np.abs(yy - 7.5) < 1))
            rgb[bars] = steel[3]
            rgb[inner & ((xx == 2) | (yy == 2))] = steel[3]
            rgb[inner & ((xx == 13) | (yy == 13))] = steel[0]
            rgb[7:9, 7:9] = steel[0]                            # the lid's lock
    elif face in ("front", "side"):
        for x in (3, 5, 10, 12):                                # vertical steel ribs
            rgb[2:12, x] = steel[3]
            rgb[2:12, x + 1] = steel[0]
        if face == "front":
            rgb[4:9, 7:9] = steel[0]                            # key slot
            rgb[4, 7:9] = steel[3]
            rgb[6, 7] = (10, 10, 14)
        lit = state in ("on", "ejecting")
        for x in range(2, 14):                                  # the light strip at the foot
            rgb[12, x] = glow[0] if lit else steel[0]
            rgb[13, x] = glow[1 if x % 2 else 2] if lit else steel[0]
            emis[12:14, x] = 200 if lit else 0
        if face == "front" and lit:
            rgb[5, 7] = glow[2] if state == "ejecting" else glow[1]
            emis[5, 7] = 220
    else:                                                       # bottom
        rgb[inner] = steel[1]
        rgb[inner & ((xx + yy) % 4 == 0)] = steel[0]
    t = tex(rgb, None, np.where(frame, 0.8, 0.5), rough=110, metal=np.where(frame, 0, 180))
    t.emis = emis
    return t


def build(out, flip, variations):
    for nm in [k for k in out if k.startswith("bubble_column")]:
        out[nm] = recolour(out[nm], nm)
    for nm, (leaf, bark, style) in SAPLINGS.items():
        if nm in STATS:
            out[nm] = sapling(nm, leaf, bark, style)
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
