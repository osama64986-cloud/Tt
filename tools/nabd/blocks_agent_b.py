"""Agent fix pass (b): textures redrawn after the audit.  Each entry here overrides
earlier modules; blocks_grass still runs after this.

Most of these are model textures (plants, crops, doors, shelves, eggs...) that
must fit the game's model, so they follow the game's own layout and see-through
map.  Each one is redrawn in our house style: the game's areas are split into
materials (leaf, petal, wood, metal...) and every material is drawn in a few
clean flat tones of our own palette, light from the upper-left, lonely pixels
tidied away."""
import colorsys

import numpy as np

from .blocks_refresh6 import vanilla_image
from .core import N, STATS, Tex, make_ramp, stack_frames


def C(*cols):
    return np.array(cols, float)


# our plant greens (the same five tones the pack's flowers and crops use)
PLANT = C((37, 121, 20), (44, 133, 20), (54, 141, 34), (74, 169, 44), (89, 187, 58), (122, 206, 82))


# ------------------------------------------------------------------ helpers
def game(name):
    im = vanilla_image(name)
    return None if im is None else np.array(im).astype(float)


def hsv(rgb):
    r, g, b = rgb[..., 0] / 255, rgb[..., 1] / 255, rgb[..., 2] / 255
    mx, mn = np.maximum(np.maximum(r, g), b), np.minimum(np.minimum(r, g), b)
    d = mx - mn + 1e-9
    h = np.where(mx == r, ((g - b) / d) % 6, np.where(mx == g, (b - r) / d + 2, (r - g) / d + 4)) * 60
    s = np.where(mx > 0, (mx - mn) / (mx + 1e-9), 0)
    return h, s, mx


def ramp(base, k=5, contrast=0.42, **kw):
    return C(*make_ramp(tuple(int(c) for c in base), k, contrast, **kw))


def tidy(idx, mask, rounds=2, keep=None):
    """a pixel unlike all four same-material neighbours follows them"""
    for _ in range(rounds):
        nb = np.stack([np.roll(idx, 1, 0), np.roll(idx, -1, 0), np.roll(idx, 1, 1), np.roll(idx, -1, 1)])
        nm = np.stack([np.roll(mask, 1, 0), np.roll(mask, -1, 0), np.roll(mask, 1, 1), np.roll(mask, -1, 1)])
        same = nm.sum(0)
        nbv = np.where(nm, nb, idx[None])
        lone = mask & (same >= 3) & (nbv != idx[None]).all(0)
        if keep is not None:
            lone &= ~keep
        med = np.sort(nbv, 0)[1]
        idx = np.where(lone, med, idx)
    return idx


# calm tone splits: most of a material sits in its middle tones, the extremes
# are kept for real edges (frames, seams, rims)
AUTO_CUTS = {3: [15, 85], 4: [8, 35, 88], 5: [6, 20, 76, 95], 6: [5, 14, 30, 84, 96]}


class G:
    """A game texture split into materials and redrawn in our tones.
    mats: list of (selector(h, s, v, rgb) -> mask, palette dark->light) in priority
    order; pixels no selector takes go to the last material."""

    def __init__(self, name, mats, rounds=2, lo=4, hi=96, frame=False, soft=0.0, cuts=None):
        v = game(name)
        if frame:
            v = v[:v.shape[1]]
        self.name = name
        self.src = v
        self.a = v[..., 3].astype(np.uint8)
        self.H, self.W = self.a.shape
        rgb = v[..., :3]
        h, s, val = hsv(rgb)
        op = self.a > 0
        lab = np.full(self.a.shape, -1)
        for i, (sel, pal) in enumerate(mats):
            m = op & (lab < 0)
            if sel is not None:
                m &= sel(h, s, val, rgb)
            lab[m] = i
        lab[op & (lab < 0)] = len(mats) - 1
        self.lab = lab
        lum = rgb @ [0.3, 0.59, 0.11]
        if soft:
            # calm the game's grain: each pixel leans toward its same-material neighbours
            acc, cnt = lum.copy(), np.ones(lum.shape)
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                same = np.roll(lab, (dy, dx), (0, 1)) == lab
                acc += np.where(same, np.roll(lum, (dy, dx), (0, 1)), 0)
                cnt += same
            lum = lum * (1 - soft) + soft * acc / cnt
        idx = np.zeros(self.a.shape, int)
        out = np.zeros(rgb.shape)
        for i, (sel, pal) in enumerate(mats):
            m = lab == i
            if not m.any():
                continue
            if isinstance(pal, str):                          # "keep": the game's own colours (tiny multi-colour details)
                out[m] = rgb[m]
                continue
            pal = np.asarray(pal, float)
            k = len(pal)
            cc = AUTO_CUTS.get(k) if cuts == "auto" else cuts
            if cc is not None and m.sum() > 12:
                ii = np.searchsorted(np.percentile(lum[m], cc[:k - 1]), lum)
            else:
                a, b = np.percentile(lum[m], lo), np.percentile(lum[m], hi)
                t = np.clip((lum - a) / max(1.0, b - a), 0, 0.999)
                ii = (t * k).astype(int)
            ii = tidy(ii, m, rounds) if rounds else ii
            idx[m] = ii[m]
            out[m] = pal[np.clip(ii[m], 0, k - 1)]
        self.idx = idx
        self.rgb = out
        self.mats = mats

    def tex(self, rough=200, metal=0, sss=0, emis=None, hgt=None):
        if hgt is None:
            hgt = np.where(self.a > 0, 0.35 + 0.08 * self.idx, 0.0)
        t = Tex(np.clip(self.rgb, 0, 255).astype(np.uint8), np.clip(hgt, 0, 1), alpha=self.a,
                rough=rough, metal=metal, sss=sss)
        if emis is not None:
            t.emis = emis
        return t


