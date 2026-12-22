"""Item style pass (b): Nabd's own look on top of the game's recognisable shapes.
Runs after items_agent, so entries here override it.

`redraw()` repaints an icon in the pack's own cartoon style: it keeps only
the game's silhouette and the layout of its materials (so every item reads
instantly), then paints every material from scratch with the pack's ramps -
lit on the upper-left, shaded on the lower-right, three to five flat tones,
violet-leaning shadows and warm highlights - with a soft outline in a deep
shade of the material and a crisp glint.  None of the game's own shading,
noise or colours survive; only big shapes and carved detail lines do."""
import colorsys

import numpy as np

from .blocks_rest import shade_mask
from .core import Tex
from .items import R
from .items_agent import _kmeans, lab, rgb_of, vimg


def _nb8(a):
    return [np.roll(np.roll(a, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx]


def _pad_shift(m, dy, dx, fill=False):
    h, w = m.shape
    p = np.pad(m, 1, constant_values=fill)
    return p[1 + dy:1 + dy + h, 1 + dx:1 + dx + w]


def _boost(rgb, sat=1.12, val=1.04):
    h, s, v = colorsys.rgb_to_hsv(*(np.asarray(rgb, float) / 255))
    r, g, b = colorsys.hsv_to_rgb(h, min(1, s * sat), min(1, v * val))
    return (int(r * 255), int(g * 255), int(b * 255))


def materials(v, a, mats=None, seeds=None, lw=0.15, hue_tol=24.0, light_tol=32.0, chroma_tol=26.0):
    """Material label per pixel (-1 outside).  seeds: explicit RGB colours."""
    h, w = a.shape
    L = lab(v[..., :3])
    mat = np.full((h, w), -1)
    px = L[a]
    if seeds is not None:
        seeds = [sd[0] if isinstance(sd[0], (tuple, list)) else sd for sd in seeds]
        sl = lab(np.array(seeds, float))
        d = ((px[:, None, 1:] - sl[None, :, 1:]) ** 2).sum(-1) + lw * (px[:, None, 0] - sl[None, :, 0]) ** 2
        mat[a] = d.argmin(1)
        return mat, len(seeds)
    feat = np.c_[px[:, 1], px[:, 2], px[:, 0] * 0.25]
    lb, c = _kmeans(feat, mats or 8)
    if mats is None:
        # merge clusters of one material: same hue family, or both greyish
        chroma = np.hypot(c[:, 0], c[:, 1])
        hue = np.degrees(np.arctan2(c[:, 1], c[:, 0]))
        def same(i, j):
            dh = abs((hue[i] - hue[j] + 180) % 360 - 180)
            if chroma[i] < 9 and chroma[j] < 9:
                return abs(c[i, 2] - c[j, 2]) / 0.25 < light_tol * 1.3
            return (min(chroma[i], chroma[j]) >= 9 and dh < hue_tol and abs(chroma[i] - chroma[j]) < chroma_tol
                    and abs(c[i, 2] - c[j, 2]) / 0.25 < light_tol)
        groups = [[i] for i in range(len(c))]
        merged = True
        while merged:                                    # complete linkage: no chains
            merged = False
            for gi in range(len(groups)):
                for gj in range(gi + 1, len(groups)):
                    if all(same(i, j) for i in groups[gi] for j in groups[gj]):
                        groups[gi] += groups.pop(gj)
                        merged = True
                        break
                if merged:
                    break
        remap = np.zeros(len(c), int)
        for g, members in enumerate(groups):
            remap[members] = g
        roots = groups
        lb = remap[lb]
        mats = len(roots)
    mat[a] = lb
    return mat, mats


def redraw(name=None, src=None, mats=None, seeds=None, hue_tol=24.0, cols=None, contrast=0.4, sat=1.12, val=1.04, macro=7.0,
           detail=11.0, glint=None, outline_dark=24.0, ink_k=1.0, smooth=2, absorb=26.0, motif=None, motif_tone=None, motif_lift=True, lw=0.15, motif_col=None, accents=None, rim=True, emis=None):
    """Repaint an icon in the pack's style (see the module notes).
    cols: {material index: RGB} to force a material's colour; macro: lightness
    step that keeps the game's big light/shadow masses (None = off); detail:
    how much darker than its surroundings a pixel must be to stay a carved
    line; glint: list of (x, y) for the crisp highlight, 'auto' or None."""
    v = vimg(name) if src is None else np.asarray(src, float)
    if v is None:
        return None
    h, w = v.shape[:2]
    a = v[..., 3] >= 128
    L = lab(v[..., :3])[..., 0]
    mat, k = materials(v, a & (L >= outline_dark * 0.6), mats, seeds, lw, hue_tol)
    # pixels too dark to belong to a material (game outline) join their neighbours'
    edge = a & ~np.logical_and.reduce([_pad_shift(a, dy, dx) for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1))])
    for _ in range(3):
        un = a & (mat < 0)
        if not un.any():
            break
        votes = np.zeros((k, h, w), int)
        for nb in _nb8(mat):
            for m in range(k):
                votes[m] += nb == m
        mat = np.where(un & (votes.max(0) > 0), votes.argmax(0), mat)
    mat = np.where(a & (mat < 0), 0, mat)
    # tidy: lone pixels take the material around them
    # (only between look-alike materials: chips, sprinkles and eyes stay)
    LL = lab(v[..., :3])
    cen = np.array([np.median(LL[a & (mat == m)], 0) if (a & (mat == m)).any() else np.zeros(3) for m in range(k)])
    close = np.sqrt(((cen[:, None] - cen[None]) ** 2).sum(-1)) < absorb
    for _ in range(smooth):
        votes = np.zeros((k, h, w), int)
        for nb in _nb8(np.where(a, mat, -1)):
            for m in range(k):
                votes[m] += nb == m
        win = votes.argmax(0)
        ok = close[np.clip(mat, 0, k - 1), win]
        mat = np.where(a & (votes.max(0) >= 5) & (win != mat) & ok, win, mat)
    # outline: silhouette edge pixels the game drew dark
    med = np.zeros(k)
    for m in range(k):
        s = a & (mat == m) & ~edge
        med[m] = np.median(L[s]) if s.any() else np.median(L[a & (mat == m)]) if (a & (mat == m)).any() else 50
    ol = edge & ((L < outline_dark) | (L < med[np.clip(mat, 0, k - 1)] - 22))
    ink = a & ~edge & (L < outline_dark * ink_k) & (L < med[np.clip(mat, 0, k - 1)] - 25)                     # eyes, pupils, holes: kept as ink
    if rim:
        # thick parts always get a clean outline on their silhouette edge
        inner = a & np.logical_and.reduce([_pad_shift(a, dy, dx) for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1))])
        near_inner = np.logical_or.reduce([_pad_shift(inner, dy, dx) for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1))])
        ol |= edge & near_inner & (L < med[np.clip(mat, 0, k - 1)] - 8)
    ol |= ink
    body = a & ~ol
    rgb = np.zeros((h, w, 3))
    hgt = np.zeros((h, w))
    deep = np.zeros((h, w, 3))
    ramps = {}
    for m in range(k):
        sel = mat == m
        if not sel.any():
            continue
        bsel = sel & body if (sel & body).any() else sel
        if cols and m in cols:
            base = cols[m]
        elif seeds is not None and isinstance(seeds[m][0], (tuple, list)) and seeds[m][1] is not None:
            base = tuple(seeds[m][1])
        else:
            c = np.median(lab(v[..., :3])[bsel], 0)
            base = _boost(np.clip(rgb_of(c), 0, 255), sat, val)
        ramp = R(base, contrast)
        ramps[m] = ramp
        idx = shade_mask(sel & body) if (sel & body).sum() >= 6 else np.full((h, w), 2)
        if macro:
            # keep the game's big light / shadow masses, not its texture:
            # lightness blurred over 5x5 inside the material, three steps
            Ls, ms = np.where(sel, L, 0.0), sel.astype(float)
            num, den = np.zeros((h, w)), np.zeros((h, w))
            for dy in range(-2, 3):
                for dx in range(-2, 3):
                    wgt = 1.0 / (1 + abs(dy) + abs(dx))
                    num += wgt * np.roll(np.roll(Ls, dy, 0), dx, 1)
                    den += wgt * np.roll(np.roll(ms, dy, 0), dx, 1)
            blur = num / np.maximum(den, 1e-6)
            mm = np.median(L[bsel])
            q = np.where(blur > mm + macro, 1, np.where(blur < mm - macro, -1, 0))
            idx = np.clip(idx + q, 0, 4)
            if detail:
                # carved lines / seeds / seams: much darker than their surroundings
                line = sel & body & (L < blur - detail)
                idx = np.where(line, 0, idx)
        if motif:
            # carved / printed motif: clearly darker than the material
            mm = np.median(L[bsel])
            line = sel & body & (L < mm - motif)
            idx = np.where(line, 0 if motif_tone is None else motif_tone, np.maximum(idx, 1) if motif_lift else idx)
        ar = np.array(ramp, float)
        rgb = np.where((sel & body)[..., None], ar[idx + 1], rgb)
        if motif and motif_col is not None:
            rgb = np.where(line[..., None], np.array(motif_col, float), rgb)
        hgt = np.where(sel & body, 0.45 + idx * 0.1, hgt)
        deep = np.where(sel[..., None], ar[0], deep)
    # outline: lighter where it faces the light (top / left), deep elsewhere
    if ol.any():
        up = ~_pad_shift(a, -1, 0)
        lf = ~_pad_shift(a, 0, -1)
        soft = (up | lf) & ~(~_pad_shift(a, 1, 0) | ~_pad_shift(a, 0, 1))
        col = np.where(soft[..., None], deep * 0.74, deep * 0.56)
        rgb = np.where(ol[..., None], col, rgb)
        hgt = np.where(ol, 0.3, hgt)
    for match, paint in accents or ():
        # small coloured details (gems, runes) kept as one flat colour
        hit = body & (np.abs(v[..., :3] - np.array(match, float)).max(-1) < 26)
        rgb = np.where(hit[..., None], np.array(paint, float), rgb)
    if glint is not None:
        pts = glint
        if glint == "auto":
            big = max(ramps, key=lambda m: (mat == m).sum())
            cand = np.argwhere(body & (mat == big) & ~edge)
            pts = []
            if len(cand):
                y, x = min(cand, key=lambda p: (p[0] + p[1], p[0]))
                pts = [(x + 1, y + 1)] if body[y + 1, x + 1] else [(x, y)]
        for x, y in pts:
            m = mat[y, x]
            if m in ramps:
                rgb[y, x] = ramps[m][5]
    alpha = np.where(a, 255, 0).astype(np.uint8)
    semi = (v[..., 3] > 0) & ~a
    if semi.any():
        rgb[semi] = v[..., :3][semi]
        alpha = np.where(semi, v[..., 3], alpha).astype(np.uint8)
    t = Tex(np.clip(rgb, 0, 255).astype(np.uint8), hgt, alpha=alpha, rough=180, bump=0.7)
    if emis is not None:
        t.emis = np.where(a, emis, 0)
    t.mat = mat
    return t


