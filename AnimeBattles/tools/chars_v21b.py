"""2.1 batch B: Rimuru Tempest (slime, human form and True Demon Lord: three fighters of their own), Sung Jinwoo
(Hunter -> Shadow Monarch) and Eren Yeager (human -> Attack Titan -> Founding Titan).

Same house style as chars_new22 (8x8 head, 32 px faces painted by face32 + MARKS, strand hair, flat 2D blades).
Imported at the very end of chars_extra.py, which chains FORMS and build(). Jinwoo's shadow soldiers are creatures
(summons_v21b.py), like Megumi's Ten Shadows.
"""
import math

import models as M
import sculpt as SC
from models import SIDES, _put, both_arms, both_legs, base_body, dark, head_paint, layered, light, lines, mix, shell, solid
from chars_extra import region, skin_swap
from chars_new22 import mark, eye_iris, nichirin, gradient

FORMS = {}
BUILDERS = {}


def fighter_b(name, forms):
    def deco(fn):
        FORMS[name] = list(forms)
        BUILDERS[name] = fn
        return fn
    return deco


def build(char, form):
    m = M.Model()
    BUILDERS[char](m, form)
    return m


INK = (20, 12, 14)
WHITE_E = (250, 250, 250)


# ==================================================================================
# faces
# ==================================================================================
@mark("rimuru_eyes")
def _rimuru_eyes(F):  # big golden eyes, amber at the top fading to bright gold, a soft glint
    if not F.open:
        return
    for y in range(16, 23):
        t = (y - 16) / 6
        c = mix((176, 110, 30), (255, 214, 90), t)
        for x in range(8, 13):
            F.both(x, y, c)
    for y in range(18, 21):
        F.both(10, y, (120, 70, 20)); F.both(11, y, (120, 70, 20))
    F.put(9, 17, WHITE_E); F.put(20, 17, WHITE_E); F.put(12, 21, (255, 240, 190)); F.put(23, 21, (255, 240, 190))


@mark("demon_lord_eyes")
def _demon_lord_eyes(F):  # True Demon Lord: the gold burns brighter, a thin black slit down the middle, a dark lid shadow
    if not F.open:
        return
    for y in range(16, 23):
        t = (y - 16) / 6
        c = mix((255, 190, 40), (255, 246, 170), t)
        for x in range(8, 13):
            F.both(x, y, c)
    for y in range(17, 22):
        F.both(10, y, (40, 20, 10))
    F.put(9, 17, WHITE_E); F.put(20, 17, WHITE_E)
    for x in range(5, 15):
        F.both(x, 15, (30, 20, 40))


@mark("jinwoo_eyes")
def _jinwoo_eyes(F):  # Hunter: cool dark grey irises
    eye_iris(F, 9, [18, 19, 20], [(50, 52, 64), (70, 74, 92), (90, 94, 112)])


@mark("monarch_eyes")
def _monarch_eyes(F):  # the Shadow Monarch: the irises glow violet, a pale core, faint light spilling at the corners
    if not F.open:
        return
    for y in range(18, 21):
        for x in range(8, 13):
            F.both(x, y, (150, 80, 255) if x in (8, 12) else (210, 170, 255))
    F.both(10, 19, (250, 240, 255))
    F.both(13, 18, (120, 60, 220)); F.both(14, 17, (90, 40, 180))


@mark("eren_eyes")
def _eren_eyes(F):  # big intense sea-green eyes
    eye_iris(F, 9, [17, 18, 19, 20], [(30, 100, 90), (50, 150, 130), (70, 180, 150), (110, 200, 170)])


@mark("titan_face")
def _titan_face(F):  # the Attack Titan: no lips — the teeth bared right across, ridged out toward the ears;
    sh = dark(F.skin, 0.7)  # dark hollows round the green eyes
    for x in range(6, 14):
        F.both(x, 16, sh)
        F.both(x, 22, sh)
    for x in range(5, 27):
        F.put(x, 25, INK); F.put(x, 29, INK)
    for x in range(6, 26):
        F.put(x, 26, (238, 232, 214)); F.put(x, 27, (150, 120, 110)); F.put(x, 28, (238, 232, 214))
    for x in range(7, 26, 2):
        F.put(x, 26, (180, 170, 150)); F.put(x, 28, (180, 170, 150))
    for k in range(4):  # the ridges of muscle carrying the jaw out to the cheeks
        F.both(3 + k, 24 + k % 2, sh)


@mark("titan_eyes")
def _titan_eyes(F):
    eye_iris(F, 9, [18, 19, 20], [(40, 140, 110), (70, 190, 150), (90, 210, 170)])


