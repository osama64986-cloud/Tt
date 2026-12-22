"""Item style pass (a): Nabd's own look on top of the game's recognisable shapes.
Runs after items_agent, so entries here override it.

Every icon here is redrawn by hand as a small fill map (no game pixels are
copied).  The silhouettes, proportions and key details follow the game so
every item is recognised at a glance, but the painting is Nabd's own: bold
flat tones (shadow / body / light / glint) lit from the upper left, and a soft
outline in a deep shade of the material instead of black.

Fill maps: each character is one pixel of a material group and tone
    1 2 3 4 5      main material   (deep, shadow, body, light, glint)
    a b c d e      trim            (same five tones)
    w x y z        handle / wood   (shadow, body, light, glint)
    P Q R S T      second colour   (same five tones)
    k l m n p      third colour    (same five tones)
    f g h i j      thin lines (strings): no outline of their own
    K L            fixed dark detail / fixed white detail
    o / O          force an outline pixel of the main / trim group
    .              empty
The outline is added around the filled pixels automatically (4-neighbour),
lighter on the lit (top / left) side, deeper on the shaded side, so all
families share the same line.  Families share one map; only the palette
changes from tier to tier."""
import os

import numpy as np
from PIL import Image

from .core import Tex

VAN = "/home/user/mojang/bedrock-samples/resource_pack/textures/items/"

N = 16


# ------------------------------------------------------------------ palettes
def pal(*cols):
    """outline, shadow, body, light, glint (+ optional second glint)."""
    return [tuple(c) for c in cols]


def ramp(base, out_k=0.36, sh=0.74, li=1.22, gl=1.45, hue_sh=(0, 0, 0)):
    """A five tone ramp from one body colour (simple, keeps hue)."""
    b = np.array(base, float)

    def cl(c):
        return tuple(int(v) for v in np.clip(c, 0, 255))
    hs = np.array(hue_sh, float)
    return [cl(b * out_k + hs), cl(b * sh + hs * 0.5), cl(b), cl(b * li + (255 - b) * 0.06), cl(b + (255 - b) * (gl - 1) * 1.6)]


WOODP = pal((54, 38, 16), (100, 72, 32), (134, 98, 44), (166, 126, 62), (198, 160, 92))
STICK = pal((48, 32, 14), (80, 56, 24), (110, 80, 36), (142, 106, 52), (172, 136, 76))
STONE = pal((48, 48, 54), (96, 96, 102), (128, 128, 134), (160, 160, 166), (196, 196, 202))
IRON = pal((72, 74, 84), (158, 162, 172), (198, 202, 210), (228, 230, 236), (255, 255, 255))
GOLD = pal((112, 68, 10), (218, 160, 30), (250, 214, 62), (255, 240, 118), (255, 255, 214))
DIAM = pal((18, 78, 84), (34, 166, 160), (74, 222, 206), (150, 248, 234), (236, 255, 252))
NETH = pal((30, 22, 28), (64, 54, 62), (92, 80, 90), (124, 112, 122), (170, 158, 168))
NSTICK = pal((26, 18, 16), (46, 34, 30), (66, 50, 42), (90, 70, 58), (118, 96, 80))
COPP = pal((96, 40, 26), (186, 94, 68), (228, 134, 104), (250, 166, 138), (255, 216, 200))
CHAIN = pal((44, 46, 56), (92, 96, 108), (130, 134, 146), (170, 174, 186), (214, 218, 228))
LEATH = pal((70, 36, 20), (120, 66, 38), (156, 92, 52), (190, 124, 76), (220, 160, 110))
WHITE = pal((96, 96, 104), (196, 196, 202), (226, 226, 230), (244, 244, 246), (255, 255, 255))
DARK = (28, 22, 30)
LIGHT = (255, 255, 255)


# ------------------------------------------------------------------ painter
GROUPS = {"M": "12345", "A": "abcde", "V": "wxyz", "P": "PQRST", "F": "fghij", "B": "klmnp"}
NO_LINE = ("F",)        # thin strings / glows: no outline of their own


def _norm(rows):
    rows = [r.ljust(N, ".")[:N] for r in rows]
    return rows + ["." * N] * (N - len(rows))


