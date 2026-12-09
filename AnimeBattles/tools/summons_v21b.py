"""2.1 batch B: Sung Jinwoo's shadow soldiers, raised with ARISE — creatures of their own (constructs.CREATURES), like
Megumi's Ten Shadows. Every one is a shadow: black, with a faint violet rim and glowing violet eyes. Face -z."""
import math

import models as M
import sculpt as S
from models import layered, solid, lines, SIDES, _put, dark
from chars_extra import region
from summons import _bones, QUAD, _quad
from shadow_kit import (Shade, P, hline, vline, rim_bottom, rim_top, border, vee, dots, streaks, FRONT, BACK, SIDES4,
                        mix, track, cycle, anim, sinw, rise, sink, VIO, VIO_L)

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


# ------------------------------------------------------------------ Igris, the Blood-Red Commander
IG_A, IG_B, IG_E = (50, 38, 56), (30, 24, 36), (96, 82, 116)        # plate, dark plate / gaps, steel edge light
IG_R, IG_R2, IG_RL = (172, 26, 40), (112, 14, 26), (226, 70, 76)     # crimson: plume, cape, trims
IG_EYE, IG_CORE = (176, 120, 255), (246, 236, 255)
IG_STEEL, IG_STEEL2 = (122, 116, 140), (196, 192, 214)