@mark("founding_face")
def _founding_face(F):  # the Founding Titan: deep hollow sockets with tiny glowing pupils, the teeth set right across
    for y in range(15, 23):
        for x in range(6, 14):
            F.both(x, y, (30, 22, 24))
    if F.open:
        F.both(10, 19, (230, 240, 255)); F.both(10, 18, (170, 190, 230))
    for x in range(4, 28):
        F.put(x, 24, INK); F.put(x, 30, INK)
    for y in range(25, 30):
        for x in range(5, 27):
            F.put(x, y, (232, 226, 206) if (x % 2 or y in (25, 29)) else (170, 160, 140))
    for x in range(5, 27):
        F.put(x, 27, (120, 96, 90))


# ==================================================================================
# RIMURU TEMPEST — That Time I Got Reincarnated as a Slime
# ==================================================================================
SLIME, SLIME_D, SLIME_L = (108, 186, 240), (64, 136, 210), (196, 232, 255)
RIM_HAIR = (156, 198, 238)
RIM_SKIN = (252, 232, 220)


def _slime_mat(face, img, base=SLIME):
    """The slime's jelly: a soft vertical gradient, darker at the bottom, a pale rim at the top."""
    w, h = img.size
    px = img.load()
    k = {"north": 1.0, "east": 0.93, "west": 0.88, "south": 0.84, "up": 1.06, "down": 0.6}[face]
    for y in range(h):
        t = y / max(1, h - 1)
        c = mix(light(base, 0.18), dark(base, 0.82), t) if face not in ("up", "down") else base
        c = tuple(max(0, min(255, int(v * k))) for v in c)
        for x in range(w):
            px[x, y] = c + (255,)


def slime_face(face, img):
    """The front of the slime's body: two tall dark oval eyes with a glint, a tiny mouth, and a pale shine
    in the top corner. Expressions: blink (closed arcs), hurt (> <), shout (open mouth)."""
    w, h = img.size
    px = img.load()
    base = M.tones(SLIME)[SC.FACE_TONE[face]]
    for y in range(h):
        for x in range(w):
            px[x, y] = base + (255,)
    if face != "north":
        return
    k = w / 19.0                         # 19 x 10 design grid

    def put(x, y, c):
        for dx in range(max(1, int((x + 1) * k) - int(x * k))):
            for dy in range(max(1, int((y + 1) * k) - int(y * k))):
                xx, yy = int(x * k) + dx, int(y * k) + dy
                if 0 <= xx < w and 0 <= yy < h:
                    px[xx, yy] = c + (255,)
    e = M.EXPR
    eye = (24, 30, 52)
    for cx in (6, 11):
        if e == "blink":
            for x in range(cx - 1, cx + 2):
                put(x + 1, 5, eye)
            put(cx - 1, 4, eye); put(cx + 2, 4, eye)
        elif e == "hurt":
            for d in range(3):
                put(cx - 1 + d, 2 + d if cx < 9 else 4 - d, eye)
                put(cx - 1 + d, 6 - d if cx < 9 else 4 + d, eye)
        else:
            for y in range(2, 7):
                put(cx, y, eye); put(cx + 1, y, eye)
            put(cx, 3, (230, 244, 255))
    if e == "shout":
        for x in range(8, 11):
            put(x, 7, (40, 40, 70)); put(x, 8, (200, 80, 100))
    else:
        put(9, 8, (40, 60, 110))


@fighter_b("rimuru_slime", ["slime"])
def rimuru_slime(m, form):
    """Rimuru as the little blue slime: a small round teardrop of pale blue jelly with a soft point on top, two tall
    dark eyes and a tiny mouth. No arms and no legs: it hops (animation.ab.slime_hop)."""
    m.bones = M.BONES + [{"name": "slime", "parent": "body", "pivot": [0, 0, 0]}]
    m.box("slime", [-4.75, 1.75, -7.2], [9.5, 4.75, 0.25], slime_face)                   # the face, on the front of the jelly
    J, JL = SC.swatch(SLIME), SC.swatch(SLIME_L)
    prof = [5.0, 6.2, 6.6, 6.8, 6.8, 6.6, 6.2, 5.6, 4.8, 3.9, 3.0, 2.2, 1.4, 0.8]   # the teardrop's radius, unit by unit
    for y, r in enumerate(prof):
        zc = 0.08 * max(0, y - 6)                                                         # the point leans back a little
        m.box("slime", [-r, y, -r * 0.95 + zc], [2 * r, 1.0, 2 * r * 0.95], J if y else SC.swatch(SLIME_D))
        m.box("slime", [-r * 0.72, y, -r * 1.02 + zc], [2 * r * 0.72, 1.0, 2 * r * 1.02], J if y else SC.swatch(SLIME_D))
        m.box("slime", [-r * 1.03, y, -r * 0.66 + zc], [2 * r * 1.03, 1.0, 2 * r * 0.66], J if y else SC.swatch(SLIME_D))
    SC.box_at(m, "slime", [-3.4, 8.3, -4.2], [1.6, 0.8, 0.5], JL, rot=[0, 30, 20])       # the shine