def paint(rows, groups, outline=True, metal=None, emis=None, soft=0.42, out_override=None, checker=False):
    """rows: fill map (see module doc); groups: {"M": ramp, "A": ramp, ...}."""
    rows = _norm(rows)
    h = len(rows)
    rgb = np.zeros((h, N, 3), np.uint8)
    alpha = np.zeros((h, N), np.uint8)
    hgt = np.zeros((h, N))
    mt = np.zeros((h, N))
    em = np.zeros((h, N))
    deep = np.zeros((h, N, 3))
    fill = np.zeros((h, N), bool)
    forced = []
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch == ".":
                continue
            if ch in "oO":
                forced.append((x, y, "M" if ch == "o" else "A"))
                continue
            if ch == "K":
                k = groups.get("K") or tuple(int(c * 0.55) for c in groups["M"][0])
                rgb[y, x], alpha[y, x], hgt[y, x] = k, 255, 0.2
                continue
            if ch == "L":
                rgb[y, x], alpha[y, x], hgt[y, x] = LIGHT, 255, 0.9
                deep[y, x] = groups["M"][0]
                fill[y, x] = True
                continue
            for g, chars in GROUPS.items():
                if ch in chars:
                    t = chars.index(ch)
                    p = groups[g]
                    tone = t + 1 if g == "V" else t          # digits 1..5 = tones 0..4, w..z = 1..4
                    if checker and g == "M" and (x + y) % 2 == 0 and 1 < tone < 4:
                        tone -= 1
                    tone = min(tone, len(p) - 1)
                    rgb[y, x] = p[tone]
                    deep[y, x] = p[0]
                    alpha[y, x] = 255
                    hgt[y, x] = 0.4 + 0.12 * tone
                    fill[y, x] = g not in NO_LINE
                    if metal and g in metal:
                        mt[y, x] = metal[g]
                    if emis and g in emis:
                        em[y, x] = emis[g]
                    break
            else:
                raise ValueError("bad map char %r" % ch)
    if outline:
        # outline: empty pixels 4-touching the fill; colour from the fill
        # neighbour, lighter where the fill lies below/right of it (lit side)
        for (dy, dx, lit) in ((1, 0, True), (0, 1, True), (-1, 0, False), (0, -1, False)):
            # neighbour at (y+dy, x+dx) is filled -> this empty pixel is its outline
            nb = np.zeros((h, N), bool)
            nd = np.zeros((h, N, 3))
            sy0, sy1 = max(0, dy), h + min(0, dy)
            sx0, sx1 = max(0, dx), N + min(0, dx)
            nb[sy0 - dy:sy1 - dy, sx0 - dx:sx1 - dx] = fill[sy0:sy1, sx0:sx1]
            nd[sy0 - dy:sy1 - dy, sx0 - dx:sx1 - dx] = deep[sy0:sy1, sx0:sx1]
            edge = nb & (alpha == 0)
            if lit:
                col = nd
            else:
                col = nd * (1 - soft * 0.0) * 0.82
            rgb[edge] = np.clip(col[edge], 0, 255).astype(np.uint8)
            alpha[edge] = 255
            hgt[edge] = 0.3
    for (x, y, g) in forced:
        rgb[y, x] = groups[g][0]
        alpha[y, x] = 255
        hgt[y, x] = 0.3
    if out_override:
        for (x, y, c) in out_override:
            rgb[y, x] = c
            alpha[y, x] = 255
    t = Tex(rgb, hgt, alpha=alpha, rough=np.where(mt > 0, 90, 190), metal=mt, bump=0.7)
    t.emis = em
    return t


# ------------------------------------------------------------------ redraw from a silhouette
TONECH = {"M": "12345", "A": "abcde", "P": "PQRST", "V": " wxyz", "F": "fghij", "B": "klmnp"}


def _game(name):
    for ext in (".png", ".tga"):
        if os.path.exists(VAN + name + ext):
            return np.array(Image.open(VAN + name + ext).convert("RGBA")).astype(float)
    return None


def trace(name, refs, split=(0.22, 0.66), glint=1, strip=True, flat=False):
    """A fill map traced over the game icon's silhouette.  Only the outline
    and the material layout are taken from the game; the painting is ours:
    each material gets three flat tones from broad (blurred) light, its own
    lit top-left edge and shaded bottom-right edge, and a glint.
    refs: [(group, rgb)] -- each pixel joins the group with the nearest rgb."""
    v = _game(name)
    h, w = v.shape[:2]
    a = v[..., 3] >= 128
    lum = v[..., :3] @ np.array([0.3, 0.59, 0.11])
    pad = np.pad(a, 1)
    edge = a & ~(pad[:-2, 1:-1] & pad[2:, 1:-1] & pad[1:-1, :-2] & pad[1:-1, 2:])
    cols = np.array([c for _, c in refs], float)
    d = ((v[..., None, :3] - cols[None, None]) ** 2).sum(-1)
    near = d.argmin(-1)
    thin = np.isin(near, [i for i, (g, _) in enumerate(refs) if g in NO_LINE])
    if strip:
        thr = np.percentile(lum[a], 30) if a.any() else 0
        body = a & ~(edge & (lum <= max(thr, 70)) & ~thin)
    else:
        body = a.copy()
    grp = np.where(body, near, -1)
    rows = [["."] * w for _ in range(h)]
    for gi, (g, _) in enumerate(refs):
        m = grp == gi
        if not m.any():
            continue
        # broad light: luminance averaged with same-material neighbours
        acc = np.zeros((h, w))
        cnt = np.zeros((h, w))
        for dy in (-1, 0, 1):
            for dx in (-1, 0, 1):
                mm = np.roll(np.roll(m, dy, 0), dx, 1)
                acc += np.roll(np.roll(lum, dy, 0), dx, 1) * mm
                cnt += mm
        bl = np.where(m, acc / np.maximum(cnt, 1), 0)
        vals = bl[m]
        lo, hi = np.quantile(vals, split[0]), np.quantile(vals, split[1])
        tone = np.where(bl <= lo, 1, np.where(bl >= hi, 3, 2))
        if flat:
            tone[:] = 2
        mp = np.pad(m, 1)
        up, lf = ~mp[:-2, 1:-1], ~mp[1:-1, :-2]
        dn, rt = ~mp[2:, 1:-1], ~mp[1:-1, 2:]
        tone = np.where(m & (up | lf) & ~(dn | rt), np.maximum(tone, 3), tone)
        tone = np.where(m & (dn | rt) & ~(up | lf), np.minimum(tone, 1 if flat else 2), tone)
        # glint: the top-left-most light pixels
        if glint:
            ys, xs = np.nonzero(m & (tone == 3))
            if len(ys):
                order = np.argsort(ys + xs * 0.9)
                for k in order[:glint]:
                    tone[ys[k], xs[k]] = 4
        ch = TONECH[g]
        for y, x in zip(*np.nonzero(m)):
            rows[y][x] = ch[int(tone[y, x])]
    return ["".join(r) for r in rows]