# --------------------------------------------------------------- specs
# m: the materials, each the colour to pick it out by (and optionally the
# colour to paint it with).  Everything else is redraw()'s defaults.
RED, BROWN, STEM, LEAF = (200, 30, 35), (120, 80, 40), (100, 40, 8), (40, 150, 40)
SPEC = {
    "apple": dict(m=[(RED, (222, 38, 44)), (STEM, (110, 62, 26))], glint=[(5, 6), (5, 7)]),
    "apple_golden": dict(m=[((225, 180, 40), (246, 200, 52)), (STEM, (120, 70, 26))], glint=[(5, 6), (5, 7)], macro=11),
    "bread": dict(m=[((160, 115, 35), (196, 140, 58))], macro=12, detail=None),
    "carrot": dict(m=[((230, 120, 15), (240, 128, 30)), ((30, 140, 30), (60, 170, 50))], glint="auto"),
    "carrot_golden": dict(m=[((225, 190, 50), (248, 206, 60)), ((90, 50, 6), (150, 96, 30))], glint="auto"),
    "potato": dict(m=[((200, 155, 70), (214, 166, 84)), ((130, 70, 0), (156, 96, 40))], glint="auto"),
    "potato_baked": dict(m=[((190, 145, 60), (214, 160, 70)), ((130, 70, 0), (150, 86, 30))], glint="auto"),
    "potato_poisonous": dict(m=[((200, 154, 70), (212, 164, 84)), ((90, 120, 60), (120, 160, 60)), ((129, 68, 0), (140, 80, 30))], absorb=80, smooth=3),
    "beetroot": dict(m=[((160, 40, 45), (184, 40, 60)), ((100, 25, 20), (120, 36, 36))], glint="auto"),
    "beef_raw": dict(m=[((220, 70, 60), (220, 60, 58)), ((150, 26, 22), (170, 34, 36)), ((232, 130, 115), (240, 150, 140))], glint="auto", absorb=80, smooth=3),
    "beef_cooked": dict(m=[((120, 70, 50), (140, 82, 52))], glint="auto", macro=10),
    "porkchop_raw": dict(m=[((240, 120, 120), (244, 130, 136)), ((255, 185, 185), (252, 196, 196))], glint="auto"),
    "porkchop_cooked": dict(m=[((205, 185, 130), (214, 180, 120)), ((140, 105, 50), (150, 108, 58))], glint="auto"),
    "mutton_raw": dict(m=[((200, 50, 42), (214, 56, 52)), ((230, 120, 110), (236, 136, 128))], glint="auto"),
    "mutton_cooked": dict(m=[((130, 75, 58), (150, 92, 64)), ((160, 108, 88), (176, 124, 96))], glint="auto"),
    "chicken_raw": dict(m=[((230, 180, 165), (240, 196, 180))], glint="auto", macro=12),
    "chicken_cooked": dict(m=[((200, 125, 80), (212, 136, 80))], glint="auto", macro=12),
    "rabbit_raw": dict(m=[((240, 200, 185), (244, 204, 190))], glint="auto", macro=12),
    "rabbit_cooked": dict(m=[((200, 140, 100), (210, 146, 96))], glint="auto", macro=12),
    "hoglin_meat_raw": dict(m=[((220, 70, 60), (220, 64, 70)), ((150, 26, 22), (170, 34, 46)), ((232, 130, 115), (240, 150, 150))], glint="auto", absorb=80, smooth=3),
    "hoglin_meat_cooked": dict(m=[((120, 70, 50), (140, 82, 56))], glint="auto", macro=10),
    "fish_raw": dict(m=[((170, 130, 85), (176, 136, 92)), ((214, 197, 173), (224, 208, 180))], glint="auto"),
    "fish_cooked": dict(m=[((170, 130, 90), (184, 146, 100)), ((215, 205, 175), (230, 214, 180))], glint="auto"),
    "fish_salmon_raw": dict(m=[((170, 55, 52), (214, 74, 64)), ((75, 70, 62), (88, 84, 80)), ((90, 115, 96), (90, 130, 104))]),
    "fish_salmon_cooked": dict(m=[((180, 90, 45), (200, 110, 60)), ((70, 85, 72), (80, 104, 88))]),
    "fish_clownfish_raw": dict(m=[((230, 110, 40), (244, 120, 40)), ((245, 210, 190), (250, 236, 226))], glint="auto"),
    "fish_pufferfish_raw": dict(m=[((210, 150, 35), (240, 190, 50)), ((244, 217, 170), (250, 232, 196)), ((101, 161, 185), (100, 170, 200))]),
    "cookie": dict(m=[((220, 140, 70), (226, 146, 74)), ((75, 42, 22), (96, 54, 30))]),
    "cake": dict(m=[((250, 240, 220), (252, 250, 244)), ((152, 70, 32), (170, 86, 44)), ((212, 65, 43), (226, 50, 54))], glint="auto"),
    "pumpkin_pie": dict(m=[((235, 170, 100), (240, 180, 110)), ((176, 89, 18), (220, 120, 40))]),
    "melon": dict(m=[((190, 45, 32), (226, 60, 56)), ((100, 110, 25), (110, 150, 40)), ((214, 182, 155), (236, 214, 180)), ((60, 30, 20), (70, 40, 34))]),
    "melon_speckled": dict(m=[((187, 44, 24), (226, 60, 56)), ((200, 150, 30), (246, 200, 52)), ((238, 188, 184), (244, 214, 200))], glint="auto"),
    "sweet_berries": dict(m=[((150, 10, 10), (200, 32, 50)), ((40, 89, 55), (50, 120, 60))]),
    "glow_berries": dict(m=[((200, 110, 40), (246, 150, 50)), ((70, 100, 35), (90, 140, 50))]),
    "chorus_fruit": dict(m=[((130, 95, 130), (150, 110, 160))], glint="auto", macro=11),
    "chorus_fruit_popped": dict(m=[((130, 90, 130), (170, 126, 176))], glint="auto", macro=11),
    "spider_eye": dict(m=[((120, 15, 40), (170, 30, 60))], glint="auto", macro=11),
    "spider_eye_fermented": dict(m=[((120, 15, 40), (170, 30, 60))], glint="auto", macro=11),
    "rotten_flesh": dict(m=[((150, 70, 30), (170, 90, 50)), ((60, 120, 50), (110, 150, 70))]),
    "dried_kelp": dict(m=[((60, 55, 45), (70, 74, 56))], macro=10, outline_dark=10),
    "beetroot_soup": dict(m=[((80, 55, 14), (150, 100, 50)), ((180, 40, 45), (196, 40, 56))]),
    "mushroom_stew": dict(m=[((80, 55, 14), (150, 100, 50)), ((200, 140, 110), (214, 160, 130))]),
    "rabbit_stew": dict(m=[((80, 55, 14), (150, 100, 50)), ((209, 130, 89), (214, 140, 96)), ((246, 134, 9), (244, 140, 30))]),
    "tide_armor_trim_smithing_template": dict(m=[(110, 185, 170), (57, 120, 97)], macro=None, absorb=40,
                                              accents=[((75, 201, 201), (70, 220, 226)), ((96, 232, 232), (150, 250, 250)), ((32, 154, 184), (40, 150, 200))]),
    "coast_armor_trim_smithing_template": dict(m=[(50, 50, 60), (140, 145, 150)], macro=None, absorb=60, smooth=2,
                                               accents=[((75, 201, 201), (70, 220, 226)), ((131, 248, 248), (160, 250, 250)), ((32, 154, 184), (40, 150, 200))]),
    "door_spruce": dict(m=[((110, 82, 46), (132, 96, 56)), ((80, 80, 80), (96, 96, 100))], macro=None, motif=5.0),
    "door_dark_oak": dict(m=[((70, 45, 22), (96, 62, 34)), ((111, 111, 111), (130, 130, 134)), ((230, 180, 40), (250, 206, 60))], macro=None, motif=7.0),
    "suspicious_stew": dict(m=[((80, 55, 14), (150, 100, 50)), ((192, 168, 106), (204, 176, 120)), ((142, 95, 165), (160, 110, 190)), ((91, 243, 84), (110, 220, 90))]),
}