def rimuru_hair(m, col=RIM_HAIR, horns=False):
    """Long, straight silver-blue hair: soft bangs over the forehead, locks framing the face down to the chest, the
    rest falling straight down the back."""
    hp = M.hair_paint(col)
    shell(m, col, hairline=30.4, sideburn=False, teeth=0.7)
    for x, tilt, L in ((-2.8, -0.15, 3.2), (-1.2, -0.05, 3.8), (0.4, 0.05, 3.6), (2.0, 0.12, 3.4), (3.2, 0.2, 2.8)):
        m.strand([x, 31.6, -4.2], [tilt, -1, -0.25], L, 2.0, hp, bone="hair", thick=0.6)
    for s_ in (1, -1):                                                                    # locks before the ears, to the chest
        m.strand([s_ * 3.9, 30.6, -3.2], [s_ * 0.05, -1, -0.05], 9.0, 2.2, hp, bone="hair", thick=0.6)
        m.strand([s_ * 4.3, 30.0, -0.6], [s_ * 0.12, -1, 0.1], 7.0, 2.4, hp, bone="hair", thick=0.6)
    m.box("hair", [-4.3, 14.0, 3.6], [8.6, 16.0, 1.2], layered(col, [gradient([col, dark(col, 0.86)], 0.0, 1.0)]))   # down the back
    for x in (-3.0, -1.0, 1.0, 3.0):                                                        # tapering ends
        m.strand([x, 14.6, 4.2], [x * 0.03, -1, 0.05], 2.6, 2.0, hp, bone="hair", thick=0.6, segs=2)
    if horns:  # the True Demon Lord: two small black horns
        for s_ in (1, -1):
            SC.curve_tube(m, "hair", [[s_ * 2.6, 32.0, -1.0], [s_ * 3.4, 33.6, -0.4], [s_ * 3.6, 35.0, 0.6]], 0.55, 0.12,
                          [SC.swatch((28, 24, 32)), SC.swatch((60, 50, 70))], n=2)


ST_RIMURU = dict(wrap=(26, 26, 32), diamond=(90, 120, 190), metal=(40, 40, 46), blade=(206, 212, 222), edge=(244, 248, 255),
                 spine=(110, 116, 130), tsuba=(30, 30, 36), tsuba_in=(70, 100, 170), tsuba_shape="round",
                 saya=(24, 24, 30), saya_band=(80, 110, 180))
ST_DEMON_LORD = dict(ST_RIMURU, blade=(40, 36, 52), edge=(230, 196, 90), spine=(14, 12, 20), diamond=(220, 180, 70),
                     tsuba=(200, 160, 60), tsuba_in=(40, 30, 20), saya_band=(220, 180, 70))


def fur(col=(236, 236, 242), dk=(196, 200, 212)):
    """A fluffy fur trim: soft tufts, darker between them."""
    def f(face, px, w, h, base):
        for y in range(h):
            for x in range(w):
                c = col if ((x * 3 + y * 5) % 7) > 1 else dk
                if y == h - 1 and x % 3 == 0:
                    c = dk
                _put(px, w, h, x, y, c if face in ("north", "east", "up") else dark(c, 0.92))
    return layered(col, [f])