def green(h, s, v, rgb):
    return (h > 55) & (h < 170) & (s > 0.18)


def hue_in(a, b, smin=0.2):
    def f(h, s, v, rgb):
        hh = h if a < b else (h + 360 - a) % 360 + a
        return (((h >= a) & (h <= b)) if a < b else ((h >= a) | (h <= b))) & (s >= smin)
    return f


def pale(smax=0.2, vmin=0.6):
    return lambda h, s, v, rgb: (s < smax) & (v > vmin)


def anything(h, s, v, rgb):
    return np.ones(h.shape, bool)


# ------------------------------------------------------------------ 5: small flowers
def petals(*cols):
    """a clean 4-tone petal ramp from a mid colour"""
    return ramp(cols[0], 4, 0.5) if len(cols) == 1 else C(*cols)


FLOWERS = {
    "flower_dandelion": [(hue_in(35, 62, 0.3), C((200, 126, 6), (238, 174, 14), (255, 210, 36), (255, 236, 104)))],
    "flower_rose": [(hue_in(330, 20, 0.3), C((130, 10, 20), (186, 22, 26), (226, 40, 36), (250, 86, 70)))],
    "flower_rose_blue": [(hue_in(170, 260, 0.25), C((24, 96, 170), (40, 140, 214), (80, 186, 240), (150, 222, 255)))],
    "flower_tulip_red": [(hue_in(330, 25, 0.35), C((150, 14, 20), (206, 28, 30), (238, 52, 44), (255, 112, 92)))],
    "flower_tulip_orange": [(hue_in(15, 50, 0.4), C((200, 84, 10), (238, 120, 20), (255, 160, 40), (255, 204, 100)))],
    "flower_tulip_white": [(pale(0.3, 0.55), C((186, 196, 200), (220, 228, 230), (244, 248, 248), (255, 255, 255)))],
    "flower_tulip_pink": [(lambda h, s, v, r: ((h > 250) | (h < 20)) & (v > 0.6), C((206, 132, 190), (232, 166, 214), (246, 200, 232), (255, 230, 246)))],
    "flower_oxeye_daisy": [(hue_in(35, 65, 0.35), C((220, 150, 10), (250, 200, 30), (255, 236, 90))),
                           (pale(0.25, 0.5), C((196, 204, 208), (226, 232, 234), (248, 250, 250), (255, 255, 255)))],
    "flower_cornflower": [(hue_in(200, 260, 0.3), C((40, 64, 170), (62, 96, 214), (90, 132, 240), (140, 178, 255)))],
    "flower_allium": [(hue_in(250, 330, 0.15), C((126, 66, 176), (160, 98, 210), (192, 136, 234), (222, 182, 250)))],
    "flower_houstonia": [(hue_in(35, 70, 0.3), C((230, 190, 40), (255, 226, 80))),
                         (pale(0.35, 0.5), C((196, 206, 216), (228, 234, 240), (250, 252, 255)))],
    "flower_blue_orchid": [(hue_in(170, 230, 0.3), C((16, 120, 190), (26, 164, 230), (70, 200, 250), (150, 232, 255)))],
    "flower_lily_of_the_valley": [(pale(0.25, 0.55), C((196, 206, 200), (232, 238, 234), (255, 255, 255)))],
    "flower_paeonia": [(lambda h, s, v, r: ((h > 250) | (h < 30)) & (v > 0.5) & (s < 0.6), C((190, 132, 190), (216, 160, 214), (236, 190, 234), (250, 220, 248), (255, 240, 255)))],
    "flower_wither_rose": [(lambda h, s, v, r: (v < 0.32) & ~((h > 55) & (h < 170) & (s > 0.3)), C((22, 18, 18), (40, 32, 30), (60, 50, 44), (84, 70, 60))),
                           (None, C((34, 44, 22), (50, 62, 30), (68, 82, 40), (90, 104, 52)))],
}


