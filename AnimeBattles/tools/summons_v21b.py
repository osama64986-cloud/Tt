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

SH_EYE, SH_CORE = (124, 98, 255), (232, 228, 255)    # the shadow army's blue-violet eye glow, white-hot core


def yvisor(col):
    """Igris's visor: a Y-shaped opening - two arms rising from the middle of the face to its upper corners, a slot
    running down from where they meet."""
    def f(face, px, w, h, base):
        if face != "north":
            return
        cx, cy = (w - 1) / 2, h * 0.52
        for i in range(41):
            t = i / 40
            for sx in (-1, 1):
                x, y = cx + sx * t * w * 0.4, cy - t * h * 0.27
                for dy in (0, 1):
                    _put(px, w, h, int(round(x)), int(round(y)) + dy, col)
            for dx in (0, 1) if w % 2 == 0 else (0,):
                _put(px, w, h, int(cx) + dx, int(cy + t * h * 0.36), col)
    return f


# ------------------------------------------------------------------ Igris, the Blood-Red Commander
IG_A, IG_B, IG_E = (58, 14, 22), (28, 8, 14), (112, 34, 44)        # blood-red plate, dark plate / gaps, edge light
IG_T = (16, 10, 14)                                                  # blackened trims
IG_R, IG_R2, IG_RL = (172, 26, 40), (112, 14, 26), (226, 70, 76)     # crimson: plume, cape, trims
IG_EYE, IG_CORE = SH_EYE, SH_CORE
IG_STEEL, IG_STEEL2 = (122, 116, 140), (196, 192, 214)
IG_GOLD, IG_GOLD2 = (150, 112, 52), (204, 166, 92)
IG_BLADE, IG_BLADE_L = (38, 36, 50), (64, 61, 82)                        # his greatsword: dark slate blade, lighter bevel
IG_GRIP, IG_GRIP2 = (86, 82, 116), (50, 48, 70)                          # slate-blue wrapped grip
IG_CAPE, IG_CAPE2, IG_CAPE_L = (30, 28, 38), (18, 16, 24), (48, 44, 58)  # the black tattered cape