def redraw(name, refs, groups, **kw):
    """trace() + paint(): groups maps group letter -> five tone ramp."""
    pk = {k: kw.pop(k) for k in ("metal", "emis", "checker") if k in kw}
    return paint(trace(name, refs, **kw), groups, **pk)


# ------------------------------------------------------------------ tools
SWORD = [
    "",
    ".............54.",
    "............543.",
    "...........542..",
    "..........432...",
    ".........432....",
    "........432.....",
    "...cb..432......",
    "....dc432.......",
    ".....dc2........",
    ".....ydc........",
    "....yx.cb.......",
    "...yx...........",
    ".dc.............",
    ".cb.............",
    "................",
]

PICK = [
    "",
    "",
    ".......445444...",
    ".....333333332..",
    "............32..",
    "...........y32..",
    "..........yx22..",
    ".........yx.21..",
    "........yx..21..",
    ".......yx...2...",
    "......yx....1...",
    ".....yx.........",
    "....yx..........",
    "...yx...........",
]
AXE = [
    "",
    ".........44.....",
    "........4543....",
    ".......443332...",
    "......4433322...",
    "......4333222...",
    ".......21.y32...",
    ".........yx21...",
    "........yx......",
    ".......yx.......",
    "......yx........",
    ".....yx.........",
    "....yx..........",
    "...yx...........",
]
SHOVEL = [
    "",
    "",
    "...........44...",
    "..........4543..",
    ".........44332..",
    ".........43322..",
    "..........3221..",
    ".........yx2....",
    "........yx......",
    ".......yx.......",
    "......yx........",
    ".....yx.........",
    "....yx..........",
    "...yx...........",
]
HOE = [
    "",
    "",
    "......445444....",
    "......21..332...",
    "...........32...",
    "...........yx...",
    "..........yx....",
    ".........yx.....",
    "........yx......",
    ".......yx.......",
    "......yx........",
    ".....yx.........",
    "....yx..........",
    "...yx...........",
]


def leaf(tip, base, widths, light="34", shade="21", core="3"):
    """Rows for a leaf-shaped blade along the x+y=15 diagonal, from d=x-y=tip
    down to d=base.  widths[d] = half width (in diagonal steps)."""
    g = [["."] * N for _ in range(N)]
    for y in range(N):
        for x in range(N):
            s, d = x + y - 15, x - y
            if base <= d <= tip and abs(s) <= widths.get(d, 0):
                if s < 0:
                    g[y][x] = light[min(len(light) - 1, -s - 1)] if d < tip - 1 else "5"
                elif s > 0:
                    g[y][x] = shade[min(len(shade) - 1, s - 1)]
                else:
                    g[y][x] = core if d < tip - 2 else "5"
    return g


def spear_rows():
    rows = [
        "",
        ".............54.",
        "...........4432.",
        ".........44332..",
        "........443321..",
        ".........3321...",
        ".........dccb...",
    ]
    for y in range(7, 16):
        rows.append("." * (15 - y) + "yx")
    return rows


SPEAR = spear_rows()

# ------------------------------------------------------------------ armour
HELMET = [
    "", "", "", "",
    ".....454443.....",
    "....44333332....",
    "....eddddddc....",
    "....32KKKK12....",
    "....3KKKKKK2....",
    "....3KKKKKK1....",
    "....2KKKKKK1....",
]
CHEST = [
    "", "", "",
    "..5443.....4432.",
    "..44332...43322.",
    "..43333bb333322.",
    "..2333333333311.",
    "...3333333332...",
    "....45332332....",
    "....43332332....",
    "....33332322....",
    "....33332322....",
    "....eddbbddc....",
    ".....222221.....",
]
LEGS = [
    "", "", "",
    "....eddbbddc....",
    "....45333332....",
    "....43322332....",
    "....432..432....",
    "....43....32....",
    "....43....32....",
    "....43....32....",
    "....33....22....",
    "....32....21....",
    "....32....21....",
]
BOOTS = [
    "", "", "",
    "", "....ed....dc....",
    "....43....43....",
    "....43....32....",
    "....43....32....",
    "....43....32....",
    "...443....432...",
    "..4432....4322..",
    "..bbbb....bbbb..",
]