def flower(name, extra):
    stem = (green, PLANT[:5])
    mats = list(extra) + [stem, (None, PLANT[:5])]
    g = G(name, mats, rounds=1)
    return g.tex(rough=210, sss=120)


def torchflower():
    mats = [(hue_in(20, 60, 0.45), C((226, 110, 20), (252, 160, 30), (255, 210, 70), (255, 240, 160))),
            (hue_in(270, 340, 0.15), C((92, 40, 120), (132, 62, 160), (170, 96, 196))),
            (hue_in(330, 20, 0.4), C((190, 50, 30), (230, 80, 40))),
            (green, C((20, 84, 66), (28, 112, 84), (44, 140, 104), (70, 170, 124))),
            (None, C((20, 84, 66), (28, 112, 84), (44, 140, 104)))]
    return G("torchflower", mats, rounds=1).tex(rough=200, sss=120)


def eyeblossom(state):
    grey = C((58, 52, 60), (86, 78, 88), (118, 110, 118), (156, 148, 152), (196, 190, 192), (232, 228, 228))
    mats = [(hue_in(15, 50, 0.45), C((220, 110, 20), (250, 150, 40), (255, 196, 90))),
            (None, grey)]
    if state == "dormant":                                     # the closed bud stays a soft grey
        mats[1] = (None, grey[:5])
    g = G("eyeblossom_" + state, mats, rounds=1)
    return g.tex(rough=210, sss=100)


# ------------------------------------------------------------------ plants & crops
GREYT = C((96, 98, 96), (110, 112, 110), (124, 126, 124), (138, 140, 138), (154, 156, 154))   # biome-tinted
OLIVE = C((80, 110, 26), (104, 140, 36), (132, 168, 50), (164, 196, 72))
AZALEA = C((84, 110, 20), (100, 128, 30), (118, 146, 42), (137, 165, 56), (162, 188, 76))
BARK = C((62, 42, 24), (88, 60, 34), (116, 82, 46), (146, 106, 62))
BERRY = C((136, 14, 30), (196, 26, 42), (240, 60, 66), (255, 140, 130))
TEAL = C((12, 96, 90), (18, 126, 112), (34, 158, 136), (70, 192, 164), (120, 224, 196))
CRIMSON = C((96, 8, 16), (132, 14, 22), (172, 28, 28), (212, 56, 40))
EMBER = C((232, 86, 30), (255, 140, 56), (255, 196, 110))


def dark(vmax):
    return lambda h, s, v, r: v < vmax


def brightish(a, b, smin, vmin):
    f = hue_in(a, b, smin)
    return lambda h, s, v, r: f(h, s, v, r) & (v > vmin)


def plant(name, mats, rounds=1, sss=120, rough=210, soft=0.35):
    return G(name, mats, rounds=rounds, soft=soft).tex(rough=rough, sss=sss)


def crops(out):
    carrot = C((196, 84, 12), (236, 124, 22), (255, 166, 52))
    potato = C((150, 110, 48), (196, 152, 80), (228, 190, 112))
    beet = C((112, 14, 32), (160, 26, 42), (204, 48, 56))
    for i in range(4):
        out["carrots_stage_%d" % i] = plant("carrots_stage_%d" % i, [(hue_in(15, 45, 0.6), carrot), (None, PLANT[:5])])
        out["potatoes_stage_%d" % i] = plant("potatoes_stage_%d" % i, [(hue_in(25, 55, 0.25) if i == 3 else None, potato), (None, PLANT[:5])] if i == 3 else [(None, PLANT[:5])])
        out["beetroots_stage_%d" % i] = plant("beetroots_stage_%d" % i, [(hue_in(320, 25, 0.35), beet), (None, PLANT[:5])])
    out["carrots_stage3"] = plant("carrots_stage3", [(hue_in(15, 45, 0.6), carrot), (None, PLANT[:5])])


