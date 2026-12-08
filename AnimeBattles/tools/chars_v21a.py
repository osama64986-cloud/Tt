"""2.1 batch A: Gogeta, Jiren, Goku Black and Saitama.

Built on the helpers of models.py, chars_extra.py and chars_new22.py (same house style: 8x8 head, 32 px faces, clean
cel pixel art, strand hair). Imported at the very end of chars_extra.py, which chains FORMS and build().
"""
import math

import models as M
import sculpt as SC
from models import SIDES, _put, both_arms, both_legs, base_body, dark, head_paint, layered, light, lines, mix, solid
from chars_extra import _strip_ears, region, skin_swap
from chars_new22 import mark, plain_head, INK, WHITE_E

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


def with_skin(skin, fn, *a, **kw):
    """Run fn while models.SKIN is `skin` (ears and other skin boxes painted at call time)."""
    old = M.SKIN
    M.SKIN = skin
    try:
        return fn(*a, **kw)
    finally:
        M.SKIN = old


# ==================================================================================
# shared Dragon Ball pieces
# ==================================================================================
def db_boots(m, boot, toe=None, cuff=None):
    """Goku-style boots: the shaft, a darker cuff at the top, a toe cap and a light sole."""
    both_legs(m, [-0.3, 0, -2.3], [4.4, 5.25, 4.6], layered(boot, [lines((("north",), [[(0.3, 0.3), (0.7, 0.3)], [(0.3, 0.55), (0.7, 0.55)]]),
                                                                       cuff or dark(boot, 0.6))]))
    both_legs(m, [-0.5, 4.5, -2.5], [4.8, 1.25, 5], solid(cuff or dark(boot, 0.8)))
    both_legs(m, [0.1, 0, -3.3], [3.6, 1.75, 1.25], solid(toe or boot))
    both_legs(m, [-0.35, 0, -2.4], [4.5, 0.5, 4.8], solid((228, 214, 186)))


def baggy_pants(m, col):
    pants = layered(col, [lines((SIDES, [[(0.5, 0.05), (0.55, 0.6), (0.4, 1)], [(0.15, 0.3), (0.3, 0.9)]]), dark(col, 0.7))])
    both_legs(m, [-0.4, 5, -2.4], [4.6, 7, 4.8], pants)


def sash(m, col, knot_front=True):
    belt = layered(col, [lines((SIDES, [[(0, 0.5), (1, 0.45)]]), light(col, 0.25))])
    m.box("body", [-4.6, 12, -2.6], [9.2, 1.75, 5.2], belt)
    if knot_front:
        m.box("body", [-2.6, 11.4, -3.2], [2.6, 2.4, 1.2], solid(col))
        m.strand([-2.2, 11.6, -3.1], [-0.25, -1, -0.15], 4.2, 1.4, solid(col), bone="body", segs=2, thick=0.4)
        m.strand([-1.2, 11.6, -3.1], [0.1, -1, -0.15], 3.6, 1.4, solid(col), bone="body", segs=2, thick=0.4)
    else:
        m.box("body", [-1.25, 11.5, 2.4], [2.5, 2.25, 1], solid(dark(col, 0.9)))
        m.strand([-0.6, 12, 3], [-0.35, -1, 0.25], 4.5, 1.25, solid(col), bone="body", segs=2)
        m.strand([0.6, 12, 3], [0.35, -1, 0.3], 4, 1.25, solid(col), bone="body", segs=2)


def muscle_chest(skin):
    """Bare chest seen through an open vest: pecs, sternum, abs."""
    def f(face, px, w, h, base):
        if face != "north":
            return
        t = M.ramp(skin)
        cx = w // 2
        for x in range(int(w * 0.3), int(w * 0.7)):
            _put(px, w, h, x, int(h * 0.34) + (1 if abs(x - cx) < 2 else 0), t[1])
        for y in range(int(h * 0.12), int(h * 0.9)):
            _put(px, w, h, cx, y, t[1])
        for row in (0.5, 0.63, 0.76):
            for x in range(cx - 3, cx + 4):
                if x != cx:
                    _put(px, w, h, x, int(h * row), t[1])
    return f