# ------------------------------------------------------------------ traced materials
def T(*pairs, **kw):
    """T(("M", game_rgb, our_body_rgb), ...) -> (refs, groups, kw)."""
    refs = [(g, ref) for g, ref, _ in pairs]
    groups = {}
    for g, _, body in pairs:
        groups.setdefault(g, body if isinstance(body, list) else ramp(body))
    return refs, groups, kw


TRACED = {
    "stick": T(("V", (73, 54, 21), STICK), ("V", (137, 103, 39), STICK)),
    "string": T(("M", (247, 247, 247), (236, 236, 240)), ("M", (219, 219, 219), (236, 236, 240))),
    "feather": T(("M", (230, 230, 230), (238, 238, 244)), ("A", (190, 190, 190), (176, 178, 190))),
    "leather": T(("M", (203, 96, 57), (200, 104, 62)), ("M", (151, 68, 40), (200, 104, 62))),
    "rabbit_hide": T(("M", (182, 141, 92), (196, 152, 100)), ("M", (130, 96, 65), (196, 152, 100))),
    "paper": T(("M", (252, 252, 242), (246, 244, 232)), ("M", (200, 200, 200), (246, 244, 232))),
    "bone": T(("M", (246, 245, 232), (242, 238, 220)), ("M", (203, 198, 165), (242, 238, 220))),
    "gunpowder": T(("M", (121, 121, 121), (112, 112, 118)), ("M", (70, 70, 70), (112, 112, 118))),
    "redstone_dust": T(("M", (196, 10, 0), (220, 30, 20)), ("M", (101, 4, 0), (220, 30, 20)), emis={"M": 60}),
    "glowstone_dust": T(("M", (247, 188, 104), (250, 196, 104)), ("M", (160, 100, 50), (250, 196, 104)), emis={"M": 90}),
    "sugar": T(("M", (230, 230, 236), (240, 240, 246)), ("M", (185, 185, 203), (240, 240, 246))),
    "slimeball": T(("M", (116, 183, 105), (118, 196, 104)), ("M", (71, 122, 66), (118, 196, 104))),
    "ender_pearl": T(("M", (13, 85, 73), (26, 112, 96)), ("M", (60, 180, 160), (26, 112, 96))),
    "ender_eye": T(("M", (117, 173, 102), (120, 186, 104)), ("A", (49, 99, 100), (44, 110, 112))),
    "blaze_rod": T(("M", (190, 151, 29), (240, 176, 40)), ("M", (255, 235, 58), (240, 176, 40)), ("M", (180, 95, 10), (240, 176, 40)), emis={"M": 110}),
    "blaze_powder": T(("M", (254, 198, 19), (252, 190, 30)), ("M", (190, 100, 0), (252, 190, 30)), ("M", (255, 255, 165), (252, 190, 30)), emis={"M": 110}),
    "breeze_rod": T(("M", (126, 131, 198), (140, 146, 214)), ("M", (186, 170, 201), (140, 146, 214)), ("M", (87, 108, 157), (140, 146, 214))),
    "ghast_tear": T(("M", (190, 225, 225), (200, 236, 240))),
    "nether_star": T(("M", (214, 223, 191), (236, 240, 214)), ("M", (120, 155, 150), (236, 240, 214)), emis={"M": 160}),
    "phantom_membrane": T(("M", (208, 202, 177), (214, 206, 176)), ("A", (140, 120, 120), (150, 128, 130))),
    "shulker_shell": T(("M", (154, 110, 154), (164, 110, 164)), ("M", (95, 62, 100), (164, 110, 164))),
    "flint": T(("M", (40, 38, 38), (62, 60, 66)), ("M", (106, 106, 106), (62, 60, 66))),
    "clay_ball": T(("M", (161, 167, 181), (164, 172, 190)), ("M", (110, 119, 143), (164, 172, 190))),
    "brick": T(("M", (183, 90, 64), (190, 96, 66)), ("M", (131, 64, 45), (190, 96, 66))),
    "netherbrick": T(("M", (71, 38, 43), (96, 46, 54)), ("M", (55, 25, 32), (96, 46, 54))),
    "honeycomb": T(("M", (250, 200, 41), (252, 196, 56)), ("M", (250, 222, 41), (252, 196, 56)), ("A", (232, 128, 32), (226, 124, 30))),
    "echo_shard": T(("M", (6, 71, 87), (14, 92, 110)), ("A", (5, 155, 159), (20, 190, 196)), ("M", (17, 27, 33), (14, 92, 110))),
    "heartofthesea_closed": T(("M", (31, 143, 172), (40, 156, 190)), ("M", (14, 80, 106), (40, 156, 190))),
    "nautilus": T(("M", (197, 187, 170), (220, 206, 186)), ("A", (160, 110, 85), (176, 110, 82)), ("P", (212, 128, 128), (226, 140, 140))),
    "turtle_shell_piece": T(("M", (67, 180, 70), (74, 186, 76)), ("A", (41, 125, 73), (44, 128, 74))),
    "armadillo_scute": T(("M", (188, 127, 123), (196, 132, 124)), ("M", (140, 80, 78), (196, 132, 124))),
    "saddle": T(("M", (221, 112, 59), (200, 104, 56)), ("M", (127, 57, 25), (200, 104, 56)), ("A", (106, 91, 83), (150, 150, 160))),
    "lead": T(("M", (167, 109, 69), (176, 120, 76)), ("M", (133, 70, 27), (176, 120, 76)), ("A", (171, 159, 151), (190, 186, 182))),
    "name_tag": T(("M", (213, 195, 153), (222, 200, 150)), ("M", (206, 172, 109), (222, 200, 150)), ("A", (122, 131, 129), (150, 156, 160)), ("A", (218, 234, 234), (150, 156, 160))),
    "coal": T(("M", (37, 34, 36), (52, 50, 58)), ("M", (52, 53, 54), (52, 50, 58))),
    "charcoal": T(("M", (40, 36, 27), (62, 54, 42)), ("M", (104, 92, 73), (62, 54, 42))),
    "netherite_scrap": T(("M", (108, 79, 72), (112, 80, 72)), ("M", (70, 35, 25), (112, 80, 72))),
    "raw_iron": T(("M", (245, 218, 199), (226, 196, 170)), ("M", (175, 142, 119), (226, 196, 170)), ("A", (136, 116, 85), (150, 122, 90))),
    "raw_gold": T(("M", (248, 209, 47), (250, 206, 56)), ("M", (226, 145, 4), (250, 206, 56)), ("M", (255, 250, 198), (250, 206, 56)), ("A", (178, 100, 17), (180, 104, 20))),
    "raw_copper": T(("M", (174, 88, 48), (206, 110, 70)), ("M", (241, 145, 116), (206, 110, 70)), ("A", (64, 129, 109), (70, 160, 130))),
    "quartz": T(("M", (226, 219, 209), (236, 228, 218)), ("M", (180, 162, 144), (236, 228, 218))),
    "prismarine_shard": T(("M", (154, 201, 183), (140, 206, 184)), ("M", (70, 130, 112), (140, 206, 184))),
    "prismarine_crystals": T(("M", (202, 224, 211), (210, 236, 222)), ("M", (114, 164, 152), (210, 236, 222)), emis={"M": 80}),
    "amethyst_shard": T(("M", (216, 176, 235), (190, 140, 236)), ("M", (111, 79, 171), (190, 140, 236))),
    "dye_powder_black": T(("M", (40, 40, 50), (44, 44, 56)), ("M", (100, 100, 120), (44, 44, 56))),
    "dye_powder_glow": T(("M", (60, 200, 180), (60, 206, 186)), ("M", (20, 90, 90), (60, 206, 186)), emis={"M": 140}),
    "dye_powder_blue": T(("M", (40, 80, 200), (44, 88, 210)), ("M", (20, 40, 120), (44, 88, 210))),
    "dye_powder_white": T(("M", (240, 240, 230), (238, 238, 228)), ("M", (190, 190, 180), (238, 238, 228))),
    "dye_powder_brown": T(("M", (140, 90, 50), (146, 92, 54)), ("M", (90, 55, 30), (146, 92, 54))),
}