def cocoa(stage):
    pal = [C((86, 122, 26), (112, 150, 36), (142, 178, 52), (176, 204, 80)),
           C((150, 116, 44), (182, 146, 64), (210, 176, 90), (236, 206, 126)),
           C((112, 54, 22), (150, 82, 38), (186, 116, 60), (220, 152, 92))][stage]
    stem = C((88, 120, 30), (120, 150, 44), (156, 180, 70)) if stage == 0 else C((150, 116, 60), (196, 160, 96), (230, 204, 140))
    g = G("cocoa_stage_%d" % stage, [(None, pal)], rounds=0)
    # the stem is the little top-right sprig: brighter, kept apart from the pod
    m = (g.a > 0) & (np.mgrid[0:g.H, 0:g.W][1] >= 11) & (np.mgrid[0:g.H, 0:g.W][0] <= 4 + stage)
    lumv = g.src[..., :3] @ [0.3, 0.59, 0.11]
    if m.any():
        t = np.clip((lumv - lumv[m].min()) / max(1, np.ptp(lumv[m])), 0, 0.999)
        g.rgb[m] = stem[(t[m] * 3).astype(int)]
    return g.tex(rough=200)


def double_plants(out):
    reds = (hue_in(330, 20, 0.4), C((140, 10, 22), (196, 24, 30), (236, 48, 44), (255, 110, 96)))
    pinks = (lambda h, s, v, r: ((h > 250) | (h < 30)) & (v > 0.55) & (s < 0.55),
             C((196, 136, 200), (222, 166, 224), (240, 196, 242), (252, 228, 252)))
    lilac = (lambda h, s, v, r: (h > 250) & (h < 340) & (v > 0.45) & (s > 0.15),
             C((150, 86, 160), (182, 116, 196), (210, 150, 222), (236, 190, 244)))
    darkleaf = C((24, 84, 22), (34, 104, 26), (46, 126, 32), (66, 152, 42), (86, 178, 56))
    for kind, petal in (("rose", reds), ("paeonia", pinks), ("syringa", lilac)):
        for part in ("bottom", "top"):
            n = "double_plant_%s_%s" % (kind, part)
            out[n] = plant(n, [petal, (None, darkleaf)])
    for part in ("bottom", "top"):
        n = "double_plant_fern_" + part
        out[n] = plant(n, [(None, GREYT[:4])], sss=100)


def vines(out):
    for n in ("cave_vines_body", "cave_vines_head", "cave_vines_body_berries", "cave_vines_head_berries"):
        out[n] = plant(n, [(brightish(18, 50, 0.6, 0.72), C((222, 112, 18), (255, 160, 40), (255, 214, 100))),
                           (lambda h, s, v, r: (h < 50) & (v < 0.5), BARK[:3]),
                           (None, C((70, 108, 24), (96, 136, 32), (126, 164, 46), (160, 192, 70)))])
    for n in ("weeping_vines", "weeping_vines_plant", "weeping_vines_base", "weeping_vines_bottom"):
        if game(n) is not None:
            out[n] = plant(n, [(brightish(5, 45, 0.5, 0.75), EMBER), (None, CRIMSON)], sss=80)
    for n in ("twisting_vines_base", "twisting_vines_bottom", "nether_sprouts"):
        out[n] = plant(n, [(None, TEAL)], sss=80)
    for i in range(4):
        n = "sweet_berry_bush_stage%d" % i
        out[n] = plant(n, [(brightish(330, 25, 0.45, 0.35), BERRY),
                           (None, C((30, 78, 48), (40, 100, 58), (56, 124, 70), (80, 150, 88)))])


