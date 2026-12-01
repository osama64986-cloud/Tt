"""Grass block top (grass_top, grey for biome tint, and grass_carried, the green
inventory/carried picture).  Runs last in the build, so it has the final word on
these two textures.  Owned by the grass-top redesign; nothing else edits it.

Design ("tufts"): a calm lawn of two soft tones in broad, gentle patches, with
little grass tufts spread evenly over it.  Each tuft is a small fan of three
blades - a bright tip, a mid body, a shaded root - so a field reads as many
clean cartoon clumps lit from the upper left rather than as noise.  A few tiny
clover leaves add life.  The same tone map is painted grey (biome tint) and
green (carried).  Everything wraps at the edges, so fields tile seamlessly."""
import numpy as np

from .core import N, Tex, make_ramp, rng_of

yy, xx = np.mgrid[0:N, 0:N]
GREY_MEAN = 151.0                       # keep the biome tint's brightness where it was
CARRIED = (79, 134, 31)


def soft_field(r, k=2):
    """broad, tileable two-tone variation built from a couple of low sine waves"""
    f = np.zeros((N, N))
    for _ in range(k):
        fx, fy = int(r.integers(1, 3)), int(r.integers(1, 3))
        ph = r.uniform(0, 2 * np.pi)
        f += np.sin(2 * np.pi * (fx * xx + fy * yy) / N + ph)
    return f / k


def jittered_points(r, cells=3, jitter=1.6):
    """evenly spread points: one per cell of a cells x cells grid, nudged a little"""
    pts = []
    step = N / cells
    for j in range(cells):
        for i in range(cells):
            x = (i + 0.5) * step + r.uniform(-jitter, jitter) + (step / 2 if j % 2 else 0)
            y = (j + 0.5) * step + r.uniform(-jitter, jitter)
            pts.append((int(round(x)) % N, int(round(y)) % N))
    return pts


# tone indices: 0 deep shade .. 5 bright tip
TUFT = [  # (dx, dy, tone): three blades fanning out of a shaded root, tips lit
    (0, -3, 5), (0, -2, 4), (0, -1, 4),          # middle blade
    (-2, -2, 5), (-1, -1, 4),                    # left blade leaning out
    (2, -2, 4), (1, -1, 3),                      # right blade, a little in shadow
    (-1, 0, 1), (0, 0, 1), (1, 0, 1),            # root shadow
]


def design_tufts(seed="grass_tufts9"):
    r = rng_of(seed)
    idx = np.where(soft_field(r) > 0.15, 3, 2)
    pts = jittered_points(r, 3, 2.0)
    r.shuffle(pts)
    for (x, y) in pts[:6]:
        flip = r.random() < 0.5
        for dx, dy, t in TUFT:
            dx = -dx if flip else dx
            idx[(y + dy) % N, (x + dx) % N] = t
    # a few single blades between the tufts
    for (x, y) in pts[6:]:
        idx[y % N, x % N] = 4
        idx[(y + 1) % N, x % N] = 1
    # one tiny clover
    x, y = int(r.integers(N)), int(r.integers(N))
    for dx, dy, t in ((0, 0, 4), (1, 0, 5), (0, 1, 4), (1, 1, 1)):
        idx[(y + dy) % N, (x + dx) % N] = t
    return idx


def design_strokes(seed="grass_strokes9"):
    r = rng_of(seed)
    idx = np.where(soft_field(r) > 0.1, 3, 2)
    for (x, y) in jittered_points(r, 4, 1.0):
        for k, t in enumerate((5, 4, 3)):                      # short diagonal blade, lit at the top-left
            idx[(y + k) % N, (x + k) % N] = t
        idx[(y + 3) % N, (x + 3) % N] = 1
    return idx


def design_clover(seed="grass_clover9"):
    r = rng_of(seed)
    idx = np.where(soft_field(r) > 0.0, 3, 2)
    leaf = [(0, 0, 5), (1, 0, 4), (0, 1, 4), (1, 1, 3), (2, 1, 4), (1, 2, 4), (2, 2, 3), (1, 3, 1), (2, 3, 1)]
    for (x, y) in jittered_points(r, 3, 1.5):
        for dx, dy, t in leaf:
            idx[(y + dy) % N, (x + dx) % N] = t
    return idx


def paint(idx, base, contrast):
    ramp = np.array(make_ramp(base, 6, contrast, sat=1.0, warm=0.0), float)
    return ramp[np.clip(idx, 0, 5)]


def grey_top(idx):
    rgb = paint(idx, (151, 151, 151), 0.48)
    rgb = rgb * (GREY_MEAN / rgb.mean())
    return np.clip(rgb, 0, 255)


def green_top(idx):
    rgb = paint(idx, CARRIED, 0.5)
    rgb = rgb * (np.array(CARRIED, float) / rgb.reshape(-1, 3).mean(0)) ** 0.5 * np.array(CARRIED, float) ** 0
    return np.clip(rgb, 0, 255)


def tex(rgb, idx):
    return Tex(np.clip(rgb, 0, 255).astype(np.uint8), 0.35 + 0.1 * idx, rough=225, sss=60, bump=0.9)


DESIGNS = {"tufts": design_tufts, "strokes": design_strokes, "clover": design_clover}
CHOSEN = "tufts"


def build(out, flip, variations):
    idx = DESIGNS[CHOSEN]()
    out["grass_top"] = tex(grey_top(idx), idx)
    out["grass_carried"] = tex(green_top(idx), idx)