GREYS = [(66, 66, 66), (112, 112, 112), (150, 150, 150), (185, 185, 185)]
WOODREF = [(73, 54, 21), (104, 78, 30), (137, 103, 39), (80, 59, 23), (118, 89, 34)]
STRINGP = pal((60, 60, 66), (120, 120, 126), (160, 160, 166), (204, 204, 210), (236, 236, 240))
FLETCH = ramp((236, 236, 240))
HEAD = pal((52, 52, 60), (110, 110, 118), (150, 150, 158), (196, 196, 204), (236, 236, 244))

XBOW = pal((44, 26, 12), (86, 52, 22), (124, 78, 34), (158, 106, 52), (190, 140, 80))

SPARKS = ((4, 4), (2, 8), (11, 9), (9, 13), (6, 1))


def effect_colour(name):
    v = _game(name)
    px = v[..., :3][v[..., 3] >= 128]
    base = np.array(WOODREF + GREYS + [(219, 219, 219), (245, 245, 245)], float)
    far = ((px[:, None] - base[None]) ** 2).sum(-1).min(1) > 45 ** 2
    return tuple(int(c) for c in (px[far].mean(0) if far.any() else (200, 60, 60)))


def tipped(name):
    """Our arrow with the tip dipped in the effect colour and a few sparks."""
    eff = effect_colour(name)
    r_ = ramp(eff, gl=1.3)
    rows = [list(r) for r in _norm(trace("arrow", ARROW_REFS))]
    for (x, y) in SPARKS:
        if rows[y][x] == ".":
            rows[y][x] = "i"
    # the tip (metal head) takes the effect colour
    rows = ["".join(r).translate(str.maketrans("12345", "PQRST")) for r in rows]
    return paint(rows, {"P": r_, "A": FLETCH, "V": WOODP, "F": r_})


