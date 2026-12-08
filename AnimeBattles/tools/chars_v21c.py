"""v2.1 batch C: Yoriichi Tsugikuni, Kokushibo (Upper Moon One) and Whitebeard (Edward Newgate).

Same house style and helpers as chars_new22.py (8x8 head, 32 px faces painted by MARKS, strand hair, flat 2D sword
sprites). Imported at the very end of chars_extra.py, which chains FORMS and build().
"""
import math

import models as M
import sculpt as SC
import weapons as WP
from models import SIDES, _put, both_legs, base_body, dark, head_paint, layered, light, lines, mix, shell, solid
from chars_extra import checker, region, skin_swap
from chars_new22 import INK, WHITE_E, haori, mark, nichirin, saya

FORMS = {}
BUILDERS = {}


def fighter(name, forms):
    def deco(fn):
        FORMS[name] = list(forms)
        BUILDERS[name] = fn
        return fn
    return deco


def build(char, form):
    m = M.Model()
    BUILDERS[char](m, form)
    return m


M.FACE32.update({
    "yoriichi": dict(eye="narrow", brow="fine", brow_col=(70, 20, 26), mouth="neutral", marks=["yori_eyes", "yori_mark"]),
    "yoriichi_selfless": dict(eye="narrow", brow="fine", brow_col=(70, 20, 26), mouth="neutral", marks=["yori_eyes", "yori_mark", "yori_mark_hot"]),
    "kokushibo": dict(eye="narrow", brow="none", mouth="neutral", marks=["koku_eyes", "koku_mark"]),
    "kokushibo_final": dict(eye="narrow", brow="none", mouth="clench", marks=["koku_eyes", "koku_mark", "koku_final"]),
    "whitebeard": dict(eye="narrow", brow="sharp", brow_col=(236, 226, 196), mouth="none", marks=["wb_face"]),
    "whitebeard_last": dict(eye="narrow", brow="sharp", brow_col=(236, 226, 196), mouth="none", marks=["wb_face", "wb_blood"]),
})


# ==================================================================================
# faces
# ==================================================================================
@mark("yori_eyes")
def _yori_eyes(F):  # calm, half-lidded eyes: deep red irises under a heavy upper lid
    if not F.open:
        return
    for cx in (9, 20):
        for x in range(cx - 1, cx + 4):
            F.put(x, 17, INK)                               # the heavy lid line
            F.put(x, 18, F.sr[1])                           # the lid itself covers the top of the eye
        for x in range(cx, cx + 3):
            F.put(x, 19, (120, 24, 34))
            F.put(x, 20, (160, 40, 44))
        F.put(cx + 1, 19, (40, 8, 12))
        F.put(cx + 1, 20, (70, 14, 20))


def _flame(F, cols, big):
    """The flame-shaped birthmark over the LEFT side of his forehead, licking up into the hairline."""
    R, D = cols
    rows = [
        "....R.....R.",
        "...RR....RR.",
        "..RRR...RRR.",
        "..RRRR.RRRR.",
        ".RRDRRRRDRR.",
        ".RRDDRRDDRR.",
        "RRRDDDDDRR..",
        ".RRRDDDRR...",
        "..RRRRRR....",
        "...RRRR.....",
    ]
    F.art(18, 4 if big else 5, rows, {"R": R, "D": D})
    if big:                                                 # the mark spreads down past the outer corner of the eye
        for y, x in ((15, 28), (16, 28), (16, 29), (17, 29), (18, 29), (19, 29), (20, 28), (21, 28)):
            F.put(x, y, R)


@mark("yori_mark")
def _yori_mark(F):
    if "yori_mark_hot" in F.marks:
        return
    _flame(F, ((150, 30, 36), (110, 16, 24)), False)


@mark("yori_mark_hot")
def _yori_mark_hot(F):  # Selfless State: the mark burns a brighter red
    _flame(F, ((222, 46, 40), (255, 120, 70)), True)


KOKU_SCL, KOKU_IRIS, KOKU_PUP = (196, 28, 40), (246, 206, 60), (30, 8, 10)