# --------------------------------------------------------------- signs
# Drawn by hand: the clean board of our older sign, in the game's proportions
# (wide board, thick lower edge, post under the middle) with a hint of the
# game's carved writing as two rows of short grooves.
SIGN = ["", "",
        "..444444444443",
        "..433333333332",
        "..431131113132",
        "..433333333332",
        "..431113131132",
        "..433333333332",
        "..222222222221",
        "..111111111110",
        ".......zx",
        ".......yw",
        ".......yw",
        ".......xw",
        ".......xv"]
HANGING = ["",
           ".RSSSSSSSSSSSSR",
           "...d......d",
           "..a.a....a.a",
           "...d......d",
           "..444444444443",
           "..433333333332",
           "..431131113132",
           "..433333333332",
           "..431113131132",
           "..433333333332",
           "..222222222221",
           "..111111111110"]


def _wood(name, ds=0.10, dv=0.06):
    from .items import ISTATS
    from .core import shift
    st = ISTATS[name]
    return shift(tuple(st.get("dom", st["mean"])), ds=ds, dv=dv)


def sign(name):
    from .items import exact
    from .core import shift
    w = _wood(name)
    # the post keeps the colour of the game's post (birch is pale, crimson red...)
    v = vimg(name)
    p = v[11:15, 7:10]
    p = p[..., :3][p[..., 3] > 128]
    post = tuple(int(c) for c in np.median(p, 0)) if len(p) else (128, 92, 52)
    post = _boost(post, 1.1, 1.08)
    return exact(SIGN, {"M": R(w, 0.36), "V": R(post, 0.4)})