def wood_refs(g="V", pal_=None):
    return [(g, c, pal_ or STICK) for c in WOODREF]


TRACED.update({
    "mace": T(("M", (66, 71, 82), (86, 92, 108)), ("M", (41, 57, 78), (86, 92, 108)), ("A", (162, 168, 196), (176, 182, 206)),
              ("P", (98, 108, 128), (104, 122, 176)), metal={"M": 200, "A": 200}),
    "trident": T(("M", (235, 235, 235), (214, 240, 236)), ("P", (126, 152, 146), (110, 196, 180)), ("A", (51, 102, 87), (52, 120, 104)),
                 ("A", (107, 107, 107), (52, 120, 104)), metal={"M": 160}),
    "brush": T(("M", (211, 160, 138), (226, 176, 148)), ("M", (238, 195, 155), (226, 176, 148)), ("V", (130, 106, 88), STICK), ("A", (154, 87, 39), (176, 110, 60))),
    "shears": T(("M", (185, 185, 185), (206, 208, 214)), ("M", (112, 112, 112), (206, 208, 214)), ("A", (126, 60, 48), (196, 64, 54)), metal={"M": 220}),
    "flint_and_steel": T(("M", (150, 150, 150), (180, 182, 190)), ("M", (110, 110, 110), (180, 182, 190)), ("A", (50, 50, 50), (70, 68, 76)), ("A", (74, 74, 74), (70, 68, 76)), metal={"M": 200}),
    "fishing_rod_uncast": T(*[("V", c, STICK) for c in WOODREF], ("F", (172, 171, 171), STRINGP), ("F", (68, 68, 68), STRINGP), ("A", (200, 40, 40), (210, 50, 50))),
    "fishing_rod_cast": T(*[("V", c, STICK) for c in WOODREF], ("F", (172, 171, 171), STRINGP), ("F", (68, 68, 68), STRINGP)),
    "arrow": T(*[("V", c, WOODP) for c in WOODREF[:3]], ("A", (219, 219, 219), FLETCH), ("M", (150, 150, 150), HEAD), ("M", (66, 66, 66), HEAD)),
    "turtle_helmet": T(("M", (67, 179, 70), (74, 186, 76)), ("A", (27, 91, 49), (36, 110, 60)), ("A", (48, 114, 63), (36, 110, 60))),
    "elytra": T(("M", (133, 133, 154), (146, 146, 176)), ("M", (113, 112, 127), (146, 146, 176)), ("A", (75, 75, 75), (96, 94, 112))),
    "broken_elytra": T(("M", (144, 144, 190), (140, 140, 176)), ("M", (130, 130, 150), (140, 140, 176)), ("A", (78, 78, 78), (92, 90, 106))),
    "wolf_armor": T(("M", (170, 112, 106), (186, 124, 112)), ("M", (130, 72, 72), (186, 124, 112))),
})
for _b in ("bow_standby", "bow_pulling_0", "bow_pulling_1", "bow_pulling_2"):
    TRACED[_b] = T(("V", (80, 59, 23), WOODP), ("V", (137, 103, 39), WOODP), ("V", (104, 78, 30), WOODP),
                   ("F", (117, 117, 117), STRINGP), ("F", (77, 77, 77), STRINGP), ("A", (199, 199, 199), FLETCH), ("A", (230, 230, 230), FLETCH))
for _c in ("crossbow_standby", "crossbow_pulling_0", "crossbow_pulling_1", "crossbow_pulling_2", "crossbow_arrow", "crossbow_firework"):
    TRACED[_c] = T(("V", (75, 49, 24), XBOW), ("V", (122, 75, 27), XBOW), ("V", (143, 97, 35), XBOW), ("M", (143, 143, 143), HEAD), ("M", (190, 190, 190), HEAD),
                   ("P", (189, 46, 41), (210, 56, 50)), ("A", (46, 40, 38), (70, 64, 70)))
HORSE = {"iron": ((181, 181, 181), IRON), "gold": ((237, 215, 79), GOLD), "diamond": ((48, 212, 194), DIAM),
         "copper": ((220, 114, 77), COPP), "netherite": ((93, 86, 93), NETH)}
