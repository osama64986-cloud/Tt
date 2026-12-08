"""2.1 batch B: Sung Jinwoo's shadow soldiers, raised with ARISE — creatures of their own (constructs.CREATURES), like
Megumi's Ten Shadows. Every one is a shadow: black, with a faint violet rim and glowing violet eyes. Face -z."""
import math

import models as M
import sculpt as S
from models import layered, solid, lines, SIDES, _put, dark
from chars_extra import region
from summons import _bones, QUAD, _quad

SH, SH2, SH3 = (26, 22, 36), (44, 38, 60), (62, 54, 84)       # shadow black, armour, highlights
VIO, VIO_L = (150, 90, 255), (220, 196, 255)


def _plate(col, rim=VIO, seams=True):
    def f(face, px, w, h, base):
        if face in ("up", "down"):
            return
        for x in range(w):
            _put(px, w, h, x, h - 1, rim)
        if seams and face in ("north", "south"):
            for y in range(h):
                _put(px, w, h, w // 2, y, dark(col, 0.7))
    return layered(col, [f])


def _knight(m, plume=None, cape=None, sword_len=20.0, horns=False):
    """A shadow knight in full plate: helmet with a visor slit glowing violet, pauldrons, gauntlets, greaves, a long
    sword in the right hand (on the swing bone)."""
    m.bones = _bones({"root": [0, 0, 0], "body": [0, 18, 0], "head": [0, 30, 0], "rightArm": [7.2, 28, 0], "leftArm": [-7.2, 28, 0],
                      "rightLeg": [2.4, 16, 0], "leftLeg": [-2.4, 16, 0], "tails": [0, 28, 3.5]})
    A, B, C = _plate(SH2), _plate(SH), _plate(SH3, seams=False)
    for s_, leg in ((1, "rightLeg"), (-1, "leftLeg")):
        m.box(leg, [s_ * 2.4 - 2.2, 1.6, -2.4], [4.4, 14.4, 4.8], A)                       # greaves
        m.box(leg, [s_ * 2.4 - 2.4, 0.0, -3.4], [4.8, 1.8, 6.0], C)                        # sabatons
        m.box(leg, [s_ * 2.4 - 2.5, 7.0, -2.7], [5.0, 2.2, 5.4], C)                        # knee cop
    m.box("body", [-5.0, 13.0, -2.8], [10.0, 4.4, 5.6], layered(SH, [region((0, 0, 1, 0.25), SH3)]))    # the fauld
    m.box("body", [-5.6, 17.0, -3.2], [11.2, 11.4, 6.4], A)                                 # breastplate
    m.box("body", [-2.4, 28.0, -2.4], [4.8, 2.0, 4.8], B)                                   # gorget
    S.box_at(m, "body", [0, 22.6, -3.4], [1.0, 9.0, 0.5], solid(SH3))                       # the ridge down the chest
    for s_, arm in ((1, "rightArm"), (-1, "leftArm")):
        m.box(arm, [s_ * 7.4 - 3.0, 25.4, -3.2], [6.0, 4.4, 6.4], C)                        # pauldron
        m.box(arm, [s_ * 7.4 - 2.0, 18.0, -2.0], [4.0, 7.6, 4.0], A)
        m.box(arm, [s_ * 7.4 - 2.3, 12.6, -2.3], [4.6, 5.6, 4.6], C)                         # gauntlet
    # helmet with the visor slit, glowing eyes behind it
    def visor(face, px, w, h, base):
        if face == "north":
            for x in range(int(w * 0.12), int(w * 0.88)):
                _put(px, w, h, x, int(h * 0.42), (10, 8, 14)); _put(px, w, h, x, int(h * 0.42) + 1, (10, 8, 14))
            for cx in (0.3, 0.7):
                _put(px, w, h, int(w * cx), int(h * 0.42), VIO_L); _put(px, w, h, int(w * cx) + 1, int(h * 0.42), VIO)
            for y in range(int(h * 0.5), h):
                _put(px, w, h, w // 2, y, SH3)
    m.box("head", [-3.6, 30.0, -3.8], [7.2, 8.4, 7.6], layered(SH2, [visor]))
    if plume:  # Igris: the long red plume streaming back from the crest
        for k in range(6):
            S.box_at(m, "head", [0, 38.8 - k * 0.6, -2.4 + k * 1.6], [1.2, 1.4 + k * 0.2, 2.0], S.swatch(plume if k % 2 else dark(plume, 0.8)))
        S.curve_tube(m, "head", [[0, 36.6, 6.0], [0, 33.0, 8.6], [0, 27.0, 9.4]], 1.0, 0.4, [S.swatch(plume), S.swatch(dark(plume, 0.8))], n=2)
    if horns:
        for s_ in (1, -1):
            S.curve_tube(m, "head", [[s_ * 3.4, 36.0, -1.0], [s_ * 5.4, 38.0, -0.6], [s_ * 6.0, 41.0, 0.4]], 0.7, 0.2, [S.swatch(SH3)], n=2)
    if cape:
        m.box("tails", [-5.4, 6.0, 3.3], [10.8, 22.0, 0.6], layered(cape, [region((0, 0.92, 1, 1), dark(cape, 0.6))]))
    # the long sword, point down-forward in the right hand
    blade = S.swatch((60, 56, 76))
    S.box_at(m, "rightArm", [7.4, 13.6, -3.4], [1.2, 1.2, 4.4], S.swatch((20, 18, 26)))       # grip
    S.box_at(m, "rightArm", [7.4, 13.6, -6.0], [5.0, 1.0, 1.0], S.swatch(VIO))                # cross guard
    S.box_at(m, "rightArm", [7.4, 13.6, -6.4 - sword_len / 2], [0.5, 2.0, sword_len], blade)
    S.box_at(m, "rightArm", [7.4, 14.7, -6.4 - sword_len / 2], [0.55, 0.3, sword_len], S.swatch(VIO_L))
    S.box_at(m, "rightArm", [7.4, 13.6, -6.9 - sword_len], [0.5, 1.2, 1.0], blade, rot=[45, 0, 0])
    return m


def igris():
    """Igris the Bloodred Commander: a knight in black plate with a long red plume and a red cape, eyes glowing violet."""
    return _knight(M.Model(), plume=(200, 30, 40), cape=(150, 20, 30), sword_len=22.0)


def shadow_soldier():
    """A shadow knight of Jinwoo's army: plain black plate, two small horns on the helm, a shorter sword."""
    return _knight(M.Model(), horns=True, sword_len=15.0)


def beru():
    """Beru, the Ant King's shadow: a hunched insect warrior — a black-violet chitin body, an ant head with
    glowing violet compound eyes and mandibles (on the jaw), long arms ending in three claws, two pairs of thin wings."""
    m = M.Model()
    m.bones = _bones({"root": [0, 0, 0], "body": [0, 16, 0], "head": [0, 30, -2], "jaw": [0, 29, -6], "rightArm": [6, 27, -1], "leftArm": [-6, 27, -1],
                      "rightLeg": [2.4, 14, 0], "leftLeg": [-2.4, 14, 0], "rightWing": [2, 27, 3], "leftWing": [-2, 27, 3]})
    CH, CH2, EYE, WING = S.swatch((30, 24, 44)), S.swatch((56, 44, 80)), S.swatch((200, 150, 255)), S.swatch((120, 100, 170), 150)
    for s_, leg in ((1, "rightLeg"), (-1, "leftLeg")):  # digitigrade legs
        S.tube(m, leg, [[s_ * 2.4, 14, 0], [s_ * 3.0, 8, -2.4], [s_ * 2.8, 3, 1.2], [s_ * 2.8, 0.4, -1.6]], [1.6, 1.3, 1.0, 0.8], [CH, CH2])
    S.blob(m, "body", [0, 15.0, 1.4], [3.6, 3.0, 4.2], CH, slices=3)                         # abdomen
    S.blob(m, "body", [0, 22.0, -0.4], [5.2, 5.0, 3.6], CH, slices=4)                        # thorax
    for k in range(3):
        S.box_at(m, "body", [0, 19.0 + k * 2.4, -3.6], [6.0 - k * 0.6, 0.6, 0.6], CH2)        # chitin bands
    S.blob(m, "head", [0, 31.0, -3.0], [3.0, 2.8, 3.2], CH, slices=3)
    for s_ in (1, -1):
        S.blob(m, "head", [s_ * 2.0, 31.8, -5.4], [1.0, 1.4, 0.8], EYE, slices=2)              # compound eyes
        S.curve_tube(m, "head", [[s_ * 1.0, 33.4, -4.0], [s_ * 2.4, 36.4, -5.0], [s_ * 4.0, 37.6, -3.0]], 0.3, 0.15, [CH2], n=2)   # antennae
        S.curve_tube(m, "jaw", [[s_ * 1.6, 29.2, -5.6], [s_ * 1.4, 28.4, -8.0], [s_ * 0.3, 28.8, -9.0]], 0.6, 0.2, [CH2], n=2)     # mandibles
        arm = "rightArm" if s_ > 0 else "leftArm"
        S.tube(m, arm, [[s_ * 6, 27, -1], [s_ * 8, 20, -1.6], [s_ * 7.6, 13, -4.0]], [1.6, 1.3, 1.1], [CH, CH2])
        for c in (-1, 0, 1):
            S.blade(m, arm, [s_ * 7.6 + c * 0.6, 13.0, -4.0], [c * 0.3, -0.6, -1], 3.2, 0.7, 0.4, CH2)   # claws
        wing = "rightWing" if s_ > 0 else "leftWing"
        for k in range(2):
            S.blade(m, wing, [s_ * 2, 27 - k * 2, 3.4], [s_ * 1.0, 0.6 - k * 0.8, 0.5], 12.0 - k * 2, 3.0, 0.2, WING, taper=False, width_dir=[0, 1, 0])
    return m


def tank():
    """Tank, the shadow of the ice bear chieftain: a hulking black bear with violet eyes and white-violet frost
    claws, a craggy hump of shadow on its back."""
    m = M.Model()
    m.bones = _bones(dict(QUAD, head=[0, 14, -7], jaw=[0, 12.4, -9.5]))
    F, F2, EYE, CL = S.swatch((30, 26, 40)), S.swatch((48, 42, 66)), S.swatch((210, 170, 255)), S.swatch((220, 210, 250))
    _quad(m, F, F2, leg_r=1.7, foot=F2, w=4.6, h=4.2, l=7.0, leg_x=2.8)
    S.blob(m, "body", [0, 14.0, -2.0], [4.0, 3.0, 3.6], F, slices=3)                        # the hump
    S.blob(m, "head", [0, 13.6, -8.6], [2.8, 2.6, 2.8], F, slices=3)
    S.blob(m, "jaw", [0, 12.0, -11.4], [1.6, 1.0, 1.8], F2, slices=2, axis="z")
    for s_ in (1, -1):
        S.box_at(m, "head", [s_ * 1.4, 14.6, -11.2], [0.8, 0.5, 0.3], EYE)
        S.blob(m, "head", [s_ * 2.2, 16.2, -7.8], [0.8, 0.8, 0.5], F2, slices=2)              # ears
        S.blade(m, "jaw", [s_ * 0.7, 12.6, -12.8], [0, -1, 0], 1.0, 0.4, 0.3, CL)
    for arm, sx in (("rightArm", 1), ("leftArm", -1)):
        for c in (-1, 0, 1):
            S.blade(m, arm, [sx * 2.8 + c * 0.7, 0.8, -5.2], [0, -0.2, -1], 1.6, 0.5, 0.4, CL)
    return m


def wall_titan():
    """One of the Wall Titans of the Rumbling: a colossal skinless giant — red-brown muscle with pale sinew lines,
    a blank face of exposed teeth, steam-pale eyes. Built in plain boxes; the script marches it forward."""
    m = M.Model()
    m.bones = _bones({"root": [0, 0, 0], "body": [0, 24, 0], "head": [0, 36, 0], "rightArm": [7, 34, 0], "leftArm": [-7, 34, 0],
                      "rightLeg": [2.4, 22, 0], "leftLeg": [-2.4, 22, 0]})
    MEAT, SIN = (150, 60, 52), (226, 196, 176)
    mus = layered(MEAT, [lines((SIDES, [[(0.3, 0), (0.25, 1)], [(0.7, 0), (0.75, 1)], [(0, 0.5), (1, 0.45)]]), SIN)])

    def face(face_, px, w, h, base):
        if face_ == "north":
            for x in range(int(w * 0.1), int(w * 0.9)):
                for y in range(int(h * 0.62), int(h * 0.82)):
                    _put(px, w, h, x, y, (236, 230, 214) if (x % 3) else (150, 120, 110))
            for cx in (0.3, 0.7):
                for dx in range(2):
                    _put(px, w, h, int(w * cx) + dx, int(h * 0.4), (250, 240, 220))
    for s_, leg in ((1, "rightLeg"), (-1, "leftLeg")):
        m.box(leg, [s_ * 2.6 - 2.4, 0.0, -2.4], [4.8, 22.0, 4.8], mus)
    m.box("body", [-6.0, 21.0, -3.2], [12.0, 14.0, 6.4], mus)
    for s_, arm in ((1, "rightArm"), (-1, "leftArm")):
        m.box(arm, [s_ * 7.8 - 2.0, 14.0, -2.0], [4.0, 21.0, 4.0], mus)
    m.box("head", [-3.6, 35.0, -3.8], [7.2, 8.0, 7.6], layered(MEAT, [face]))
    return m


CREATURES = {
    "igris": dict(fn=igris, size=1.25, poses={1: "swing", 7: "barrage"}, appear=0.3, label="Igris"),
    "beru": dict(fn=beru, size=1.2, poses={4: "bite", 7: "barrage"}, appear=0.3, label="Beru"),
    "tank": dict(fn=tank, size=1.6, loops=["trot"], poses={3: "leap", 4: "bite"}, appear=0.3, label="Tank"),
    "shadow_soldier": dict(fn=shadow_soldier, size=1.0, poses={1: "swing"}, appear=0.3, label="Shadow Soldier"),
    "wall_titan": dict(fn=wall_titan, size=2.4, appear=0.4, label="Wall Titan"),
}