def bamboo(out):
    stalk = C((66, 112, 18), (90, 142, 26), (118, 172, 36), (152, 200, 58), (190, 226, 96))
    leaf = C((64, 112, 20), (92, 148, 28), (128, 186, 38), (172, 222, 64))
    out["bamboo_stem"] = plant("bamboo_stem", [(None, stalk)], rounds=1, sss=40)
    for n in ("bamboo_leaf", "bamboo_singleleaf", "bamboo_small_leaf"):
        out[n] = plant(n, [(None, leaf)])
    out["bamboo_sapling"] = plant("bamboo_sapling", [(lambda h, s, v, r: (h < 50) | (s < 0.2), BARK), (None, leaf)])


def dripleaf(out):
    for n in ("small_dripleaf_top", "small_dripleaf_side", "small_dripleaf_stem_top", "small_dripleaf_stem_bottom",
              "big_dripleaf_top", "big_dripleaf_side1", "big_dripleaf_side2", "big_dripleaf_stem"):
        out[n] = plant(n, [(None, OLIVE)], rounds=1)


def bushes(out):
    out["bush"] = plant("bush", [(None, GREYT)])
    out["firefly_bush"] = plant("firefly_bush", [(lambda h, s, v, r: (h < 45) & (s > 0.3), C((110, 76, 34), (150, 108, 52), (190, 146, 76))),
                                                 (None, C((46, 56, 22), (70, 82, 30), (98, 110, 40), (130, 140, 54)))])
    for n in ("azalea_plant", "potted_azalea_bush_plant", "potted_flowering_azalea_bush_plant"):
        out[n] = plant(n, [(hue_in(280, 340, 0.25), C((170, 64, 170), (214, 104, 210), (240, 150, 236))),
                           (lambda h, s, v, r: (h < 52) | (v < 0.3), BARK),
                           (None, AZALEA)], sss=80)


def eggs(out):
    cream = C((200, 190, 140), (226, 216, 170), (242, 236, 200), (252, 250, 228))
    spot = C((36, 128, 104), (64, 168, 132), (110, 204, 164))
    for n in ("turtle_egg_not_cracked", "turtle_egg_slightly_cracked", "turtle_egg_very_cracked"):
        out[n] = G(n, [(hue_in(120, 210, 0.2), spot), (dark(0.45), C((120, 104, 70), (150, 134, 92))), (None, cream)], rounds=1).tex(rough=170)
    g = G("frogspawn", [(dark(0.3), C((22, 22, 28), (44, 44, 52))), (None, C((150, 156, 160), (186, 192, 196), (218, 224, 226)))], rounds=0)
    out["frogspawn"] = g.tex(rough=60, sss=120)


# ------------------------------------------------------------------ woods: doors, trapdoors, shelves
# our plank tones (dark -> light), as the pack's planks_* draw them
PLANKS = {
    "oak": [(157, 110, 36), (170, 125, 48), (184, 142, 62), (195, 154, 74), (207, 166, 86)],
    "spruce": [(111, 64, 16), (121, 75, 25), (130, 87, 34), (138, 96, 43), (147, 105, 52)],
    "birch": [(180, 151, 73), (195, 169, 87), (210, 187, 102), (223, 200, 116), (237, 214, 130)],
    "jungle": [(154, 83, 35), (167, 98, 47), (180, 113, 60), (192, 125, 72), (204, 138, 84)],
    "acacia": [(157, 48, 0), (170, 63, 11), (184, 80, 25), (195, 92, 37), (207, 106, 50)],
    "dark_oak": [(67, 30, 2), (73, 37, 7), (79, 44, 13), (84, 49, 18), (89, 55, 23)],
    "mangrove": [(110, 20, 21), (120, 30, 29), (129, 41, 38), (137, 50, 46), (146, 59, 55)],
    "cherry": [(212, 139, 133), (222, 148, 141), (230, 157, 150), (248, 177, 168), (251, 184, 175)],
    "pale_oak": [(195, 189, 187), (204, 197, 195), (212, 205, 203), (228, 221, 219), (242, 234, 232)],
    "bamboo": [(185, 150, 20), (199, 168, 34), (213, 186, 50), (226, 199, 63), (238, 212, 77)],
    "crimson": [(92, 23, 53), (102, 30, 61), (112, 39, 69), (121, 47, 77), (130, 56, 85)],
    "warped": [(11, 96, 85), (19, 107, 94), (28, 117, 104), (36, 127, 111), (45, 136, 119)],
    "poplar": [(142, 122, 108), (154, 134, 119), (166, 147, 131), (176, 158, 142), (187, 169, 153)],
}