def _igris():
    """Igris, the Blood-Red Commander, as Jinwoo's shadow: a tall, slender knight (2.7 blocks) in close-fitting black
    plate with crimson trims - a closed great helm with a keel down the visor and two violet eyes burning in the
    slit, a long crimson horse-hair plume streaming back from its crest, layered pointed pauldrons, a tattered black
    cape from the shoulders to the ankles, and a broad guardless greatsword held in the right fist (the grip runs through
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
    red_rim = rim_bottom(IG_T)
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
    k.box("body", [-4.9, 19.4, -2.9], [9.8, 2.2, 5.8], P(IG_T, hline(0.5, IG_B)))                         # black belt
    k.at("body", [0, 20.5, -3.0], [2.2, 1.6, 0.6], P(IG_STEEL))                                          # buckle
    k.box("body", [-4.6, 21.5, -2.8], [9.2, 3.2, 5.6], B(hline(0.5, IG_A, SIDES4)))                      # abdomen lames
    k.box("body", [-6.0, 24.5, -3.6], [12.0, 9.0, 7.0], A(vee(IG_B, 0.55, 0.85), vline(0.5, IG_E, FRONT, 0.0, 0.55),
                                                          rim_bottom(IG_T, FRONT + BACK), hline(0.3, IG_B, BACK)))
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
        k.box(fore, [cx - 2.3, 18.6, -2.3], [4.6, 2.0, 4.6], B(rim_top(IG_T)))                          # flared cuff
        k.box(fore, [cx - 1.8, 15.6, -2.0], [3.6, 3.2, 4.0], B(hline(0.3, IG_A, ("north", "east", "west")))) # fist
    # ---- the head: a closed great helm with Igris's Y-shaped opening (the eyes burn in its two arms), four horns
    # (two to a side, swept up and back; the upper one on the right broken off), neck guard, crest
    k.box("head", [-3.3, 34.8, -3.5], [6.6, 7.0, 7.0], A(yvisor((10, 6, 12)), dots(IG_B, [(0.25, 0.75), (0.25, 0.85), (0.75, 0.75), (0.75, 0.85)]),
                                                          rim_top(IG_E, FRONT), hline(0.45, (12, 8, 16), ("east", "west"), 0.0, 0.3, 2)))
    for s_ in (1, -1):
        k.at("head", [s_ * 3.3, 36.6, -2.2], [1.0, 4.2, 3.6], A(rim_bottom(IG_T, ("east", "west", "north"))), rot=[0, -s_ * 12, 0])  # cheek guards
        k.at("head", [s_ * 3.45, 40.4, 0.2], [0.6, 1.6, 4.4], B())                                      # temple ridges
        k.glow("head", [s_ * 1.35, 39.05, -3.62], [1.7, 0.7, 0.3], IG_EYE, IG_CORE, rot=[0, 0, -s_ * 30])
    horn = [P(IG_B, vline(0.5, IG_E, ("up",)))]
    for s_ in (1, -1):
        S.curve_tube(k.m, "head", [[s_ * 3.4, 39.8, -1.0], [s_ * 4.8, 40.8, 0.2], [s_ * 5.4, 42.2, 2.4], [s_ * 5.2, 43.2, 5.0]],
                     0.85, 0.25, horn, n=2, knuckles=False)                                             # lower horns
        if s_ > 0:  # the upper right horn: broken off short, a jagged stump
            S.curve_tube(k.m, "head", [[s_ * 2.5, 41.4, -0.8], [s_ * 3.0, 43.0, 0.1], [s_ * 3.2, 43.9, 0.8]], 0.8, 0.6, horn, n=1, knuckles=False)
            k.at("head", [s_ * 3.7, 44.3, 0.9], [0.6, 0.7, 0.6], P(IG_E), rot=[20, 0, 30])
        else:
            S.curve_tube(k.m, "head", [[s_ * 2.5, 41.4, -0.8], [s_ * 3.1, 43.6, 0.4], [s_ * 3.4, 45.2, 2.6], [s_ * 3.1, 46.0, 5.4]],
                         0.8, 0.22, horn, n=2, knuckles=False)                                          # upper horns
    k.box("head", [-3.6, 33.8, 0.4], [7.2, 2.4, 3.6], B(red_rim))                                         # neck guard
    k.at("head", [0, 42.0, 0.0], [1.2, 1.2, 6.6], B())                                                    # crest
    k.at("head", [0, 42.4, 2.5], [2.0, 1.6, 2.0], P(IG_R2))                                               # plume socket
    # ---- the plume: a crimson horse-hair tail, up out of the crest and streaming down the back
    pts = S.spline([[0, 42.4, 2.2], [0, 43.2, 4.8], [0, 41.4, 7.2], [0, 37.4, 8.4], [0, 32.6, 8.6], [0, 27.6, 7.8]], 2)
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        w = 3.6 - 2.2 * (i / (len(pts) - 1)) ** 1.5
        S.obox(k.m, "plume", S.mul(S.add(a, b), 0.5), [w, S.length(S.sub(b, a)) + 0.8, w * 0.8],
               P(IG_R if i % 2 == 0 else mix(IG_R, IG_R2, 0.4), streaks(IG_R2, 3), streaks(IG_RL, 4, offset=1)), S.sub(b, a))
    # ---- the cape (2.6.1): black and tattered, as in the anime (the render of the Blood-Red Commander and every shot of
    # him as Jinwoo's shadow) - only the plume is crimson. Hangs from under the pauldrons to the ankles, its hem torn into
    # strips of different lengths
    CP = lambda *d: P(IG_CAPE, streaks(IG_CAPE2, 4, ("north", "south")), *d)
    k.box("cape", [-5.6, 27.0, 3.8], [11.2, 6.6, 0.8], CP(rim_top(IG_CAPE_L)))
    for i, (x0, L) in enumerate(((-5.6, 18.0), (-2.8, 21.0), (0.0, 19.5), (2.8, 22.0))):   # to the calves
        k.box("cape", [x0, 27.0 - L, 3.8], [2.8, L, 0.8], CP(rim_bottom(IG_CAPE2, ("north", "south"))))
    for s_ in (1, -1):  # the clasps
        k.at("cape", [s_ * 4.6, 32.0, 3.6], [1.6, 1.6, 0.8], P(IG_STEEL))
    # ---- his sword (2.6.1), after the anime's render of Igris the Blood-Red: a broad, straight, guardless greatsword
    # about two-thirds his height - a flat dark slate-black blade with a squared shoulder, a gold band down each edge
    # that runs into a sharp angled point and a gold dagger-shaped inlay down the middle from the hilt; no crossguard,
    # only a gold collar where the slate-blue wrapped grip meets the blade, and a gold pommel with a spike finial.
    # The grip runs through the right fist (sword bone pivot), the blade points along -z.
    sw, cx, cy = "sword", 7.8, 17.2
    k.at(sw, [cx, cy, 0.8], [1.0, 1.0, 6.2], P(IG_GRIP, streaks(IG_GRIP2, 2)))                          # the wrapped grip
    k.at(sw, [cx, cy, -2.6], [1.5, 1.7, 0.9], P(IG_GOLD, rim_top(IG_GOLD2)))                            # gold collar
    k.at(sw, [cx, cy, 4.3], [1.5, 1.5, 1.0], P(IG_GOLD, rim_bottom(IG_GOLD2)))                          # gold pommel
    k.at(sw, [cx, cy, 5.3], [1.0, 1.0, 1.2], P(IG_GOLD2))                                              # its finial
    k.at(sw, [cx, cy, 6.0], [0.7, 0.7, 0.7], P(IG_GOLD2), rot=[45, 0, 0])                              # the spike tip
    Z0, Z1, ZP = -3.1, -26.6, -32.4           # shoulder, where the point starts, the tip
    W0, W1 = 5.6, 4.6                          # blade width at the shoulder and above the point
    core = lambda *d: P(IG_BLADE, hline(0.0, IG_BLADE_L, ("east", "west"), thick=2), *d)
    zm = (Z0 + Z1) / 2
    k.at(sw, [cx, cy, (Z0 + zm) / 2], [0.8, W0 - 0.9, Z0 - zm + 0.2], core(rim_top(IG_BLADE_L, ("north",))))   # upper flat
    k.at(sw, [cx, cy, (zm + Z1) / 2], [0.8, (W0 + W1) / 2 - 0.9, zm - Z1 + 0.2], core())                     # lower flat
    PL = Z1 - ZP
    for f0, f1, wd in ((0.0, 0.36, W1 - 1.5), (0.36, 0.66, W1 - 2.7), (0.66, 0.88, 1.0)):  # the point, stepped in
        z0, z1 = Z1 - f0 * PL, Z1 - f1 * PL
        k.at(sw, [cx, cy, (z0 + z1) / 2], [0.8, wd, z0 - z1 + 0.1], P(IG_BLADE))
    tilt = math.degrees(math.atan2((W0 - W1) / 2, Z0 - Z1))
    L = math.hypot(Z0 - Z1, (W0 - W1) / 2)
    pl = math.hypot(ZP - Z1, W1 / 2)
    pa = math.degrees(math.atan2(W1 / 2, Z1 - ZP))
    for s_ in (1, -1):
        # the gold edge bands: down each side of the blade (tapering in), then in to the point
        k.at(sw, [cx, cy + s_ * (W0 + W1) / 4 - s_ * 0.3, (Z0 + Z1) / 2], [1.0, 0.6, L], P(IG_GOLD, hline(0.5, IG_GOLD2, ("east", "west"))),
             rot=[-s_ * tilt, 0, 0])
        k.at(sw, [cx, cy + s_ * (W1 / 4 - 0.15), (Z1 + ZP) / 2], [1.0, 0.6, pl], P(IG_GOLD, hline(0.5, IG_GOLD2, ("east", "west"))),
             rot=[-s_ * pa, 0, 0])
    k.at(sw, [cx, cy, Z0 - 0.3], [1.0, W0, 0.6], P(IG_BLADE_L))                                         # the squared shoulder
    # the gold inlay: a narrow dagger shape from the collar down the middle of the blade
    k.at(sw, [cx, cy, Z0 - 1.4], [0.95, 1.2, 2.2], P(IG_GOLD, rim_top(IG_GOLD2)))
    k.at(sw, [cx, cy, Z0 - 3.4], [0.95, 0.7, 2.0], P(IG_GOLD))
    k.at(sw, [cx, cy, Z0 - 5.0], [0.95, 0.35, 1.4], P(IG_GOLD))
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
    """Timed to his brain in main.js (PET[CR.igris]): pose 1 and 2 are single cuts landing at 0.25 s (tick 5) and over by
    0.55 s; pose 3 is the cross: the blow lands at 0.3 s as the script carries him straight through the enemy, done by 0.8 s."""
    def idle(ph):
        return {"body": {"rotation": [sinw(ph, 1.2), 0, 0], "position": [0, sinw(ph, 0.25, 2), 0]},
                "head": {"rotation": [sinw(ph, 2, 1, 0.1), sinw(ph, 6, 1, 0.3), 0]},
                "rightArm": {"rotation": [sinw(ph, 2), 0, 6]}, "rightFore": {"rotation": [-14, 0, 0]},
                "sword": {"rotation": [6, 0, -6]},   # the greatsword's point rests near the ground before him, as in the anime
                "leftArm": {"rotation": [-sinw(ph, 2), 0, -3]}, "leftFore": {"rotation": [-10 + sinw(ph, 2), 0, 0]},
                "cape": {"rotation": [5 + sinw(ph, 2, 2), 0, sinw(ph, 1.5)]},
                "plume": {"rotation": [sinw(ph, 4, 1, 0.2), sinw(ph, 4, 1, 0.5), 0]}}

    def walk(ph):
        legs = _walk_legs(ph)
        b = {k_: {"rotation": v} for k_, v in legs.items()}
        b["rightFore"] = {"rotation": [-26, 0, 0]}       # the sword carried point-forward, clear of the ground
        b["sword"] = {"rotation": [-14, 0, 0]}
        b["body"] = {"rotation": [4, 4 * math.sin(2 * math.pi * ph), 0], "position": [0, 0.6 * math.cos(4 * math.pi * ph) - 0.3, 0]}
        b["head"] = {"rotation": [-4, -3 * math.sin(2 * math.pi * ph), 0]}
        b["cape"] = {"rotation": [22 + 5 * math.sin(4 * math.pi * ph), 0, 2 * math.sin(2 * math.pi * ph)]}
        b["plume"] = {"rotation": [10 + 4 * math.sin(4 * math.pi * ph + 1), 0, 0]}
        return b
    R = lambda *k: {"rotation": track(list(k))}
    stance = lambda T, t0, t1: {  # feet planted for the cut: right foot forward, knees bent
        "rightLeg": R((0, [0, 0, 0]), (t0, [-22, 0, 4]), (t1, [-22, 0, 4]), (T, [0, 0, 0])),
        "rightShin": R((0, [0, 0, 0]), (t0, [18, 0, 0]), (t1, [18, 0, 0]), (T, [0, 0, 0])),
        "leftLeg": R((0, [0, 0, 0]), (t0, [16, 0, -3]), (t1, [16, 0, -3]), (T, [0, 0, 0])),
        "leftShin": R((0, [0, 0, 0]), (t0, [10, 0, 0]), (t1, [10, 0, 0]), (T, [0, 0, 0])),
        "root": {"position": track([(0, [0, 0, 0]), (t0, [0, -0.8, -2.5], "out"), (t1, [0, -0.8, -2.5]), (T, [0, 0, 0])])}}
    # pose 1: a diagonal cut from over the right shoulder down across to the left hip
    atk1 = anim(0.55, dict(stance(0.55, 0.2, 0.4), **{
        "rightArm": R((0, [0, 0, 0]), (0.12, [-160, -10, 24], "out"), (0.25, [-40, 22, -24], "in"), (0.4, [-34, 22, -26]), (0.55, [0, 0, 0])),
        "rightFore": R((0, [0, 0, 0]), (0.12, [-30, 0, 0]), (0.25, [-8, 0, 0], "in"), (0.4, [-14, 0, 0]), (0.55, [0, 0, 0])),
        "sword": R((0, [0, 0, 0]), (0.12, [10, 0, 0]), (0.25, [-28, 0, 0], "in"), (0.4, [-28, 0, 0]), (0.55, [0, 0, 0])),
        "leftArm": R((0, [0, 0, 0]), (0.12, [-30, 0, -24]), (0.25, [20, 0, -14]), (0.55, [0, 0, 0])),
        "body": R((0, [0, 0, 0]), (0.12, [-6, 24, 0], "out"), (0.25, [10, -22, 0], "in"), (0.4, [8, -18, 0]), (0.55, [0, 0, 0])),
        "head": R((0, [0, 0, 0]), (0.12, [4, -16, 0]), (0.25, [-6, 16, 0]), (0.55, [0, 0, 0])),
        "cape": R((0, [0, 0, 0]), (0.25, [22, 0, 6]), (0.55, [0, 0, 0])),
        "plume": R((0, [0, 0, 0]), (0.25, [14, 0, -8]), (0.55, [0, 0, 0])),
    }))
    # pose 2: the rising backhand - the blade drawn low across to the left, then swept up and out to the right
    atk2 = anim(0.55, dict(stance(0.55, 0.2, 0.4), **{
        "rightArm": R((0, [0, 0, 0]), (0.12, [-58, 28, -34], "out"), (0.25, [-150, -18, 30], "in"), (0.4, [-140, -20, 32]), (0.55, [0, 0, 0])),
        "rightFore": R((0, [0, 0, 0]), (0.12, [-36, 0, 0]), (0.25, [-6, 0, 0], "in"), (0.4, [-10, 0, 0]), (0.55, [0, 0, 0])),
        "sword": R((0, [0, 0, 0]), (0.12, [36, 0, 0]), (0.25, [-36, 0, 0], "in"), (0.4, [-30, 0, 0]), (0.55, [0, 0, 0])),
        "leftArm": R((0, [0, 0, 0]), (0.12, [10, 0, -20]), (0.25, [-36, 0, -30]), (0.55, [0, 0, 0])),
        "body": R((0, [0, 0, 0]), (0.12, [8, -26, 0], "out"), (0.25, [-8, 22, 0], "in"), (0.4, [-6, 18, 0]), (0.55, [0, 0, 0])),
        "head": R((0, [0, 0, 0]), (0.12, [2, 18, 0]), (0.25, [-8, -14, 0]), (0.55, [0, 0, 0])),
        "cape": R((0, [0, 0, 0]), (0.25, [18, 0, -6]), (0.55, [0, 0, 0])),
        "plume": R((0, [0, 0, 0]), (0.25, [16, 0, 8]), (0.55, [0, 0, 0])),
    }))
    # pose 3: the cross - crouched, sword drawn back low at his right; a lunge that sweeps it level across through the
    # enemy (the script carries him through), held in the follow-through on the far side, then he rises
    special = anim(0.8, {
        "root": {"position": track([(0, [0, 0, 0]), (0.18, [0, -2.4, 2.0], "out"), (0.3, [0, -4.2, -10.0], "in"), (0.55, [0, -3.8, -10.0]),
                                    (0.8, [0, 0, 0])])},
        "body": R((0, [0, 0, 0]), (0.18, [14, 34, 0], "out"), (0.3, [22, -30, 0], "in"), (0.55, [20, -28, 0]), (0.8, [0, 0, 0])),
        "head": R((0, [0, 0, 0]), (0.18, [-10, -28, 0]), (0.3, [-18, 24, 0]), (0.55, [-16, 22, 0]), (0.8, [0, 0, 0])),
        "rightArm": R((0, [0, 0, 0]), (0.18, [-40, 64, 24], "out"), (0.3, [-84, -58, 0], "in"), (0.55, [-80, -56, 0]), (0.8, [0, 0, 0])),
        "rightFore": R((0, [0, 0, 0]), (0.18, [-20, 0, 0]), (0.3, [-4, 0, 0], "in"), (0.55, [-6, 0, 0]), (0.8, [0, 0, 0])),
        "sword": R((0, [0, 0, 0]), (0.18, [20, 0, 0]), (0.3, [56, 0, 0], "in"), (0.55, [56, 0, 0]), (0.8, [0, 0, 0])),
        "leftArm": R((0, [0, 0, 0]), (0.18, [-50, 0, -14]), (0.3, [30, 0, -36], "in"), (0.55, [30, 0, -36]), (0.8, [0, 0, 0])),
        "leftFore": R((0, [0, 0, 0]), (0.18, [-30, 0, 0]), (0.3, [-10, 0, 0]), (0.8, [0, 0, 0])),
        "rightLeg": R((0, [0, 0, 0]), (0.18, [-16, 0, 0]), (0.3, [-56, 0, 0], "in"), (0.55, [-54, 0, 0]), (0.8, [0, 0, 0])),
        "rightShin": R((0, [0, 0, 0]), (0.18, [30, 0, 0]), (0.3, [56, 0, 0], "in"), (0.55, [54, 0, 0]), (0.8, [0, 0, 0])),
        "leftLeg": R((0, [0, 0, 0]), (0.18, [18, 0, 0]), (0.3, [40, 0, 0], "in"), (0.55, [38, 0, 0]), (0.8, [0, 0, 0])),
        "leftShin": R((0, [0, 0, 0]), (0.18, [20, 0, 0]), (0.3, [10, 0, 0], "in"), (0.8, [0, 0, 0])),
        "cape": R((0, [0, 0, 0]), (0.18, [8, 0, 0]), (0.3, [46, 0, 10], "in"), (0.55, [40, 0, 8]), (0.8, [0, 0, 0])),
        "plume": R((0, [0, 0, 0]), (0.3, [36, 0, 0], "in"), (0.55, [30, 0, 0]), (0.8, [0, 0, 0])),
    })
    return {"idle": anim(None, _cyc(3.0, idle), True), "walk": anim(None, _cyc(1.0, walk), True), "atk1": atk1, "atk2": atk2,
            "special": special,
            "appear": rise(46, APPEAR, {"cape": {"rotation": track([(0, [30, 0, 0]), (APPEAR - 0.2, [30, 0, 0]), (APPEAR, [0, 0, 0])])}}),
            "vanish": sink(46, 0.45)}


APPEAR = 0.7   # seconds to climb out of the shadow (main.js holds a shadow's first move until it is up: PET_RISE)
SHADOW_POSES = {1: "atk1", 2: "atk2", 3: "special"}
# their animations and controllers go in files of their own (RP/animations/jinwoo_shadows.animation.json and
# RP/animation_controllers/jinwoo_shadows.animation_controllers.json), not in the big ab.animation.json
OWN_FILE = ("igris", "beru", "tank", "shadow_soldier")


# ------------------------------------------------------------------ Beru, the Ant King's shadow
BE_C, BE_C2, BE_E = (40, 32, 56), (22, 18, 32), (98, 82, 136)        # carapace, deep joints, chitin edge light
BE_CL, BE_W, BE_WV = (172, 156, 210), (58, 42, 92), (120, 92, 190)    # claws, wing membrane, wing veins
BE_WL = (176, 156, 240)                                              # the wings' glowing rim
BE_EYE, BE_CORE = SH_EYE, SH_CORE


def wing_paint(vein, rim):
    """A see-through insect wing: a rim and branching veins, the membrane between them clear but for a sparse
    violet haze (cut out by the alpha-tested material)."""
    def p(face, img):
        w, h = img.size
        px = img.load()
        flat_side = face in ("north", "south")
        for y in range(h):
            for x in range(w):
                c = None
                if not flat_side or x in (0, w - 1) or y in (0, h - 1):
                    c = rim
                elif x == w // 2 or (y > h * 0.3 and abs(x - w // 2) == int((y - h * 0.3) * 0.18) + 0) or y % max(3, h // 5) == 0 and x % 2 == 0:
                    c = vein
                elif (x + 2 * y) % 5 == 0:
                    c = BE_W
                px[x, y] = (c + (255,)) if c else (0, 0, 0, 0)
    return p


def _limb(k, bone, a, b, w, d, paint, spin=0.0):
    """A straight limb segment from a to b (w across, d deep)."""
    S.obox(k.m, bone, S.mul(S.add(a, b), 0.5), [w, S.length(S.sub(b, a)) + 0.6, d], paint, S.sub(b, a), spin)


def _beru():
    """Beru, the shadow of the Ant King: a muscular humanoid ant a head taller than a man (2.4 blocks) in black chitin
    with the shadows' violet glow - an ant's head with two burning compound eyes, two antennae swept back and a pair of
    hooked mandibles that open and snap; a broad armoured thorax pinched to an ant's waist; thick arms ending in three
    long pale claws; digitigrade legs; four see-through veined wings folded down its back; a short ant's abdomen
    behind the waist with two small pincers reaching out of it. Faces -z."""
    piv = {"root": [0, 0, 0], "pool": [0, 0, 0], "body": [0, 21, 0], "head": [0, 33.4, -2.6], "rightMand": [1.4, 31.6, -6.4],
           "leftMand": [-1.4, 31.6, -6.4], "rightArm": [6.6, 30.4, -0.6], "leftArm": [-6.6, 30.4, -0.6], "rightFore": [7.6, 23.2, -1.0],
           "leftFore": [-7.6, 23.2, -1.0], "rightWing": [1.6, 30.0, 3.0], "leftWing": [-1.6, 30.0, 3.0], "rightLeg": [2.6, 19, 0],
           "leftLeg": [-2.6, 19, 0], "rightShin": [2.8, 11.5, -2.2], "leftShin": [-2.8, 11.5, -2.2], "tail": [0, 17.5, 2.6], "tail2": [0, 12.6, 10.2]}
    par = {"body": "root", "head": "body", "rightMand": "head", "leftMand": "head", "rightArm": "body", "leftArm": "body",
           "rightFore": "rightArm", "leftFore": "leftArm", "rightWing": "body", "leftWing": "body", "rightLeg": "root", "leftLeg": "root",
           "rightShin": "rightLeg", "leftShin": "leftLeg", "tail": "root", "tail2": "tail"}
    k = Shade(piv, par, rest={"body": [16, 0, 0], "head": [-14, 0, 0]})
    C = lambda *d: P(BE_C, *d)
    D = lambda *d: P(BE_C2, *d)
    edge = rim_top(BE_E, ("north", "east", "west"))
    # ---- digitigrade legs: thigh forward-down, shin back-down, a long foot, two toe claws and a knee spike
    for s_, leg, shin in ((1, "rightLeg", "rightShin"), (-1, "leftLeg", "leftShin")):
        c = s_ * 2.8
        _limb(k, leg, [c, 19.5, 0], [c, 11.5, -2.2], 3.8, 4.0, C(vline(0.5, BE_E, FRONT, 0.1, 0.8)))
        k.at(leg, [c + s_ * 1.2, 17.0, -0.4], [1.6, 4.0, 3.6], D(edge))                                   # hip plate
        _limb(k, shin, [c, 11.5, -2.2], [c, 4.2, 1.8], 2.8, 3.0, C(edge))
        k.at(shin, [c, 11.8, -3.4], [1.4, 1.4, 1.4], P(BE_E), rot=[45, 0, 0])                             # knee spike
        _limb(k, shin, [c, 4.2, 1.8], [c, 0.8, -0.6], 2.2, 2.2, D())
        for dx in (-0.6, 0.6):
            _limb(k, shin, [c + dx, 0.6, -0.4], [c + dx * 1.4, 0.3, -3.6], 0.8, 0.6, P(BE_CL))
    # ---- body: pelvis, a pinched waist of rings, a broad armoured thorax, shoulder carapace
    k.box("body", [-3.4, 16.6, -2.4], [6.8, 4.0, 5.0], C(hline(0.5, BE_C2), edge))
    k.box("body", [-2.4, 20.4, -1.8], [4.8, 3.8, 3.6], D(hline(0.33, BE_E, SIDES4), hline(0.66, BE_E, SIDES4)))   # waist rings
    k.box("body", [-5.8, 24.0, -3.4], [11.6, 8.0, 6.8], C(vee(BE_C2, 0.45, 0.8), vline(0.5, BE_C2, FRONT, 0.0, 0.6),
                                                       hline(0.86, BE_C2, FRONT), edge, hline(0.4, BE_E, BACK)))
    k.box("body", [-3.0, 31.6, -2.6], [6.0, 1.8, 4.6], D())                                            # neck
    k.at("body", [0, 29.6, 3.0], [3.4, 6.0, 1.6], P(BE_C2, hline(0.5, BE_E, BACK)))                     # spine ridge
    for s_ in (1, -1):
        k.at("body", [s_ * 2.8, 27.6, -3.7], [4.6, 4.6, 1.0], C(rim_bottom(BE_C2, FRONT)), rot=[0, -s_ * 10, 0])   # pectoral plates
        k.at("body", [s_ * 1.6, 22.6, -2.0], [2.2, 1.2, 0.6], P(BE_E))                                    # abdominal ridges
    # ---- head: an ant's head - broad skull, swept crest, snout plate, burning compound eyes, antennae
    k.box("head", [-2.9, 32.0, -6.2], [5.8, 4.4, 5.6], C(edge, hline(0.7, BE_C2, FRONT, 0.25, 0.75)))
    k.at("head", [0, 31.4, -6.8], [3.6, 2.2, 1.6], D(rim_top(BE_E, FRONT)))                           # snout plate
    k.at("head", [0, 36.6, -3.0], [3.0, 1.2, 4.4], C(edge), rot=[-14, 0, 0])                         # crest
    for s_ in (1, -1):
        k.at("head", [s_ * 2.9, 34.2, -5.0], [0.9, 2.2, 2.8], D(), rot=[0, -s_ * 14, 0])            # eye sockets
        k.glow("head", [s_ * 2.3, 34.3, -6.05], [1.9, 1.5, 0.5], BE_EYE, BE_CORE, rot=[0, s_ * 24, 0])
        S.curve_tube(k.m, "head", [[s_ * 1.2, 36.2, -5.2], [s_ * 2.6, 38.8, -4.0], [s_ * 3.6, 40.0, -0.4], [s_ * 4.0, 39.0, 2.6]],
                     0.45, 0.2, [P(BE_E)], n=2, knuckles=False)                                          # antennae
        mand = "rightMand" if s_ > 0 else "leftMand"
        _limb(k, mand, [s_ * 1.5, 31.5, -6.4], [s_ * 2.5, 31.0, -8.6], 1.4, 1.2, C(edge))
        _limb(k, mand, [s_ * 2.5, 31.0, -8.6], [s_ * 1.4, 30.8, -10.4], 1.1, 1.0, P(BE_CL))
        _limb(k, mand, [s_ * 1.4, 30.8, -10.4], [s_ * 0.4, 30.8, -10.6], 0.8, 0.8, P(BE_CL))
    k.glow("head", [0, 30.9, -6.6], [2.2, 0.4, 0.4], (120, 70, 220))                                   # the glow in its maw
    # ---- arms: carapace shoulder, long upper arm, a forearm with a blade ridge, a hand of three long claws
    for s_, arm, fore in ((1, "rightArm", "rightFore"), (-1, "leftArm", "leftFore")):
        k.at(arm, [s_ * 7.0, 30.6, -0.6], [5.2, 3.2, 5.6], C(edge, rim_bottom(BE_C2)), rot=[0, 0, -s_ * 18])   # shoulder shell
        k.at(arm, [s_ * 8.6, 31.8, 0.8], [1.2, 2.6, 1.2], P(BE_E), rot=[-30, 0, -s_ * 30])                  # its spike
        _limb(k, arm, [s_ * 6.8, 29.4, -0.6], [s_ * 7.6, 23.2, -1.0], 3.8, 3.8, D(vline(0.5, BE_C, FRONT)))
        k.at(arm, [s_ * 7.3, 26.6, -1.6], [3.0, 4.2, 1.6], C(edge, rim_bottom(BE_C2)))                     # biceps plate
        _limb(k, fore, [s_ * 7.6, 23.2, -1.0], [s_ * 8.0, 15.0, -2.2], 3.6, 3.6, C(edge))
        k.at(fore, [s_ * 7.7, 20.6, -1.8], [3.9, 3.4, 3.4], C(edge, rim_bottom(BE_C2)), rot=[-8, 0, 0])   # forearm bulge
        _limb(k, fore, [s_ * 8.7, 22.0, -0.4], [s_ * 9.2, 15.6, -1.4], 0.8, 1.6, P(BE_E))                   # blade ridge
        k.at(fore, [s_ * 8.0, 14.0, -2.4], [3.0, 2.6, 3.2], D())                                          # hand
        for c in (-0.85, 0.0, 0.85):
            S.blade(k.m, fore, [s_ * 8.0 + c, 13.2, -3.2], [c * 0.3, -0.8, -1], 6.6, 1.1, 0.7, P(BE_CL, rim_top(BE_CORE)), width_dir=[1, 0, 0])
    # ---- wings: two pairs of long see-through insect wings (veins and rim only), folded down along the back
    for s_, wing in ((1, "rightWing"), (-1, "leftWing")):
        for i, (d, L, w) in enumerate((([s_ * 0.3, -0.88, 0.5], 15.0, 5.6), ([s_ * 0.62, -0.8, 0.3], 12.0, 4.6))):
            base = [s_ * 1.8, 30.4 - i * 1.4, 3.6 + i * 0.3]
            dn = S.norm(d)
            S.obox(k.m, wing, S.add(base, S.mul(dn, L / 2)), [w, L, 0.3], wing_paint(BE_WV, BE_WL), dn, 0, [1, 0, 0])
            S.obox(k.m, wing, S.add(base, S.mul(dn, L + 0.9)), [w * 0.55, 2.0, 0.3], wing_paint(BE_WV, BE_WL), dn, 0, [1, 0, 0])
    # ---- the abdomen: a petiole node behind the waist, then a short ringed gaster; two small pincers reach out of its tip
    k.at("tail", [0, 17.0, 3.6], [2.6, 2.4, 2.4], D(edge))                                                   # petiole
    S.obox(k.m, "tail", [0, 15.2, 6.6], [5.6, 6.4, 4.8], C(hline(0.3, BE_E, SIDES4), hline(0.62, BE_E, SIDES4), edge), [0, -0.55, 1])
    S.obox(k.m, "tail", [0, 13.4, 9.0], [4.2, 3.0, 3.6], D(hline(0.5, BE_E, SIDES4)), [0, -0.55, 1])
    for s_ in (1, -1):
        _limb(k, "tail2", [s_ * 0.8, 12.6, 10.2], [s_ * 2.0, 11.8, 12.2], 0.9, 0.9, P(BE_C2))
        _limb(k, "tail2", [s_ * 2.0, 11.8, 12.2], [s_ * 1.0, 11.4, 13.6], 0.7, 0.7, P(BE_CL))
    k.pool(13.0)
    return k


def beru():
    return _beru().m


def beru_glow():
    return _beru().g


def _beru_anims():
    def idle(ph):
        snap = max(0.0, math.sin(2 * math.pi * ph * 3)) ** 8   # the mandibles snap now and then
        return {"body": {"rotation": [sinw(ph, 2), sinw(ph, 2, 1, 0.3), 0], "position": [0, sinw(ph, 0.35, 2), 0]},
                "head": {"rotation": [sinw(ph, 4, 2, 0.1), sinw(ph, 14, 1, 0.4), sinw(ph, 4, 1)]},
                "rightMand": {"rotation": [0, 14 * snap, 0]}, "leftMand": {"rotation": [0, -14 * snap, 0]},
                "rightArm": {"rotation": [-18 + sinw(ph, 4), 0, 8]}, "rightFore": {"rotation": [-34 + sinw(ph, 4, 1, 0.2), 0, 0]},
                "leftArm": {"rotation": [-14 - sinw(ph, 4), 0, -8]}, "leftFore": {"rotation": [-38 - sinw(ph, 4, 1, 0.2), 0, 0]},
                "rightWing": {"rotation": [0, sinw(ph, 5, 4), 0]}, "leftWing": {"rotation": [0, -sinw(ph, 5, 4), 0]},
                "tail": {"rotation": [sinw(ph, 4), sinw(ph, 8, 1, 0.2), 0]}, "tail2": {"rotation": [sinw(ph, 8, 1, 0.1), sinw(ph, 12, 1, 0.4), 0]},
                "rightLeg": {"rotation": [-8, 0, 0]}, "leftLeg": {"rotation": [-8, 0, 0]},
                "rightShin": {"rotation": [8, 0, 0]}, "leftShin": {"rotation": [8, 0, 0]}, "root": {"position": [0, -0.4, 0]}}

    def walk(ph):
        s, c = math.sin(2 * math.pi * ph), math.cos(2 * math.pi * ph)
        return {"rightLeg": {"rotation": [-24 * s, 0, 0]}, "leftLeg": {"rotation": [24 * s, 0, 0]},
                "rightShin": {"rotation": [26 * max(0.0, -c) ** 1.5, 0, 0]}, "leftShin": {"rotation": [26 * max(0.0, c) ** 1.5, 0, 0]},
                "rightArm": {"rotation": [20 * s, 0, 0]}, "leftArm": {"rotation": [-20 * s, 0, 0]},
                "body": {"rotation": [6, 6 * s, 0], "position": [0, 0.7 * math.cos(4 * math.pi * ph) - 0.3, 0]},
                "head": {"rotation": [-4, -4 * s, 0]}, "tail": {"rotation": [6, -10 * s, 0]}, "tail2": {"rotation": [0, -14 * s, 0]},
                "rightWing": {"rotation": [0, 0, 4 * s]}, "leftWing": {"rotation": [0, 0, 4 * s]}}
    R = lambda *k: {"rotation": track(list(k))}
    # Timed to his brain (PET[CR.beru]): pose 1 and 2 land at 0.25 s and are over by 0.5-0.55 s; pose 3 is a storm of
    # five blows every 3 ticks (petBarrage), the frenzy loop below.
    lunge = lambda T: {
        "root": {"position": track([(0, [0, 0, 0]), (0.25, [0, -1.0, -4.0], "out"), (T - 0.15, [0, -1.0, -4.0]), (T, [0, 0, 0])])},
        "rightLeg": R((0, [0, 0, 0]), (0.25, [-22, 0, 0]), (T - 0.15, [-22, 0, 0]), (T, [0, 0, 0])),
        "rightShin": R((0, [0, 0, 0]), (0.25, [20, 0, 0]), (T - 0.15, [20, 0, 0]), (T, [0, 0, 0])),
        "leftLeg": R((0, [0, 0, 0]), (0.25, [20, 0, 0]), (T - 0.15, [20, 0, 0]), (T, [0, 0, 0]))}
    # pose 1: the right claws rake down and across
    atk1 = anim(0.5, dict(lunge(0.5), **{
        "rightArm": R((0, [0, 0, 0]), (0.12, [-135, 12, 34], "out"), (0.25, [-70, 36, -16], "in"), (0.35, [-62, 32, -14]), (0.5, [0, 0, 0])),
        "rightFore": R((0, [0, 0, 0]), (0.12, [-50, 0, 0]), (0.25, [0, 0, 0], "in"), (0.5, [0, 0, 0])),
        "leftArm": R((0, [0, 0, 0]), (0.12, [-30, 0, -20]), (0.25, [10, 0, -10]), (0.5, [0, 0, 0])),
        "body": R((0, [0, 0, 0]), (0.12, [-4, 22, 0], "out"), (0.25, [10, -22, 0], "in"), (0.35, [8, -18, 0]), (0.5, [0, 0, 0])),
        "head": R((0, [0, 0, 0]), (0.12, [-4, -10, 0]), (0.25, [-6, 14, 0]), (0.5, [0, 0, 0])),
        "rightMand": R((0, [0, 0, 0]), (0.15, [0, 22, 0]), (0.25, [0, -4, 0]), (0.5, [0, 0, 0])),
        "leftMand": R((0, [0, 0, 0]), (0.15, [0, -22, 0]), (0.25, [0, 4, 0]), (0.5, [0, 0, 0])),
    }))
    # pose 2: the left claws rake across and the head darts in, mandibles snapping shut
    atk2 = anim(0.55, dict(lunge(0.55), **{
        "leftArm": R((0, [0, 0, 0]), (0.12, [-135, -12, -34], "out"), (0.25, [-70, -36, 16], "in"), (0.38, [-62, -32, 14]), (0.55, [0, 0, 0])),
        "leftFore": R((0, [0, 0, 0]), (0.12, [-50, 0, 0]), (0.25, [0, 0, 0], "in"), (0.55, [0, 0, 0])),
        "rightArm": R((0, [0, 0, 0]), (0.12, [-30, 0, 20]), (0.25, [10, 0, 10]), (0.55, [0, 0, 0])),
        "body": R((0, [0, 0, 0]), (0.12, [-4, -22, 0], "out"), (0.25, [14, 20, 0], "in"), (0.38, [12, 16, 0]), (0.55, [0, 0, 0])),
        "head": R((0, [0, 0, 0]), (0.12, [-16, 8, 0]), (0.25, [18, -12, 0], "in"), (0.38, [14, -10, 0]), (0.55, [0, 0, 0])),
        "rightMand": R((0, [0, 0, 0]), (0.15, [0, 28, 0]), (0.25, [0, -6, 0], "in"), (0.55, [0, 0, 0])),
        "leftMand": R((0, [0, 0, 0]), (0.15, [0, -28, 0]), (0.25, [0, 6, 0], "in"), (0.55, [0, 0, 0])),
        "rightWing": R((0, [0, 0, 0]), (0.2, [0, -16, 12]), (0.55, [0, 0, 0])),
        "leftWing": R((0, [0, 0, 0]), (0.2, [0, 16, -12]), (0.55, [0, 0, 0])),
    }))

    # special: frenzy - both claws tearing in turn, faster and faster, wings buzzing, mandibles snapping
    def frenzy(ph):
        s, c = math.sin(2 * math.pi * ph), math.cos(2 * math.pi * ph)
        return {"rightArm": {"rotation": [-88 - 46 * s, 14 * c, 26]}, "leftArm": {"rotation": [-88 + 46 * s, 14 * c, -26]},
                "rightFore": {"rotation": [-30 - 20 * c, 0, 0]}, "leftFore": {"rotation": [-30 + 20 * c, 0, 0]},
                "body": {"rotation": [14, 16 * s, 3 * c], "position": [0, -0.6, 0]}, "head": {"rotation": [-10, -10 * s, 0]},
                "rightMand": {"rotation": [0, 12 + 12 * math.sin(4 * math.pi * ph), 0]}, "leftMand": {"rotation": [0, -12 - 12 * math.sin(4 * math.pi * ph), 0]},
                "rightWing": {"rotation": [0, -20 + 16 * math.sin(8 * math.pi * ph), 18 * math.sin(8 * math.pi * ph)]},
                "leftWing": {"rotation": [0, 20 - 16 * math.sin(8 * math.pi * ph), -18 * math.sin(8 * math.pi * ph)]},
                "rightLeg": {"rotation": [-22, 0, 6]}, "leftLeg": {"rotation": [16, 0, -6]}, "rightShin": {"rotation": [24, 0, 0]},
                "tail": {"rotation": [-8, 14 * c, 0]}, "root": {"position": [0, -1.2, 0]}}
    return {"idle": anim(None, _cyc(2.4, idle), True), "walk": anim(None, _cyc(0.8, walk), True), "atk1": atk1, "atk2": atk2,
            "special": anim(None, _cyc(0.4, frenzy), True), "appear": rise(42, APPEAR), "vanish": sink(42, 0.45)}


# ------------------------------------------------------------------ Tank, the ice bear's shadow
TK_F, TK_F2, TK_S = (30, 28, 42), (16, 14, 24), (74, 68, 108)        # black fur, deep shade, blue-violet sheen
TK_M, TK_CL = (44, 40, 60), (196, 188, 230)                           # muzzle, claws and fangs
TK_SC = (92, 84, 128)                                                 # its scars, paler than the fur
TK_P, TK_PE = (40, 38, 56), (96, 90, 128)                             # the pauldrons: blackened plate, edge light
TK_EYE, TK_CORE = SH_EYE, SH_CORE


def _tank():
    """Tank, the shadow of the Ice Bear chieftain: a colossal black bear the size of a tank (2.6 blocks at the hump, 4
    long) - a towering shoulder hump with a thin strip of violet shadow-flame running from its brow down its back,
    armoured pauldrons on its shoulders, thick forelegs on broad paws with pale claws, a heavy head with a bear's
    muzzle, small round ears, two violet eyes burning under a heavy brow, three claw scars across the left eye and a
    great X-shaped scar on its chest; a jaw of white fangs that gapes when it roars. Faces -z."""
    piv = {"root": [0, 0, 0], "pool": [0, 0, 0], "body": [0, 20, 10], "head": [0, 27, -17], "jaw": [0, 23.0, -23.5],
           "rightArm": [6.4, 22, -11], "leftArm": [-6.4, 22, -11], "rightLeg": [6.2, 20, 10], "leftLeg": [-6.2, 20, 10]}
    par = {"body": "root", "head": "body", "jaw": "head", "rightArm": "body", "leftArm": "body", "rightLeg": "root", "leftLeg": "root"}
    k = Shade(piv, par)
    fur = lambda base=TK_F, *d: P(base, streaks(TK_F2, 7, SIDES4, 0.45, 1.0, 3), streaks(TK_S, 7, SIDES4, 0.0, 0.22, 0), *d)
    top = rim_top(TK_S, SIDES4, 1)
    # ---- the body: shoulder mass with a hump, barrel, heavy hindquarters, a stub of a tail
    k.box("body", [-8.0, 13.0, -17.0], [16.0, 17.5, 13.0], fur(TK_F, top))
    k.box("body", [-6.5, 28.5, -15.0], [13.0, 5.0, 10.0], fur(TK_F, top))                              # the hump
    k.box("body", [-7.0, 12.5, -5.0], [14.0, 14.5, 10.0], fur(TK_F, top))
    k.box("body", [-7.5, 11.5, 4.0], [15.0, 15.0, 11.5], fur(TK_F, top))
    k.at("body", [0, 23.0, 16.0], [3.0, 3.0, 2.0], fur(TK_F2))                                       # tail
    k.box("body", [-6.0, 11.0, -14.0], [12.0, 2.5, 24.0], P(TK_F2))                                    # belly shadow
    for s_ in (1, -1):  # ruffs of fur at the shoulders
        k.at("body", [s_ * 7.6, 24.0, -11.0], [2.0, 9.0, 9.0], fur(TK_F, top), rot=[0, 0, s_ * 8])
    # ---- forelegs: thick, a ruff at the elbow, broad paws with four pale claws
    for s_, arm in ((1, "rightArm"), (-1, "leftArm")):
        cx = s_ * 6.6
        k.box(arm, [cx - 3.4, 8.0, -14.6], [6.8, 14.5, 7.2], fur(TK_F, top))
        k.box(arm, [cx - 3.0, 2.0, -14.2], [6.0, 6.5, 6.4], fur(TK_F2))
        k.box(arm, [cx - 3.4, 0.0, -16.6], [6.8, 2.6, 8.6], P(TK_F2, rim_top(TK_F)))                   # paw
        for i in range(4):
            x = cx - 2.4 + i * 1.6
            S.blade(k.m, arm, [x, 1.2, -16.4], [0, -0.35, -1], 2.4, 0.8, 0.7, P(TK_CL))
    # ---- hind legs: heavy thighs, paws
    for s_, leg in ((1, "rightLeg"), (-1, "leftLeg")):
        cx = s_ * 6.4
        k.box(leg, [cx - 3.6, 7.5, 5.0], [7.2, 14.0, 9.6], fur(TK_F, top))
        k.box(leg, [cx - 3.0, 2.0, 8.0], [6.0, 6.0, 6.0], fur(TK_F2))
        k.box(leg, [cx - 3.2, 0.0, 5.8], [6.4, 2.6, 8.4], P(TK_F2, rim_top(TK_F)))
        for i in range(3):
            S.blade(k.m, leg, [cx - 1.8 + i * 1.8, 1.2, 5.9], [0, -0.35, -1], 1.8, 0.8, 0.7, P(TK_CL))
    # ---- head: broad skull, heavy brow, short muzzle, black nose, round ears, burning eyes
    k.box("head", [-5.0, 22.0, -27.0], [10.0, 9.0, 10.0], fur(TK_F, top))
    k.box("head", [-5.4, 28.2, -27.4], [10.8, 1.6, 2.2], P(TK_F2, rim_top(TK_S)))                      # brow
    k.box("head", [-3.4, 22.4, -32.6], [6.8, 5.0, 5.8], P(TK_M, rim_top(TK_S), hline(0.75, TK_F2, FRONT, 0.3, 0.7), vline(0.5, TK_F2, FRONT, 0.3, 0.75)))  # muzzle
    k.box("head", [-1.7, 25.4, -33.2], [3.4, 2.0, 1.2], P((8, 6, 12), rim_top(TK_S)))                                  # nose
    for s_ in (1, -1):
        k.box("head", [s_ * 4.3 - 1.4, 30.4, -21.6], [2.8, 2.8, 1.8], fur(TK_F, top))                   # ears
        k.box("head", [s_ * 4.3 - 0.8, 30.8, -21.9], [1.6, 1.6, 0.4], P(TK_F2))
        k.box("head", [s_ * 5.0 - 0.6, 22.4, -24.0], [1.2, 6.0, 6.0], fur(TK_F))                        # cheek ruff
        k.glow("head", [s_ * 2.7, 27.4, -27.15], [2.4, 1.1, 0.4], TK_EYE, TK_CORE)
    # ---- the jaw: lower jaw with fangs, a violet glow in the throat
    k.box("jaw", [-3.0, 20.2, -32.0], [6.0, 2.2, 7.6], P(TK_M, rim_bottom(TK_F2)))
    for s_ in (1, -1):
        S.blade(k.m, "jaw", [s_ * 2.1, 22.2, -31.4], [0, 1, 0], 1.6, 0.8, 0.6, P(TK_CL))
        S.blade(k.m, "head", [s_ * 2.1, 22.6, -32.2], [0, -1, 0], 1.8, 0.8, 0.6, P(TK_CL))
    k.glow("jaw", [0, 22.4, -26.0], [3.6, 0.3, 4.0], (110, 70, 210))
    # ---- the old wounds: three claw scars raked across the left eye, a great X across the chest
    for i in range(3):
        k.at("head", [-2.7 + (i - 1) * 1.1, 27.6, -27.25], [0.5, 5.2, 0.4], P(TK_SC), rot=[0, 0, -22])
    for s_ in (1, -1):
        k.at("body", [0, 19.6, -17.25], [0.8, 11.0, 0.4], P(TK_SC), rot=[0, 0, s_ * 38])
    # ---- the pauldrons strapped over its shoulders
    for s_, arm in ((1, "rightArm"), (-1, "leftArm")):
        k.at(arm, [s_ * 7.4, 25.0, -11.0], [8.0, 2.6, 9.6], P(TK_P, rim_top(TK_PE), rim_bottom(TK_F2)), rot=[0, 0, -s_ * 16])
        k.at(arm, [s_ * 8.6, 22.8, -11.0], [6.6, 2.2, 8.8], P(TK_P, rim_bottom(TK_PE)), rot=[0, 0, -s_ * 24])
        k.at(arm, [s_ * 7.2, 26.6, -11.0], [1.2, 1.4, 7.0], P(TK_PE), rot=[0, 0, -s_ * 16])            # its ridge
    # ---- the strip of violet shadow-flame from the brow over the hump and down the back (drawn unlit)
    flames = [("head", 0, 31.0, -24.5, 2.2), ("head", 0, 31.0, -21.5, 2.8), ("head", 0, 31.0, -18.5, 2.4),
              ("body", 0, 33.5, -14.0, 3.0), ("body", 0, 33.5, -10.5, 3.6), ("body", 0, 33.5, -7.0, 3.0),
              ("body", 0, 27.0, -3.0, 2.6), ("body", 0, 26.5, 1.0, 2.8), ("body", 0, 26.5, 5.0, 2.4), ("body", 0, 26.5, 9.0, 2.0),
              ("body", 0, 26.0, 13.0, 1.4)]
    for i, (bone, x, y, z, hgt) in enumerate(flames):
        k.glow(bone, [x, y + hgt / 2, z], [1.4, hgt, 2.6], VIO, VIO_L, rot=[-24, 0, 0])
        k.glow(bone, [x, y + hgt * 0.95, z + 0.9], [0.8, hgt * 0.5, 1.2], VIO_L, rot=[-30, 0, 0])
    k.pool(22.0)
    return k


def tank():
    return _tank().m


def tank_glow():
    return _tank().g


def _tank_anims():
    def idle(ph):
        return {"body": {"rotation": [sinw(ph, 1.0), 0, sinw(ph, 0.8, 1, 0.25)], "position": [0, sinw(ph, 0.4, 2), 0]},
                "head": {"rotation": [sinw(ph, 3, 1, 0.1), sinw(ph, 10, 1, 0.35), sinw(ph, 3, 1)]},
                "jaw": {"rotation": [3 + sinw(ph, 3, 2), 0, 0]}}

    def walk(ph):
        s = math.sin(2 * math.pi * ph)
        return {"rightArm": {"rotation": [-24 * s, 0, 0]}, "leftLeg": {"rotation": [-20 * s, 0, 0]},
                "leftArm": {"rotation": [24 * s, 0, 0]}, "rightLeg": {"rotation": [20 * s, 0, 0]},
                "body": {"rotation": [0, 3 * s, 2 * s], "position": [0, 0.8 * math.cos(4 * math.pi * ph) - 0.4, 0]},
                "head": {"rotation": [3 * math.cos(4 * math.pi * ph), -4 * s, 0]}}
    R = lambda *k: {"rotation": track(list(k))}
    # Timed to his brain (PET[CR.tank]): pose 1 lands at 0.35 s (over by 0.7 s), pose 2 at 0.3 s (over by 0.6 s), pose 3
    # (petSlam) shakes the ground at 0.5 s and is over by 1.0 s.
    # pose 1: a paw swipe - it rises on its haunches a little and rakes the right paw across, swung out wide of its head
    atk1 = anim(0.7, {
        "body": R((0, [0, 0, 0]), (0.2, [-14, 10, 0], "out"), (0.35, [6, -14, 0], "in"), (0.5, [4, -10, 0]), (0.7, [0, 0, 0])),
        "rightArm": R((0, [0, 0, 0]), (0.2, [-70, 0, 42], "out"), (0.35, [-18, 22, -4], "in"), (0.5, [-14, 18, -2]), (0.7, [0, 0, 0])),
        "leftArm": R((0, [0, 0, 0]), (0.2, [-16, 0, 0]), (0.35, [4, 0, 0]), (0.7, [0, 0, 0])),
        "head": R((0, [0, 0, 0]), (0.2, [10, -16, 0]), (0.35, [-6, 16, 0]), (0.7, [0, 0, 0])),
        "jaw": R((0, [0, 0, 0]), (0.25, [26, 0, 0]), (0.45, [8, 0, 0]), (0.7, [0, 0, 0])),
        "root": {"position": track([(0, [0, 0, 0]), (0.35, [0, 0, -3.0], "out"), (0.5, [0, 0, -3.0]), (0.7, [0, 0, 0])])},
    })
    # pose 2: a lunging bite - the head drives forward, jaws wide, and snaps shut
    atk2 = anim(0.6, {
        "body": R((0, [0, 0, 0]), (0.15, [-6, 0, 0], "out"), (0.3, [10, 0, 0], "in"), (0.42, [8, 0, 0]), (0.6, [0, 0, 0])),
        "head": R((0, [0, 0, 0]), (0.15, [-22, 0, 0], "out"), (0.3, [16, 0, 0], "in"), (0.42, [12, 0, 0]), (0.6, [0, 0, 0])),
        "jaw": R((0, [0, 0, 0]), (0.15, [40, 0, 0], "out"), (0.3, [2, 0, 0], "in"), (0.6, [4, 0, 0])),
        "rightArm": R((0, [0, 0, 0]), (0.15, [-14, 0, 0]), (0.3, [-24, 0, 0]), (0.6, [0, 0, 0])),
        "leftArm": R((0, [0, 0, 0]), (0.15, [10, 0, 0]), (0.3, [-20, 0, 0]), (0.6, [0, 0, 0])),
        "root": {"position": track([(0, [0, 0, 0]), (0.15, [0, 0, 1.5], "out"), (0.3, [0, -0.6, -5.0], "in"), (0.42, [0, -0.6, -5.0]), (0.6, [0, 0, 0])])},
    })
    # pose 3: it rears up on its hind legs, towering, crashes down on both forepaws (the ground shakes) and roars
    special = anim(1.0, {
        "body": R((0, [0, 0, 0]), (0.3, [-46, 0, 0], "out"), (0.38, [-48, 0, 0]), (0.5, [8, 0, 0], "in"), (0.62, [6, 0, 0]), (1.0, [0, 0, 0])),
        "root": {"position": track([(0, [0, 0, 0]), (0.3, [0, 1.5, 2.0], "out"), (0.38, [0, 2.0, 2.0]), (0.5, [0, -2.0, -8.0], "in"),
                                    (0.62, [0, -1.5, -8.0]), (1.0, [0, 0, 0])])},
        "rightArm": R((0, [0, 0, 0]), (0.3, [-10, 0, 20], "out"), (0.38, [-20, 0, 24]), (0.5, [-30, 0, 6], "in"), (0.62, [-24, 0, 6]), (1.0, [0, 0, 0])),
        "leftArm": R((0, [0, 0, 0]), (0.3, [-10, 0, -20], "out"), (0.38, [-20, 0, -24]), (0.5, [-30, 0, -6], "in"), (0.62, [-24, 0, -6]), (1.0, [0, 0, 0])),
        "rightLeg": R((0, [0, 0, 0]), (0.3, [-20, 0, 0]), (0.5, [6, 0, 0]), (1.0, [0, 0, 0])),
        "leftLeg": R((0, [0, 0, 0]), (0.3, [-20, 0, 0]), (0.5, [6, 0, 0]), (1.0, [0, 0, 0])),
        "head": {"rotation": track([(0, [0, 0, 0]), (0.3, [30, 0, 0]), (0.38, [30, 0, 0]), (0.5, [-10, 0, 0], "in"), (0.62, [-30, 0, 0], "out"),
                                    (0.7, [-28, 6, 4]), (0.78, [-30, -6, -4]), (0.86, [-28, 5, 3]), (1.0, [0, 0, 0])])},
        "jaw": R((0, [0, 0, 0]), (0.3, [34, 0, 0]), (0.5, [10, 0, 0]), (0.62, [42, 0, 0], "out"), (0.88, [40, 0, 0]), (1.0, [0, 0, 0])),
    })
    return {"idle": anim(None, _cyc(3.2, idle), True), "walk": anim(None, _cyc(1.2, walk), True), "atk1": atk1, "atk2": atk2,
            "special": special, "appear": rise(36, APPEAR), "vanish": sink(36, 0.45)}


# ------------------------------------------------------------------ the shadow soldiers (infantry)
SO_A, SO_B, SO_E = (36, 32, 50), (18, 16, 26), (84, 78, 116)          # black plate, gaps, steel edge light
SO_STEEL, SO_STEEL2, SO_WOOD = (118, 114, 140), (190, 188, 212), (46, 34, 40)
SMOKE, SMOKE2 = (20, 12, 36), (66, 46, 128)
WPN = {0: ("wpnSword", "wpnShield"), 1: ("wpnSpear",), 2: ("wpnAxe",)}   # variable.wpn: which arms this soldier carries


def _soldier():
    """A soldier of the shadow army (2.2 blocks): black plate - a rounded sallet helm with a crest and a dark visor
    with two blue-violet eyes, a plain breastplate with a centre ridge, spaulders, a mail skirt, greaves - and wisps of
    shadow smoke curling round its feet. It carries one of three sets of arms (chosen when it appears, variable.wpn):
    sword and kite shield, a long spear, or a bearded war axe. Faces -z."""
    piv = {"root": [0, 0, 0], "pool": [0, 0, 0], "body": [0, 18, 0], "head": [0, 29.4, 0], "rightArm": [6.4, 27, 0], "leftArm": [-6.4, 27, 0],
           "rightFore": [6.6, 21.6, 0], "leftFore": [-6.6, 21.6, 0], "wpnSword": [6.6, 14.6, 0], "wpnSpear": [6.6, 14.6, 0],
           "wpnAxe": [6.6, 14.6, 0], "wpnShield": [-8.2, 17.0, 0], "rightLeg": [2.4, 17, 0], "leftLeg": [-2.4, 17, 0],
           "rightShin": [2.4, 9.4, 0], "leftShin": [-2.4, 9.4, 0], "smoke0": [3.6, 0, -2.6], "smoke1": [-3.8, 0, -1.6],
           "smoke2": [3.2, 0, 3.0], "smoke3": [-3.0, 0, 3.4]}
    par = {"body": "root", "head": "body", "rightArm": "body", "leftArm": "body", "rightFore": "rightArm", "leftFore": "leftArm",
           "wpnSword": "rightFore", "wpnSpear": "rightFore", "wpnAxe": "rightFore", "wpnShield": "leftFore", "rightLeg": "root",
           "leftLeg": "root", "rightShin": "rightLeg", "leftShin": "leftLeg", "smoke0": "root", "smoke1": "root", "smoke2": "root", "smoke3": "root"}
    k = Shade(piv, par, rest={"wpnSword": [32, 0, 0], "wpnAxe": [24, 0, 0]})
    A = lambda *d: P(SO_A, *d)
    B = lambda *d: P(SO_B, *d)
    # ---- legs
    for s_, leg, shin in ((1, "rightLeg", "rightShin"), (-1, "leftLeg", "leftShin")):
        c = s_ * 2.4
        k.box(leg, [c - 2.0, 9.4, -2.1], [4.0, 8.6, 4.2], B(vline(0.5, SO_A, FRONT)))
        k.box(shin, [c - 1.9, 2.2, -2.0], [3.8, 7.6, 4.0], A(vline(0.5, SO_E, FRONT), rim_top(SO_E, FRONT)))
        k.at(shin, [c, 9.2, -2.3], [3.4, 2.6, 1.2], A(rim_bottom(SO_B)))                                   # knee cop
        k.box(shin, [c - 2.1, 0.0, -3.2], [4.2, 2.2, 5.4], B(rim_top(SO_A)))                              # sabaton
    # ---- torso: mail skirt, belt, breastplate, spaulders' anchor
    k.box("body", [-4.6, 12.4, -2.7], [9.2, 5.4, 5.4], B(hline(0.3, SO_A, SIDES4), hline(0.6, SO_A, SIDES4), hline(0.9, SO_A, SIDES4)))  # mail skirt
    k.box("body", [-4.6, 17.4, -2.8], [9.2, 1.8, 5.6], P((26, 20, 26), hline(0.5, SO_B)))                # belt
    k.at("body", [0, 18.3, -2.95], [1.8, 1.4, 0.4], P(SO_STEEL))                                          # buckle
    k.box("body", [-5.2, 19.0, -3.2], [10.4, 9.0, 6.4], A(vline(0.5, SO_E, FRONT, 0.0, 0.8), vee(SO_B, 0.5, 0.75),
                                                          rim_bottom(SO_B, FRONT + BACK), hline(0.35, SO_B, BACK)))
    k.box("body", [-3.0, 27.8, -2.5], [6.0, 1.8, 5.0], B())                                               # gorget
    # ---- arms: spaulder, upper arm, couter, vambrace, gauntlet
    for s_, arm, fore in ((1, "rightArm", "rightFore"), (-1, "leftArm", "leftFore")):
        cx = s_ * 6.6
        k.at(arm, [cx + s_ * 0.4, 27.2, 0], [5.6, 3.0, 6.2], A(rim_bottom(SO_B), rim_top(SO_E)), rot=[0, 0, -s_ * 14])
        k.at(arm, [cx + s_ * 0.9, 25.2, 0], [5.0, 2.0, 5.6], B(), rot=[0, 0, -s_ * 20])
        k.box(arm, [cx - 1.7, 21.4, -1.7], [3.4, 4.6, 3.4], B())
        k.box(fore, [cx - 1.9, 20.2, -1.9], [3.8, 2.4, 3.8], A())
        k.box(fore, [cx - 1.7, 16.8, -1.7], [3.4, 3.6, 3.4], A(vline(0.5, SO_E, FRONT)))
        k.box(fore, [cx - 1.7, 13.2, -1.9], [3.4, 3.0, 3.8], B(rim_top(SO_A)))                           # gauntlet
    # ---- head: a rounded sallet with a crest, a dark visor and two blue-violet eyes
    k.box("head", [-3.2, 29.6, -3.3], [6.4, 6.4, 6.6], A(hline(0.45, (8, 6, 12), FRONT, 0.1, 0.9, 2), vline(0.5, SO_E, FRONT, 0.62, 1.0)))
    k.box("head", [-3.5, 34.4, -3.6], [7.0, 1.6, 7.2], A(rim_top(SO_E)))                                 # the dome's brim
    k.box("head", [-3.4, 29.0, 0.6], [6.8, 2.0, 3.2], B())                                                # neck guard
    k.at("head", [0, 36.4, 0.2], [1.0, 1.6, 6.4], B(rim_top(SO_E)))                                       # crest
    for s_ in (1, -1):
        k.glow("head", [s_ * 1.35, 32.4, -3.42], [1.7, 0.7, 0.3], SH_EYE, SH_CORE)
    # ---- arms 0: a straight sword (grip through the fist) and a kite shield on the left forearm
    sw = "wpnSword"
    k.at(sw, [6.6, 14.6, 0.4], [0.9, 0.9, 4.6], P(SO_WOOD))
    k.at(sw, [6.6, 14.6, 3.0], [1.4, 1.4, 1.2], P(SO_STEEL))
    k.at(sw, [6.6, 14.6, -2.4], [1.0, 5.0, 0.9], P(SO_STEEL, rim_top(SO_STEEL2)))
    blade = P(SO_STEEL, rim_top(SO_STEEL2, ("east", "west", "up")), hline(0.5, (74, 70, 92), ("east", "west")))
    k.at(sw, [6.6, 14.6, -11.6], [0.6, 1.9, 17.6], blade)
    k.at(sw, [6.6, 14.6, -20.6], [0.6, 1.3, 1.3], blade, rot=[45, 0, 0])
    sh = "wpnShield"
    k.box(sh, [-9.0, 12.0, -4.6], [0.9, 10.0, 9.2], P(SO_A, border(SO_E, ("west", "east")), vline(0.5, SO_E, ("west",)), hline(0.4, SO_E, ("west",))))
    k.at(sh, [-9.0, 11.2, 0.0], [0.9, 2.2, 6.0], P(SO_A, rim_bottom(SO_E, ("west", "east"))))           # the kite's point
    k.at(sh, [-9.0, 9.6, 0.0], [0.9, 1.6, 2.8], P(SO_A))
    k.glow(sh, [-9.5, 17.6, 0.0], [0.2, 1.4, 1.4], SH_EYE, SH_CORE)                                    # the boss: a shadow rune
    k.at(sh, [-8.3, 17.0, 0.0], [0.6, 1.2, 5.0], P(SO_WOOD))                                              # strap to the forearm
    # ---- arms 1: a long spear, the shaft through the fist, the head forward
    sp = "wpnSpear"
    k.at(sp, [6.6, 14.6, -4.0], [0.9, 0.9, 32.0], P(SO_WOOD, streaks((60, 46, 52), 3, ("east", "west", "up", "down"))))
    k.at(sp, [6.6, 14.6, -21.4], [1.4, 1.4, 1.4], P(SO_STEEL))                                            # socket
    k.at(sp, [6.6, 14.6, -24.6], [0.5, 2.6, 5.4], P(SO_STEEL, rim_top(SO_STEEL2, ("east", "west", "up"))))
    k.at(sp, [6.6, 14.6, -27.6], [0.5, 1.6, 1.6], P(SO_STEEL), rot=[45, 0, 0])
    k.at(sp, [6.6, 14.6, 12.2], [1.2, 1.2, 1.2], P(SO_STEEL))                                             # butt cap
    # ---- arms 2: a bearded war axe
    ax = "wpnAxe"
    k.at(ax, [6.6, 14.6, -5.0], [1.0, 1.0, 17.0], P(SO_WOOD))
    k.at(ax, [6.6, 14.6, 3.6], [1.3, 1.3, 1.0], P(SO_STEEL))
    k.at(ax, [6.6, 15.6, -12.0], [0.7, 4.2, 3.4], P(SO_STEEL, rim_top(SO_STEEL2, ("east", "west", "up"))))   # the blade above the haft
    k.at(ax, [6.6, 18.2, -11.4], [0.7, 1.6, 4.4], P(SO_STEEL2), rot=[-20, 0, 0])                          # the bearded edge
    k.at(ax, [6.6, 13.0, -12.4], [0.7, 1.6, 2.6], P(SO_STEEL))
    k.at(ax, [6.6, 14.6, -12.0], [1.3, 1.3, 2.0], P(SO_B))                                               # the eye round the haft
    # ---- the wisps of shadow smoke round its feet
    for i in range(4):
        b = f"smoke{i}"
        x, _, z = piv[b]
        for j, (dy, w) in enumerate(((0.8, 3.4), (2.4, 2.6), (4.0, 1.8), (5.4, 1.0))):
            k.at(b, [x + (0.4 if j % 2 else -0.3), dy, z], [w, 1.6, w], P(SMOKE if j % 2 == 0 else SMOKE2), rot=[0, 25 * j + 20 * i, 0])
    k.pool(11.0)
    return k


def shadow_soldier():
    return _soldier().m


def shadow_soldier_glow():
    return _soldier().g


def _soldier_anims():
    def idle(ph):
        return {"body": {"rotation": [sinw(ph, 1.2), 0, 0], "position": [0, sinw(ph, 0.25, 2), 0]},
                "head": {"rotation": [sinw(ph, 2, 1, 0.1), sinw(ph, 7, 1, 0.3), 0]},
                "rightArm": {"rotation": [sinw(ph, 2), 0, 2]}, "rightFore": {"rotation": [-12, 0, 0]},
                "leftArm": {"rotation": [-8 - sinw(ph, 2), 0, -4]}, "leftFore": {"rotation": [-34, 0, 0]}}

    def walk(ph):
        b = {k_: {"rotation": v} for k_, v in _walk_legs(ph, 24, 30, 10, 8).items()}
        b["body"] = {"rotation": [3, 4 * math.sin(2 * math.pi * ph), 0], "position": [0, 0.5 * math.cos(4 * math.pi * ph) - 0.25, 0]}
        b["head"] = {"rotation": [-3, -3 * math.sin(2 * math.pi * ph), 0]}
        return b

    def smoke(ph):  # each wisp curls up and thins out, then a new one wells up (four out of step)
        out = {}
        for i in range(4):
            f = (ph + i / 4) % 1.0
            out[f"smoke{i}"] = {"position": [0, 3.0 * f, 0], "rotation": [0, 160 * f, 0],
                                "scale": [max(0.05, 1.0 - 0.8 * f) * min(1.0, f * 6 + 0.15)] * 3}
        return out

    def arms(ph):  # only the arms this soldier carries are drawn
        return {}
    R = lambda *k: {"rotation": track(list(k))}
    # Timed to its brain (PET[CR.shadowSoldier]): pose 1 lands at 0.3 s (over by 0.6 s), pose 2 at 0.25 s (over by
    # 0.55 s), pose 3 is petPounce - a leap in an arc onto the enemy, the blow at 0.35 s, over by 0.7 s.
    # pose 1: a cut from the shoulder (or a sweeping blow of the spear / axe)
    atk1 = anim(0.6, {
        "rightArm": R((0, [0, 0, 0]), (0.15, [-150, -10, 22], "out"), (0.3, [-30, 20, -24], "in"), (0.4, [-24, 20, -26]), (0.6, [0, 0, 0])),
        "rightFore": R((0, [0, 0, 0]), (0.15, [-30, 0, 0]), (0.3, [-6, 0, 0], "in"), (0.6, [0, 0, 0])),
        "wpnSword": R((0, [0, 0, 0]), (0.15, [10, 0, 0]), (0.3, [-26, 0, 0], "in"), (0.6, [0, 0, 0])),
        "wpnAxe": R((0, [0, 0, 0]), (0.15, [10, 0, 0]), (0.3, [-20, 0, 0], "in"), (0.6, [0, 0, 0])),
        "leftArm": R((0, [0, 0, 0]), (0.15, [-30, 0, -10]), (0.3, [-10, 0, -6]), (0.6, [0, 0, 0])),
        "body": R((0, [0, 0, 0]), (0.15, [-6, 22, 0], "out"), (0.3, [10, -20, 0], "in"), (0.4, [8, -16, 0]), (0.6, [0, 0, 0])),
        "rightLeg": R((0, [0, 0, 0]), (0.22, [-20, 0, 3]), (0.46, [-20, 0, 3]), (0.6, [0, 0, 0])),
        "rightShin": R((0, [0, 0, 0]), (0.22, [16, 0, 0]), (0.46, [16, 0, 0]), (0.6, [0, 0, 0])),
        "leftLeg": R((0, [0, 0, 0]), (0.22, [14, 0, -3]), (0.46, [14, 0, -3]), (0.6, [0, 0, 0])),
        "root": {"position": track([(0, [0, 0, 0]), (0.27, [0, -0.6, -2.5], "out"), (0.46, [0, -0.6, -2.5]), (0.6, [0, 0, 0])])},
    })
    # pose 2: a lunging thrust, weapon levelled (the spear's natural blow; the sword and axe drive in point / spike first)
    atk2 = anim(0.55, {
        "rightArm": R((0, [0, 0, 0]), (0.14, [30, 20, 0], "out"), (0.19, [30, 20, 0]), (0.25, [-84, -4, 0], "in"), (0.38, [-84, -4, 0]), (0.55, [0, 0, 0])),
        "rightFore": R((0, [0, 0, 0]), (0.14, [-76, 0, 0], "out"), (0.19, [-76, 0, 0]), (0.25, [-4, 0, 0], "in"), (0.38, [-4, 0, 0]), (0.55, [0, 0, 0])),
        "wpnSword": R((0, [0, 0, 0]), (0.14, [30, 0, 0]), (0.25, [58, 0, 0], "in"), (0.38, [58, 0, 0]), (0.55, [0, 0, 0])),
        "wpnSpear": R((0, [0, 0, 0]), (0.14, [46, 0, 0]), (0.25, [88, 0, 0], "in"), (0.38, [88, 0, 0]), (0.55, [0, 0, 0])),
        "wpnAxe": R((0, [0, 0, 0]), (0.14, [30, 0, 0]), (0.25, [60, 0, 0], "in"), (0.38, [60, 0, 0]), (0.55, [0, 0, 0])),
        "leftArm": R((0, [0, 0, 0]), (0.14, [-50, 0, -6]), (0.25, [-60, 10, -10], "in"), (0.55, [0, 0, 0])),
        "body": R((0, [0, 0, 0]), (0.14, [6, 28, 0], "out"), (0.19, [8, 30, 0]), (0.25, [20, -6, 0], "in"), (0.38, [20, -6, 0]), (0.55, [0, 0, 0])),
        "head": R((0, [0, 0, 0]), (0.14, [-4, -24, 0]), (0.25, [-16, 6, 0], "in"), (0.55, [0, 0, 0])),
        "rightLeg": R((0, [0, 0, 0]), (0.14, [-12, 0, 0]), (0.25, [-46, 0, 0], "in"), (0.38, [-46, 0, 0]), (0.55, [0, 0, 0])),
        "rightShin": R((0, [0, 0, 0]), (0.14, [22, 0, 0]), (0.25, [44, 0, 0], "in"), (0.38, [44, 0, 0]), (0.55, [0, 0, 0])),
        "leftLeg": R((0, [0, 0, 0]), (0.14, [18, 0, 0]), (0.25, [36, 0, 0], "in"), (0.38, [36, 0, 0]), (0.55, [0, 0, 0])),
        "root": {"position": track([(0, [0, 0, 0]), (0.14, [0, -1.4, 1.8], "out"), (0.19, [0, -1.6, 2.0]), (0.25, [0, -4.2, -10.0], "in"),
                                    (0.38, [0, -4.2, -10.0]), (0.55, [0, 0, 0])])},
    })

    # pose 3: the leap - weapon raised high overhead and knees tucked as it flies in, a chop straight down as it lands
    special = anim(0.7, {
        "rightArm": R((0, [0, 0, 0]), (0.1, [-170, 0, 10], "out"), (0.28, [-176, 0, 10]), (0.35, [-40, 0, 0], "in"), (0.5, [-36, 0, 0]), (0.7, [0, 0, 0])),
        "rightFore": R((0, [0, 0, 0]), (0.1, [-30, 0, 0]), (0.28, [-34, 0, 0]), (0.35, [-4, 0, 0], "in"), (0.7, [0, 0, 0])),
        "wpnSword": R((0, [0, 0, 0]), (0.1, [20, 0, 0]), (0.35, [-30, 0, 0], "in"), (0.5, [-30, 0, 0]), (0.7, [0, 0, 0])),
        "wpnAxe": R((0, [0, 0, 0]), (0.1, [20, 0, 0]), (0.35, [-24, 0, 0], "in"), (0.5, [-24, 0, 0]), (0.7, [0, 0, 0])),
        "wpnSpear": R((0, [0, 0, 0]), (0.1, [-40, 0, 0]), (0.35, [34, 0, 0], "in"), (0.5, [34, 0, 0]), (0.7, [0, 0, 0])),
        "leftArm": R((0, [0, 0, 0]), (0.1, [-60, 0, -12]), (0.35, [-30, 0, -10]), (0.7, [0, 0, 0])),
        "leftFore": R((0, [0, 0, 0]), (0.1, [-30, 0, 0]), (0.35, [-10, 0, 0]), (0.7, [0, 0, 0])),
        "body": R((0, [0, 0, 0]), (0.1, [-14, 0, 0], "out"), (0.28, [-16, 0, 0]), (0.35, [24, 0, 0], "in"), (0.5, [20, 0, 0]), (0.7, [0, 0, 0])),
        "head": R((0, [0, 0, 0]), (0.1, [-10, 0, 0]), (0.35, [-14, 0, 0]), (0.7, [0, 0, 0])),
        "rightLeg": R((0, [0, 0, 0]), (0.1, [-50, 0, 0], "out"), (0.28, [-46, 0, 0]), (0.35, [-30, 0, 0], "in"), (0.5, [-30, 0, 0]), (0.7, [0, 0, 0])),
        "rightShin": R((0, [0, 0, 0]), (0.1, [70, 0, 0], "out"), (0.28, [64, 0, 0]), (0.35, [34, 0, 0], "in"), (0.5, [34, 0, 0]), (0.7, [0, 0, 0])),
        "leftLeg": R((0, [0, 0, 0]), (0.1, [-30, 0, 0], "out"), (0.28, [-26, 0, 0]), (0.35, [24, 0, 0], "in"), (0.5, [22, 0, 0]), (0.7, [0, 0, 0])),
        "leftShin": R((0, [0, 0, 0]), (0.1, [60, 0, 0], "out"), (0.28, [56, 0, 0]), (0.35, [26, 0, 0], "in"), (0.5, [24, 0, 0]), (0.7, [0, 0, 0])),
        "root": {"position": track([(0, [0, 0, 0]), (0.28, [0, 0, 0]), (0.35, [0, -2.6, -2.0], "in"), (0.5, [0, -2.4, -2.0]), (0.7, [0, 0, 0])])},
    })
    show = {b_: {"scale": f"variable.wpn == {v} ? 1.0 : 0.0"} for v, bs in WPN.items() for b_ in bs}
    return {"idle": anim(None, _cyc(3.0, idle), True), "walk": anim(None, _cyc(1.0, walk), True), "atk1": atk1, "atk2": atk2,
            "special": special, "smoke": anim(None, _cyc(1.6, smoke), True), "arms": {"loop": True, "bones": show},
            "appear": rise(38, APPEAR), "vanish": sink(38, 0.45)}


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
    "beru": dict(fn=beru, glow_fn=beru_glow, size=1.0, loops=["idle"], anims=_beru_anims(), poses=SHADOW_POSES, walk="walk", label="Beru"),
    "tank": dict(fn=tank, glow_fn=tank_glow, size=1.2, loops=["idle"], anims=_tank_anims(), poses=SHADOW_POSES, walk="walk", label="Tank"),
    "shadow_soldier": dict(fn=shadow_soldier, glow_fn=shadow_soldier_glow, size=0.9, loops=["idle", "smoke", "arms"], anims=_soldier_anims(),
                           pre=["variable.wpn = variable.wpn ?? math.random_integer(0, 2);"], poses=SHADOW_POSES, walk="walk",
                           label="Shadow Soldier"),
    "wall_titan": dict(fn=wall_titan, size=2.4, appear=0.4, label="Wall Titan"),
}
