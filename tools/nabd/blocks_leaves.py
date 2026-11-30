"""Leaves redrawn so a tree reads as foliage, not a flat green cube.

The old leaves covered about 95% of the face, so in the world a canopy looked
like a solid block.  These are built from two layers of small leaves - a dark
back layer, then lighter front leaves each lit on the upper-left and shaded on
the lower-right - and stop once they cover as much of the face as the game's
own leaves do (each kind has its own density: birch is airy, mangrove dense).
Spruce uses short needles.  The *_opaque copies (Fast graphics) fill the gaps
with the darkest tone; *_carried are the inventory pictures in full colour."""
import os

import numpy as np
from PIL import Image

from .core import N, STATS, Tex, rng_of, vramp

VAN = "/home/user/mojang/bedrock-samples/resource_pack/textures/blocks/"

BASES = ["leaves_oak", "leaves_birch", "leaves_spruce", "leaves_jungle", "leaves_acacia", "leaves_big_oak",
         "mangrove_leaves", "cherry_leaves", "azalea_leaves", "pale_oak_leaves",
         "yellow_poplar_leaves", "orange_poplar_leaves", "red_poplar_leaves"]


def game_holes(name):
    for ext in (".tga", ".png"):
        if os.path.exists(VAN + name + ext):
            a = np.array(Image.open(VAN + name + ext).convert("RGBA"))[..., 3][:N]
            return float((a == 0).mean())
    return 0.25


def is_grey(name):
    m = STATS[name]["mean"]
    return abs(m[0] - m[1]) < 8 and abs(m[1] - m[2]) < 8


LEAF = [[0, 1, 1, 0], [1, 1, 1, 1], [0, 1, 1, 0]]          # a small leaf, 4x3
LEAF_V = [[0, 1, 0], [1, 1, 1], [1, 1, 1], [0, 1, 0]]       # the same leaf turned
NEEDLE = [[1], [1], [1]]


def foliage(name, ramp, holes, needles=False):
    r = rng_of(name + "_leaves8")
    idx = np.full((N, N), -1)
    shapes = [NEEDLE] if needles else [LEAF, LEAF_V, [[1, 1], [1, 1]]]
    cover_goal = 1.0 - holes

    def stamp(shape, x0, y0, tone, lit=True):
        h, w = len(shape), len(shape[0])
        for j in range(h):
            for i in range(w):
                if not shape[j][i]:
                    continue
                y, x = (y0 + j) % N, (x0 + i) % N
                t = tone
                if lit and (j == 0 or i == 0) and shape[j][i]:
                    t += 1                                   # lit upper-left edge
                if lit and (j == h - 1 or i == w - 1):
                    t -= 1                                   # shaded lower-right edge
                idx[y, x] = max(0, min(len(ramp) - 1, t))

    # back layer: darker leaves, about 60% of the goal
    tries = 0
    while (idx >= 0).mean() < cover_goal * 0.6 and tries < 2000:
        tries += 1
        s = shapes[int(r.integers(len(shapes)))]
        stamp(s, int(r.integers(N)), int(r.integers(N)), 1, lit=False)
    # front layer: lighter, lit leaves until the face is covered as much as the game's
    tries = 0
    while (idx >= 0).mean() < cover_goal and tries < 4000:
        tries += 1
        s = shapes[int(r.integers(len(shapes)))]
        stamp(s, int(r.integers(N)), int(r.integers(N)), int(r.choice([2, 3, 3])), lit=True)
    alpha = np.where(idx >= 0, 255, 0).astype(np.uint8)
    rgb = np.array(ramp, float)[np.clip(idx, 0, len(ramp) - 1)]
    hgt = np.where(idx >= 0, 0.3 + 0.12 * idx, 0)
    return Tex(np.clip(rgb, 0, 255).astype(np.uint8), hgt, alpha=alpha, rough=205, sss=140, bump=0.9)


def build(out, flip, variations):
    for nm in BASES:
        if nm not in STATS or nm not in out:
            continue
        grey = is_grey(nm)
        ramp = vramp(nm, 5, grey=True, contrast=0.46) if grey else vramp(nm, 5, contrast=0.46)
        needles = "spruce" in nm
        t = foliage(nm, ramp, game_holes(nm), needles)
        out[nm] = t
        if nm + "_opaque" in STATS:
            o = t.copy()
            dark = (np.array(ramp[0], float) * 0.75).astype(np.uint8)
            o.rgb = np.where((o.alpha == 0)[..., None], dark, o.rgb)
            o.alpha = np.full((N, N), 255, np.uint8)
            out[nm + "_opaque"] = o
        if nm + "_carried" in STATS:
            cr = vramp(nm + "_carried", 5, contrast=0.46)
            out[nm + "_carried"] = foliage(nm, cr, game_holes(nm + "_carried"), needles)