def wood(kind, k=6):
    """six clean tones for a wood: two shadow tones under the plank tones, which
    are spread a little wider so the game's panels and frames read clearly"""
    p = C(*PLANKS[kind])
    mid = p[2]
    lo = p[0] + (p[0] - mid) * 0.6
    hi = np.minimum(p[4] + (p[4] - mid) * 0.6 + 6, 255)
    if kind in ("pale_oak", "birch", "cherry"):                  # pale woods keep soft shadows
        tones = [p[0] * 0.74, p[0] * 0.88, p[0], mid, p[4], hi]
    else:
        tones = [lo * 0.62, lo * 0.84, p[0], mid, p[4], hi]
    return np.clip(C(*tones), 0, 255)


IRON = C((52, 54, 62), (86, 90, 98), (132, 136, 144), (182, 186, 192), (226, 228, 232))
GOLD = C((176, 116, 10), (236, 178, 30), (255, 226, 90))


def iron_sel(kind):
    if kind == "pale_oak":
        return lambda h, s, v, r: (s < 0.03) & (v < 0.5)
    if kind in ("birch", "poplar"):
        return lambda h, s, v, r: (s < 0.12) & (v < 0.5)
    return lambda h, s, v, r: (s < 0.12)


def wooden(name, kind, rounds=2):
    mats = [(lambda h, s, v, r: (h > 40) & (h < 64) & (s > 0.55) & (v > 0.7) & (kind not in ("bamboo", "birch", "oak")), GOLD),
            (lambda h, s, v, r: (h > 150) & (h < 200) & (s > 0.55) & (v > 0.55) & (kind == "warped"),
             C((30, 160, 146), (60, 200, 176), (120, 232, 206))),
            (iron_sel(kind), IRON[:3] if kind == "pale_oak" else IRON[:4]),
            (None, wood(kind))]
    return G(name, mats, rounds=rounds, soft=0.6, cuts=[5, 14, 30, 84, 96]).tex(rough=200)


DOORS = {
    "oak": ("door_wood_lower", "door_wood_upper", "trapdoor"),
    "spruce": ("door_spruce_lower", "door_spruce_upper", "spruce_trapdoor"),
    "birch": ("door_birch_lower", "door_birch_upper", "birch_trapdoor"),
    "jungle": ("door_jungle_lower", "door_jungle_upper", "jungle_trapdoor"),
    "acacia": ("door_acacia_lower", "door_acacia_upper", "acacia_trapdoor"),
    "dark_oak": ("door_dark_oak_lower", "door_dark_oak_upper", "dark_oak_trapdoor"),
    "mangrove": ("mangrove_door_bottom", "mangrove_door_top", "mangrove_trapdoor"),
    "cherry": ("cherry_door_bottom", "cherry_door_top", "cherry_trapdoor"),
    "bamboo": ("bamboo_door_bottom", "bamboo_door_top", "bamboo_trapdoor"),
    "pale_oak": ("pale_oak_door_bottom", "pale_oak_door_top", "pale_oak_trapdoor"),
    "poplar": ("poplar_door_bottom", "poplar_door_top", "poplar_trapdoor"),
    "crimson": ("huge_fungus/crimson_door_lower", "huge_fungus/crimson_door_top", "huge_fungus/crimson_trapdoor"),
    "warped": ("huge_fungus/warped_door_lower", "huge_fungus/warped_door_top", "huge_fungus/warped_trapdoor"),
}


def doors(out):
    for kind, names in DOORS.items():
        for n in names:
            if game(n) is not None:
                out[n] = wooden(n, kind)


def shelves(out):
    for kind in PLANKS:
        n = kind + "_shelf"
        if game(n) is not None:
            out[n] = wooden(n, kind)
    cream = C((206, 180, 140), (230, 208, 170), (246, 232, 204), (255, 248, 230))
    brown = C((112, 64, 36), (146, 90, 52), (178, 118, 72), (204, 146, 96))
    for n in ("shelf_mushroom_large", "shelf_mushroom_small"):
        out[n] = G(n, [(lambda h, s, v, r: (v > 0.72) & (s < 0.42), cream), (None, brown)], rounds=2).tex(rough=210)


