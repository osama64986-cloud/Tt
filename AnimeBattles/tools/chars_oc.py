"""Original character "Hoodie" (ab:oc_hoodie): an anime teen in an open black hoodie with royal-blue accents.

Look only (geometry + texture), built on the same rig and helpers as Sung Jinwoo's Hunter form (chars_v21b.py):
8x8 head with a 32 px painted face, strand hair, the standard fighter bones. Imported at the very end of
chars_extra.py, which chains FORMS and build().
"""
import models as M
from models import SIDES, _put, dark, head_paint, layered, light, mix, shell
from chars_extra import region
from chars_new22 import mark, eye_iris

FORMS = {}
BUILDERS = {}


def fighter_oc(name, forms):
    def deco(fn):
        FORMS[name] = list(forms)
        BUILDERS[name] = fn
        return fn
    return deco


def build(char, form):
    m = M.Model()
    BUILDERS[char](m, form)
    return m


HAIR = (14, 14, 20)
BLACK = (11, 11, 15)     # #0b0b0f
BLACK2 = (22, 22, 28)    # #16161c
BLUE = (42, 92, 255)     # #2a5cff
BLUE2 = (31, 69, 214)    # #1f45d6
SOLE = (240, 240, 244)


@mark("oc_hoodie_eyes")
def _oc_eyes(F):  # clear royal-blue irises, darker at the top, lighter at the lower rim
    eye_iris(F, 9, [18, 19, 20], [(20, 40, 150), (42, 92, 255), (110, 150, 255)])


M.FACE32.update({"oc_hoodie": dict(eye="anime", brow="flat", mouth="neutral", marks=["oc_hoodie_eyes"])})


