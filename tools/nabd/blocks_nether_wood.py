"""Nether wood made into one matching set.

Stem sides: the old ones were neon stripes running straight up, unlike the
ringed tops and the plain stripped wood.  Now the dark skin of the stem carries
wavy veins that twist around it (red on crimson, teal on warped), with a soft
glow that travels up them over the animation.  The skin colour is the same one
used for the rim of the cut ends.

Stripped stems and planks keep their drawing but take the game's calmer
palette, so stem, cut end, stripped wood and planks sit together."""
import numpy as np

from .blocks_refresh6 import recolour
from .core import N, STATS, Tex, fbm, rng_of, shift, stack_frames, vbase

yy, xx = np.mgrid[0:N, 0:N]

SETS = {
    "crimson": dict(side="huge_fungus/crimson_log_side", strip="huge_fungus/stripped_crimson_stem_side",
                    planks="huge_fungus/crimson_planks",
                    vein=[(96, 14, 20), (150, 24, 30), (196, 44, 44), (236, 92, 70)]),
    "warped": dict(side="huge_fungus/warped_stem_side", strip="huge_fungus/stripped_warped_stem_side",
                   planks="huge_fungus/warped_planks",
                   vein=[(14, 84, 82), (22, 128, 122), (40, 176, 160), (110, 226, 200)]),
}


def stem_side(kind, frames):
    s = SETS[kind]
    r = rng_of(kind + "_stem7")
    skin = shift(vbase(s["side"]), dv=-0.04)
    sk = [shift(skin, dv=-0.06), skin, shift(skin, dv=0.05), shift(skin, dv=0.1)]
    g = fbm(r, ((2, 1.0), (16, 0.6)), sx=1, sy=6)                # fine vertical grain in the skin
    base_idx = np.clip(1 + (g > 0.62) - (g < 0.3), 0, 3)
    # three smooth veins, two pixels wide, winding around the stem; the slope never
    # passes one pixel per row, so each vein stays one clean unbroken line
    vein = np.zeros((N, N), int) - 1                              # vein id per pixel
    side = np.zeros((N, N), int)                                 # 0 left (lit) pixel, 1 right (shaded)
    along = np.zeros((N, N))
    for k in range(3):
        x0 = k * 16 / 3 + r.uniform(0, 2)
        a, ph = r.uniform(1.6, 2.4), r.uniform(0, 2 * np.pi)
        for y in range(N):
            x = int(np.round(x0 + a * np.sin(2 * np.pi * y / N + ph)))
            for j in (0, 1):
                vein[y, (x + j) % N] = k
                side[y, (x + j) % N] = j
                along[y, (x + j) % N] = y / N
    edge = np.zeros((N, N), bool)
    out = []
    for f in range(frames):
        rgb = np.array(sk, float)[base_idx]
        rgb[edge] = sk[0]
        emis = np.zeros((N, N))
        wave = 0.5 + 0.5 * np.sin(2 * np.pi * (along + f / frames) * 2)
        on = vein >= 0
        lvl = np.clip((0.6 + 1.8 * wave).astype(int), 0, 2)
        rgb[on] = np.array(s["vein"], float)[np.clip(lvl + 1 - side, 0, 3)][on]
        emis[on] = (20 + 50 * wave)[on]
        hgt = np.where(on, 0.85, 0.45)
        t = Tex(np.clip(rgb, 0, 255).astype(np.uint8), hgt, rough=200, bump=1.1)
        t.emis = emis
        out.append(t)
    return stack_frames(out)


def build(out, flip, variations):
    for kind, s in SETS.items():
        n = STATS[s["side"]]["size"][1] // N
        out[s["side"]] = stem_side(kind, n)
        for nm in (s["strip"],):
            if nm in out:
                out[nm] = recolour(out[nm], nm)
