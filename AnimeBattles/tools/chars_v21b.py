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
def _monarch_eyes(F):  # the Shadow Monarch: the irises glow blue-violet, a pale core, faint light spilling at the corners
    if not F.open:
        return
    for y in range(18, 21):
        for x in range(8, 13):
            F.both(x, y, (110, 100, 255) if x in (8, 12) else (176, 180, 255))
    F.both(10, 19, (240, 244, 255))
    F.both(13, 18, (110, 80, 230)); F.both(14, 17, (80, 60, 190))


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

# ---- the slime (anime look): a pale sky-blue water drop, broad and a little flattened, rising to a soft point on
# top; brighter towards the top, a deeper blue at the bottom with a pale rim of light along the ground; a white
# shine high on one side; two small dark oval eyes and a tiny mouth. Built from stacked half-unit slices, each four
# axis-aligned slabs (a stepped circle), so the front stays flat enough to carry the face exactly on its surface.
SLIME_H, SLIME_R = 12.5, 7.0             # height to the tip, widest radius
SLIME_HINGE = 4.0                        # the body splits here (between the mouth and the eyes) for Predator's maw
SLIME_TOP_C, SLIME_BOT_C = (168, 222, 250), (78, 152, 220)
SLIME_EYE = (22, 34, 74)
SLIME_MAW = (30, 44, 104)
_SLIME_STEPS = [(math.cos(math.radians(a_)), math.sin(math.radians(a_))) for a_ in (12, 34, 56, 78)]  # (half-width, half-depth) / r


def slime_radius(y):
    """The drop's radius at height y: a rounded foot, widest low down, the sides drawing in to a soft point."""
    t = max(0.0, min(1.0, y / SLIME_H))
    if t < 0.22:
        f = 0.8 + 0.2 * math.sin(t / 0.22 * math.pi / 2)
    else:
        f = math.cos((t - 0.22) / 0.78 * math.pi / 2) ** 1.25
    return max(0.35, SLIME_R * f)


def slime_color(y):
    t = max(0.0, min(1.0, y / (SLIME_H * 0.85)))
    t = round(t * 6) / 6                  # a few clean bands of colour, not a smear
    return mix(SLIME_BOT_C, SLIME_TOP_C, t)


def slime_face_px(x, y):
    """The face in model units (x across, 0 = centre, mirrored; y up). Returns a colour or None (plain jelly).
    Expressions: None = calm dark ovals with a glint and a tiny smile; shout = angry (lids slanting down to the
    middle, brows, open mouth); hurt = > < and a wobbly mouth; blink = happy closed arcs and rosy cheeks."""
    e = M.EXPR
    ax = abs(x)
    ex, ey, rx, ry = 2.15, 5.35, 0.5, 0.8          # the eyes
    u, v = ax - ex, y - ey                          # u > 0: towards the outer side
    if e == "blink":                                # ^ ^ : happy closed arcs
        d = math.hypot(u / 0.6, (v + 0.3) / 0.6)
        if 0.7 < d < 1.0 and v > -0.3:
            return SLIME_EYE
        if math.hypot((ax - 3.4) / 0.55, (y - 4.3) / 0.3) <= 1.0:
            return (238, 160, 196)                  # rosy cheeks
    elif e == "hurt":                               # > < : squeezed shut, the points towards the middle
        if -0.5 <= u <= 0.5 and abs(abs(v) - (u + 0.5) * 0.8) < 0.17:
            return SLIME_EYE
    else:
        if (u / rx) ** 2 + (v / ry) ** 2 <= 1.0:
            if e == "shout" and v > 0.2 + u * 0.9:  # angry: the lid slants down toward the middle
                return None
            if math.hypot((u + 0.12) / 0.2, (v - 0.33) / 0.2) <= 1.0:
                return (236, 246, 255)              # the glint
            return SLIME_EYE
        if e == "shout" and abs(u) < 0.7 and abs(y - (ey + 1.05 + u * 0.6)) < 0.13:
            return SLIME_EYE                        # angry brows
    my = 3.2                                        # the mouth
    if e == "shout":
        if math.hypot(x / 0.55, (y - my) / 0.42) <= 1.0:
            return (226, 104, 128) if y < my - 0.12 else (40, 30, 70)
    elif e == "hurt":
        if ax < 0.7 and abs(y - (my + 0.12 * math.sin(x * 9))) < 0.1:
            return SLIME_EYE
    elif ax < 0.45 and abs(y - (my + x * x * 0.6)) < 0.1:   # a tiny soft smile
        return SLIME_EYE
    return None