def _koku_eye(F, x0, y0, w, h, kanji=False):
    """One demon eye: an ink upper rim, crimson sclera, a golden iris with a slit pupil."""
    for x in range(x0 - 1, x0 + w + 1):
        F.put(x, y0 - 1, INK)
    for y in range(y0, y0 + h):
        for x in range(x0, x0 + w):
            F.put(x, y, KOKU_SCL)
    ix = x0 + w // 2 - 1
    for y in range(y0, y0 + h):
        F.put(ix, y, KOKU_IRIS)
        F.put(ix + 1, y, KOKU_IRIS)
    F.put(ix + (1 if x0 > 15 else 0), y0 + h // 2, KOKU_PUP)
    if kanji:                                               # the engraved "Upper Moon / One" marks on the irises
        F.put(ix + (0 if x0 > 15 else 1), y0, (120, 70, 10))


@mark("koku_eyes")
def _koku_eyes(F):
    """Six eyes in three pairs: a small pair high on the forehead, the main pair, and a pair low on the cheeks."""
    F.wipe_eyes(15, 22, 5, 14)
    if not F.open:                                          # all six closed: three dark lid lines
        for x0, y0, w in ((8, 11, 4), (7, 18, 5), (5, 23, 4), (20, 11, 4), (20, 18, 5), (23, 23, 4)):
            for x in range(x0, x0 + w):
                F.put(x, y0, INK)
        return
    for x0, y0, w, h, kj in ((8, 11, 4, 2, False), (7, 17, 5, 3, True), (5, 23, 4, 2, False)):
        _koku_eye(F, x0, y0, w, h, kj)
        _koku_eye(F, 31 - (x0 + w - 1), y0, w, h, kj)


@mark("koku_mark")
def _koku_mark(F):
    """The Demon Slayer mark he carried into demonhood: red flames over the forehead and down both sides of the face
    to the jaw."""
    R, D = (176, 26, 34), (120, 12, 20)
    F.art(9, 6, ["R..R...R..R...", "RR.RR.RR.RR.R.", ".RRRRRRRRRRR..", "..RDRRRRDR...."], {"R": R, "D": D})
    for y in range(12, 31):
        w = 1 + (1 if y % 5 < 2 else 0)
        for k in range(w):
            F.put(k, y, R if k == 0 else D)
            F.put(31 - k, y, R if k == 0 else D)


@mark("koku_final")
def _koku_final(F):  # the final form: the flesh cracks open, more small eyes crowd the cheeks
    for x0, y0 in ((2, 14), (27, 14), (12, 28), (17, 28)):
        F.put(x0, y0, KOKU_SCL); F.put(x0 + 1, y0, KOKU_SCL); F.put(x0, y0 - 1, INK); F.put(x0 + 1, y0 - 1, INK)
        F.put(x0 + (1 if x0 < 16 else 0), y0, KOKU_IRIS)
    for x, y in ((14, 9), (15, 10), (16, 10), (17, 9), (13, 22), (18, 22)):
        F.put(x, y, (90, 20, 40))


WB_SKIN = (222, 162, 116)


@mark("wb_face")
def _wb_face(F):  # small amber eyes under a heavy brow, deep crow's feet and the lines of an old captain
    sh, sh2 = F.sr[0], F.sr[1]
    for x in range(5, 14):
        F.both(x, 16, sh2)
    if F.open:
        for x in range(8, 13):
            F.both(x, 18, INK)
            F.both(x, 19, (246, 240, 230))
        F.both(10, 19, (190, 140, 40)); F.both(11, 19, (150, 100, 30))
    F.both(4, 20, sh); F.both(3, 21, sh)                     # crow's feet
    for y in (21, 22, 23):
        F.put(16, y, sh2)
    F.put(15, 23, sh); F.put(17, 23, sh)
    for x in range(6, 11):
        F.both(x, 22, sh2)                                  # the deep line under each eye
    for y in range(27, 30):
        F.both(9, y, sh2)                                   # the lines down from the nose to the chin
    for x in range(13, 19):
        F.put(x, 28, (120, 60, 50))                         # the mouth, half hidden under the moustache


@mark("wb_blood")
def _wb_blood(F):  # Marineford: blood running from his brow and the corner of his mouth
    B, D = (176, 20, 26), (120, 10, 16)
    for y in range(9, 18):
        F.put(23 + (y % 2), y, B)
    for y in range(28, 32):
        F.put(19, y, B)
    F.put(23, 18, D); F.put(19, 31, D); F.put(24, 13, D)


# ==================================================================================
# shared painters
# ==================================================================================
def kimono_front(base, collar, under=None, y1=0.62):
    """A kimono closed left over right: a V of the under-collar, the collar bands crossing to the belt."""
    def f(face, px, w, h, b):
        if face != "north":
            return
        for y in range(int(h * y1)):
            t = y / (h * y1)
            c = int(w / 2 - (1 - t) * w * 0.32)
            for x in range(w):
                if abs(x - (w / 2 - (1 - t) * w * 0.32 + t * w * 0.08)) < 1.2 or abs(x - (w / 2 + (1 - t) * w * 0.32)) < 1.2:
                    _put(px, w, h, x, y, collar)
                elif c < x < w / 2 + (1 - t) * w * 0.32 and under:
                    _put(px, w, h, x, y, under)
    return f


def hakama_leg(base, foot_wrap=(236, 234, 228), sole=(60, 40, 30), line=None):
    return layered(base, [lines((SIDES, [[(0.3, 0), (0.25, 0.86)], [(0.7, 0), (0.75, 0.86)]]), line or dark(base, 0.8)),
                          region((0, 0.86, 1, 0.95), foot_wrap), region((0, 0.95, 1, 1), sole),
                          lines((("north",), [[(0.2, 0.86), (0.5, 0.95)], [(0.8, 0.86), (0.5, 0.95)]]), (90, 40, 40))])


def hanafuda(m):
    """The hanafuda earrings: a white card with a red rising sun and a band across it."""
    for s_ in (1, -1):
        m.box("head", [s_ * 4.0 - (0.5 if s_ > 0 else 0.1), 23.8, -0.5], [0.6, 2.2, 1.2],
              layered((244, 240, 230), [region((0.1, 0.25, 0.9, 0.7), (206, 36, 30)), region((0, 0.75, 1, 0.85), (40, 40, 44))]))


def high_ponytail(m, col, length, tie, tones=None, z0=3.0):
    """A long ponytail tied high at the back of the head: it rises a little out of the tie, then falls down the back."""
    hp = M.hair_paint(col)
    SC.blob(m, "hair", [0, 32.2, z0 + 0.6], [1.6, 1.4, 1.5], SC.swatch(col), slices=3)                 # the gathered hair
    m.box("hair", [-1.0, 31.6, z0 + 1.6], [2.0, 1.4, 1.0], solid(tie))                                   # the tie
    for x, k in ((-0.9, 0), (0.0, 1), (0.9, 2)):
        m.strand([x, 32.4, z0 + 2.2], [x * 0.12, 0.35, 1], 3.0, 2.4, hp, bone="hair", segs=2, thick=0.7)
        m.strand([x * 1.4, 32.2, z0 + 4.0], [x * 0.08, -1, 0.22 + 0.04 * k], length - k * 1.2, 2.8, hp, bone="hair", segs=3, thick=0.7,
                 bend=(0, 0, -0.04))


# ==================================================================================
# YORIICHI TSUGIKUNI
# ==================================================================================
YORI_HAIR = (126, 36, 42)       # key for his hair ramp: near black in shadow, dark red where light catches it
_YORI_TONES = [(24, 8, 12), (48, 14, 20), (80, 22, 28), (120, 34, 40), (164, 52, 52)]
_tones_prev_yori = M.tones


def _tones_yori(base):
    return list(_YORI_TONES) if tuple(base) == YORI_HAIR else _tones_prev_yori(base)


M.tones = _tones_yori
# his black Nichirin blade; in the Selfless State it burns red-hot
ST_YORI = dict(wrap=(28, 26, 30), diamond=(200, 60, 50), metal=(40, 36, 40), blade=(30, 30, 36), edge=(176, 182, 196),
               spine=(12, 12, 16), tsuba=(52, 40, 34), tsuba_in=(180, 140, 70), tsuba_shape="round", guard=2.4,
               saya=(30, 22, 24), saya_band=(170, 140, 90))
ST_YORI_HOT = dict(ST_YORI, blade=(196, 34, 24), edge=(255, 196, 120), spine=(110, 12, 8), kanji=(255, 140, 60))


@M.smooth_hair
def yoriichi_hair(m):
    """Long dark red hair: soft parted bangs, side locks to the jaw, a high ponytail falling to the middle of his back."""
    col = YORI_HAIR
    hp = M.hair_paint(col)
    shell(m, col, hairline=30.8, sideburn=False, teeth=0.6)
    for x, tilt in ((2.8, 0.35), (1.2, 0.15), (-1.0, -0.3)):              # swept to his right: the mark on his left shows
        m.strand([x, 31.8, -4.2], [tilt, -1, -0.3], 3.0, 2.0, hp, bone="hair", thick=0.7)
    for s_ in (1, -1):
        m.strand([s_ * 3.9, 31.2, -3.4], [s_ * 0.12, -1, -0.1], 6.0, 1.8, hp, bone="hair", thick=0.6)   # the locks framing his face
        m.strand([s_ * 4.2, 30.6, -0.6], [s_ * 0.1, -1, 0.1], 4.0, 2.0, hp, bone="hair", thick=0.6)
    high_ponytail(m, col, 15.0, (200, 40, 40))


@fighter("yoriichi", ["sun", "selfless"])
def yoriichi(m, form):
    """Yoriichi Tsugikuni, the first Sun Breathing swordsman: long dark red hair in a high ponytail, the hanafuda
    earrings, the flame-shaped birthmark on the left of his forehead, a calm half-lidded face; a black kimono under a
    dark maroon haori, grey hakama, white tabi and straw sandals; his black Nichirin sword with a plain round guard.
    Selfless State: the mark burns brighter and spreads, the black blade glows red-hot."""
    hot = form == "selfless"
    head = head_paint(YORI_HAIR, (150, 36, 40), True, "yoriichi_selfless" if hot else "yoriichi")
    kim, hak = (34, 30, 36), (92, 86, 90)
    torso = layered(kim, [kimono_front(kim, (58, 52, 60), (24, 20, 26))])
    arm = layered(kim, [region((0, 0.88, 1, 1), M.SKIN)])
    base_body(m, torso, arm, hakama_leg(hak), head)
    both_legs(m, [-0.7, 3.8, -2.7], [5.1, 8.4, 5.4], layered(hak, [lines((SIDES, [[(0.3, 0), (0.25, 1)], [(0.7, 0), (0.75, 1)]]), dark(hak, 0.8))]))
    m.box("body", [-4.4, 11.4, -2.5], [8.8, 1.6, 5.0], layered((56, 46, 44), [region((0, 0.45, 1, 0.55), (80, 66, 60))]))  # the obi
    maroon = (112, 30, 36)

    def hem(face, px, w, h, b):                              # a darker band along the hem of the haori
        if face in ("up", "down"):
            return
        for y in range(int(h * 0.9), h):
            for x in range(w):
                _put(px, w, h, x, y, dark(maroon, 0.7))
    hao = layered(maroon, [hem])
    haori(m, hao, hao, sleeve_len=11.0, lining=(70, 18, 24))
    yoriichi_hair(m)
    hanafuda(m)
    st = ST_YORI_HOT if hot else ST_YORI
    nichirin(m, st, length=15.0)
    saya(m, st)


# ==================================================================================
# KOKUSHIBO
# ==================================================================================
KOKU_SKIN = (230, 206, 190)


def kyoko_shape(final=False):
    """Kyokokukamusari seen flat: a dark grip, a flesh-coloured guard, then the long blade of demon flesh, purple-red,
    with eyes opening all along it."""
    flesh, flesh_d, edge = (150, 46, 86), (96, 24, 56), (236, 170, 196)
    hf = 0.18 if not final else 0.13
    eyes = (0.22, 0.4, 0.58, 0.76) if not final else (0.16, 0.28, 0.4, 0.52, 0.64, 0.76, 0.88)

    def f(xf, u):
        dx = xf - 0.5
        if u < hf:
            if abs(dx) > 0.12:
                return None
            return (40, 24, 40) if int(u * 70) % 3 else (130, 60, 120)
        if u < hf + 0.02:
            return (120, 30, 60) if abs(dx) < 0.44 else None
        t = (u - hf - 0.02) / (1 - hf - 0.02)
        half = 0.16 * (1 - 0.15 * t)
        cx = 0.5 + 0.05 * t * t
        a, b = WP.kissaki((t - 0.88) / 0.12) if t > 0.88 else (0.0, 1.0)
        q = (xf - (cx - half)) / (2 * half)
        if not (a <= q <= b):
            return None
        for ey in eyes:                                      # an eye: red rim, yellow iris, black slit
            if abs(t - ey) < 0.03 and 0.2 < q < 0.85:
                r = abs(t - ey) / 0.03 + abs(q - 0.52) / 0.32
                if r < 0.55:
                    return (20, 6, 8) if abs(q - 0.52) < 0.08 else KOKU_IRIS
                if r < 1.0:
                    return KOKU_SCL
        if q - a < 0.18:
            return flesh_d
        if b - q < 0.12:
            return edge
        return flesh
    return f


def kyoko(m, final=False):
    L = 17.0 if not final else 24.0
    hilt = 4.0
    M.flat_blade(m, "rightArm", (6, 13.1, -0.4), (0, 0.1, -1), hilt, L, 3.0 if not final else 3.6, kyoko_shape(final), grip=2.0)
    if final:  # the blade branches: lesser crescent blades grow out of its spine
        d = M.norm((0, 0.1, -1))
        g = [6, 13.1 + 0.1 * 2.0, -0.4 - 2.0]
        flesh = SC.swatch((150, 46, 86))
        edge = SC.swatch((236, 170, 196))
        # swept forward toward the tip like barbs: branches standing straight out of the blade pointed back at his
        # own head and chest whenever the sword arm came up
        # (the barbs on the underside stay near the guard: one under the tip dipped into the ground when he ran)
        for k, (at, side, ln) in enumerate(((0.3, 1, 6.0), (0.42, -1, 6.4), (0.66, 1, 5.6), (0.86, 1, 4.4))):
            p = [g[i] + d[i] * L * at for i in range(3)]
            SC.blade(m, "rightArm", [p[0], p[1] + 0.6 * side, p[2]], [0, side * 0.55, -1.0], ln, 1.4, 0.4, flesh if k % 2 else edge)


@M.smooth_hair
def kokushibo_hair(m, final=False):
    """Long black hair in a high ponytail, bangs hanging over the forehead in points, long locks down the cheeks."""
    col = (22, 20, 26)
    hp = M.hair_paint(col)
    shell(m, col, hairline=31.2, sideburn=False, teeth=0.8)
    for x, tilt in ((-3.0, -0.25), (-1.0, -0.05), (1.0, 0.05), (3.0, 0.25)):
        m.strand([x, 32.0, -4.2], [tilt, -1, -0.25], 2.4, 2.0, hp, bone="hair", thick=0.7)
    for s_ in (1, -1):
        m.strand([s_ * 4.0, 31.4, -3.2], [s_ * 0.1, -1, -0.15], 8.0, 2.0, hp, bone="hair", thick=0.6)   # long locks down the cheeks
        m.strand([s_ * 4.2, 30.8, 0.0], [s_ * 0.1, -1, 0.2], 6.0, 2.2, hp, bone="hair", thick=0.6)
    high_ponytail(m, col, 19.0 if not final else 21.0, (120, 30, 40))


@fighter("kokushibo", ["moon", "final"])
def kokushibo(m, form):
    """Kokushibo, Upper Moon One: six eyes in three pairs (crimson with golden irises), the red Demon Slayer mark over
    his forehead and down the sides of his face, long black hair in a high ponytail; a purple kimono, a black and grey
    checked hakama; Kyokokukamusari, the sword of his own flesh with eyes along its blade.
    Final form: the blade grows long and sprouts branching blades, bone blades break out of his back and his face."""
    final = form == "final"
    head = skin_swap(head_paint((22, 20, 26), (246, 206, 60), True, "kokushibo_final" if final else "kokushibo"), KOKU_SKIN)
    kim, hak1, hak2 = (98, 52, 126), (34, 30, 40), (84, 78, 92)
    torso = layered(kim, [kimono_front(kim, (60, 30, 80), (24, 20, 28)),
                          lines((("east", "west", "south"), [[(0.5, 0), (0.5, 1)]]), dark(kim, 0.85))])
    arm = layered(kim, [region((0, 0.88, 1, 1), KOKU_SKIN)])
    leg = layered(hak1, [checker(hak1, hak2, 4), region((0, 0.86, 1, 0.95), (60, 54, 64)), region((0, 0.95, 1, 1), (30, 24, 28))])
    base_body(m, torso, arm, leg, head)
    both_legs(m, [-0.7, 3.8, -2.7], [5.1, 8.4, 5.4], layered(hak1, [checker(hak1, hak2, 5)]))
    m.box("body", [-4.4, 11.4, -2.5], [8.8, 1.6, 5.0], layered((30, 24, 34), [region((0, 0.4, 1, 0.6), (110, 70, 130))]))   # the obi
    for s_ in (1, -1):  # the wide kimono sleeves
        x0 = 3.5 if s_ > 0 else -8.5
        m.box("rightArm" if s_ > 0 else "leftArm", [x0, 14.0, -2.7], [5.0, 10.2, 5.4], layered(kim, [region((0, 0.9, 1, 1), dark(kim, 0.75))]))
    kokushibo_hair(m, final)
    kyoko(m, final)
    WP.saya(m, "body", (-4.6, 12.4, -1.6), (0.05, -0.55, 1), 12, dict(saya=(60, 20, 40), saya_band=(150, 46, 86)))
    if final:  # bone blades from his back and the sides of his face
        bone_c = SC.swatch((236, 226, 214))
        flesh = SC.swatch((150, 46, 86))
        for k, (x, y, dx, dy) in enumerate(((2.6, 21, 0.6, 0.8), (-2.6, 21, -0.6, 0.8), (3.2, 16, 0.9, 0.3), (-3.2, 16, -0.9, 0.3))):
            SC.blade(m, "body", [x, y, 2.4], [dx, dy, 0.7], 6.0 - k * 0.6, 1.6, 0.5, flesh if k > 1 else bone_c)
        for s_ in (1, -1):
            SC.blade(m, "head", [s_ * 4.0, 26.4, -2.2], [s_ * 0.9, 0.5, -0.2], 2.6, 0.9, 0.4, bone_c)


# ==================================================================================
# WHITEBEARD (Edward Newgate)
# ==================================================================================
def moustache_shape():
    """The great white crescent moustache seen from the front (xf across 16 units, u up 8): thick under the nose,
    sweeping out and up into two fine points level with his brow."""
    def f(xf, u):
        a = abs(2 * xf - 1)
        yc = 0.17 + 0.7 * a ** 1.7
        th = 0.1 * (1 - a * a) + 0.022
        if abs(u - yc) > th or a > 0.97:
            return None
        return (214, 216, 222) if u < yc - th * 0.4 else (250, 250, 246)
    return f


def bisento_shape(hf=0.78):
    """The bisento seen flat (u from the butt to the tip): a gold butt cap, a long black haft bound with gold rings,
    a gold collar, then the broad curved blade: steel, a bright edge on the curved front, a dark spine notch."""
    gold, gold_d = (232, 190, 70), (170, 120, 30)
    haft, haft_l = (30, 26, 30), (60, 52, 58)
    steel, steel_d = (206, 210, 222), (140, 146, 160)

    def f(xf, u):
        dx = xf - 0.3
        if u < 0.025:
            return gold if abs(dx) < 0.07 else None
        if u < hf:
            if abs(dx) > 0.05:
                return None
            if int(u * 40) % 9 == 0:
                return gold
            return haft_l if dx < -0.02 else haft
        if u < hf + 0.025:
            return gold if abs(dx) < 0.1 else (gold_d if abs(dx) < 0.13 else None)
        t = (u - hf - 0.025) / (1 - hf - 0.025)
        lo = 0.22 + 0.06 * t                                   # the straight spine side
        hi = 0.42 + 0.48 * math.sin(math.pi * min(1, t * 0.85 + 0.1)) * (1 - t * 0.35)   # the broad curving belly
        if t > 0.86:
            hi = lo + (hi - lo) * (1 - (t - 0.86) / 0.14) + 0.02
        if not (lo <= xf <= hi):
            return None
        if xf < lo + 0.04:
            return steel_d
        if hi - xf < 0.05:
            return WP.EDGE_HI
        if hi - xf < 0.1:
            return (232, 236, 246)
        if 0.06 < t < 0.2 and abs(xf - (lo + 0.1)) < 0.03:
            return gold                                        # the gold inlay at the root of the blade
        return steel
    return f


@fighter("whitebeard", ["captain", "laststand"])
def whitebeard(m, form):
    """Whitebeard, Edward Newgate: a giant, broad and heavily muscled (built bulky here and scaled up in game); the
    great white crescent moustache curving up past his cheeks, a black bandana, small amber eyes; bare scarred chest,
    a dark sash, pale blue-violet trousers, black boots; the white captain's coat on his shoulders; the bisento.
    Last Stand: blood running from his wounds, the coat torn."""
    last = form == "laststand"
    skin = WB_SKIN
    head = skin_swap(head_paint((232, 214, 160), (190, 140, 40), True, "whitebeard_last" if last else "whitebeard"), skin)
    sh = dark(skin, 0.8)
    blood = (150, 16, 22)

    def chest(face, px, w, h, base):
        if face == "south":
            for y in range(int(h * 0.1), h):
                _put(px, w, h, w // 2, y, sh)
            return
        if face != "north":
            return
        for x in range(2, w - 2):                              # the great pecs
            yy = int(h * 0.34 - ((x - w / 2) / (w / 2)) ** 2 * h * 0.1)
            _put(px, w, h, x, yy, sh)
        for y in range(int(h * 0.04), h):
            _put(px, w, h, w // 2, y, sh)
        for fy in (0.52, 0.68, 0.84):                          # the abs
            for x in range(int(w * 0.34), int(w * 0.66)):
                _put(px, w, h, x, int(h * fy), sh)
        S = (176, 110, 86)                                     # old scars crossing his chest
        for i in range(int(w * 0.5)):
            _put(px, w, h, int(w * 0.18) + i, int(h * 0.12) + i // 2, S)
            _put(px, w, h, int(w * 0.8) - i // 2, int(h * 0.2) + i, S)
        if last:                                               # Marineford: wounds and blood
            for cx, cy, r in ((0.3, 0.3, 0.09), (0.66, 0.55, 0.11), (0.45, 0.8, 0.08)):
                for y in range(h):
                    for x in range(w):
                        if ((x + 0.5) / w - cx) ** 2 + (((y + 0.5) / h - cy) * 0.7) ** 2 < r * r:
                            _put(px, w, h, x, y, blood)
                for y in range(int(h * (cy + r)), min(h, int(h * (cy + r + 0.18)))):
                    _put(px, w, h, int(w * cx), y, blood)

    def muscle(face, px, w, h, base):
        if face in ("north", "south"):
            for y in range(int(h * 0.25), int(h * 0.85)):
                _put(px, w, h, w // 2, y, dark(skin, 0.88))
        if last and face == "north":
            for y in range(int(h * 0.3), int(h * 0.55)):
                _put(px, w, h, int(w * 0.3), y, blood)
    trousers = (150, 152, 200)
    legs = layered(trousers, [lines((SIDES, [[(0.3, 0), (0.24, 1)], [(0.7, 0), (0.76, 1)]]), dark(trousers, 0.84))])
    base_body(m, layered(skin, [chest]), solid(skin), legs, head)
    m.cubes[:] = [c for c in m.cubes if c["bone"] not in ("rightArm", "leftArm", "body", "rightLeg", "leftLeg")]
    m.box("body", [-6.0, 10.6, -3.4], [12.0, 14.2, 6.8], layered(skin, [chest]))
    m.box("body", [-4.4, 23.6, -1.8], [8.8, 2.4, 4.4], solid(skin))                          # the trapezius
    arm_p = layered(skin, [muscle])
    for bone, s_ in (("rightArm", 1), ("leftArm", -1)):
        def B(x0, y0, z0, sx, sy, sz, p, bone=bone, s_=s_):
            m.box(bone, [x0 if s_ > 0 else -(x0 + sx), y0, z0], [sx, sy, sz], p)
        B(5.4, 17.6, -3.4, 6.0, 7.0, 6.8, arm_p)              # the deltoid
        B(5.8, 12.4, -2.9, 5.4, 6.0, 5.8, arm_p)              # the upper arm
        B(5.6, 7.8, -3.0, 5.8, 5.0, 6.0, arm_p)               # the forearm
        B(5.8, 5.4, -2.8, 5.4, 2.6, 5.6, solid(skin))         # the fist
        B(5.5, 9.8, -3.1, 6.0, 1.2, 6.2, solid((40, 40, 50)))  # the dark wrist band
    for bone, s_ in (("rightLeg", 1), ("leftLeg", -1)):
        m.box(bone, [-0.6 if s_ > 0 else -5.6, 3.4, -3.1], [6.2, 8.8, 6.2], legs)              # baggy trousers
        m.box(bone, [-0.3 if s_ > 0 else -5.0, 0, -2.9], [5.3, 4.2, 5.8], layered((26, 24, 28), [region((0, 0, 1, 0.15), (60, 58, 66))]))   # black boots
    # the sash: a wide dark band knotted at his left hip, its ends hanging
    sash = (36, 40, 66)
    m.box("body", [-6.4, 9.6, -3.8], [12.8, 3.0, 7.6], layered(sash, [region((0, 0.42, 1, 0.5), dark(sash, 0.75))]))
    m.box("body", [-6.6, 4.0, -3.0], [1.6, 6.0, 2.4], layered(sash, [region((0, 0.9, 1, 1), dark(sash, 0.7))]))
    # the white captain's coat on his shoulders, its long empty sleeves hanging, pale blue inside
    coat, lining = (242, 242, 238), (170, 186, 214)

    def coat_p(face, px, w, h, base):
        if face == "north":
            for y in range(h):
                for x in range(w):
                    _put(px, w, h, x, y, lining)
        if last and face in ("south", "east", "west"):         # torn and bloodied
            for x in range(w):
                cut = int(h * 0.06 * (1 + math.sin(x * 1.7)))
                for y in range(h - cut, h):
                    px[x, y] = (0, 0, 0, 0)
            for cx, cy in ((0.3, 0.4), (0.7, 0.62)):
                for y in range(int(h * cy), int(h * (cy + 0.12))):
                    _put(px, w, h, int(w * cx), y, blood)
                    _put(px, w, h, int(w * cx) + 1, y, dark(blood, 0.8))
    cp = layered(coat, [lines((("south",), [[(x, 0.05), (x + 0.02, 0.95)] for x in (0.18, 0.38, 0.62, 0.82)]), (214, 214, 210)), coat_p])
    m.box("body", [-11.6, 1.6, 3.7], [23.2, 23.6, 0.8], cp)
    for s_ in (1, -1):
        m.box("body", [s_ * 11.6 - 0.4, 1.6, 0.8], [0.8, 23.6, 2.9], cp)
        m.box("body", [s_ * 8.8 - 3.6, 23.6, -4.0], [7.2, 2.8, 8.2], layered(coat, [region((0, 0.8, 1, 1), lining, faces=("down",))]))   # over the shoulders
    m.box("body", [-5.0, 24.6, 2.0], [10.0, 3.4, 2.4], layered(coat, [region((0, 0, 1, 1), lining, faces=("north",))]))   # the collar
    # the black bandana: tied over the top of the head, its knot and tails at the back
    band = (24, 22, 28)
    m.box("hat", [-4.25, 29.5, -4.25], [8.5, 2.8, 8.5], layered(band, [region((0, 0.85, 1, 1), (44, 42, 50), faces=SIDES)]))
    SC.blob(m, "hat", [0, 30.4, 4.6], [1.0, 0.9, 0.7], SC.swatch(band), slices=2)
    for s_ in (1, -1):
        m.strand([s_ * 0.6, 30.2, 4.8], [s_ * 0.35, -1, 0.4], 5.0, 1.6, solid(band), bone="hat", segs=2, thick=0.3)
    # blond hair under the bandana at the temples and the nape
    hp = M.hair_paint((232, 214, 160))
    for s_ in (1, -1):
        m.box("head", [s_ * 4.05 - 0.4, 26.6, -1.6], [0.8, 2.8, 4.4], hp)
    m.box("head", [-3.8, 25.8, 4.0], [7.6, 3.6, 0.6], hp)
    # the great crescent moustache: from under the nose out across the cheeks, sweeping up past the head in points
    m.box("head", [-8.0, 24.4, -4.6], [16.0, 8.0, 0], M._sprite(moustache_shape()))
    m.cubes[-1]["hires"] = 4
    # held a fifth of the way up the haft, so the butt stays clear of the ground and the legs when he walks
    WB_BIS = 39.0
    WP.broad(m, "rightArm", (8.6, 6.7, -0.2), (0.08, 1, -0.75), (-1, 0, 0.1), WB_BIS * 0.2, WB_BIS, 10.0, bisento_shape(0.75),
             (28, 24, 28), grip=0.0, shift=-(0.5 - 0.3) * 10.0, t=0.3)