def hanging_sign(name):
    from .items import exact
    w = _wood(name)
    chain = R((120, 124, 136), 0.4)
    from .core import shift
    return exact(HANGING, {"M": R(w, 0.36), "A": chain, "P": R(shift(w, dv=-0.1), 0.4)})


# --------------------------------------------------------------- boats
def _boat_rows(chest=False, raft=False):
    """One boat drawing for every wood, seen from above at the game's angle:
    a chunky rounded hull running from the upper-left to the lower-right,
    light rim, darker inside with a seat plank, and a paddle sticking out to
    the lower right.  Characters as in items.exact()."""
    g = [["."] * 16 for _ in range(16)]
    th = np.radians(38)
    u = np.array([np.cos(th), np.sin(th)])
    nrm = np.array([-u[1], u[0]])
    c = np.array([7.0, 7.2])
    for y in range(1, 15):
        for x in range(1, 15):
            d = np.array([x, y]) - c
            s_, t_ = d @ u, d @ nrm
            if raft:
                outer = abs(s_) <= 7.0 and abs(t_) <= 4.2
                inner = abs(s_) <= 5.8 and -3.2 <= t_ <= 2.0
            else:
                outer = (s_ / 7.6) ** 2 + (t_ / 4.9) ** 2 <= 1.0
                inner = (s_ / 6.0) ** 2 + ((t_ + 0.7) / 3.1) ** 2 <= 1.0
            if not outer:
                continue
            if inner:
                if raft:
                    ch = "3" if int(np.floor(t_ + 10)) % 2 else "2"
                    if abs(s_ - 0.5) < 0.8:
                        ch = "1"                      # lashing
                else:
                    ch = "R" if t_ < -1.2 else "Q" if t_ < 0.8 else "P"
                    if abs(s_ - 0.8) < 0.75:
                        ch = "2" if t_ > -1.0 else "3"   # seat plank
            else:
                ch = "4" if t_ < -2.0 else "3" if t_ < 0.5 else "2" if t_ < 2.8 else "1"
            g[y][x] = ch
    # paddle: from the seat to the lower-right corner, with a broad blade
    for i in range(4):
        g[8 + i][9 + i] = "x"
    for (x, y, ch) in ((12, 12, "z"), (13, 12, "y"), (12, 13, "y"), (13, 13, "y"), (14, 13, "x"), (13, 14, "x"), (14, 14, "w")):
        g[y][x] = ch
    if chest:
        top = [".ccccccb", "cddddddc", "bbbbbbba", "bbbbbbba", "bbbbbbba", ".aaaaaa"]
        for dy, row in enumerate(top):
            for dx, ch in enumerate(row):
                if ch != ".":
                    g[1 + dy][3 + dx] = ch
    return ["".join(r) for r in g]