for _t, (_ref, _p) in HORSE.items():
    TRACED[_t + "_horse_armor"] = T(("M", _ref, _p), ("M", tuple(int(c * 0.6) for c in _ref), _p), ("A", (114, 114, 114), STONE), ("A", (63, 63, 63), STONE),
                                    ("P", (174, 169, 4), GOLD), ("P", (185, 87, 1), COPP), ("B", (110, 20, 24), (150, 34, 40)), metal={"M": 200})
    TRACED["nautilus_armor/" + _t + "_nautilus_armor"] = T(("M", _ref, _p), ("M", tuple(int(c * 0.6) for c in _ref), _p), ("A", (86, 86, 86), STONE), metal={"M": 200})

ARROW_REFS = [("V", c) for c in WOODREF[:3]] + [("A", (219, 219, 219)), ("M", (150, 150, 150)), ("M", (66, 66, 66))]
TIPPED = [k for k in __import__("json").load(open(os.path.join(os.path.dirname(__file__), "vanilla_item_stats.json")))
          if k.startswith("tipped_arrow") and k not in ("tipped_arrow_base", "tipped_arrow_head")]
AUTO = ["bucket_cod", "bucket_salmon", "bucket_tropical", "bucket_pufferfish", "bucket_axolotl", "bucket_tadpole", "bucket_sulfur_cube"]


def auto(name, mats=None, letters="MAPB", **kw):
    """T() entry built from the game icon's own materials (clustered on hue),
    for items without a hand-picked palette.  Each material gets a fresh
    ramp around its average colour, a touch brighter and more saturated."""
    from .items_agent import _kmeans, lab
    v = _game(name)
    a = v[..., 3] >= 128
    px = v[..., :3][a]
    L = lab(px)
    keep = L[:, 0] > 18                                    # ignore the dark outline
    feat = np.c_[L[:, 1], L[:, 2], L[:, 0] * 0.35][keep]
    if mats is None:
        mats = 1
        for k in range(2, len(letters) + 1):
            lab_, c = _kmeans(feat, k)
            cc = c[:, :2]
            dmin = min(np.hypot(*(cc[i] - cc[j])) for i in range(k) for j in range(i + 1, k))
            if dmin < 16 or np.bincount(lab_, minlength=k).min() < 3:
                break
            mats = k
    lab_, _ = _kmeans(feat, mats)
    pk = px[keep]
    pairs = []
    for m in range(mats):
        sel = pk[lab_ == m]
        if not len(sel):
            continue
        sl = sel @ np.array([0.3, 0.59, 0.11])
        mean = sel[sl >= np.median(sl)].mean(0)
        grey = mean.mean()
        body = np.clip(grey + (mean - grey) * 1.12 + 6, 0, 255)
        r_ = ramp(tuple(body))
        for c in {tuple(int(x) for x in q) for q in sel}:
            pairs.append((letters[m], c, r_))
    return T(*pairs, **kw)



def creature_bucket(name):
    """Our water bucket with the creature traced in where the game's icon
    differs from its plain water bucket."""
    vf, vw = _game(name), _game("bucket_water")
    diff = (vf[..., 3] >= 128) & ((vw[..., 3] < 128) | (np.abs(vf[..., :3] - vw[..., :3]).sum(-1) > 40))
    refs, groups, _ = auto(name, letters="ABV")
    groups["V"] = groups.get("V", STICK)
    crit = _norm(trace(name, refs))
    rows = [list(r) for r in _norm(BUCKET)]
    for y, x in zip(*np.nonzero(diff)):
        rows[y][x] = crit[y][x]
    groups.update({"M": PAIL, "P": WATER})
    return paint(["".join(r) for r in rows], groups, metal={"M": 200})


# ------------------------------------------------------------------ shared small shapes
INGOT = [
    "", "", "",
    "..........44....",
    ".......44444455.",
    ".....4444445533.",
    "...444445553333.",
    ".44444553333333.",
    ".24553333333332.",
    ".2253333333322..",
    ".22233333322....",
    "..222333322.....",
    "....2222........",
]
NUGGET = [
    "", "", "", "", "",
    "......44........",
    ".....45443......",
    "....4443332.....",
    "....4333322.....",
    ".....33222......",
    "......222.......",
]
GEM = [
    "", "", "",
    "......4554......",
    ".....445543.....",
    "....44554433....",
    "...4444443332...",
    "...4443333322...",
    "...4433333222...",
    "...4333332222...",
    "....33332221....",
    ".....332221.....",
    "......2221......",
]
EMERALD = [
    "", "", "",
    "......4554......",
    ".....445543.....",
    "....44553333....",
    "....44533322....",
    "....44533322....",
    "....44533322....",
    "....44533322....",
    "....44433322....",
    ".....443322.....",
    "......4322......",
]
DYE = [
    "", "", "", "",
    ".....454..44....",
    "....44434443....",
    "...4424443323...",
    "...4443324332...",
    "..444324333232..",
    "..442333342322..",
    ".44333324332222.",
    ".dd2222222222cc.",
    "..ddcccccccccb..",
    "....ccccbbbb....",
]
BUCKET = [
    "", "",
    ".....454443.....",
    "...4RSSRRRRR3...",
    "...3RRRRRRQR2...",
    "...4444444333...",
    "...2222222222...",
    "...4533333322...",
    "...4533333322...",
    "...4433333222...",
    "....43333322....",
    "....43333222....",
    ".....433322.....",
    ".....222221.....",
]