# ------------------------------------------------------------------ copper doors, trapdoors, bars
COPPER = {
    "": (C((140, 44, 18), (170, 62, 30), (204, 88, 50), (230, 110, 68), (250, 134, 90), (255, 170, 128)), None),
    "exposed_": (C((120, 78, 50), (148, 100, 66), (176, 128, 88), (200, 152, 108), (222, 176, 132)),
                 C((92, 120, 92), (112, 140, 108), (134, 162, 126), (156, 184, 146))),
    "weathered_": (C((92, 122, 74), (108, 150, 96), (122, 168, 112), (142, 186, 130)),
                   C((62, 132, 100), (80, 152, 116), (98, 174, 132), (120, 196, 152))),
    "oxidized_": (C((24, 118, 90), (34, 146, 112), (56, 180, 138), (76, 206, 160), (102, 230, 184)), None),
}


def copper_tex(name, stage, rounds=2):
    base, pat = COPPER[stage]
    handle = (lambda h, s, v, r: (s < 0.22) & (v < 0.5), C((44, 44, 50), (72, 74, 82), (108, 110, 118)))
    if pat is None:
        mats = [handle, (None, base)]
    else:
        mats = [handle, (lambda h, s, v, r: (h > 80) & (h < 200) & (s > 0.1), pat), (None, base)]
    return G(name, mats, rounds=rounds, soft=0.5, cuts="auto").tex(rough=120, metal=170)


def coppers(out):
    for st in COPPER:
        for part in ("copper_door_bottom", "copper_door_top", "copper_trapdoor", "copper_bars"):
            n = st + part
            if game(n) is not None:
                out[n] = copper_tex(n, st)
    out["iron_bars"] = G("iron_bars", [(None, IRON)], rounds=1).tex(rough=110, metal=200)


# ------------------------------------------------------------------ sniffer eggs
def sniffer(out):
    red = C((118, 20, 22), (156, 32, 28), (192, 50, 38), (222, 78, 54))
    grn = C((36, 104, 70), (52, 134, 88), (76, 164, 108), (110, 192, 134))
    for st in ("not_cracked", "slightly_cracked", "very_cracked"):
        for face in ("top", "bottom", "north", "south", "east", "west"):
            n = "sniffer_egg_%s_%s" % (st, face)
            if game(n) is None:
                continue
            g = G(n, [(lambda h, s, v, r: (h > 80) & (h < 220) & (s > 0.15), grn),
                      (lambda h, s, v, r: v < 0.3, C((70, 12, 16), (92, 18, 20))),
                      (None, red)], rounds=1, soft=0.3)
            out[n] = g.tex(rough=150)


# ------------------------------------------------------------------ workstations
OAK = wood("oak")


def loom_lectern(out):
    cloth = (lambda h, s, v, r: ((h < 22) | (h > 330)) & (s > 0.3), C((112, 36, 34), (148, 56, 46), (180, 80, 62), (204, 106, 84)))
    thread = (lambda h, s, v, r: (s < 0.22) & (v > 0.55), C((186, 176, 160), (218, 210, 194), (244, 238, 226)))
    for n in ("loom_front", "loom_side", "loom_top", "loom_bottom"):
        out[n] = G(n, [cloth, thread, (None, OAK)], rounds=2, soft=0.6, cuts=[5, 14, 30, 84, 96]).tex(rough=200)
    for n in ("lectern_base", "lectern_front", "lectern_sides", "lectern_top"):
        mats = []
        if n == "lectern_front":                               # the little row of books keeps its colours
            rows = np.mgrid[0:N, 0:N][0]
            mats.append((lambda h, s, v, r: (s > 0.3) & ((h < 22) | (h > 62)) & (rows >= 9), "keep"))
        mats.append((lambda h, s, v, r: ((h < 15) | (h > 330)) & (s > 0.45) & (v > 0.4), C((140, 24, 30), (184, 40, 40), (220, 64, 56))))
        mats.append((None, OAK))
        out[n] = G(n, mats, rounds=2, soft=0.6, cuts=[5, 14, 30, 84, 96]).tex(rough=200)