def boat(name):
    from .items import exact
    from .core import shift
    w = _wood(name, ds=0.08, dv=0.06)
    raft = "raft" in name
    groups = {"M": R(w, 0.38), "P": R(shift(w, dv=-0.25), 0.42), "V": R(shift(w, dv=0.14, ds=-0.06), 0.36),
              "A": R((176, 120, 52), 0.38)}
    rows = _boat_rows("chest" in name, raft)
    ex = [(6, 3, (250, 214, 90)), (6, 4, (214, 160, 50))] if "chest" in name else None
    return exact(rows, groups, extra=ex)


# --------------------------------------------------------------- potions
GLASS_PX = [(100, 147, 196), (190, 214, 239), (93, 143, 194), (179, 207, 236), (212, 229, 247), (139, 173, 208),
            (102, 149, 196), (188, 213, 239), (191, 215, 240)]
CORK_PX = [(164, 67, 33), (204, 175, 165), (212, 109, 73), (158, 61, 28), (151, 55, 22), (164, 30, 24)]


def _liquid(name):
    """The colour of the game's potion liquid (everything that is not glass or cork)."""
    v = vimg(name)
    if v is None:
        return None
    px = v[..., :3][v[..., 3] > 128]
    ref = np.array(GLASS_PX + CORK_PX[:5], float)
    d = np.sqrt(((px[:, None] - ref[None]) ** 2).sum(-1)).min(1)
    liq = px[d > 18]
    if len(liq) < 4:
        return None
    c = lab(liq)
    c = np.median(c[c[:, 0] >= np.percentile(c[:, 0], 30)], 0)      # the lit part of the liquid
    return _boost(np.clip(rgb_of(c), 0, 255), 1.15, 1.18)