def spike_paint(inner):
    """Hair paint with a bright royal-blue stripe down the inner side (the side facing the other spike)."""
    hp = M.hair_paint(HAIR)

    def p(face, img):
        hp(face, img)
        w, h = img.size
        px = img.load()
        if face == inner:
            cols = range(1, w - 1)
        elif face == "north":
            n = max(1, w // 3)
            left = (face == "north") == (inner == "east")
            cols = range(1, 1 + n) if left else range(w - 1 - n, w - 1)
        else:
            return
        for y in range(1, h - 1):
            for x in cols:
                px[x, y] = (BLUE if y < h * 0.6 else BLUE2) + (255,)
    return p


def oc_hair(m):
    """Spiky black hair: messy bangs and side tufts, and two very tall pointed spikes rising from the crown."""
    hp = M.hair_paint(HAIR)
    shell(m, HAIR, hairline=30.6, sideburn=True, teeth=0.9)
    for x, tilt in ((-2.8, -0.35), (-1.2, -0.12), (0.4, 0.1), (2.2, 0.3)):
        m.strand([x, 31.8, -4.2], [tilt, -1, -0.35], 3.2, 2.2, hp, bone="hair", thick=0.7)
    for s_ in (1, -1):
        for k, (y, z) in enumerate(((30.6, -2.0), (30.0, 0.6), (30.8, 2.6))):
            m.strand([s_ * 4.2, y, z], [s_ * 0.8, -0.4 - 0.1 * k, 0.3], 2.8 + 0.3 * k, 2.2, hp, bone="hair", thick=0.6)
    for x, z in ((-2.2, -1.4), (0.2, -1.8), (2.4, -1.2), (-1.4, 1.6), (1.6, 1.6), (0.0, 3.0)):
        m.strand([x, 31.8, z], [x * 0.45, 0.45, z * 0.4 + (0.45 if z > 0 else -0.1)], 2.8, 2.8, hp, bone="hair", thick=0.7, bend=(0, -0.3, 0))
    for x in (-2.0, 0.0, 2.0):
        m.strand([x, 29.6, 4.1], [x * 0.15, -1, 0.4], 3.0, 2.4, hp, bone="hair", thick=0.6)
    # the two tall ear-like spikes, blue on the inner side
    for s_ in (1, -1):
        m.strand([s_ * 2.0, 31.4, 0.2], [s_ * 0.45, 1, 0.06], 12.5, 4.2, spike_paint("west" if s_ > 0 else "east"),
                 bone="hair", thick=0.55, bend=(s_ * 0.04, 0, 0))


def torso_front(face, px, w, h, base):
    """Open hoodie: the black t-shirt between the blue-edged zip sides, drawstrings with blue tips."""
    if face != "north":
        return
    x0, x1 = int(w * 0.3), int(w * 0.7)
    for y in range(h):
        for x in range(x0, x1):
            _put(px, w, h, x, y, BLACK if (x + y // 3) % 5 else dark(BLACK, 0.7))
        _put(px, w, h, x0 - 1, y, BLUE)
        _put(px, w, h, x1, y, BLUE)
    for x in range(x0, x1):  # the collar of the t-shirt
        for y in range(0, max(1, h // 14)):
            _put(px, w, h, x, y, M.SKIN if abs(x - w / 2) < (x1 - x0) * 0.3 else BLACK)
    for dx in (int(w * 0.38), int(w * 0.62)):  # drawstrings
        for y in range(1, int(h * 0.34)):
            _put(px, w, h, dx, y, (8, 8, 12))
        for y in range(int(h * 0.34), int(h * 0.4)):
            _put(px, w, h, dx, y, BLUE)


def sleeve(outer):
    """A blue stripe down the outer side of the sleeve."""
    def f(face, px, w, h, base):
        if face != outer:
            return
        for y in range(int(h * 0.04), int(h * 0.84)):
            for x in range(int(w * 0.35), int(w * 0.65)):
                _put(px, w, h, x, y, BLUE if y < h * 0.5 else BLUE2)
    return f


def oc_legs(m):
    pants = BLACK2
    for bone, x0, outer in (("rightLeg", -0.1, "east"), ("leftLeg", -3.9, "west")):
        sgn = 1 if outer == "east" else -1
        leg = layered(pants, [region((0, 0.75, 1, 0.82), dark(pants, 0.6))])
        m.box(bone, [x0, 0, -2], [4, 12, 4], leg)
        # baggy joggers over the thigh and shin
        m.box(bone, [x0 - 0.4, 3.4, -2.4], [4.8, 8.6, 4.8],
              layered(pants, [M.lines((SIDES, [[(0.5, 0.05), (0.55, 0.6), (0.4, 1)], [(0.15, 0.3), (0.3, 0.9)]]), dark(pants, 0.6))]))
        # the ankle cuff
        m.box(bone, [x0 - 0.25, 2.4, -2.25], [4.5, 1.0, 4.5], layered(BLACK, [region((0, 0.4, 1, 0.5), dark(BLACK, 0.5))]))
        # cargo pocket on the outer thigh, blue piping down its front edge, a strap hanging below
        px0 = x0 + 4.4 if sgn > 0 else x0 - 1.2

        def pocket(face, px, w, h, base, outer=outer):
            if face == outer:
                for y in range(h):
                    for x in range(max(1, w // 5)):
                        _put(px, w, h, x, y, BLUE)
                for x in range(w):
                    _put(px, w, h, x, 1, dark(BLACK2, 0.5))
        m.box(bone, [px0, 6.2, -1.6], [0.8, 3.4, 3.2], layered(BLACK2, [pocket]))
        m.box(bone, [px0 + (0.1 if sgn > 0 else 0.1), 4.0, 0.6], [0.6, 2.2, 0.6], layered(BLACK, []))
        # high-top sneakers: black with royal-blue panels and a white sole
        def shoe(face, px, w, h, base):
            if face in ("east", "west", "south"):  # royal-blue side and heel panels, a black swoosh line
                for y in range(1, h - 1):
                    for x in range(1, w - 1):
                        if y < h * 0.7 and (face == "south" or x > w * 0.35 or y < h * 0.35):
                            _put(px, w, h, x, y, BLUE if y < h * 0.4 else BLUE2)
                if face != "south":
                    for x in range(int(w * 0.25), int(w * 0.8)):
                        _put(px, w, h, x, int(h * 0.55 - (x - w * 0.25) * 0.15), BLACK)
            if face == "north":  # royal-blue toe cap below the black lace panel
                for y in range(int(h * 0.55), h - 1):
                    for x in range(1, w - 1):
                        _put(px, w, h, x, y, BLUE2)
            if face in ("up", "north"):  # white laces down the black toe box
                for y in range(1, h - 1, 2):
                    _put(px, w, h, w // 2 - 1, y, (230, 230, 236)); _put(px, w, h, w // 2, y, (230, 230, 236))
        m.box(bone, [x0 - 0.3, 0.5, -2.9], [4.6, 2.0, 5.2], layered(BLACK, [shoe]))
        m.box(bone, [x0 - 0.35, 0, -3.0], [4.7, 0.5, 5.4], layered(SOLE, [region((0, 0, 1, 1), SOLE)]))


@fighter_oc("oc_hoodie", ["base"])
def oc_hoodie(m, form):
    """Hoodie (original character): tall black hair spikes striped royal blue, blue eyes, an oversized open black
    hoodie with blue lining, zip edges, drawstring tips and sleeve stripes over a black t-shirt, baggy black cargo
    joggers with blue-piped pockets, black-and-blue high-top sneakers with white soles."""
    head = head_paint(HAIR, BLUE, True, "oc_hoodie")
    hood = BLACK2
    torso = layered(hood, [torso_front, region((0, 0.9, 1, 1), dark(hood, 0.7))])
    m.box("head", [-4, 24, -4], [8, 8, 8], head)
    m.box("body", [-4, 12, -2], [8, 12, 4], torso)
    for bone, x0, outer in (("rightArm", 4, "east"), ("leftArm", -8, "west")):
        arm = layered(hood, [sleeve(outer), region((0, 0.84, 1, 0.9), dark(hood, 0.6)), region((0, 0.9, 1, 1), M.SKIN)])
        m.box(bone, [x0, 12, -2], [4, 12, 4], arm)
        m.box(bone, [x0 - 0.3 if outer == "west" else x0, 19.6, -2.3], [4.3, 4.6, 4.6],
              layered(hood, [sleeve(outer), region((0, 0.92, 1, 1), dark(hood, 0.7))]))   # dropped shoulder
    M.ears(m)
    oc_hair(m)
    oc_legs(m)
    # the hoodie hem below the waist, open in front
    def hem(face, px, w, h, base):
        if face == "north":
            for y in range(h):
                for x in range(int(w * 0.32), int(w * 0.68)):
                    _put(px, w, h, x, y, BLACK)
                _put(px, w, h, int(w * 0.32) - 1, y, BLUE)
                _put(px, w, h, int(w * 0.68), y, BLUE)
    m.box("body", [-4.3, 10.8, -2.3], [8.6, 1.6, 4.6], layered(hood, [hem]))
    # the hood, down on the back, blue lining showing
    m.box("body", [-3.6, 20.2, 2.0], [7.2, 3.8, 1.6], layered(hood, [region((0, 0, 1, 0.3), BLUE, faces=("north", "east", "west", "south"))]))
    m.box("body", [-3.6, 23.9, -2.4], [7.2, 0.3, 4.4], layered(BLUE, []))     # lining round the neck
    for s_ in (1, -1):  # the collar sides, blue inside
        m.box("body", [s_ * 2.9 - 0.6, 21.6, -2.5], [1.2, 2.6, 4.8],
              layered(hood, [region((0, 0, 1, 1), BLUE, faces=("west" if s_ > 0 else "east",))]))