# ==================================================================================
# GOGETA — the Fusion Dance of Goku and Vegeta (Dragon Ball Super: Broly)
# ==================================================================================
GOG_VEST, GOG_TRIM = (30, 34, 58), (238, 160, 40)
GOG_PANTS, GOG_SASH = (240, 234, 214), (60, 150, 160)   # Broly film: cream-white trousers, a teal sash
GOG_SKIN = M.SKIN
M.FACE32.update({
    "gogeta": dict(eye="anime", brow="angled", mouth="smirk", marks=["gogeta_eyes"]),
})


@mark("gogeta_eyes")
def _gogeta_eyes(F):  # Vegeta's sharper lids over Goku's eyes: a heavier ink line slanting in to the nose
    if F.open:
        for x in range(10, 14):
            F.both(x, 16 + (x - 10) // 2, INK)


def gogeta_vest(face, img):
    """The Metamoran vest: dark navy over the shoulders, sides and back, open down the chest (see-through there), the
    edges trimmed in padded orange-gold."""
    M.pixel_mat(img, GOG_VEST, face)
    if face in ("up", "down"):
        return
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            u, v = (x + 0.5) / w, (y + 0.5) / h
            if face == "north":
                half = 0.2 + 0.12 * v                  # the opening widens toward the waist
                if abs(u - 0.5) < half:
                    px[x, y] = (0, 0, 0, 0)
                elif abs(u - 0.5) < half + 0.09:
                    px[x, y] = GOG_TRIM + (255,)
            elif v > 0.93:
                px[x, y] = GOG_TRIM + (255,)


def gogeta_hair_fringe(m, c, ssj):
    hp = M.hair_paint(c)
    if ssj:  # the fused Saiyan's signature: a long lock falling over his forehead, a shorter one beside it
        m.strand([0.1, 31.8, -4.4], [0.1, -1, -0.45], 4.6, 1.5, hp, bend=(-0.1, 0, 0))
    else:    # base: Goku's bangs with Vegeta's widow's peak lock down the middle
        m.strand([0.2, 31.8, -4.35], [0.05, -1, -0.35], 5.0, 2.0, hp)


@fighter("gogeta", ["base", "ssj", "ssb"])
def gogeta(m, form):
    """Gogeta (Dragon Ball Super: Broly): Goku and Vegeta fused by the Fusion Dance. Spiky Goku-like hair with the
    Gogeta fringe falling over his forehead; the Metamoran vest (dark navy, open down the bare chest, padded orange
    trim), bare arms, orange baggy trousers held by a white sash, dark boots. Super Saiyan: golden hair, teal eyes.
    Super Saiyan Blue: cyan hair, blue eyes."""
    hair, iris, hair_fn = {
        "base": ((24, 22, 32), (36, 30, 36), M.goku_hair_base),
        "ssj": ((255, 208, 40), (0, 172, 160), M.goku_hair_ssj),
        "ssb": ((40, 176, 255), (30, 126, 236), M.goku_hair_ssj),
    }[form]
    head = head_paint(hair, iris, True, "gogeta")
    torso = layered(GOG_SKIN, [muscle_chest(GOG_SKIN)])
    base_body(m, torso, M.skin_arm(), solid(GOG_PANTS), head)
    m.box("body", [-4.3, 12.4, -2.35], [8.6, 11.8, 4.7], gogeta_vest)                         # the vest
    for s_ in (1, -1):  # padded shoulders, trimmed in orange
        pad = layered(GOG_VEST, [region((0, 0.7, 1, 1), GOG_TRIM)])
        m.box("body", [3.4 if s_ > 0 else -7.6, 21.8, -2.5], [4.2, 2.4, 5.0], pad)
    baggy_pants(m, GOG_PANTS)
    sash(m, GOG_SASH, knot_front=True)
    both_arms(m, [3.6, 12, -2.4], [4.8, 2.6, 4.8], layered((30, 34, 58), [lines((SIDES, [[(0, 0.2), (1, 0.2)]]), (60, 66, 100))]))   # wristbands
    db_boots(m, (26, 26, 34), toe=(26, 26, 34), cuff=(234, 230, 220))
    hair_fn(m, hair)
    gogeta_hair_fringe(m, hair, form != "base")


# ==================================================================================
# GOKU BLACK — Zamasu in Goku's body (Dragon Ball Super, Future Trunks saga)
# ==================================================================================
BLK_GI, BLK_UNDER, BLK_SASH, BLK_BOOT = (122, 122, 128), (64, 64, 72), (200, 30, 36), (40, 40, 48)
M.FACE32.update({
    "goku_black": dict(eye="narrow", brow="sharp", mouth="smirk", marks=["black_lids"]),
    "goku_rose": dict(eye="narrow", brow="sharp", mouth="smirk", marks=["black_lids"]),
})


@mark("black_lids")
def _black_lids(F):  # Zamasu's cold look: heavy lids half over the eyes, a crease under them
    if F.open:
        for x in range(6, 14):
            F.both(x, 17, INK)
        for x in range(7, 13):
            F.both(x, 22, F.sr[1])


def black_gi_front(face, px, w, h, base):
    """The dark grey gi top over a black turtleneck: a V of black at the neck, no emblem."""
    if face != "north":
        return
    rp = M.ramp(BLK_GI)
    cx = w // 2
    for y in range(0, h // 3 + 1):
        half = max(0, (h // 3 - y) * 3 // 4)
        for x in range(cx - half, cx + half):
            _put(px, w, h, x, y, BLK_UNDER)
        _put(px, w, h, cx - half - 1, y, rp[0])
        _put(px, w, h, cx + half, y, rp[0])
    for x, y in ((3, h - 7), (4, h - 6), (4, h - 5), (5, h - 4), (w - 4, h - 7), (w - 5, h - 6), (w - 5, h - 5), (w - 6, h - 4)):
        _put(px, w, h, x, y, rp[1])


@fighter("goku_black", ["base", "rose"])
def goku_black(m, form):
    """Goku Black: Goku's body worn by Zamasu. The dark charcoal gi with no emblem over a black long-sleeved turtleneck,
    a crimson sash, dark boots; one green Potara earring on his left ear and the silver Time Ring on his right hand.
    Super Saiyan Rose: Goku's Super Saiyan hair turned a soft rose pink, the eyes a cold silver-grey."""
    rose = form == "rose"
    hair = (244, 120, 178) if rose else (24, 22, 30)
    iris = (150, 150, 162) if rose else (34, 30, 36)
    head = head_paint(hair, iris, True, "goku_rose" if rose else "goku_black")
    sleeve = layered(BLK_UNDER, [region((0, 0.86, 1, 1), M.SKIN), region((0, 0.8, 1, 0.86), dark(BLK_UNDER, 0.7))])
    base_body(m, solid(BLK_UNDER), sleeve, solid(BLK_UNDER), head)
    m.box("body", [-4.25, 12.5, -2.3], [8.5, 11.75, 4.6], layered(BLK_GI, [black_gi_front]))
    m.box("body", [-4.4, 9.5, -2.45], [8.8, 3.25, 4.9], layered(BLK_GI, [lines((SIDES, [[(0.2, 0), (0.15, 1)], [(0.75, 0), (0.85, 1)]]), dark(BLK_GI, 0.7))]))
    m.box("body", [-0.5, 18, -2.6], [1, 6.5, 0.5], solid(dark(BLK_GI, 0.85)), rot=[0, 0, -26], pivot=[0, 18, -2.6])
    m.box("body", [-0.5, 18, -2.6], [1, 6.5, 0.5], solid(dark(BLK_GI, 0.85)), rot=[0, 0, 26], pivot=[0, 18, -2.6])
    m.box("body", [-2.4, 23.2, -2.4], [4.8, 1.2, 4.8], solid(BLK_UNDER))                     # the turtleneck collar
    both_arms(m, [3.75, 19.25, -2.25], [4.5, 5, 4.5], layered(BLK_GI, [lines((SIDES, [[(0, 0.85), (1, 0.85)]]), dark(BLK_GI, 0.6))]))
    baggy_pants(m, BLK_UNDER)
    sash(m, BLK_SASH, knot_front=True)
    db_boots(m, BLK_BOOT, cuff=(20, 20, 26))
    # the green Potara earring on his left ear
    SC.box_at(m, "head", [-4.75, 25.6, -0.1], [0.5, 0.6, 0.5], SC.swatch((230, 196, 70)))
    SC.blob(m, "head", [-4.85, 24.6, -0.1], [0.55, 0.65, 0.55], SC.swatch((60, 200, 90)), slices=2)
    # the Time Ring on his right hand: silver band, green stone
    SC.box_at(m, "rightArm", [6.0, 12.9, -2.15], [1.4, 0.5, 0.3], SC.swatch((206, 210, 220)))
    SC.box_at(m, "rightArm", [6.0, 12.9, -2.35], [0.5, 0.5, 0.3], SC.swatch((60, 200, 90)))
    M.goku_hair_ssj(m, hair) if rose else M.goku_hair_base(m, hair)


# ==================================================================================
# JIREN — the Pride Trooper of Universe 11
# ==================================================================================
JIR_SKIN = (204, 198, 216)   # pale lavender-grey
JIR_RED, JIR_BLACK, JIR_WHITE = (214, 40, 36), (58, 58, 64), (240, 240, 244)   # red over charcoal, white gloves and boots
M.FACE32.update({
    "jiren": dict(eye="__none__", brow="none", mouth="none", marks=["jiren_face"]),
    "jiren_full": dict(eye="__none__", brow="none", mouth="none", marks=["jiren_face", "jiren_glow"]),
})


def expr_mouth(F, y=26):
    """Shout / hurt mouths for faces whose marks repaint the whole skin (the base face's mouth is wiped)."""
    if F.expr == "shout":
        for yy in range(y, y + 4):
            for x in range(13, 19):
                if (x in (13, 18)) and yy in (y, y + 3):
                    continue
                F.put(x, yy, (90, 20, 26) if yy > y else (240, 240, 240))
    elif F.expr == "hurt":
        for x in range(12, 20):
            F.put(x, y + 1, (240, 240, 240))
            F.put(x, y, (60, 30, 30)); F.put(x, y + 2, (60, 30, 30))


@mark("jiren_face")
def _jiren_face(F):
    """Jiren (Dragon Ball Super): smooth lavender-grey skin, no hair at all; two raised ridges running up the forehead
    from the inner ends of the brows over the huge cranium; a heavy stern brow slanting down to the middle; big black
    almond eyes, wide set and tilted up at the outer corners like a grey alien's, each with one tiny white pupil;
    high cheekbone lines, a small flat nose, a small hard mouth."""
    sr = F.sr
    INK_J = (16, 14, 22)
    for y in range(0, 32):  # the whole face skin (no hair at all)
        for x in range(32):
            F.put(x, y, sr[1] if x < 1 or x > 30 else sr[2])
    ridge = mix(sr[1], sr[2], 0.45)
    for y in range(0, 12):  # the forehead ridges: one soft crease each side, drawing in toward the brow
        F.both(10 + (1 if y > 6 else 0), y, ridge)
    for x in range(4, 14):  # the brow: a heavy shelf slanting down toward the nose, the crease shaded under it
        yb = 11 + round((x - 4) * 2.4 / 9)
        F.both(x, yb, sr[3] if x < 12 else sr[2])
        F.both(x, yb + 1, sr[1])
        F.both(x, yb + 2, sr[0])
    for y in (13, 14):  # the frown: two short creases where the ridges meet the brow
        F.both(14, y, sr[1])
    if F.open:  # big black almond eyes, the outer corner high, a tiny white pupil
        for y, (x0, x1) in ((15, (5, 10)), (16, (5, 12)), (17, (5, 13)), (18, (6, 13)), (19, (7, 12)), (20, (9, 11))):
            for x in range(x0, x1 + 1):
                F.both(x, y, INK_J)
        F.both(10, 17, (238, 238, 246))
        F.both(8, 19, (64, 60, 78))      # a dim sheen along the lower rim
        F.both(9, 19, (64, 60, 78))
    elif F.expr == "hurt":  # screwed shut
        for x in range(5, 13):
            F.both(x, 16 + (x - 5) // 3, INK_J)
    else:  # blink: a heavy closed lid line under the brow
        for x in range(5, 14):
            F.both(x, 17 + (1 if x > 9 else 0), INK_J)
    for x in range(8, 13):  # the shadow under each eye
        F.both(x, 21, sr[1])
    for y, x in ((22, 5), (23, 5), (24, 6)):  # the high cheekbone lines
        F.both(x, y, mix(sr[1], sr[2], 0.4))
    for y in (18, 19, 20, 21):  # the flat nose: a lit bridge, two small nostrils
        F.put(15, y, sr[3])
    F.put(15, 22, sr[1]); F.put(16, 22, sr[1])
    F.put(14, 23, sr[0]); F.put(17, 23, sr[0])
    if F.mouth_free:  # small and hard, the corners turned down
        for x in range(13, 19):
            F.put(x, 27, sr[0])
        F.put(12, 28, sr[1]); F.put(19, 28, sr[1])
        for x in range(14, 18):
            F.put(x, 28, sr[1])
    expr_mouth(F, 26)
    for x in range(14, 18):  # the chin
        F.put(x, 30, sr[1])
    for y in range(29, 32):  # the strong jaw: the sides in shade
        for x in range(1, 3 + (y - 29)):
            F.both(x, y, mix(sr[1], sr[2], 0.5))


@mark("jiren_glow")
def _jiren_glow(F):  # Full Power: the eyes burn red round the pupil
    if F.open:
        F.both(10, 17, (255, 214, 200))
        for x, y in ((9, 17), (11, 17), (10, 16), (10, 18)):
            F.both(x, y, (226, 40, 36))
        for x, y in ((8, 17), (12, 17), (11, 18), (9, 16), (9, 18), (11, 16)):
            F.both(x, y, (120, 16, 26))


def _jiren_ridges(u=0.33):
    """The two cranium ridges continued over the dome boxes: a lit crest and its inner groove."""
    sk = M.ramp(JIR_SKIN)
    crease = lines((("north", "up"), [[(u, 0), (u, 1)], [(1 - u, 0), (1 - u, 1)]]), mix(sk[1], sk[2], 0.45))
    return layered(JIR_SKIN, [crease], grain=0.0)


def _jiren_suit(face, px, w, h, base):
    """Pride Trooper suit: charcoal, the red covering the shoulders and coming down the chest to a V point, the same
    on the back; a charcoal collar at the neck."""
    for y in range(h):
        for x in range(w):
            u, v = (x + 0.5) / w, (y + 0.5) / h
            c = JIR_BLACK
            if face in ("north", "south"):
                if v < 0.62 - abs(u - 0.5) * 0.9 or v < 0.2:
                    c = JIR_RED
                if face == "north" and v < 0.24 and abs(u - 0.5) < 0.2 - v * 0.4:
                    c = JIR_BLACK                   # the charcoal yoke round the neck
            elif face in ("east", "west") and v < 0.22:
                c = JIR_RED
            elif face == "up":
                c = JIR_RED
            _put(px, w, h, x, y, c if face in ("north", "east", "up") else dark(c, 0.9))


jiren_suit = layered(JIR_BLACK, [_jiren_suit], grain=0.0)


@fighter("jiren", ["base", "full"])
def jiren(m, form):
    """Jiren: a towering, heavily muscled grey alien with a huge smooth cranium, small black eyes and a furrowed brow;
    the Pride Trooper suit: charcoal with the red over the shoulders and down the chest to a V, long white gloves, tall white boots.
    Full Power: a deep red glint in his eyes (the red aura is drawn in game)."""
    full = form == "full"
    face = skin_swap(head_paint(JIR_SKIN, (14, 12, 16), False, "jiren_full" if full else "jiren"), JIR_SKIN)
    head = plain_head(JIR_SKIN, face)
    # black sleeves under the red shoulders, the long white gloves up to the elbow
    arm = layered(JIR_BLACK, [region((0, 0, 1, 0.2), JIR_RED), region((0, 0.6, 1, 1), JIR_WHITE), region((0, 0.58, 1, 0.62), (206, 206, 216))])
    leg = layered(JIR_BLACK, [region((0, 0.6, 1, 1), JIR_WHITE)])
    with_skin(JIR_SKIN, base_body, m, jiren_suit, arm, leg, head)
    _strip_ears(m)
    sk = SC.swatch(JIR_SKIN)
    m.box("head", [-4.1, 31.9, -4.1], [8.2, 1.6, 8.2], _jiren_ridges(0.33))           # the huge cranium rising
    m.box("head", [-3.5, 33.5, -3.4], [7.0, 0.8, 7.2], _jiren_ridges(0.31))            # ...rounding off at the top
    m.box("head", [-4.2, 26.4, 3.2], [8.4, 5.4, 1.6], solid(dark(JIR_SKIN, 0.95)))           # bulging out at the back
    for s_ in (1, -1):  # small flat ears set low
        m.box("head", [s_ * 4.1 - (0.6 if s_ < 0 else 0), 25.6, -0.4], [0.6, 1.8, 1.2], solid(JIR_SKIN))
    # a thicker chest and shoulders: the suit's red panel over a broad torso
    m.box("body", [-4.6, 15.0, -2.5], [9.2, 9.0, 5.0], jiren_suit)
    m.box("body", [-4.7, 11.8, -2.6], [9.4, 1.6, 5.2], solid(JIR_BLACK))                     # the black belt
    both_arms(m, [3.8, 18.4, -2.3], [4.6, 5.8, 4.6], solid(JIR_RED))                          # heavy deltoids
    both_arms(m, [3.7, 12.0, -2.25], [4.5, 4.6, 4.5], layered(JIR_WHITE, [region((0, 0.86, 1, 1), (214, 214, 222))]))  # the long white gloves
    both_legs(m, [-0.35, 0, -2.35], [4.5, 6.6, 4.7], layered(JIR_WHITE, [region((0, 0.9, 1, 1), (214, 214, 222))]))    # tall white boots
    both_legs(m, [0.1, 0, -3.1], [3.6, 1.5, 1.0], solid(JIR_WHITE))


# ==================================================================================
# SAITAMA — One Punch Man
# ==================================================================================
SAI_SKIN = (250, 220, 190)
SAI_SUIT, SAI_RED, SAI_CAPE, SAI_BELT = (250, 214, 40), (210, 30, 34), (248, 248, 246), (24, 24, 28)
M.FACE32.update({
    "saitama": dict(eye="__none__", brow="none", mouth="none", marks=["saitama_face"]),
    "saitama_serious": dict(eye="__none__", brow="none", mouth="none", marks=["saitama_serious"]),
})


def _bald(F):
    sr = F.sr
    for y in range(0, 32):
        for x in range(32):
            c = sr[2]
            if x < 2 or x > 29:
                c = sr[1]
            F.put(x, y, c)
    for x in range(9, 13):  # a little shine on the dome
        F.put(x, 2, light(F.skin, 0.4))
    F.put(9, 3, light(F.skin, 0.4))


@mark("saitama_face")
def _saitama_face(F):
    """The deadpan Saitama: a smooth bald egg of a head, tiny dot eyes with no lids or brows to speak of, a small
    simple mouth line. Nothing in the world can make him care."""
    _bald(F)
    sr = F.sr
    if F.open:
        for x, y in ((10, 19), (11, 19), (10, 20), (11, 20)):
            F.both(x, y, (24, 20, 22))
        for x in range(8, 14):
            F.both(x, 17, sr[1])                   # the faint lids
    else:
        for x in range(9, 13):
            F.both(x, 20, (24, 20, 22))
    F.put(16, 23, sr[1]); F.put(15, 24, sr[1])
    if F.mouth_free:
        for x in range(13, 18):
            F.put(x, 27, (150, 90, 80))
    expr_mouth(F, 26)


@mark("saitama_serious")
def _saitama_serious(F):
    """Serious Saitama: the drawing sharpens — real eyes with dark irises under hard straight brows, shading under the
    cheekbones, a firm set mouth."""
    _bald(F)
    sr = F.sr
    for x in range(6, 14):  # hard brows angled down to the nose
        F.both(x, 15 + (1 if x > 10 else 0), (60, 40, 36))
        F.both(x, 14 + (1 if x > 10 else 0), sr[1])
    if F.open:
        for y in range(18, 21):
            for x in range(7, 13):
                F.both(x, y, WHITE_E)
        for y in range(18, 21):
            for x in (9, 10, 11):
                F.both(x, y, (40, 30, 30) if y > 18 else (70, 50, 44))
        F.both(10, 19, (10, 8, 8))
        for x in range(6, 14):
            F.both(x, 17, INK)
        F.both(13, 18, INK)
        F.put(9, 18, WHITE_E); F.put(20, 18, WHITE_E)
    else:
        for x in range(7, 13):
            F.both(x, 19, INK)
    for y in range(22, 26):
        F.both(6, y, sr[1])                        # cheek shading
    F.put(16, 22, sr[1]); F.put(16, 23, sr[1]); F.put(15, 24, sr[0])
    if F.mouth_free:
        for x in range(12, 20):
            F.put(x, 27, (110, 60, 54))
    expr_mouth(F, 26)


def saitama_suit(face, px, w, h, base):
    """The yellow hero suit: a zip down the front."""
    if face == "north":
        for y in range(int(h * 0.06), h):
            _put(px, w, h, w // 2, y, dark(SAI_SUIT, 0.72))


@fighter("saitama", ["casual", "serious"])
def saitama(m, form):
    """Saitama, the One Punch Man: completely bald, a plain face. The yellow one-piece hero suit zipped down the front,
    a black belt with a round buckle, red rubber gloves and red boots, and a white cape fastened at the collarbones by
    two round black clasps. Serious: the same man, the face finally drawn in full."""
    serious = form == "serious"
    face = skin_swap(head_paint(SAI_SKIN, (24, 20, 22), False, "saitama_serious" if serious else "saitama"), SAI_SKIN)
    head = plain_head(SAI_SKIN, face)
    arm = layered(SAI_SUIT, [region((0, 0.6, 1, 1), SAI_RED), region((0, 0.6, 1, 0.66), dark(SAI_RED, 0.8))])
    leg = layered(SAI_SUIT, [region((0, 0.52, 1, 1), SAI_RED), region((0, 0.52, 1, 0.57), dark(SAI_RED, 0.8))])
    with_skin(SAI_SKIN, base_body, m, layered(SAI_SUIT, [saitama_suit]), arm, leg, head)
    m.bones = M.BONES + [{"name": "cape", "parent": "body", "pivot": [0, 23.6, 2.4]}]
    m.box("head", [-3.5, 32.0, -3.5], [7.0, 0.5, 7.0], solid(SAI_SKIN))                       # the rounded egg top
    m.box("body", [-4.4, 11.6, -2.4], [8.8, 1.5, 4.8], solid(SAI_BELT))                        # the belt
    SC.blob(m, "body", [0, 12.35, -2.55], [1.0, 1.0, 0.35], SC.swatch((240, 210, 80)), slices=2)  # the round buckle
    both_arms(m, [3.7, 12.0, -2.25], [4.5, 4.4, 4.5], layered(SAI_RED, [region((0, 0, 1, 0.14), dark(SAI_RED, 0.8))]))   # gloves
    both_legs(m, [-0.4, 0, -2.4], [4.8, 5.8, 4.8], layered(SAI_RED, [region((0, 0, 1, 0.1), dark(SAI_RED, 0.8))]))       # boots
    cape = layered(SAI_CAPE, [region((0, 0.96, 1, 1), (222, 222, 226)),
                              lines((("south",), [[(0.3, 0.1), (0.25, 1)], [(0.7, 0.1), (0.75, 1)]]), (226, 226, 230))])
    m.box("cape", [-4.8, 4.0, 2.25], [9.6, 19.6, 0.5], cape)
    m.box("body", [-4.6, 22.8, -2.5], [9.2, 1.3, 5.0], solid(SAI_CAPE))                       # the cape's collar over the shoulders
    for s_ in (1, -1):
        SC.blob(m, "body", [s_ * 2.6, 22.6, -2.6], [0.8, 0.8, 0.3], SC.swatch((24, 24, 28)), slices=2)   # the black clasps