def _potion_rows(shape, filled=True):
    """Round flask: glass rim (a-e), liquid (0-4), cork (v-z).
    shape: 'drink' (straight neck, cork on top), 'splash' (neck bent to the
    right with a slanted cork), 'linger' (short neck, two-pronged stopper)."""
    g = [["."] * 16 for _ in range(16)]
    cx, cy, r = 8.0, 10.5, 4.6
    for y in range(16):
        for x in range(16):
            d = np.hypot(x - cx + 0.5, y - cy + 0.5)
            if d <= r:
                rim = d > r - 1.05
                if rim:
                    g[y][x] = "d" if (x - cx + 0.5) + (y - cy + 0.5) < -1 else "b" if (x - cx) + (y - cy) > 1 else "c"
                elif filled and y >= 8:
                    t = (x - cx + 0.5) * 0.6 + (y - cy + 0.5)
                    g[y][x] = "4" if t < -1.6 else "3" if t < 0.8 else "2" if t < 2.4 else "1"
                else:
                    g[y][x] = "a"
    if shape == "drink":
        for y in (4, 5):
            g[y][7], g[y][8] = "d", "b"
        for x in range(6, 10):
            g[3][x] = "c"
        for x, ch in zip(range(6, 10), "xzyx"):
            g[2][x] = ch
        for x, ch in zip(range(6, 10), "wyxw"):
            g[1][x] = ch
    elif shape == "splash":
        for (x, y) in ((7, 5), (8, 4), (9, 3)):
            g[y][x] = "d"
        for (x, y) in ((8, 5), (9, 4), (10, 3)):
            g[y][x] = "b"
        for (x, y, ch) in ((10, 2, "x"), (11, 2, "y"), (11, 1, "z"), (12, 1, "y"), (12, 2, "w"), (11, 3, "w")):
            g[y][x] = ch
    else:
        for y in (4, 5):
            g[y][7], g[y][8] = "d", "b"
        for (x, y, ch) in ((6, 3, "y"), (9, 3, "x"), (6, 2, "x"), (9, 2, "w"), (7, 3, "c"), (8, 3, "c")):
            g[y][x] = ch
    # glint on the glass, upper-left of the body
    g[9][5] = "e"
    g[10][5] = "e"
    g[8][6] = "e"
    return ["".join(r) for r in g]