def _igris():
    """Igris, the Blood-Red Commander, as Jinwoo's shadow: a tall, slender knight (2.7 blocks) in close-fitting black
    plate with crimson trims - a closed great helm with a keel down the visor and two violet eyes burning in the
    slit, a long crimson horse-hair plume streaming back from its crest, layered pointed pauldrons, a tattered crimson
    cape from the shoulders to the ankles, and a long knightly sword held in the right fist (the grip runs through
    it). Arms and legs bend at the elbow and knee. Faces -z."""
    piv = {"root": [0, 0, 0], "pool": [0, 0, 0], "body": [0, 21, 0], "head": [0, 34.6, 0], "plume": [0, 42.6, 2.4],
           "cape": [0, 33.4, 3.8], "rightArm": [7.6, 31.6, 0], "leftArm": [-7.6, 31.6, 0], "rightFore": [7.8, 25.2, 0],
           "leftFore": [-7.8, 25.2, 0], "sword": [7.8, 17.2, 0], "rightLeg": [2.7, 20, 0], "leftLeg": [-2.7, 20, 0],
           "rightShin": [2.7, 11, 0], "leftShin": [-2.7, 11, 0]}
    par = {"body": "root", "head": "body", "plume": "head", "cape": "body", "rightArm": "body", "leftArm": "body",
           "rightFore": "rightArm", "leftFore": "leftArm", "sword": "rightFore", "rightLeg": "root", "leftLeg": "root",
           "rightShin": "rightLeg", "leftShin": "leftLeg"}
    k = Shade(piv, par, rest={"sword": [32, 0, 0]})
    A = lambda *d: P(IG_A, *d)
    B = lambda *d: P(IG_B, *d)
    red_rim = rim_bottom(IG_R)
    # ---- legs: cuisse with a crimson-rimmed tasset over it, pointed knee cop, greave with a ridge, pointed sabaton
    for s_, leg, shin in ((1, "rightLeg", "rightShin"), (-1, "leftLeg", "leftShin")):
        c = s_ * 2.7
        k.box(leg, [c - 2.2, 11.0, -2.3], [4.4, 9.5, 4.6], A(vline(0.5, IG_E, FRONT, 0.1, 0.9)))
        k.box(leg, [c - 2.6, 15.5, -2.8], [5.2, 5.0, 5.6], B(hline(0.45, IG_A), red_rim))                 # tasset
        k.box(shin, [c - 2.0, 2.5, -2.2], [4.0, 8.5, 4.4], A(vline(0.5, IG_E, FRONT, 0.0, 1.0), rim_top(IG_B)))
        k.at(shin, [c, 10.6, -2.5], [3.8, 3.0, 1.4], B(red_rim))                                           # knee cop
        k.at(shin, [c, 10.8, -3.2], [1.4, 1.4, 1.4], A(), rot=[45, 0, 0])                                  # its point
        k.box(shin, [c - 2.3, 0.0, -3.6], [4.6, 2.5, 6.0], B(rim_top(IG_A)))                               # sabaton
        k.at(shin, [c, 0.9, -4.0], [3.0, 1.8, 2.4], B(), rot=[0, 45, 0])                                   # pointed toe
    # ---- torso: belt, abdomen lames, a sculpted breastplate with a keel, gorget
    k.box("body", [-4.9, 19.4, -2.9], [9.8, 2.2, 5.8], P(IG_R2, hline(0.5, IG_R)))                       # crimson belt
    k.at("body", [0, 20.5, -3.0], [2.2, 1.6, 0.6], P(IG_STEEL))                                          # buckle
    k.box("body", [-4.6, 21.5, -2.8], [9.2, 3.2, 5.6], B(hline(0.5, IG_A, SIDES4)))                      # abdomen lames
    k.box("body", [-6.0, 24.5, -3.6], [12.0, 9.0, 7.0], A(vee(IG_B, 0.55, 0.85), vline(0.5, IG_E, FRONT, 0.0, 0.55),
                                                          rim_bottom(IG_R, FRONT + BACK), hline(0.3, IG_B, BACK)))
    k.at("body", [0, 30.2, -3.8], [1.0, 5.4, 0.6], P(IG_E))                                              # keel
    k.box("body", [-3.4, 33.3, -2.8], [6.8, 1.8, 5.6], B())                                              # gorget
    k.box("body", [-4.2, 32.4, -1.6], [8.4, 2.6, 4.4], A(rim_top(IG_E)))                                  # high collar
    # ---- arms: three-lame pointed pauldron, rerebrace, elbow cop with a spike, vambrace, flared cuff, fist
    for s_, arm, fore in ((1, "rightArm", "rightFore"), (-1, "leftArm", "leftFore")):
        cx = s_ * 7.8
        for i, (y, w, d, tilt) in enumerate(((30.6, 6.8, 7.4, 12), (29.2, 6.6, 7.0, 17), (27.9, 6.2, 6.6, 22))):
            k.at(arm, [cx + s_ * (0.3 + i * 0.45), y + 1.5, 0], [w, 3.0 if i == 0 else 2.0, d],
                 A(rim_bottom(IG_B)) if i < 2 else A(red_rim), rot=[0, 0, -s_ * tilt])
        k.at(arm, [cx + s_ * 0.2, 33.6, 0], [1.2, 1.4, 6.0], P(IG_E), rot=[0, 0, -s_ * 14])              # ridge
        k.at(arm, [cx + s_ * 1.0, 34.3, -1.2], [1.2, 1.2, 1.2], P(IG_E), rot=[45, 0, -s_ * 14])          # point
        k.box(arm, [cx - 1.9, 25.0, -1.9], [3.8, 4.5, 3.8], B())                                         # rerebrace
        k.box(fore, [cx - 2.1, 23.6, -2.1], [4.2, 2.6, 4.2], A())                                        # couter
        k.at(fore, [cx, 24.9, 2.3], [1.4, 1.4, 1.4], A(), rot=[45, 0, 0])                                # its spike
        k.box(fore, [cx - 1.8, 19.8, -1.8], [3.6, 4.0, 3.6], A(vline(0.5, IG_E, FRONT)))                # vambrace
        k.box(fore, [cx - 2.3, 18.6, -2.3], [4.6, 2.0, 4.6], B(rim_top(IG_R)))                          # flared cuff
        k.box(fore, [cx - 1.8, 15.6, -2.0], [3.6, 3.2, 4.0], B(hline(0.3, IG_A, ("north", "east", "west")))) # fist
    # ---- the head: a closed great helm, keel down the visor, a slit with two violet eyes, neck guard, crest
    k.box("head", [-3.3, 34.8, -3.5], [6.6, 7.0, 7.0], A(hline(0.45, (12, 8, 16), FRONT, 0.08, 0.92, 2),
                                                          dots(IG_B, [(0.3, 0.7), (0.3, 0.8), (0.7, 0.7), (0.7, 0.8)]),
                                                          hline(0.45, (12, 8, 16), ("east", "west"), 0.0, 0.3, 2)))
    k.at("head", [0, 38.0, -3.7], [0.9, 6.4, 0.6], P(IG_E))                                              # keel
    k.box("head", [-3.5, 39.0, -3.8], [7.0, 1.2, 1.0], B(rim_top(IG_E, FRONT)))                           # brow band
    for s_ in (1, -1):
        k.at("head", [s_ * 3.3, 36.6, -2.2], [1.0, 4.2, 3.6], A(rim_bottom(IG_R, ("east", "west", "north"))), rot=[0, -s_ * 12, 0])  # cheek guards
        k.at("head", [s_ * 3.45, 40.4, 0.2], [0.6, 1.6, 4.4], B())                                      # temple ridges
    k.box("head", [-3.6, 33.8, 0.4], [7.2, 2.4, 3.6], B(red_rim))                                         # neck guard
    k.at("head", [0, 42.0, 0.0], [1.2, 1.2, 6.6], B())                                                    # crest
    k.at("head", [0, 42.4, 2.5], [2.0, 1.6, 2.0], P(IG_R2))                                               # plume socket
    for s_ in (1, -1):
        k.glow("head", [s_ * 1.45, 38.2, -3.62], [1.8, 0.75, 0.3], IG_EYE, IG_CORE)
    # ---- the plume: a crimson horse-hair tail, up out of the crest and streaming down the back
    pts = S.spline([[0, 42.4, 2.2], [0, 43.2, 4.8], [0, 41.4, 7.2], [0, 37.4, 8.4], [0, 32.6, 8.6], [0, 27.6, 7.8]], 2)
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        w = 3.6 - 2.2 * (i / (len(pts) - 1)) ** 1.5
        S.obox(k.m, "plume", S.mul(S.add(a, b), 0.5), [w, S.length(S.sub(b, a)) + 0.8, w * 0.8],
               P(IG_R if i % 2 == 0 else mix(IG_R, IG_R2, 0.4), streaks(IG_R2, 3), streaks(IG_RL, 4, offset=1)), S.sub(b, a))
    # ---- the cape: hangs from under the pauldrons to the ankles, its hem torn into strips of different lengths
    CP = lambda *d: P(IG_R2, streaks(dark(IG_R2, 0.7), 4, ("north", "south")), *d)
    k.box("cape", [-5.6, 27.0, 3.8], [11.2, 6.6, 0.8], CP(rim_top(IG_R)))
    for i, (x0, L) in enumerate(((-5.6, 21.5), (-2.8, 24.5), (0.0, 23.0), (2.8, 25.5))):
        k.box("cape", [x0, 27.0 - L, 3.8], [2.8, L, 0.8], CP(rim_bottom(dark(IG_R2, 0.6), ("north", "south"))))
    for s_ in (1, -1):  # the clasps
        k.at("cape", [s_ * 4.6, 32.0, 3.6], [1.6, 1.6, 0.8], P(IG_STEEL))
    # ---- the sword: leather grip through the fist, steel pommel, a long crossguard, a long blade with a fuller
    sw = "sword"
    k.at(sw, [7.8, 17.2, 0.4], [1.0, 1.0, 5.4], P((40, 20, 26), streaks((70, 30, 36), 2)))
    k.at(sw, [7.8, 17.2, 3.5], [1.6, 1.6, 1.4], P(IG_STEEL))
    k.at(sw, [7.8, 17.2, -2.7], [1.2, 6.2, 1.0], P(IG_STEEL, rim_top(IG_STEEL2)))
    k.at(sw, [7.8, 17.2, -2.7], [1.4, 1.4, 1.4], P(IG_R2))                                               # guard's gem
    blade = P(IG_STEEL, rim_top(IG_STEEL2, ("east", "west", "up")), hline(0.5, (78, 72, 96), ("east", "west")))
    k.at(sw, [7.8, 17.2, -16.6], [0.6, 2.2, 26.8], blade)
    k.at(sw, [7.8, 17.2, -30.4], [0.6, 1.6, 1.6], blade, rot=[45, 0, 0])
    k.pool(15.0)
    return k