def _slime_face_plate(x0, x1, y0, y1, base):
    """A thin plate on the body's front between x0..x1, y0..y1 painted with slime_face_px (jelly where empty)."""
    t = M.tones(base)

    def p(face, img):
        w, h = img.size
        px = img.load()
        for yy in range(h):
            for xx in range(w):
                c = t[2] if face in ("north", "east", "west") else t[SC.FACE_TONE[face]]
                if face == "north":
                    f = slime_face_px(x1 - (xx + 0.5) / w * (x1 - x0), y1 - (yy + 0.5) / h * (y1 - y0))
                    if f:
                        c = f
                px[xx, yy] = tuple(c) + (255,)
    return p


@fighter_b("rimuru_slime", ["slime"])
def rimuru_slime(m, form):
    """Rimuru as the little blue slime (That Time I Got Reincarnated as a Slime): a pale blue water drop, broad,
    a little flattened, with a soft point on top; two small dark oval eyes and a tiny mouth on its front.
    No arms and no legs: its own animations squish, hop, tackle, whip a tendril, open wide (Predator), spit a
    water blade (Water Cutter) and crackle Black Lightning from the tip (build.py SLIME_ANIMS). Bones:
    slime (the lower body, mouth) > slime_top (eyes and tip, hinged at the back for the maw), tendril, spit, spark."""
    m.bones = M.BONES + [
        {"name": "slime", "parent": "root", "pivot": [0, 0, 0]},
        {"name": "slime_top", "parent": "slime", "pivot": [0, SLIME_HINGE, round(slime_radius(SLIME_HINGE) * 0.95, 2)]},
        {"name": "tendril", "parent": "slime", "pivot": [2.5, 3.0, -2.0]},
        {"name": "spit", "parent": "slime", "pivot": [0, 3.2, -4.0]},
        {"name": "spark", "parent": "slime_top", "pivot": [0, 10.5, 0]},
    ]
    dy = 0.5
    for i in range(int(round(SLIME_H / dy))):
        y = i * dy
        r = slime_radius(y + dy / 2)
        bone = "slime" if y < SLIME_HINGE else "slime_top"
        col = slime_color(y) if i else mix(SLIME_BOT_C, (210, 240, 255), 0.35)   # a pale rim of light along the ground
        J = SC.swatch(col)
        for hw, hd in _SLIME_STEPS:
            w_, d_ = max(0.25, 2 * r * hw), max(0.25, 2 * r * hd)
            m.box(bone, [-w_ / 2, y, -d_ / 2], [w_, dy, d_], J)
        if 2.5 <= y < 6.5:  # the face, painted on plates laid flush on each step's front: it follows the body's curve
            for k, (hw, hd) in enumerate(_SLIME_STEPS):
                x_ = round(min(r * hw, 4.25) * 4) / 4      # the features stay within 4 units of the middle
                if k + 1 < len(_SLIME_STEPS) and x_ <= r * _SLIME_STEPS[k + 1][0]:
                    continue                                # wholly behind the next, more forward step
                m.box(bone, [-x_, y, -r * hd - 0.12], [2 * x_, dy, 0.25], _slime_face_plate(-x_, x_, y, y + dy, M.tones(col)[2]))
                m.cubes[-1]["hires"] = 2
    # Predator's maw: a dark lining on the cut faces, hidden while the body is closed
    rh = slime_radius(SLIME_HINGE) * 0.88
    MAW = SC.swatch(SLIME_MAW)
    for hw, hd in _SLIME_STEPS:
        m.box("slime", [-rh * hw, SLIME_HINGE - 0.25, -rh * hd], [2 * rh * hw, 0.3, 2 * rh * hd], MAW)
        m.box("slime_top", [-rh * hw, SLIME_HINGE - 0.05, -rh * hd], [2 * rh * hw, 0.3, 2 * rh * hd], MAW)
    # the shine: a soft white streak high on one side, a dot beside it
    SH = SC.swatch((236, 248, 255))
    SC.box_at(m, "slime_top", [2.9, 7.6, -slime_radius(7.6) * 0.62], [1.5, 0.75, 0.5], SH, rot=[0, 34, -24])
    SC.box_at(m, "slime_top", [1.8, 8.5, -slime_radius(8.5) * 0.66], [0.5, 0.5, 0.5], SH, rot=[0, 30, 0])
    # hidden inside the jelly until an animation draws them out
    m.box("tendril", [2.0, 2.5, -3.0], [1.0, 1.0, 1.0], SC.swatch(mix(SLIME_BOT_C, SLIME_TOP_C, 0.5)))   # the whip
    m.box("spit", [-0.5, 3.1, -4.5], [1.0, 0.25, 0.5], SC.swatch((214, 244, 255)))                       # Water Cutter's blade
    for ang, yaw, y_, col in ((22, 0, 10.7, (226, 206, 255)), (-30, 0, 10.6, (88, 40, 150)), (-8, 60, 10.9, (60, 24, 110)),   # Black Lightning:
                              (34, 120, 10.5, (150, 100, 230)), (-18, 150, 10.8, (226, 206, 255))):                   # bent bolts
        SC.box_at(m, "spark", [ang / 70.0, y_, 0], [0.25, 1.0, 0.25], SC.swatch(col), rot=[0, yaw, ang])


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