def enchanting(out):
    obs = C((14, 10, 24), (26, 18, 42), (42, 30, 66), (64, 48, 96))
    gem = C((34, 168, 176), (84, 222, 220), (176, 255, 248))
    red = C((104, 14, 30), (146, 24, 40), (186, 42, 52))
    for n in ("enchanting_table_side", "enchanting_table_top", "enchanting_table_bottom"):
        out[n] = G(n, [(lambda h, s, v, r: (h > 150) & (h < 210) & (s > 0.3) & (v > 0.45), gem),
                       (lambda h, s, v, r: ((h < 25) | (h > 320)) & (s > 0.45) & (v > 0.2), red),
                       (None, obs)], rounds=2, soft=0.5).tex(rough=120)
    out["brewing_stand"] = G("brewing_stand", [
        (lambda h, s, v, r: (h > 25) & (h < 65) & (s > 0.45), C((206, 112, 14), (250, 170, 30), (255, 228, 100))),
        (lambda h, s, v, r: ((h < 25) | (h > 330)) & (s > 0.4), C((170, 30, 34), (226, 60, 52), (255, 130, 110))),
        (pale(0.2, 0.8), C((230, 232, 236), (255, 255, 255))),
        (None, IRON[:4])], rounds=1).tex(rough=140, metal=60)
    out["brewing_stand_base"] = brewing_base()


def brewing_base():
    """flat stone with the three round plates the bottles stand on: a raised rim,
    lit on its upper-left, round a sunk middle"""
    v = game("brewing_stand_base")
    lumv = v[..., :3] @ [0.3, 0.59, 0.11]
    stone = C((84, 80, 82), (106, 102, 102), (126, 122, 120), (158, 154, 150), (188, 184, 180))
    idx = np.digitize(lumv, [100, 118, 140]) + 1                 # 1 sunk, 2 stone, 3 rim, 4 lit rim
    idx[(idx == 1) & (lumv < 99)] = 1
    yy, xx = np.mgrid[0:N, 0:N]
    idx[(idx == 1) & ((yy == 0) | (xx == 0))] = 2                # keep the outer border calm
    return Tex(stone[idx].astype(np.uint8), 0.3 + 0.1 * idx, rough=190)


# ------------------------------------------------------------------ small fixes (40)
def small_fixes(out):
    stone = C((74, 76, 82), (102, 104, 110), (132, 134, 140), (164, 166, 172), (200, 202, 208))
    for n in ("lodestone_top", "lodestone_side"):
        out[n] = G(n, [(None, stone)], rounds=2, soft=0.4).tex(rough=150, metal=60)
    out["conduit_base"] = G("conduit_base", [(None, C((96, 70, 44), (140, 104, 68), (184, 150, 106), (222, 198, 154)))],
                            rounds=2, soft=0.3).tex(rough=200)
    out["dried_kelp_top"] = G("dried_kelp_top", [
        (lambda h, s, v, r: (h > 25) & (h < 65) & (v > 0.32) & (s < 0.6), C((112, 102, 62), (150, 140, 92), (184, 172, 120))),
        (None, C((30, 40, 22), (42, 56, 30), (58, 74, 38), (76, 94, 48)))], rounds=2, soft=0.3).tex(rough=210)
    out["end_rod"] = G("end_rod", [(lambda h, s, v, r: (s < 0.2) & (v > 0.7), C((206, 200, 196), (236, 232, 228), (255, 255, 255))),
                                   (None, C((70, 64, 66), (104, 96, 96), (138, 130, 128), (170, 162, 158)))], rounds=0).tex(rough=120, emis=None)
    if "diamond_block" in out:                                 # tidy the one stray pixel
        t = out["diamond_block"].copy()
        rgb = t.rgb.astype(float)
        lumv = rgb @ [0.3, 0.59, 0.11]
        nb = np.stack([np.roll(lumv, d, a) for d in (1, -1) for a in (0, 1)])
        nrgb = np.stack([np.roll(rgb, d, a) for d in (1, -1) for a in (0, 1)])
        stray = (np.abs(nb - lumv[None]) > 40).all(0)
        rgb[stray] = np.median(nrgb, 0)[stray]
        t.rgb = rgb.astype(np.uint8)
        out["diamond_block"] = t


def build(out, flip, variations):
    for name, extra in FLOWERS.items():
        out[name] = flower(name, extra)
    out["torchflower"] = torchflower()
    out["eyeblossom_blooming"] = eyeblossom("blooming")
    out["eyeblossom_dormant"] = eyeblossom("dormant")
    crops(out)
    for i in range(3):
        out["cocoa_stage_%d" % i] = cocoa(i)
    double_plants(out)
    vines(out)
    bamboo(out)
    dripleaf(out)
    bushes(out)
    eggs(out)
    doors(out)
    shelves(out)
    coppers(out)
    sniffer(out)
    loom_lectern(out)
    enchanting(out)
    small_fixes(out)
