"""Yuta Okkotsu (Jujutsu Kaisen): the special-grade sorcerer bound to Rika, after the anime (JJK 0 and the Culling Game).

Same house style and helpers as chars_new22.py / chars_v21c.py (8x8 head, 32 px face painted by MARKS, strand hair,
flat 2D sword sprite). Chained at the very end of chars_extra.py like the other batches.

Look (anime reference sheet): black, messy medium hair with a fringe over the forehead and locks over the ears; dark
tired eyes with dark bags under them; pale skin. His own WHITE Jujutsu High uniform: a high-collared white jacket that
closes diagonally from the collar across to his right side with brass buttons, the loose sleeves pushed up below the
elbow; dark trousers with the white drawstring at the waist (as the anime draws them), white sneakers; the silver
ring on his left ring finger; the katana in his right hand (black wrapped hilt, round dark guard, steel blade) and its
long dark sword bag slung on his back by a strap over his right shoulder.
Forms: "base" (Okkotsu), "rika" (Rika fully manifested: the blade sheathed in her black-violet cursed energy, the ring
glowing, his eyes gone dark and fixed)."""
import math

import models as M
import sculpt as SC
from models import SIDES, _put, mix, base_body, dark, head_paint, layered, light, lines, shell, solid
from chars_extra import region
from chars_new22 import mark, nichirin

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


YU_HAIR = (22, 22, 30)
YU_SKIN = (246, 222, 204)       # pale
YU_IRIS = (44, 40, 52)          # dark, near-black eyes
WHITE = (240, 242, 246)
WHITE_SH = (206, 212, 224)
TROUSERS = (36, 36, 44)
BRASS = (214, 168, 70)
RING = (214, 220, 232)

M.FACE32.update({
    "yuta": dict(eye="round", brow="fine", mouth="neutral", marks=["yuta_bags"]),
    "yuta_rika": dict(eye="round", brow="sharp", mouth="neutral", marks=["yuta_bags", "yuta_rika"]),
})


@mark("yuta_bags")
def _yuta_bags(F):
    """the dark bags under his eyes (two rows, darker at the inner corner) - the tired look of the anime"""
    bag, bag2 = (128, 108, 122), (176, 156, 160)
    for x in range(7, 13):
        F.both(x, 22, bag if 8 <= x <= 11 else bag2)
    for x in range(8, 12):
        F.both(x, 23, bag2)


@mark("yuta_rika")
def _yuta_rika(F):
    """Rika out: the eyes go flat black with a faint violet glint, the bags deeper"""
    if F.open:
        for y in (18, 19, 20):
            for x in (9, 10, 11):
                F.both(x, y, (14, 10, 20))
        F.both(9, 18, (170, 120, 230))
    for x in range(8, 12):
        F.both(x, 22, (110, 70, 90))


@M.smooth_hair
def yuta_hair(m):
    """Messy black hair of medium length: a heavy uneven fringe over the forehead (one lock parted off to his left),
    locks over the ears, short tufts sticking out at the crown and the nape."""
    hp = M.hair_paint(YU_HAIR)
    shell(m, YU_HAIR, hairline=30.4, sideburn=True, teeth=0.9)
    for x, tilt, ln in ((-2.9, -0.35, 3.4), (-1.3, -0.12, 3.8), (0.3, 0.05, 3.2), (1.7, 0.25, 3.6), (3.0, 0.45, 2.8)):
        m.strand([x, 31.8, -4.2], [tilt, -1, -0.4], ln, 2.2, hp, bone="hair", thick=0.7)
    for s_ in (1, -1):
        m.strand([s_ * 4.2, 30.8, -1.8], [s_ * 0.25, -1, 0.05], 4.0, 2.4, hp, bone="hair", thick=0.6)
        m.strand([s_ * 4.1, 30.6, 0.8], [s_ * 0.4, -0.9, 0.3], 3.6, 2.4, hp, bone="hair", thick=0.6)
        m.strand([s_ * 3.4, 31.4, 2.8], [s_ * 0.5, -0.6, 0.7], 3.0, 2.4, hp, bone="hair", thick=0.6)
    for x, z in ((-1.8, -1.6), (1.6, -1.2), (0.0, 0.4), (-2.2, 2.2), (2.0, 2.4), (0.2, 3.0)):
        m.strand([x, 32.0, z], [x * 0.35, 0.35, z * 0.3 + 0.3], 2.8, 2.6, hp, bone="hair", thick=0.7, bend=(0, -0.25, 0))
    for x in (-1.4, 0.0, 1.4):  # the nape
        m.strand([x, 26.8, 4.1], [x * 0.2, -1, 0.35], 2.2, 2.0, hp, bone="hair", thick=0.6)