@M.smooth_hair
def jinwoo_hair(m, longer=False):
    """Black hair of medium length as in the 2024 anime: a full fringe of straight locks falling over the forehead to
    the brows, parted a little off-centre and swept toward his left; locks down over the ears; a full back reaching the
    nape; a little lift at the crown. `longer` (Shadow Monarch): the locks a touch longer."""
    hp = M.hair_paint(JW_HAIR)
    shell(m, JW_HAIR, hairline=30.2, sideburn=True, teeth=0.5, back_to=24.8)
    k = 0.5 if longer else 0.0
    for x, tilt, ln in ((-3.2, -0.34, 3.2), (-1.9, -0.22, 3.9), (-0.6, -0.12, 4.2), (0.7, 0.02, 3.9), (2.0, 0.16, 3.5), (3.3, 0.3, 3.0)):
        m.strand([x, 32.0, -4.3], [tilt, -1, -0.3], ln + k, 2.4, hp, bone="hair", thick=0.7)
    for s_ in (1, -1):  # locks over the ears, then sweeping back
        m.strand([s_ * 4.3, 31.0, -2.4], [s_ * 0.12, -1, -0.05], 4.4 + k, 2.4, hp, bone="hair", thick=0.6)
        m.strand([s_ * 4.3, 31.0, -0.2], [s_ * 0.18, -1, 0.15], 4.8 + k, 2.6, hp, bone="hair", thick=0.6)
        m.strand([s_ * 4.1, 31.0, 2.2], [s_ * 0.3, -1, 0.35], 4.6 + k, 2.6, hp, bone="hair", thick=0.6)
    for x, z in ((-1.8, -1.2), (1.4, -0.8), (-0.2, 1.2), (2.2, 2.2), (-2.4, 2.4)):  # the crown
        m.strand([x, 32.0, z], [x * 0.3, 0.45, z * 0.25 + 0.4], 2.4, 2.6, hp, bone="hair", thick=0.7, bend=(0, -0.3, 0.1))
    for x in (-2.6, -0.9, 0.9, 2.6):  # the back, down to the nape
        m.strand([x, 30.6, 4.3], [x * 0.08, -1, 0.22], 5.2 + k, 2.6, hp, bone="hair", thick=0.6)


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
KNIGHT_KILLER = dagger_shape((120, 126, 140), (226, 232, 244), (54, 56, 68), (34, 30, 38), (70, 70, 84))
# Kamish's Wrath: the twin daggers forged from the dragon Kamish's fangs - black blades, a faint blue-violet edge
KAMISH = dagger_shape((36, 34, 48), (150, 140, 255), (12, 10, 18), (24, 20, 28), (110, 104, 130), curve=0.08)
DEMON_KING = dagger_shape((40, 36, 48), (200, 60, 70), (14, 12, 18), (30, 26, 32), (90, 30, 40), jag=True)


def daggers(m, mon=False):
    """Hunter: Kasaka's Venom Fang (right) and the Knight Killer (left). Shadow Monarch: the twin Kamish's Wrath."""
    r, l = (KAMISH, KAMISH) if mon else (KASAKA, KNIGHT_KILLER)
    M.flat_blade(m, "rightArm", (6, 12.2, -1.2), (0, 0.1, -1), 2.6, 7.6, 2.6, r, grip=0.6)
    M.flat_blade(m, "leftArm", (-6, 12.2, -1.2), (0, 0.1, -1), 2.6, 7.6, 2.6, l, grip=0.6)


M.FACE32.update({
    "jinwoo": dict(eye="narrow", brow="angled", mouth="neutral", marks=["jinwoo_eyes"]),
    "jinwoo_monarch": dict(eye="narrow", brow="sharp", mouth="neutral", marks=["monarch_eyes"]),
})
JW_SKIN = (240, 212, 190)  # fair skin, as in the anime


def coat_tails(m, col, trim, top, bottom):
    """An open long coat below the waist: a back panel and two side panels hanging from the body (the front stays
    open, so the legs walk free)."""
    paint = layered(col, [region((0, 0.95, 1, 1), trim)])
    m.box("body", [-4.5, bottom, 2.0], [9.0, top - bottom, 0.5], paint)
    for s_ in (1, -1):
        m.box("body", [s_ * 4.3 - 0.25, bottom + 1.0, -1.6], [0.5, top - bottom - 1.0, 3.6], paint)