DYECOL = {"black_new": (40, 40, 48), "blue_new": (52, 76, 196), "brown_new": (128, 82, 48), "white_new": (240, 240, 240),
          "cyan": (30, 150, 156), "gray": (88, 92, 98), "green": (92, 124, 30), "light_blue": (80, 180, 230),
          "lime": (124, 200, 40), "magenta": (200, 72, 192), "orange": (246, 136, 30), "pink": (240, 146, 176),
          "purple": (136, 56, 184), "red": (190, 40, 36), "silver": (160, 160, 156), "yellow": (252, 212, 52)}
PAIL = pal((58, 60, 68), (128, 132, 140), (168, 172, 180), (204, 206, 212), (240, 240, 244))
WATER = pal((20, 50, 140), (40, 90, 210), (64, 124, 236), (110, 164, 250), (190, 220, 255))
BUCKETS = {"bucket_empty": [(36, 38, 46)] * 5, "bucket_water": WATER,
           "bucket_lava": pal((150, 40, 0), (226, 90, 10), (250, 140, 30), (255, 196, 70), (255, 240, 160)),
           "bucket_milk": pal((170, 170, 176), (224, 224, 228), (244, 244, 246), (255, 255, 255), (255, 255, 255)),
           "bucket_powder_snow": pal((150, 170, 196), (214, 228, 244), (236, 244, 252), (250, 252, 255), (255, 255, 255))}

TOTEM = [
    "", "",
    ".....444444.....",
    ".....4eeed3.....",
    ".....RSddRS.....",
    ".....3dddc2.....",
    ".....3dKKc2.....",
    ".....333322.....",
    "..444433332222..",
    "..3333dddd2221..",
    "....4dddddc2....",
    ".....433322.....",
    ".....433222.....",
    "......4322......",
    "......3222......",
]


def build(item_out):
    tiers = {"wood": (WOODP, STICK), "stone": (STONE, STICK), "iron": (IRON, STICK), "gold": (GOLD, STICK),
             "diamond": (DIAM, STICK), "netherite": (NETH, NSTICK), "copper": (COPP, STICK)}
    for tier, (m, s) in tiers.items():
        g = {"M": m, "A": m, "V": s}
        met = None if tier in ("wood", "stone") else {"M": 200, "A": 200}
        for kind, rows in (("sword", SWORD), ("pickaxe", PICK), ("axe", AXE), ("shovel", SHOVEL), ("hoe", HOE)):
            item_out[tier + "_" + kind] = paint(rows, g, metal=met)
        item_out["spear/" + tier + "_spear"] = paint(SPEAR, g, metal=met)
    for name, (refs, groups, kw) in TRACED.items():
        item_out[name] = redraw(name, refs, groups, **kw)
    item_out["totem"] = paint(TOTEM, {"M": ramp((222, 166, 78)), "A": ramp((240, 226, 160)), "P": pal((10, 80, 40), (20, 150, 70), (40, 210, 110), (120, 250, 170), (220, 255, 230))}, metal={"M": 150})
    for name in TIPPED:
        item_out[name] = tipped(name)
    for name in AUTO:
        item_out[name] = creature_bucket(name)
    for tier, m in (("iron", IRON), ("gold", GOLD), ("copper", COPP), ("netherite", NETH)):
        item_out[tier + "_ingot"] = paint(INGOT, {"M": m}, metal={"M": 200})
        if tier != "netherite":
            item_out[tier + "_nugget"] = paint(NUGGET, {"M": m}, metal={"M": 200})
    item_out["diamond"] = paint(GEM, {"M": DIAM})
    item_out["emerald"] = paint(EMERALD, {"M": pal((14, 74, 34), (24, 150, 70), (52, 206, 100), (120, 240, 150), (220, 255, 226))})
    for col, rgb in DYECOL.items():
        item_out["dye_powder_" + col] = paint(DYE, {"M": ramp(rgb), "A": ramp((172, 150, 106))})
    for name, fill in BUCKETS.items():
        item_out[name] = paint(BUCKET, {"M": PAIL, "P": fill, "K": None}, metal={"M": 200}, emis={"P": 200} if "lava" in name else None)
    arm = {"chainmail": CHAIN, "iron": IRON, "gold": GOLD, "diamond": DIAM, "netherite": NETH, "copper": COPP}
    for tier, m in arm.items():
        g = {"M": m, "A": m}
        for kind, rows in (("helmet", HELMET), ("chestplate", CHEST), ("leggings", LEGS), ("boots", BOOTS)):
            item_out[tier + "_" + kind] = paint(rows, g, metal={"M": 200, "A": 200}, checker=tier == "chainmail")