def igris():
    return _igris().m


def igris_glow():
    return _igris().g


def _walk_legs(ph, swing=26.0, bend=34.0, arm=18.0, sword_arm=8.0):
    """A knight's stride at phase ph: legs, knees bending as each leg swings through, arms countering."""
    s = math.sin(2 * math.pi * ph)
    br = bend * max(0.0, -math.cos(2 * math.pi * ph)) ** 1.5
    bl = bend * max(0.0, math.cos(2 * math.pi * ph)) ** 1.5
    return {"rightLeg": [-swing * s, 0, 0], "leftLeg": [swing * s, 0, 0], "rightShin": [br, 0, 0], "leftShin": [bl, 0, 0],
            "leftArm": [-arm * s, 0, 0], "rightArm": [sword_arm * s, 0, 0]}


def _cyc(length, fn):
    """Bones of a loop sampled from fn(ph) -> {bone: {channel: vector}}."""
    n = max(2, int(round(length / 0.05)))
    out = {}
    for i in range(n + 1):
        t = f"{round(length * i / n, 3)}"
        for bone, chans in fn(i / n).items():
            for ch, v in chans.items():
                out.setdefault(bone, {}).setdefault(ch, {})[t] = [round(x, 2) for x in v]
    return out


def _igris_anims():
    def idle(ph):
        return {"body": {"rotation": [sinw(ph, 1.2), 0, 0], "position": [0, sinw(ph, 0.25, 2), 0]},
                "head": {"rotation": [sinw(ph, 2, 1, 0.1), sinw(ph, 6, 1, 0.3), 0]},
                "rightArm": {"rotation": [sinw(ph, 2), 0, 2]}, "rightFore": {"rotation": [-12, 0, 0]},
                "leftArm": {"rotation": [-sinw(ph, 2), 0, -3]}, "leftFore": {"rotation": [-10 + sinw(ph, 2), 0, 0]},
                "cape": {"rotation": [5 + sinw(ph, 2, 2), 0, sinw(ph, 1.5)]},
                "plume": {"rotation": [sinw(ph, 4, 1, 0.2), sinw(ph, 4, 1, 0.5), 0]}}

    def walk(ph):
        legs = _walk_legs(ph)
        b = {k_: {"rotation": v} for k_, v in legs.items()}
        b["body"] = {"rotation": [4, 4 * math.sin(2 * math.pi * ph), 0], "position": [0, 0.6 * math.cos(4 * math.pi * ph) - 0.3, 0]}
        b["head"] = {"rotation": [-4, -3 * math.sin(2 * math.pi * ph), 0]}
        b["cape"] = {"rotation": [22 + 5 * math.sin(4 * math.pi * ph), 0, 2 * math.sin(2 * math.pi * ph)]}
        b["plume"] = {"rotation": [10 + 4 * math.sin(4 * math.pi * ph + 1), 0, 0]}
        return b
    R = lambda *k: {"rotation": track(list(k))}
    # combo: a diagonal cut from over the right shoulder, then a rising backhand
    atk1 = anim(0.85, {
        "rightArm": R((0, [0, 0, 0]), (0.14, [-160, -10, 24], "out"), (0.26, [-36, 20, -26], "in"), (0.38, [-28, 22, -30]),
                      (0.52, [-128, -20, 34], "in"), (0.62, [-118, -22, 36]), (0.85, [0, 0, 0])),
        "rightFore": R((0, [0, 0, 0]), (0.14, [-30, 0, 0]), (0.26, [-6, 0, 0], "in"), (0.38, [-20, 0, 0]), (0.52, [-8, 0, 0], "in"), (0.85, [0, 0, 0])),
        "sword": R((0, [0, 0, 0]), (0.14, [10, 0, 0]), (0.26, [-28, 0, 0], "in"), (0.38, [-28, 0, 0]), (0.52, [-34, 0, 0], "in"), (0.85, [0, 0, 0])),
        "leftArm": R((0, [0, 0, 0]), (0.14, [-30, 0, -24]), (0.26, [20, 0, -10]), (0.52, [-20, 0, -30]), (0.85, [0, 0, 0])),
        "body": R((0, [0, 0, 0]), (0.14, [-6, 24, 0], "out"), (0.26, [10, -22, 0], "in"), (0.38, [8, -18, 0]), (0.52, [-4, 20, 0], "in"),
                  (0.62, [-2, 18, 0]), (0.85, [0, 0, 0])),
        "head": R((0, [0, 0, 0]), (0.14, [4, -16, 0]), (0.26, [-6, 16, 0]), (0.52, [2, -14, 0]), (0.85, [0, 0, 0])),
        "rightLeg": R((0, [0, 0, 0]), (0.2, [-22, 0, 4]), (0.6, [-22, 0, 4]), (0.85, [0, 0, 0])),
        "rightShin": R((0, [0, 0, 0]), (0.2, [18, 0, 0]), (0.6, [18, 0, 0]), (0.85, [0, 0, 0])),
        "leftLeg": R((0, [0, 0, 0]), (0.2, [16, 0, -3]), (0.6, [16, 0, -3]), (0.85, [0, 0, 0])),
        "root": {"position": track([(0, [0, 0, 0]), (0.22, [0, -0.8, -3.0], "out"), (0.6, [0, -0.8, -3.0]), (0.85, [0, 0, 0])])},
        "cape": R((0, [0, 0, 0]), (0.26, [22, 0, 6]), (0.52, [16, 0, -6]), (0.85, [0, 0, 0])),
    })
    # heavy: a charging thrust - the sword drawn back level at the hip, then a lunge that drives it straight through
    atk2 = anim(1.15, {
        "rightArm": R((0, [0, 0, 0]), (0.32, [34, 26, 0], "out"), (0.5, [34, 26, 0]), (0.62, [-84, -4, 0], "in"), (0.86, [-84, -4, 0]), (1.15, [0, 0, 0])),
        "rightFore": R((0, [0, 0, 0]), (0.32, [-80, 0, 0], "out"), (0.5, [-80, 0, 0]), (0.62, [-4, 0, 0], "in"), (0.86, [-4, 0, 0]), (1.15, [0, 0, 0])),
        "sword": R((0, [0, 0, 0]), (0.32, [30, 0, 0], "out"), (0.5, [30, 0, 0]), (0.62, [58, 0, 0], "in"), (0.86, [58, 0, 0]), (1.15, [0, 0, 0])),
        "leftArm": R((0, [0, 0, 0]), (0.32, [-60, 0, -10]), (0.5, [-64, 0, -10]), (0.62, [30, 0, -20], "in"), (0.86, [34, 0, -20]), (1.15, [0, 0, 0])),
        "leftFore": R((0, [0, 0, 0]), (0.32, [-40, 0, 0]), (0.62, [-10, 0, 0]), (1.15, [0, 0, 0])),
        "body": R((0, [0, 0, 0]), (0.32, [6, 32, 0], "out"), (0.5, [8, 34, 0]), (0.62, [22, -8, 0], "in"), (0.86, [22, -8, 0]), (1.15, [0, 0, 0])),
        "head": R((0, [0, 0, 0]), (0.32, [-4, -28, 0]), (0.62, [-18, 8, 0], "in"), (0.86, [-18, 8, 0]), (1.15, [0, 0, 0])),
        "rightLeg": R((0, [0, 0, 0]), (0.32, [-14, 0, 0]), (0.62, [-50, 0, 0], "in"), (0.86, [-50, 0, 0]), (1.15, [0, 0, 0])),
        "rightShin": R((0, [0, 0, 0]), (0.32, [26, 0, 0]), (0.62, [50, 0, 0], "in"), (0.86, [50, 0, 0]), (1.15, [0, 0, 0])),
        "leftLeg": R((0, [0, 0, 0]), (0.32, [20, 0, 0]), (0.62, [40, 0, 0], "in"), (0.86, [40, 0, 0]), (1.15, [0, 0, 0])),
        "leftShin": R((0, [0, 0, 0]), (0.32, [16, 0, 0]), (0.62, [6, 0, 0], "in"), (1.15, [0, 0, 0])),
        "root": {"position": track([(0, [0, 0, 0]), (0.32, [0, -1.6, 2.0], "out"), (0.5, [0, -1.8, 2.4]), (0.62, [0, -5.0, -12.0], "in"),
                                    (0.86, [0, -5.0, -12.0]), (1.15, [0, 0, 0])])},
        "cape": R((0, [0, 0, 0]), (0.5, [8, 0, 0]), (0.62, [30, 0, 0], "in"), (0.86, [26, 0, 0]), (1.15, [0, 0, 0])),
        "plume": R((0, [0, 0, 0]), (0.62, [30, 0, 0], "in"), (0.86, [24, 0, 0]), (1.15, [0, 0, 0])),
    })

    # special: a storm of cuts - four slashes from alternating sides, round and round
    def flurry(ph):
        keys = [(0, [-150, -10, 30], 22), (0.25, [-30, 20, -34], -24), (0.5, [-140, 20, -30], -16), (0.75, [-36, -20, 34], 26), (1.0, [-150, -10, 30], 22)]
        for (p0, a0, y0), (p1, a1, y1) in zip(keys, keys[1:]):
            if p0 <= ph <= p1:
                f = (ph - p0) / (p1 - p0)
                f = f * f * (3 - 2 * f)
                arm = [a + (b - a) * f for a, b in zip(a0, a1)]
                yaw = y0 + (y1 - y0) * f
                break
        return {"rightArm": {"rotation": arm}, "rightFore": {"rotation": [-14, 0, 0]}, "sword": {"rotation": [-26, 0, 0]},
                "body": {"rotation": [6, yaw, 0]}, "head": {"rotation": [0, -yaw * 0.6, 0]},
                "leftArm": {"rotation": [-24, 0, -26]}, "leftFore": {"rotation": [-30, 0, 0]},
                "rightLeg": {"rotation": [-24, 0, 6]}, "rightShin": {"rotation": [22, 0, 0]}, "leftLeg": {"rotation": [20, 0, -6]},
                "root": {"position": [0, -1.0, 0]}, "cape": {"rotation": [18 + 6 * math.sin(4 * math.pi * ph), 0, -yaw * 0.3]}}
    return {"idle": anim(None, _cyc(3.0, idle), True), "walk": anim(None, _cyc(1.0, walk), True), "atk1": atk1, "atk2": atk2,
            "special": anim(None, _cyc(0.64, flurry), True),
            "appear": rise(46, 1.0, {"cape": {"rotation": track([(0, [30, 0, 0]), (0.8, [30, 0, 0]), (1.0, [0, 0, 0])])}}),
            "vanish": sink(46, 0.45)}


SHADOW_POSES = {1: "atk1", 2: "atk2", 3: "special"}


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
    "igris": dict(fn=igris, glow_fn=igris_glow, size=1.0, loops=["idle"], anims=_igris_anims(), poses=SHADOW_POSES, walk="walk", label="Igris"),
    "beru": dict(fn=beru, size=1.2, poses={4: "bite", 7: "barrage"}, appear=0.3, label="Beru"),
    "tank": dict(fn=tank, size=1.6, loops=["trot"], poses={3: "leap", 4: "bite"}, appear=0.3, label="Tank"),
    "shadow_soldier": dict(fn=shadow_soldier, size=1.0, poses={1: "swing"}, appear=0.3, label="Shadow Soldier"),
    "wall_titan": dict(fn=wall_titan, size=2.4, appear=0.4, label="Wall Titan"),
}
