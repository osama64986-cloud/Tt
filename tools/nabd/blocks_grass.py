"""Grass block top (grass_top, grey for biome tint, and grass_carried, the green
inventory/carried picture).  Runs last in the build, so it has the final word on
these two textures.

Same look as before - the same calm lawn in the same four tones - but drawn so a
whole field of it does not show a grid: the old tile had one large dark patch in
the same place on every block and its little marks sat in rows, so a field read
as a repeated pattern.  Here there is no large patch; small blade marks (a lit
tip over a shaded root) are spread evenly over the tile on a jittered grid, with
a few small soft shade spots between them, all wrapping across the edges."""
import numpy as np

from .core import N, Tex, rng_of

# the lawn's own four tones (unchanged): shade-dark, shade, base, light
GREY = [(132, 132, 132), (145, 145, 145), (157, 157, 157), (168, 168, 168)]
GREEN = [(60, 116, 16), (74, 128, 26), (84, 139, 35), (95, 150, 45)]


def lawn_idx(seed="grass_lawn9"):
    r = rng_of(seed)
    idx = np.full((N, N), 2)
    # soft shade spots: small, rounded, spread evenly (one per 8x8 quarter, jittered)
    for qy in (0, 8):
        for qx in (0, 8):
            cx, cy = qx + int(r.integers(1, 7)), qy + int(r.integers(1, 7))
            for (ox, oy) in ((0, 0), (1, 0), (0, 1), (1, 1), (-1, 0), (2, 1), (0, 2), (1, 2)):
                if r.random() < 0.8:
                    idx[(cy + oy) % N, (cx + ox) % N] = 1
    # blade marks: one per 4x4 cell, jittered; a lit tip over a shaded root
    for cy in range(0, N, 4):
        for cx in range(0, N, 4):
            x = (cx + int(r.integers(0, 4))) % N
            y = (cy + int(r.integers(0, 4))) % N
            idx[y, x] = 3
            idx[(y + 1) % N, x] = 1
            if r.random() < 0.3:
                idx[(y + 2) % N, x] = 0                    # a darker root on some
            if r.random() < 0.15:                             # a second blade leaning beside it
                x2 = (x + (1 if r.random() < 0.5 else -1)) % N
                idx[(y + 1) % N, x2] = 3
                idx[(y + 2) % N, x2] = 1
    return idx


def build(out, flip, variations):
    idx = lawn_idx()
    hgt = 0.4 + 0.1 * idx
    out["grass_top"] = Tex(np.array(GREY, np.uint8)[idx], hgt, rough=230, sss=60, bump=0.8)
    out["grass_carried"] = Tex(np.array(GREEN, np.uint8)[idx], hgt, rough=230, sss=60, bump=0.8)