def jacket_front(face, px, w, h, base):
    """the white jacket's diagonal closure: from the middle of the collar across to his right side, then straight
    down; two brass buttons on it, a soft fold under the arms"""
    if face == "north":
        ln = (170, 178, 194)
        cx = w // 2
        for y in range(h):
            if y < int(h * 0.3):
                x = cx + int((y / (h * 0.3)) * (w * 0.28))
            else:
                x = cx + int(w * 0.28)
            _put(px, w, h, x, y, ln)
        for fy in (0.1, 0.42):
            bx = cx + int(min(fy, 0.3) / 0.3 * w * 0.28) + 1
            _put(px, w, h, bx, int(h * fy), BRASS)
            _put(px, w, h, bx, int(h * fy) + 1, dark(BRASS, 0.7))
    if face in ("east", "west"):
        for y in range(int(h * 0.15), int(h * 0.9), 3):
            _put(px, w, h, w // 2, y, WHITE_SH)


def sleeve_folds(face, px, w, h, base):
    """loose sleeves gathered just below the elbow"""
    if face in ("up", "down"):
        return
    for y in (int(h * 0.62), int(h * 0.66)):
        for x in range(w):
            if (x + y) % 3:
                _put(px, w, h, x, y, WHITE_SH)


ST_YUTA = dict(wrap=(30, 30, 38), diamond=(80, 80, 96), metal=(60, 60, 70), blade=(196, 202, 214), edge=(240, 244, 250),
               spine=(110, 116, 130), tsuba=(34, 34, 40), tsuba_in=(70, 70, 80), tsuba_shape="round", curve=0.05)
ST_YUTA_RIKA = dict(ST_YUTA, blade=(70, 40, 100), edge=(214, 170, 255), spine=(24, 10, 36))


def sword_bag(m):
    """the long dark sword bag on his back, slung by a strap from his right shoulder down to his left hip"""
    bag = layered((30, 30, 40), [lines((SIDES, [[(0.5, 0), (0.5, 1)]]), (52, 52, 66))])
    m.box("body", [-1.3, 9.0, 2.0], [2.6, 17.0, 1.6], bag, rot=[0, 0, -24], pivot=[0, 17.5, 2.8])
    m.box("body", [-1.5, 25.2, 1.9], [3.0, 1.6, 1.8], solid((24, 26, 40)), rot=[0, 0, -24], pivot=[0, 17.5, 2.8])   # tied top
    strap = solid((48, 50, 70))
    m.box("body", [-0.45, 12.0, -2.2], [0.9, 12.6, 0.3], strap, rot=[0, 0, -34], pivot=[0, 18, -2.1])                # across the chest
    m.box("body", [-0.45, 12.0, 2.0], [0.9, 12.6, 0.3], strap, rot=[0, 0, 34], pivot=[0, 18, 2.1])                   # across the back


# ---------------------------------------------------------------- the katana, modelled (not a flat sprite)
KWRAP, KWRAP2, KGOLD, KGOLD2 = (112, 26, 34), (36, 16, 20), (206, 166, 72), (140, 104, 40)    # his first katana (anime):
KSAYA = (22, 22, 28)                                                                         # maroon wrap, gold tsuba


def _wrap_paint(face, img):
    """the tsuka: maroon cord wrapped over the same, its crossings making a row of dark diamonds"""
    w, h = img.size
    px = img.load()
    for y in range(h):
        for x in range(w):
            k = (y % 6) / 6.0
            dd = abs(x - (w - 1) / 2) / max(1, (w - 1) / 2) + abs(k - 0.5) * 2
            c = KWRAP2 if dd < 0.8 else KWRAP
            if face in ("up", "down"):
                c = KWRAP
            px[x, y] = c + (255,)


def _gold(face, img):
    w, h = img.size
    px = img.load()
    for y in range(h):
        for x in range(w):
            rim = x in (0, w - 1) or y in (0, h - 1)
            px[x, y] = (KGOLD2 if rim else KGOLD if (x + y) % 5 else (236, 204, 120)) + (255,)


def blade_paint(tip=False, rika=False, flip=False):
    """one length of the blade, its flat faces: the dark spine (shinogi-ji), the polished body, the misty white hamon
    in waves above the edge, the bright cutting edge; the kissaki tapers to its point. Rika: a black blade, its
    hamon and edge glowing violet."""
    spine, body, hamon, edge = ((70, 76, 90), (176, 184, 198), (236, 240, 248), (252, 252, 255)) if not rika else \
        ((16, 8, 26), (48, 22, 72), (186, 110, 255), (236, 206, 255))

    def p(face, img):
        w, h = img.size
        px = img.load()
        for y in range(h):
            v = 1 - y / max(1, h - 1)                         # 0 at the base of this length, 1 at its far end
            for x in range(w):
                q = (x + 0.5) / w
                if flip:
                    q = 1 - q                                 # q: 0 = spine, 1 = edge
                if face in ("up", "down"):
                    c = edge if face == "down" else spine
                elif face in ("east", "west"):
                    c = edge if (face == "west") != flip else spine
                else:
                    if tip and q < v * 0.85 - 0.05:            # the kissaki: the spine line sweeps down to the point
                        px[x, y] = (0, 0, 0, 0)
                        continue
                    wave = 0.62 + 0.06 * math.sin(y * 1.3) + 0.03 * math.sin(y * 3.1)
                    c = spine if q < 0.22 else (edge if q > 0.9 else hamon if q > wave else body)
                    if 0.22 <= q < 0.27:
                        c = mix(spine, body, 0.5)           # the shinogi ridge line
                px[x, y] = c + (255,)
    return p


def aura_paint(face, img):
    """Rika's black-violet cursed energy licking off the blade: ragged flames round the outline, hollow inside"""
    w, h = img.size
    px = img.load()
    for y in range(h):
        for x in range(w):
            px[x, y] = (0, 0, 0, 0)
    if face in ("up", "down"):
        return
    for y in range(h):
        for x in range(w):
            q = abs((x + 0.5) / w - 0.5) * 2
            lick = 0.42 + 0.3 * abs(math.sin(y * 0.9 + x * 0.3))
            if q > lick:
                px[x, y] = ((150, 70, 230) if q < lick + 0.18 else (60, 20, 110)) + (255,)


def katana(m, bone="rightArm", hand=(6, 13.1, -0.4), direction=(0, 0.1, -1), blade=19.0, hilt=5.6, rika=False, aura=False, grip_at=2.4):
    """A proper katana in the hand, modelled: the gold kashira, the wrapped tsuka through the fist, the round gold
    tsuba (two plates turned 45 apart), the habaki, then a long curved blade in four lengths, each turned a little
    further toward the spine (the sori), the last one the kissaki. aura: Rika's flames round the blade."""
    d = SC.norm(direction)
    u = SC.sub([0, 1, 0], SC.mul(d, SC.dot([0, 1, 0], d)))
    u = SC.norm(u) if SC.length(u) > 1e-3 else [0, 0, 1]
    e = SC.mul(u, -1)                                          # the edge faces down
    ts = SC.add(list(hand), SC.mul(d, grip_at))                # the tsuba, just in front of the fist
    SC.obox(m, bone, SC.sub(ts, SC.mul(d, hilt / 2)), [1.05, hilt, 0.9], _wrap_paint, d, 0, e)
    m.cubes[-1]["hires"] = 2
    SC.obox(m, bone, SC.sub(ts, SC.mul(d, hilt + 0.25)), [1.25, 0.6, 1.05], _gold, d, 0, e)
    for sp in (0, 45):
        SC.obox(m, bone, ts, [2.9, 0.45, 2.9], _gold, d, sp)
    SC.obox(m, bone, SC.add(ts, SC.mul(d, 0.65)), [1.4, 0.9, 0.55], _gold, d, 0, e)
    p = SC.add(ts, SC.mul(d, 1.1))
    n = 4
    L = blade / n
    for i in range(n):
        di = SC.norm(SC.add(d, SC.mul(u, 0.045 * (i + 0.5))))
        ei = SC.norm(SC.sub(e, SC.mul(di, SC.dot(e, di))))
        wdt = 1.7 - 0.1 * i if i < n - 1 else 1.15
        c = SC.add(p, SC.mul(di, L / 2))
        SC.obox(m, bone, c, [wdt, L + 0.12, 0.3], blade_paint(rika=rika), di, 0, ei)
        m.cubes[-1]["hires"] = 4
        if aura:
            SC.obox(m, bone, c, [wdt + 2.2, L + 0.6, 1.3], aura_paint, di, 0, ei)
            m.cubes[-1]["hires"] = 2
        p = SC.add(p, SC.mul(di, L))


def back_hilts(m):
    """Culling Game: more than one sword in the bag on his back - two hilts stick out of its open top"""
    for k, (dx, tilt) in enumerate(((-0.5, -0.1), (0.7, 0.15))):
        base = [dx - 3.4 + k * 1.2, 25.6, 3.0]
        dd = SC.norm([-0.42 + tilt, 1, 0.12])
        SC.obox(m, "body", SC.add(base, SC.mul(dd, 2.6)), [1.0, 5.2, 0.9], _wrap_paint, dd)
        for sp in (0, 45):
            SC.obox(m, "body", base, [2.4, 0.4, 2.4], _gold, dd, sp)


@fighter("yuta", ["base", "rika"])
def yuta(m, form):
    rika = form == "rika"
    head = head_paint(YU_HAIR, YU_IRIS, True, "yuta_rika" if rika else "yuta")
    torso = layered(WHITE, [jacket_front, region((0, 0.9, 1, 1), WHITE_SH)])
    arm = layered(WHITE, [sleeve_folds, region((0, 0.68, 1, 1), YU_SKIN), region((0, 0.66, 1, 0.68), WHITE_SH)])
    leg = layered(TROUSERS, [region((0, 0.0, 1, 0.08), WHITE), region((0, 0.86, 1, 1), (236, 236, 240)),
                             region((0, 0.95, 1, 1), (200, 200, 206)),
                             lines((("north",), [[(0.5, 0.86), (0.5, 0.94)]]), (150, 150, 160))])
    base_body(m, torso, arm, leg, head)
    m.box("body", [-4.25, 21.4, -2.3], [8.5, 3.2, 4.6], layered(WHITE, [region((0, 0, 1, 0.2), WHITE_SH)]))      # the high collar
    SC.box_at(m, "body", [-1.6, 23.0, -2.42], [0.6, 0.6, 0.2], SC.swatch(BRASS))                                 # its button
    m.box("body", [-4.3, 11.4, -2.35], [8.6, 1.4, 4.7], layered(WHITE, [region((0, 0.6, 1, 1), WHITE_SH)]))      # the jacket's gathered hem
    for x in (-0.5, 0.5):  # the trousers' white drawstring hanging in front
        m.box("body", [x - 0.15, 8.6, -2.45], [0.3, 3.0, 0.2], solid((236, 236, 240)))
    # the silver ring on his left ring finger
    m.box("leftArm", [-8.15, 12.5, -1.4], [0.4, 0.6, 1.4], solid(RING if not rika else (230, 200, 255)))
    yuta_hair(m)
    sword_bag(m)
    katana(m, rika=rika, aura=rika)
    if rika:
        back_hilts(m)