@fighter_b("jinwoo", ["hunter", "monarch"])
def jinwoo(m, form):
    """Sung Jinwoo (2024 anime). Hunter: medium black hair with a fringe over the brow, dark grey eyes, fair skin; the
    black hooded coat (hood down, high collar) open over a dark grey shirt, black trousers and boots; Kasaka's Venom
    Fang and the Knight Killer. Shadow Monarch: blue-violet glowing eyes, black plate edged in violet under the long
    black hooded coat, the twin Kamish's Wrath."""
    mon = form == "monarch"
    head = skin_swap(head_paint(JW_HAIR, (70, 74, 92), True, "jinwoo_monarch" if mon else "jinwoo"), JW_SKIN)
    boots = (16, 14, 18)
    if not mon:
        jk, inner = (34, 34, 44), (62, 64, 76)

        def front(face, px, w, h, base):  # the coat open in a V over the grey shirt, its edges, two pockets
            if face != "north":
                return
            for y in range(h):
                half = max(1, int(w * (0.2 - 0.12 * y / h)))
                for x in range(w // 2 - half, w // 2 + half):
                    _put(px, w, h, x, y, inner if y < h * 0.86 else (20, 20, 24))
                for x in (w // 2 - half - 1, w // 2 + half):
                    _put(px, w, h, x, y, (64, 64, 76))
            for x0 in (int(w * 0.08), int(w * 0.7)):
                for x in range(x0, x0 + max(2, w // 5)):
                    _put(px, w, h, x, int(h * 0.68), (50, 50, 60))
        torso = layered(jk, [front, region((0, 0.86, 1, 0.94), (16, 16, 20))])
        arm = layered(jk, [region((0, 0.84, 1, 0.92), (44, 44, 54)), region((0, 0.92, 1, 1), JW_SKIN)])
        leg = layered((20, 20, 26), [region((0, 0.74, 1, 1), boots), region((0, 0.74, 1, 0.78), (40, 40, 48))])
        base_body(m, torso, arm, leg, head)
        m.box("body", [-3.8, 20.2, 2.0], [7.6, 3.6, 1.6], layered(jk, [region((0, 0, 1, 0.25), (40, 40, 50))]))   # the hood, down
        for s_ in (1, -1):                                                                                       # the high collar, open at the front
            m.box("body", [s_ * 2.6 - 1.4 if s_ > 0 else -4.0, 22.2, -2.6], [2.8 if s_ > 0 else 2.8, 2.2, 5.0], layered(jk, [region((0, 0, 1, 0.15), (40, 40, 50))]))
        coat_tails(m, jk, (58, 58, 72), 12.0, 4.0)
        jinwoo_hair(m)
    else:
        arm_c, plate, rim = (18, 16, 24), (36, 32, 46), (140, 100, 255)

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
                for y in range(h):  # the coat's open edges either side of the plate
                    for x in list(range(0, max(1, w // 8))) + list(range(w - max(1, w // 8), w)):
                        _put(px, w, h, x, y, (14, 12, 20))
            if face == "south":
                for y in range(h):
                    _put(px, w, h, w // 2, y, dark(plate, 0.6))
        torso = layered(plate, [chest, region((0, 0.88, 1, 1), (24, 20, 30))])
        arm = layered((14, 12, 20), [region((0, 0.6, 1, 0.64), rim), region((0, 0.64, 1, 1), plate)])
        leg = layered(arm_c, [region((0, 0.55, 1, 1), plate), region((0, 0.55, 1, 0.58), rim)])
        base_body(m, torso, arm, leg, head)
        both_arms(m, [3.6, 19.8, -2.5], [4.8, 4.4, 5.0], layered(plate, [region((0, 0.85, 1, 1), rim)]))          # pauldrons
        coat = layered((14, 12, 20), [region((0, 0.94, 1, 1), (90, 60, 170))])
        coat_tails(m, (24, 22, 32), (110, 80, 210), 12.0, 1.0)                                                    # the long coat, to the ankles
        m.box("body", [-4.4, 12.0, 2.0], [8.8, 12.0, 0.5], coat)                                                  # its back over the plate
        m.box("body", [-3.8, 19.8, 2.4], [7.6, 4.0, 1.8], layered((14, 12, 20), [region((0, 0, 1, 0.25), (30, 26, 40))]))   # the hood, down
        m.box("body", [-2.8, 22.4, -2.7], [5.6, 2.2, 5.4], layered(plate, [region((0, 0, 1, 0.2), rim)]))          # the gorget
        jinwoo_hair(m, longer=True)
    daggers(m, mon)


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