def rimuru_body(m, demon):
    coat = (22, 22, 30) if demon else (26, 28, 40)
    trim = (214, 172, 60) if demon else (60, 110, 200)
    inner = (40, 30, 50) if demon else (232, 234, 240)
    head = skin_swap(head_paint(RIM_HAIR, (240, 190, 60), True, "rimuru_dl" if demon else "rimuru"), RIM_SKIN)

    def front(face, px, w, h, base):  # the coat open over the inner shirt, a trim down each edge, a belt
        if face != "north":
            return
        for y in range(h):
            half = int(w * (0.12 + 0.1 * y / h))
            for x in range(w // 2 - half, w // 2 + half):
                _put(px, w, h, x, y, inner)
            _put(px, w, h, w // 2 - half - 1, y, trim); _put(px, w, h, w // 2 + half, y, trim)
        for x in range(w):
            for y in range(int(h * 0.8), int(h * 0.88)):
                _put(px, w, h, x, y, (30, 26, 24) if not demon else (60, 46, 30))
        _put(px, w, h, w // 2, int(h * 0.84), trim)
    torso = layered(coat, [front, lines((("south",), [[(0.5, 0.0), (0.5, 1.0)]]), dark(coat, 0.7))])
    arm = layered(coat, [region((0, 0.84, 1, 0.9), trim), region((0, 0.9, 1, 1), RIM_SKIN)])
    leg = layered((24, 24, 30), [region((0, 0.62, 1, 1), (20, 20, 26)), region((0, 0.62, 1, 0.66), trim)])
    base_body(m, torso, arm, leg, head)
    # the long coat skirt to the knees, open at the front, trimmed
    hem = region((0, 0.92, 1, 1), trim)
    m.box("body", [-4.6, 4.0, 2.1], [9.2, 8.6, 0.5], layered(coat, [hem, lines((("south",), [[(0.5, 0), (0.5, 1)]]), dark(coat, 0.7))]))
    for x0 in (-4.6, 2.2):
        m.box("body", [x0, 4.0, -2.6], [2.4, 8.6, 0.5], layered(coat, [hem, region((0.0, 0, 0.14, 1) if x0 > 0 else (0.86, 0, 1, 1), trim, faces=("north",))]))
    for s_ in (1, -1):
        m.box("body", [s_ * 4.35 - 0.25, 4.0, -2.6], [0.5, 8.6, 5.2], layered(coat, [hem]))
    # the white fur collar (black-grey for the Demon Lord) and fur cuffs
    fc = fur() if not demon else fur((70, 64, 80), (40, 36, 48))
    m.box("body", [-4.8, 21.8, -2.9], [9.6, 2.8, 5.8], fc)
    m.box("body", [-3.0, 23.8, -2.6], [6.0, 1.2, 5.2], fc)
    both_arms(m, [3.7, 12.4, -2.3], [4.6, 1.6, 4.6], fc)
    both_legs(m, [-0.3, 0.0, -2.3], [4.6, 1.2, 4.6], layered((18, 18, 22), [region((0, 0, 1, 0.3), trim)]))   # boot soles
    rimuru_hair(m, horns=demon)
    st = ST_DEMON_LORD if demon else ST_RIMURU
    nichirin(m, st, length=14.0)
    M.sheath(m, (-4.6, 12.4, -1.6), (0.05, -0.55, 1), 12, dict(saya=st["saya"], saya_band=st["saya_band"]))


M.FACE32.update({
    "rimuru": dict(eye="big", brow="fine", mouth="smile", brow_col=(140, 170, 205), marks=["rimuru_eyes"]),
    "rimuru_dl": dict(eye="big", brow="angled", mouth="smirk", brow_col=(120, 150, 190), marks=["demon_lord_eyes"]),
})


@fighter_b("rimuru_human", ["human"])
def rimuru_human(m, form):
    """Rimuru in human form, the form he copied from Shizue Izawa: long straight silver-blue hair, big golden eyes, a
    gentle face; the black coat trimmed in blue, open over a white shirt, a white fur collar and cuffs, black trousers
    and boots; a plain straight katana with a black hilt."""
    rimuru_body(m, False)


@fighter_b("rimuru_demon_lord", ["demon_lord"])
def rimuru_demon_lord(m, form):
    """Rimuru as True Demon Lord: the same face and hair with two small black horns; the eyes burn gold with black slits;
    the coat black with gold trim and a dark fur collar; great black demonic wings, feathers edged in violet; a dark
    katana with a golden edge."""
    m.bones = M.BONES + [{"name": "wings", "parent": "body", "pivot": [0, 21.0, 2.4]}]
    rimuru_body(m, True)
    blk, edge, vein = SC.swatch((22, 18, 30)), SC.swatch((84, 50, 130)), SC.swatch((40, 30, 56))
    for s_ in (1, -1):
        SC.curve_tube(m, "wings", [[s_ * 1.6, 21.0, 2.8], [s_ * 7.0, 25.0, 5.0], [s_ * 13.0, 27.0, 6.6]], 0.8, 0.4, [vein, vein], n=2)   # the arm of the wing
        for k in range(6):  # long primaries hanging from the arm, each edged in violet
            t = k / 5
            root = [s_ * (3.0 + 10.0 * t), 22.6 + 4.4 * t, 3.4 + 3.0 * t]
            L = 13.0 - 6.0 * abs(t - 0.6)
            d = [s_ * (0.25 + 0.5 * t), -1.0, 0.25]
            SC.blade(m, "wings", root, d, L, 2.4, 0.35, blk, width_dir=[1, 0, 0.2])
            SC.blade(m, "wings", [root[0] + s_ * 0.3, root[1] - 0.5, root[2] + 0.25], d, L * 0.96, 0.7, 0.3, edge, width_dir=[1, 0, 0.2])
        SC.blade(m, "wings", [s_ * 13.0, 27.0, 6.6], [s_ * 0.6, 1.0, 0.1], 3.0, 1.0, 0.4, blk)                        # the claw at the top


# ==================================================================================
# SUNG JINWOO — Solo Leveling
# ==================================================================================
JW_HAIR = (22, 22, 30)


def jinwoo_hair(m, longer=False):
    """Messy short black hair: spiky bangs over the brow, tufts flaring out at the sides and back."""
    hp = M.hair_paint(JW_HAIR)
    shell(m, JW_HAIR, hairline=30.6, sideburn=True, teeth=0.9)
    for x, tilt in ((-2.8, -0.35), (-1.2, -0.12), (0.4, 0.08), (2.2, 0.3)):
        m.strand([x, 31.8, -4.2], [tilt, -1, -0.35], 3.4 if not longer else 4.2, 2.2, hp, bone="hair", thick=0.7)
    for s_ in (1, -1):
        for k, (y, z) in enumerate(((30.6, -2.0), (30.0, 0.6), (30.8, 2.6))):
            m.strand([s_ * 4.2, y, z], [s_ * 0.8, -0.6 - 0.1 * k, 0.3], 3.0 + 0.3 * k, 2.2, hp, bone="hair", thick=0.6)
    for x, z in ((-2.2, -1.4), (0.2, -1.8), (2.4, -1.2), (-1.4, 1.6), (1.6, 1.6), (0.0, 3.0)):
        m.strand([x, 31.8, z], [x * 0.45, 0.35, z * 0.4 + (0.45 if z > 0 else -0.1)], 2.8, 2.8, hp, bone="hair", thick=0.7, bend=(0, -0.3, 0))
    for x in (-2.0, 0.0, 2.0):
        m.strand([x, 29.6, 4.1], [x * 0.15, -1, 0.4], 3.0 if not longer else 4.0, 2.4, hp, bone="hair", thick=0.6)


def dagger_shape(blade, edge, spine, grip, guard, curve=0.0, jag=False):
    """A dagger seen flat: wrapped grip, a short cross guard, then a leaf blade (curved for Kasaka's Venom Fang,
    jagged along the spine for the Demon King's Dagger)."""
    def f(xf, u):
        dx = xf - 0.5
        if u < 0.3:
            return (grip if int(u * 40) % 2 else dark(grip, 0.7)) if abs(dx) < 0.14 else None
        if u < 0.36:
            return guard if abs(dx) < 0.45 else None
        t = (u - 0.36) / 0.64
        cx = 0.5 + curve * t * t
        half = 0.2 * (1 - t ** 1.6)
        if jag and t < 0.7 and int(t * 18) % 2 == 0:
            half += 0.06
        if abs(xf - cx) > half:
            return None
        q = (xf - (cx - half)) / max(1e-6, 2 * half)
        return spine if q < 0.25 else edge if q > 0.75 else blade
    return f


KASAKA = dagger_shape((200, 206, 214), (250, 252, 255), (90, 60, 120), (60, 30, 40), (150, 120, 60), curve=0.12)
DEMON_KING = dagger_shape((40, 36, 48), (200, 60, 70), (14, 12, 18), (30, 26, 32), (90, 30, 40), jag=True)


def daggers(m):
    M.flat_blade(m, "rightArm", (6, 12.2, -1.2), (0, 0.1, -1), 2.6, 6.4, 2.4, KASAKA, grip=0.6)
    M.flat_blade(m, "leftArm", (-6, 12.2, -1.2), (0, 0.1, -1), 2.6, 7.0, 2.4, DEMON_KING, grip=0.6)


M.FACE32.update({
    "jinwoo": dict(eye="narrow", brow="angled", mouth="neutral", marks=["jinwoo_eyes"]),
    "jinwoo_monarch": dict(eye="narrow", brow="sharp", mouth="corner", marks=["monarch_eyes"]),
})


@fighter_b("jinwoo", ["hunter", "monarch"])
def jinwoo(m, form):
    """Sung Jinwoo. Hunter: messy black hair, cool grey eyes, the black zip-up jacket with its hood down, dark trousers
    and boots; Kasaka's Venom Fang in his right hand, the Demon King's Dagger in his left. Shadow Monarch: violet glowing
    eyes, black plate armour edged in violet over a long black coat, gauntlets and greaves."""
    mon = form == "monarch"
    head = head_paint(JW_HAIR, (70, 74, 92), True, "jinwoo_monarch" if mon else "jinwoo")
    if not mon:
        jk = (28, 28, 34)

        def zip_(face, px, w, h, base):
            if face == "north":
                for y in range(h):
                    _put(px, w, h, w // 2, y, (120, 120, 132))
                for y in range(int(h * 0.3), int(h * 0.42)):
                    _put(px, w, h, int(w * 0.25), y, (60, 60, 70)); _put(px, w, h, int(w * 0.75), y, (60, 60, 70))
        torso = layered(jk, [zip_, region((0, 0.9, 1, 1), (40, 40, 48))])
        arm = layered(jk, [region((0, 0.86, 1, 0.92), (50, 50, 58)), region((0, 0.92, 1, 1), M.SKIN)])
        leg = layered((40, 42, 52), [region((0, 0.8, 1, 1), (22, 20, 24))])
        base_body(m, torso, arm, leg, head)
        m.box("body", [-3.6, 20.4, 2.0], [7.2, 3.8, 1.4], layered(jk, [region((0, 0, 1, 0.2), (44, 44, 52))]))   # the hood, down
        m.box("body", [-2.8, 22.4, -2.6], [5.6, 2.0, 5.2], layered(jk, []))                                      # the high collar
        jinwoo_hair(m)
    else:
        arm_c, plate, rim = (18, 16, 24), (36, 32, 46), (150, 90, 255)

        def chest(face, px, w, h, base):
            if face == "north":
                for x in range(w):
                    yy = int(h * 0.36 - abs(x - w / 2) / (w / 2) * h * 0.1)
                    _put(px, w, h, x, yy, rim)
                for y in range(int(h * 0.42), int(h * 0.9), max(3, h // 8)):
                    for x in range(int(w * 0.3), int(w * 0.7)):
                        _put(px, w, h, x, y, dark(plate, 0.6))
                for y in range(int(h * 0.36), h):
                    _put(px, w, h, w // 2, y, dark(plate, 0.6))
            if face == "south":
                for y in range(h):
                    _put(px, w, h, w // 2, y, dark(plate, 0.6))
        torso = layered(plate, [chest, region((0, 0.88, 1, 1), (24, 20, 30))])
        arm = layered(arm_c, [region((0, 0.55, 1, 0.6), rim), region((0, 0.6, 1, 1), plate)])
        leg = layered(arm_c, [region((0, 0.55, 1, 1), plate), region((0, 0.55, 1, 0.58), rim)])
        base_body(m, torso, arm, leg, head)
        both_arms(m, [3.6, 19.6, -2.6], [5.0, 4.8, 5.2], layered(plate, [region((0, 0.85, 1, 1), rim)]))          # pauldrons
        coat = layered((14, 12, 20), [region((0, 0.94, 1, 1), (90, 50, 160))])
        m.box("body", [-4.6, 3.0, 2.1], [9.2, 21.2, 0.5], coat)                                                    # the long coat behind
        for s_ in (1, -1):
            m.box("body", [s_ * 4.35 - 0.25, 3.0, -2.2], [0.5, 9.0, 4.4], coat)
        m.box("body", [-2.8, 22.4, -2.7], [5.6, 2.2, 5.4], layered(plate, [region((0, 0, 1, 0.2), rim)]))          # the gorget
        jinwoo_hair(m, longer=True)
    daggers(m)


# ==================================================================================
# EREN YEAGER — Attack on Titan
# ==================================================================================
EREN_HAIR = (112, 74, 50)
TITAN_SKIN = (214, 158, 134)
TITAN_HAIR = (78, 54, 42)


def wings_of_freedom(cx=0.5, cy=0.42, s=1.0, faces=("south",)):
    """The Survey Corps emblem: a white wing over a blue wing, crossed, on a shield."""
    def f(face, px, w, h, base):
        if face not in faces:
            return
        r = int(min(w, h) * 0.32 * s)
        x0, y0 = int(w * cx), int(h * cy)
        for y in range(-r, r + 1):
            for x in range(-r, r + 1):
                t = (y + r) / (2 * r)
                if abs(x) > r * (1.0 - 0.45 * t * t):
                    continue
                c = (236, 236, 240) if x < 0 else (40, 70, 160)
                if (x + y) % 4 == 0:
                    c = dark(c, 0.8)
                _put(px, w, h, x0 + x, y0 + y, c)
    return f


def eren_hair(m, col=EREN_HAIR, long_=False):
    """Shaggy dark-brown hair parted in the middle, falling over the forehead and to the jaw at the sides."""
    hp = M.hair_paint(col)
    shell(m, col, hairline=30.6, sideburn=True, teeth=0.9)
    for x, tilt in ((-2.6, -0.3), (-1.0, -0.12), (1.0, 0.12), (2.6, 0.3)):
        m.strand([x, 31.8, -4.2], [tilt, -1, -0.3], 3.6, 2.2, hp, bone="hair", thick=0.6)
    for s_ in (1, -1):
        m.strand([s_ * 4.2, 31.0, -2.2], [s_ * 0.25, -1, 0.0], 4.6 if not long_ else 7.5, 2.2, hp, bone="hair", thick=0.6)
        m.strand([s_ * 4.3, 30.6, 0.8], [s_ * 0.3, -1, 0.2], 4.2 if not long_ else 8.0, 2.4, hp, bone="hair", thick=0.6)
    for x in (-2.4, 0.0, 2.4):
        m.strand([x, 30.4, 4.1], [x * 0.12, -1, 0.35], 4.0 if not long_ else 8.5, 2.8, hp, bone="hair", thick=0.6)
    for x, z in ((-1.8, -1.0), (1.8, -1.0), (0.0, 1.4)):
        m.strand([x, 31.8, z], [x * 0.4, 0.3, z * 0.4], 2.4, 2.8, hp, bone="hair", thick=0.7, bend=(0, -0.3, 0))


def ultra_blade():
    """An ODM sword: a grey trigger grip, then the long straight thin blade with its segment lines."""
    def f(xf, u):
        if u < 0.18:
            return ((80, 80, 90) if abs(xf - 0.5) < 0.2 else None) if u > 0.04 else ((60, 60, 66) if abs(xf - 0.5) < 0.3 else None)
        t = (u - 0.18) / 0.82
        if abs(xf - 0.5) > 0.18 or (t > 0.95 and xf - 0.5 > 0.18 - (t - 0.95) * 7):
            return None
        if int(t * 8) != int((t - 0.012) * 8):
            return (150, 156, 168)                      # the snap-off segment lines
        return (236, 240, 246) if xf > 0.56 else (196, 202, 214)
    return f


def odm_gear(m):
    """The omni-directional mobility gear: the blade boxes on both hips, the gas tanks and the trigger units."""
    metal, dk = (170, 174, 184), (90, 94, 104)
    for s_ in (1, -1):
        m.box("body", [s_ * 4.6 - (0 if s_ > 0 else 1.8), 7.0, -2.6], [1.8, 4.6, 6.0], layered(metal, [region((0, 0, 1, 0.18), dk), lines((SIDES, [[(0, 0.5), (1, 0.5)]]), dk)]))
        SC.curve_tube(m, "body", [[s_ * 3.2, 11.0, 2.8], [s_ * 4.4, 9.4, 3.4], [s_ * 5.6, 8.0, 3.0]], 0.8, 0.8, [SC.swatch(metal), SC.swatch(dk)], n=2)   # gas cylinders
    m.box("body", [-1.4, 10.6, 2.2], [2.8, 2.0, 1.6], solid(dk))                                                 # the motor at the back


M.FACE32.update({
    "eren": dict(eye="anime", brow="sharp", mouth="neutral", marks=["eren_eyes"]),
    "eren_titan": dict(eye="narrow", brow="sharp", mouth="none", marks=["titan_eyes", "titan_face"]),
    "eren_founding": dict(eye="__none__", brow="none", mouth="none", marks=["founding_face"]),
})


def titan_muscles(col):
    """Painted muscle lines: pecs, abs and ribs on the front, the shoulder blades and spine behind."""
    ln = dark(col, 0.78)

    def f(face, px, w, h, base):
        if face == "north":
            for x in range(1, w - 1):
                _put(px, w, h, x, int(h * 0.34 + abs(x - w / 2) / (w / 2) * h * 0.04), ln)
            for y in range(int(h * 0.1), h):
                _put(px, w, h, w // 2, y, ln)
            for fy in (0.5, 0.64, 0.78, 0.92):
                for x in range(int(w * 0.3), int(w * 0.7)):
                    _put(px, w, h, x, int(h * fy), ln)
        elif face == "south":
            for y in range(h):
                _put(px, w, h, w // 2, y, ln)
            for i in range(int(h * 0.3)):
                _put(px, w, h, int(w * 0.15) + i // 2, int(h * 0.1) + i, ln)
                _put(px, w, h, int(w * 0.85) - i // 2, int(h * 0.1) + i, ln)
        elif face in ("east", "west"):
            for fy in (0.4, 0.5, 0.6):
                for x in range(int(w * 0.2), int(w * 0.8)):
                    _put(px, w, h, x, int(h * fy), ln)
    return f


@fighter_b("eren", ["human", "attack", "founding"])
def eren(m, form):
    """Eren Yeager. Human: shaggy dark-brown hair, big sea-green eyes; the tan Survey Corps jacket with the Wings of
    Freedom, white shirt and trousers crossed by the brown leather harness, knee boots, the green cloak with the
    emblem on its back, the ODM gear on his hips and a blade in each hand. Attack Titan: a lean, muscular titan,
    shoulder-length dark hair, pointed ears, green eyes in dark hollows and no lips — the teeth bared right across
    the face. Founding Titan: a towering skeletal giant, a ribcage of bone over dark red muscle, bone plates on the
    limbs, long hair, hollow eyes and the teeth set across its face."""
    if form == "human":
        m.bones = M.BONES + [{"name": "cape", "parent": "body", "pivot": [0, 24.0, 2.4]}]
        head = head_paint(EREN_HAIR, (60, 160, 140), True, "eren")
        tan, white, strap = (176, 136, 90), (238, 236, 228), (96, 60, 36)

        def jacket(face, px, w, h, base):  # the cropped jacket over a white shirt, the harness straps crossing
            for y in range(h):
                for x in range(w):
                    u, v = (x + 0.5) / w, (y + 0.5) / h
                    if v > 0.62 or (face == "north" and 0.32 < u < 0.68):
                        _put(px, w, h, x, y, white if face == "north" or v > 0.62 else dark(white, 0.9))
            if face == "north":
                for y in range(int(h * 0.62)):
                    t = y / (h * 0.62)
                    for k in (-1, 0):
                        _put(px, w, h, int(w * (0.2 + 0.25 * t)) + k, y, strap)
                        _put(px, w, h, int(w * (0.8 - 0.25 * t)) + k, y, strap)
            for x in range(w):  # the belt
                _put(px, w, h, x, int(h * 0.84), strap); _put(px, w, h, x, int(h * 0.84) + 1, strap)
        torso = layered(tan, [jacket, wings_of_freedom(0.22, 0.25, 0.35, ("north",))])
        arm = layered(tan, [region((0, 0.88, 1, 1), M.SKIN), region((0, 0.82, 1, 0.88), white)])
        leg = layered(white, [region((0, 0.5, 1, 1), (58, 40, 30)), region((0, 0.2, 1, 0.26), strap), region((0, 0.0, 1, 0.06), strap)])
        base_body(m, torso, arm, leg, head)
        cloak = layered((52, 96, 64), [wings_of_freedom(0.5, 0.36, 1.0), region((0, 0.96, 1, 1), dark((52, 96, 64), 0.7))])
        m.box("cape", [-4.8, 8.0, 2.2], [9.6, 15.4, 0.5], cloak)                                                     # the green cloak
        # its hood, down: lying on the shoulder blades, below the back of the head so the head never dips into it
        m.box("cape", [-3.6, 19.4, 2.6], [7.2, 3.0, 1.4], layered((52, 96, 64), []))
        m.box("body", [-4.4, 22.4, -2.6], [8.8, 1.8, 5.2], layered((52, 96, 64), []))                               # the cloak's collar
        odm_gear(m)
        eren_hair(m)
        for bone, x in (("rightArm", 6), ("leftArm", -6)):
            M.flat_blade(m, bone, (x, 12.2, -1.2), (0, 0.12, -1), 3.0, 14.0, 2.2, ultra_blade(), grip=0.4)
        return
    if form == "attack":
        S_ = TITAN_SKIN
        head = skin_swap(head_paint(TITAN_HAIR, (70, 190, 150), True, "eren_titan"), S_)
        mus = titan_muscles(S_)
        torso = layered(S_, [mus])
        arm = layered(S_, [lines((("north", "south"), [[(0.5, 0.1), (0.5, 0.5)]]), dark(S_, 0.8))])
        leg = layered(S_, [lines((("north",), [[(0.3, 0.1), (0.5, 0.45)], [(0.7, 0.1), (0.5, 0.45)]]), dark(S_, 0.8))])
        base_body(m, torso, arm, leg, head)
        both_arms(m, [3.8, 18.8, -2.4], [4.4, 5.0, 4.8], layered(S_, []))                                           # shoulders
        m.box("body", [-4.2, 11.0, -2.2], [8.4, 2.0, 4.4], layered(dark(S_, 0.9), []))                               # the hips
        for s_ in (1, -1):                                                                                         # pointed ears
            m.box("head", [s_ * 4.0 - (0 if s_ > 0 else 0.6), 27.0, -0.6], [0.6, 3.0, 1.4], solid(S_), rot=[0, 0, s_ * -18], pivot=[s_ * 4.2, 27.0, 0])
        eren_hair(m, TITAN_HAIR, long_=True)
        return
    # the Founding Titan
    BONE, MEAT = (226, 218, 196), (120, 46, 44)
    head = skin_swap(head_paint(TITAN_HAIR, (220, 230, 255), False, "eren_founding"), (196, 186, 170))

    def ribs(face, px, w, h, base):
        if face in ("north", "east", "west", "south"):
            for fy in (0.08, 0.2, 0.32, 0.44, 0.56):
                for x in range(w):
                    if face != "north" or abs(x - w / 2) > w * 0.08:
                        yy = int(h * fy + (abs(x - w / 2) / (w / 2)) * h * 0.05)
                        _put(px, w, h, x, yy, BONE); _put(px, w, h, x, yy + 1, BONE)
        if face in ("north", "south"):
            for y in range(h):
                for k in (-1, 0, 1):
                    _put(px, w, h, w // 2 + k, y, BONE if face == "north" or y % 4 else dark(BONE, 0.7))
    torso = layered(MEAT, [ribs])
    arm = layered(MEAT, [region((0.15, 0, 0.55, 1), BONE, faces=("north", "east", "west")), lines((SIDES, [[(0, 0.5), (1, 0.5)]]), dark(BONE, 0.7))])
    leg = layered(MEAT, [region((0.2, 0, 0.6, 1), BONE, faces=("north", "east", "west")), lines((SIDES, [[(0, 0.5), (1, 0.5)]]), dark(BONE, 0.7))])
    base_body(m, torso, arm, leg, head)
    bone_s = SC.swatch(BONE)
    for s_ in (1, -1):  # bony shoulder plates and the collarbones
        SC.blob(m, "rightArm" if s_ > 0 else "leftArm", [s_ * 6.0, 23.0, 0.0], [2.8, 1.6, 2.8], bone_s, slices=3)
        SC.box_at(m, "body", [s_ * 2.2, 23.6, -2.2], [4.0, 0.8, 0.8], bone_s, rot=[0, 0, s_ * -8])
    for k in range(5):  # the spine ridge down its back
        SC.box_at(m, "body", [0, 14.0 + k * 2.2, 2.3], [1.6, 1.4, 1.4], bone_s, rot=[45, 0, 0])
    m.box("head", [-4.2, 30.6, -4.2], [8.4, 1.6, 8.4], layered(BONE, []))                                           # the bare skull top
    eren_hair(m, TITAN_HAIR, long_=True)