def potion(name, liquid=None):
    from .items import exact
    shape = "splash" if "splash" in name else "linger" if "lingering" in name else "drink"
    empty = name.endswith("empty")
    if liquid is None and not empty:
        liquid = _liquid(name) or (60, 100, 220)
    glass = R((176, 206, 236), 0.32)
    groups = {"A": glass, "V": R((186, 92, 50), 0.38), "M": R(liquid or (200, 220, 240), 0.34)}
    return exact(_potion_rows(shape, filled=not empty), groups)


# --------------------------------------------------------------- families
def is_sign(n):
    return (n == "sign" or n.startswith("sign_") or n.endswith("_sign")) and not n.endswith("hanging_sign")


def family_opts(n):
    """redraw() options for whole families (None = not handled here)."""
    if n.endswith("pottery_sherd"):
        return dict(macro=None, motif=10.0)
    if n.endswith("banner_pattern"):
        return dict(macro=None, motif=10.0, motif_col=(74, 66, 70))
    if n.endswith("smithing_template"):
        return dict(macro=None, hue_tol=12.0)
    if (n.endswith("_door") or n.startswith("door_")):
        return dict(macro=None, motif=10.0)
    if n.startswith("bundle"):
        return dict(macro=9.0)
    if n.startswith(("record_", "music_disc_")):
        return dict(macro=9.0)
    if n.startswith(("bed_", "candles/", "minecart_", "map_", "book_")) or n.endswith("_cushion"):
        return dict(macro=9.0, glint="auto" if n.endswith("_cushion") or n.startswith("candles/") else None)
    if n in AUTO or n in ("experience_bottle", "ominous_bottle"):
        return dict(macro=9.0)
    return None


AUTO = {"armor_stand", "bamboo", "blue_egg", "brown_egg", "egg", "brewing_stand", "bush", "campfire", "soul_campfire", "cauldron",
        "chain", "copper_chain", "exposed_copper_chain", "weathered_copper_chain", "oxidized_copper_chain", "chalkboard_large",
        "chalkboard_medium", "chalkboard_small", "clock_item", "compass_item", "lodestonecompass_item", "recovery_compass_item",
        "comparator", "repeater", "dragon_fireball", "fireball", "end_crystal", "firefly_bush", "fireworks", "flower_pot",
        "glow_item_frame", "item_frame", "goat_horn", "hopper", "kelp", "lantern", "soul_lantern", "copper_lantern",
        "exposed_copper_lantern", "weathered_copper_lantern", "oxidized_copper_lantern", "leaf_litter", "mangrove_propagule",
        "nether_sprouts", "nether_wart", "ominous_trial_key", "trial_key", "painting", "pink_petals", "pitcher_pod", "reeds",
        "sea_pickle", "seeds_beetroot", "seeds_melon", "seeds_pumpkin", "seeds_wheat", "torchflower_seeds", "sniffer_egg",
        "snowball", "spyglass", "straw_bed", "turtle_egg", "villagebell", "wheat", "wildflowers", "wind_charge"}


def build(item_out):
    from .items import ISTATS

    def put(name, t):
        if t is not None and [t.w, t.h] == ISTATS[name]["size"]:
            item_out[name] = t

    for name in ISTATS:
        if name.startswith("spawn_eggs/") or "tga" in ISTATS[name]["ext"]:
            continue
        if is_sign(name):
            put(name, sign(name))
            continue
        if name.startswith("potion_bottle_") and name != "potion_overlay":
            put(name, potion(name))
            continue
        if name in ("honey_bottle", "dragons_breath"):
            put(name, potion(name, (250, 170, 40) if name == "honey_bottle" else (232, 130, 200)))
            continue
        if "boat" in name or name.endswith("_raft"):
            put(name, boat(name))
            continue
        if name.endswith("hanging_sign"):
            put(name, hanging_sign(name))
            continue
        if name in SPEC:
            o = dict(SPEC[name])
        else:
            o = family_opts(name)
            if o is None:
                continue
        if "m" in o:
            o["seeds"] = o.pop("m")
        o.setdefault("macro", 9.0)
        o.setdefault("detail", None)
        put(name, redraw(name, **o))
