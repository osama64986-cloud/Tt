"""Rika Orimoto, the Queen of Curses, as Yuta Okkotsu's companion (main.js PET[CR.rika]) and her partial manifestation
(one giant arm that strikes from behind him: CR.rikaArm). Creatures of their own (constructs.CREATURES), built like
Jinwoo's shadows (shadow_kit.Shade: a lit body and an unlit glow model on the same bones). Face -z.

After the anime (JJK 0 / Culling Game): a hunched giant (~5 blocks) of pale grey-white skin with its ribs showing,
no legs - the waist trails off into a long black smoky tail that floats over the ground; very long thin arms with
long clawed fingers; a massive head hidden under a hood of thick white tendrils of hair, out of which a huge vertical
mouth of jagged teeth grins; a row of small glowing eyes above it; the ring (Yuta's promise) on her left ring finger.

Animations and controllers go in files of their own (RP/animations/yuta_rika.animation.json,
RP/animation_controllers/yuta_rika.animation_controllers.json): idle (floating, breathing), walk (gliding, leaning in,
the tail whipping), atk1 (right claw raking down), atk2 (left claw backhand), special (the roar: head thrown back, jaw
wide, arms flung out), appear (she pours up out of a black pool) and vanish."""
import math

import sculpt as S
from models import _put
from shadow_kit import (Shade, P, hline, vline, rim_bottom, streaks, FRONT, SIDES4, track, anim, sinw)

SK, SK2, SK3 = (226, 228, 234), (176, 178, 190), (96, 96, 110)       # pale skin, its shade, deep lines
HAIR, HAIR2 = (236, 236, 240), (150, 150, 162)                       # the white tendrils, their dark streaks
TAIL, TAIL2 = (22, 18, 26), (58, 52, 66)                             # the black smoky lower body
MOUTH, TOOTH = (40, 8, 16), (244, 240, 228)
EYE, EYE_C = (200, 40, 70), (255, 210, 220)
RING = (230, 236, 250)


def ribs(col):
    def f(face, px, w, h, base):
        if face == "north":
            for fy in (0.25, 0.4, 0.55, 0.7):
                for x in range(w):
                    if abs(x - (w - 1) / 2) > w * 0.1:
                        _put(px, w, h, x, int(h * (fy + 0.04 * abs(x - (w - 1) / 2) / max(1, w / 2))), col)
    return f


def teeth(rows=(0.0, 1.0)):
    """the grin: a dark maw with a row of long jagged teeth along its top and its bottom"""
    def f(face, px, w, h, base):
        if face not in ("north", "east", "west"):
            return
        for y in range(h):
            for x in range(w):
                _put(px, w, h, x, y, MOUTH)
        for x in range(w):
            k = (x % 3)
            for y in range(int(h * 0.42) - (2 if k == 1 else 1 if k == 0 else 0)):
                if k != 2:
                    _put(px, w, h, x, y, TOOTH)
            for y in range(h - int(h * 0.4) + (2 if k == 2 else 1 if k == 1 else 0), h):
                if k != 0:
                    _put(px, w, h, x, y, TOOTH)
    return f


PIV = {"root": [0, 0, 0], "pool": [0, 0, 0], "tail": [0, 16, 0], "tail2": [0, 9, 3], "body": [0, 16, 0], "head": [0, 31, -3],
       "jaw": [0, 33, -8], "hair": [0, 38, -2], "rightArm": [8, 29, -1], "leftArm": [-8, 29, -1], "rightFore": [9.5, 18, -2],
       "leftFore": [-9.5, 18, -2], "rightHand": [10, 7, -3], "leftHand": [-10, 7, -3]}
PAR = {"pool": "root", "tail": "root", "tail2": "tail", "body": "root", "head": "body", "jaw": "head", "hair": "head",
       "rightArm": "body", "leftArm": "body", "rightFore": "rightArm", "leftFore": "leftArm", "rightHand": "rightFore", "leftHand": "leftFore"}


def _claws(k, bone, x, s_, ring=False):
    """a long thin hand with five clawed fingers hanging down and forward"""
    k.at(bone, [x, 6.0, -3.0], [3.2, 3.2, 2.0], P(SK, rim_bottom(SK2)))
    for i in range(5):
        fx = x + (i - 2) * 0.75 * s_
        ln = 6.5 if i in (1, 2, 3) else 4.8
        k.at(bone, [fx, 4.4 - ln / 2, -3.6 - i % 2 * 0.3], [0.55, ln, 0.6], P(SK2, rim_bottom(SK3)), rot=[-14, 0, (i - 2) * 6 * s_])
        k.at(bone, [fx, 4.4 - ln - 0.6, -4.4], [0.45, 1.6, 0.45], P((40, 36, 44)), rot=[-40, 0, 0])            # the claw
    if ring:
        k.glow(bone, [x - 0.75 * s_ * -1, 1.6, -3.7], [0.9, 0.5, 0.9], RING, (255, 255, 255))


def _rika():
    k = Shade(PIV, PAR)
    # ---- the tail: the black smoke the waist trails off into, down to the ground and back
    S.curve_tube(k.m, "tail", [[0, 16, 0.5], [0, 11, 2.0], [0.6, 6, 3.5]], 4.6, 3.0, [P(TAIL, streaks(TAIL2, 4)), P(TAIL2)], n=2)
    S.curve_tube(k.m, "tail2", [[0.6, 7, 3.5], [-0.8, 3, 6.5], [0.4, 1.2, 10.5], [1.6, 1.0, 13]], 2.8, 0.5, [P(TAIL), P(TAIL2)], n=2)
    # ---- the body: a hunched, starved torso, ribs showing, the shoulders broad and bony
    k.box("body", [-5.0, 15.0, -3.2], [10.0, 6.0, 6.0], P(SK, rim_bottom(TAIL2), hline(0.3, SK2)))      # the waist, going dark
    k.box("body", [-6.5, 20.5, -4.0], [13.0, 9.0, 7.5], P(SK, ribs(SK3), vline(0.5, SK2, FRONT, 0.1, 0.9)))
    k.box("body", [-8.0, 27.0, -3.6], [16.0, 3.4, 6.6], P(SK, hline(0.6, SK2)))                         # the shoulders
    k.at("body", [0, 28.0, 3.0], [2.4, 3.0, 1.6], P(SK2))                                              # the spine's knobs
    k.at("body", [0, 24.0, 3.6], [2.0, 2.6, 1.2], P(SK2))
    # ---- the head: massive, pushed forward, the huge mouth grinning out of a hood of white tendrils
    k.box("head", [-5.5, 33.0, -9.5], [11.0, 9.5, 10.0], P(SK, hline(0.92, SK2)))                         # the skull
    k.box("head", [-4.8, 32.6, -9.9], [9.6, 4.2, 0.8], P(MOUTH, teeth()))                                 # the upper teeth
    k.box("jaw", [-4.6, 29.0, -9.6], [9.2, 4.0, 8.0], P(SK, rim_bottom(SK2)))                              # the jaw
    k.box("jaw", [-4.3, 31.6, -10.0], [8.6, 2.2, 0.8], P(MOUTH, teeth()))                                  # the lower teeth
    for i, (x, y) in enumerate(((-3.2, 39.6), (-1.6, 40.4), (0.0, 40.0), (1.6, 40.4), (3.2, 39.6), (-2.4, 38.4), (2.4, 38.4))):
        k.glow("head", [x, y, -9.75], [0.8, 0.6, 0.3], EYE, EYE_C)                                       # the many small eyes
    hp = P(HAIR, streaks(HAIR2, 3))
    for i in range(7):  # the hood of thick tendrils falling back and down over the shoulders
        a = (i - 3) / 3.0
        S.curve_tube(k.m, "hair", [[a * 5.0, 42.6, -7.0], [a * 7.0, 43.5, -1.5], [a * 8.0, 37.0, 3.0], [a * 9.0, 29.0, 4.5]],
                     1.1, 0.4, [hp, P(HAIR2)], n=2)
    for i in range(4):  # tendrils hanging down the sides of the face like a curtain
        s_ = 1 if i % 2 else -1
        x = s_ * (5.4 + (i // 2) * 0.6)
        S.curve_tube(k.m, "hair", [[x, 42.0, -9.0 + i * 0.6], [x * 1.1, 37.0, -9.5 + i * 0.5], [x * 1.15, 31.0, -8.0 + i * 0.5]],
                     0.8, 0.35, [hp, P(HAIR2)], n=2)
    k.box("hair", [-5.8, 41.6, -10.0], [11.6, 2.2, 9.5], hp)                                              # its crown
    # ---- the arms: very long and thin, bony elbows, hands hanging past the waist
    for s_, arm, fore, hand in ((1, "rightArm", "rightFore", "rightHand"), (-1, "leftArm", "leftFore", "leftHand")):
        k.at(arm, [s_ * 8.6, 23.5, -1.4], [2.6, 11.5, 2.6], P(SK, vline(0.5, SK2, SIDES4, 0.0, 1.0)), rot=[0, 0, s_ * 6])
        k.at(fore, [s_ * 9.8, 18.0, -2.0], [2.4, 2.4, 2.4], P(SK2))                                       # the elbow
        k.at(fore, [s_ * 9.9, 12.4, -2.4], [2.0, 11.5, 2.0], P(SK, vline(0.3, SK2, SIDES4, 0.0, 1.0)))
        _claws(k, hand, s_ * 10.0, s_, ring=(s_ == -1))
    k.pool(9)
    return k


def rika():
    return _rika().m


def rika_glow():
    return _rika().g


# ------------------------------------------------------------------ the partial manifestation: one giant arm
ARM_PIV = {"root": [0, 0, 0], "pool": [0, 0, 0], "arm": [0, 2, 0], "fore": [0, 16, 0], "hand": [0, 30, 0]}
ARM_PAR = {"pool": "root", "arm": "root", "fore": "arm", "hand": "fore"}


def _rika_arm():
    """Rika's arm reaching up out of the black pool behind Yuta: a long pale forearm with its clawed hand, the ring
    on her finger. It rises straight up (y up), the hand at the top."""
    k = Shade(ARM_PIV, ARM_PAR)
    k.at("arm", [0, 9.0, 0], [4.4, 15.0, 4.4], P(SK, vline(0.5, SK2, SIDES4, 0.0, 1.0)))
    S.curve_tube(k.m, "arm", [[0, 0.5, 0], [0, 3.0, 0.4]], 5.0, 3.0, [P(TAIL), P(TAIL2)], n=2)               # smoke at its root
    k.at("fore", [0, 16.0, 0], [4.6, 4.6, 4.6], P(SK2))
    k.at("fore", [0, 23.0, 0], [3.8, 13.0, 3.8], P(SK, vline(0.3, SK2, SIDES4, 0.0, 1.0)))
    k.at("hand", [0, 31.0, 0], [6.0, 4.0, 3.4], P(SK, rim_bottom(SK2)))
    for i in range(5):
        fx = (i - 2) * 1.25
        ln = 9.0 if i in (1, 2, 3) else 6.5
        k.at("hand", [fx, 33.0 + ln / 2, -0.4 - (i % 2) * 0.3], [0.9, ln, 1.0], P(SK2, rim_bottom(SK3)), rot=[-12, 0, (i - 2) * -7])
        k.at("hand", [fx * 1.2, 33.4 + ln, -1.8], [0.7, 2.4, 0.7], P((40, 36, 44)), rot=[-50, 0, 0])
    k.glow("hand", [-1.25, 35.0, -1.1], [1.4, 0.8, 1.4], RING, (255, 255, 255))
    k.pool(5)
    return k


def rika_arm():
    return _rika_arm().m


def rika_arm_glow():
    return _rika_arm().g


# ------------------------------------------------------------------ animations
def _cyc(length, fn):
    n = max(2, int(round(length / 0.05)))
    out = {}
    for i in range(n + 1):
        t = f"{round(length * i / n, 3)}"
        for bone, chans in fn(i / n).items():
            for ch, v in chans.items():
                out.setdefault(bone, {}).setdefault(ch, {})[t] = [round(x, 2) for x in v]
    return out


R = lambda *k: {"rotation": track(list(k))}  # noqa: E731
Z = [0, 0, 0]


def _rika_anims():
    """Timed to her brain in main.js (PET[CR.rika]): atk1 / atk2 land at 0.3 s (tick 6), the roar peaks at 0.45 s."""
    def idle(ph):
        return {"root": {"position": [0, 1.2 + sinw(ph, 1.0), 0]},
                "body": {"rotation": [14 + sinw(ph, 2), sinw(ph, 3, 1, 0.2), 0]},
                "head": {"rotation": [-10 + sinw(ph, 3, 1, 0.1), sinw(ph, 8, 1, 0.3), sinw(ph, 3)]},
                "jaw": {"rotation": [6 + sinw(ph, 5, 2), 0, 0]},
                "hair": {"rotation": [sinw(ph, 3, 1, 0.4), 0, sinw(ph, 2, 1, 0.6)]},
                "rightArm": {"rotation": [-8 + sinw(ph, 5), 0, 8 + sinw(ph, 3)]}, "leftArm": {"rotation": [-8 - sinw(ph, 5), 0, -8 - sinw(ph, 3)]},
                "rightFore": {"rotation": [-18 + sinw(ph, 6, 1, 0.2), 0, 0]}, "leftFore": {"rotation": [-18 - sinw(ph, 6, 1, 0.2), 0, 0]},
                "rightHand": {"rotation": [sinw(ph, 8, 2), 0, 0]}, "leftHand": {"rotation": [-sinw(ph, 8, 2), 0, 0]},
                "tail": {"rotation": [sinw(ph, 4, 1, 0.1), sinw(ph, 10), 0]}, "tail2": {"rotation": [sinw(ph, 8, 1, 0.3), sinw(ph, 18, 1, 0.25), 0]}}

    def walk(ph):  # gliding forward, leaning into it, the arms trailing, the tail whipping
        return {"root": {"position": [0, 1.8 + sinw(ph, 0.8, 2), 0]},
                "body": {"rotation": [30 + sinw(ph, 3, 2), sinw(ph, 6), 0]},
                "head": {"rotation": [-24 + sinw(ph, 3, 2), -sinw(ph, 6), 0]},
                "jaw": {"rotation": [10 + sinw(ph, 6, 2), 0, 0]},
                "hair": {"rotation": [16 + sinw(ph, 5, 2), 0, 0]},
                "rightArm": {"rotation": [30 + sinw(ph, 18), 0, 12]}, "leftArm": {"rotation": [30 - sinw(ph, 18), 0, -12]},
                "rightFore": {"rotation": [-24 + sinw(ph, 10, 1, 0.25), 0, 0]}, "leftFore": {"rotation": [-24 - sinw(ph, 10, 1, 0.25), 0, 0]},
                "tail": {"rotation": [18 + sinw(ph, 6), sinw(ph, 16), 0]}, "tail2": {"rotation": [24 + sinw(ph, 10, 1, 0.3), sinw(ph, 30, 1, 0.25), 0]}}
    # atk1: the right claw raised high and raked down across the enemy
    atk1 = anim(0.6, {
        "rightArm": R((0, Z), (0.18, [-170, -10, 30], "out"), (0.3, [-30, 20, -10], "in"), (0.42, [-24, 20, -12]), (0.6, Z)),
        "rightFore": R((0, Z), (0.18, [-50, 0, 0]), (0.3, [-6, 0, 0], "in"), (0.6, Z)),
        "rightHand": R((0, Z), (0.18, [-30, 0, 0]), (0.3, [30, 0, 0], "in"), (0.6, Z)),
        "body": R((0, Z), (0.18, [-4, 20, 0], "out"), (0.3, [26, -18, 0], "in"), (0.42, [22, -14, 0]), (0.6, Z)),
        "head": R((0, Z), (0.18, [-16, -10, 0]), (0.3, [-4, 12, 0]), (0.6, Z)),
        "jaw": R((0, Z), (0.18, [26, 0, 0]), (0.3, [8, 0, 0]), (0.6, Z)),
        "tail": R((0, Z), (0.3, [10, -20, 0]), (0.6, Z)),
    })
    # atk2: the left claw swept in a wide backhand
    atk2 = anim(0.6, {
        "leftArm": R((0, Z), (0.18, [-70, 40, -70], "out"), (0.3, [-80, -50, 10], "in"), (0.42, [-76, -54, 12]), (0.6, Z)),
        "leftFore": R((0, Z), (0.18, [-40, 0, 0]), (0.3, [-8, 0, 0], "in"), (0.6, Z)),
        "leftHand": R((0, Z), (0.18, [-20, 0, 0]), (0.3, [20, 0, 0], "in"), (0.6, Z)),
        "body": R((0, Z), (0.18, [8, -26, 0], "out"), (0.3, [16, 24, 0], "in"), (0.42, [14, 20, 0]), (0.6, Z)),
        "head": R((0, Z), (0.18, [-8, 14, 0]), (0.3, [-12, -12, 0]), (0.6, Z)),
        "jaw": R((0, Z), (0.18, [30, 0, 0]), (0.3, [10, 0, 0]), (0.6, Z)),
        "tail": R((0, Z), (0.3, [10, 24, 0]), (0.6, Z)),
    })
    # special: the roar - she rears up, head thrown back, the jaw dropped wide, the long arms flung out, shaking
    special = anim(1.0, {
        "root": {"position": track([(0, Z), (0.3, [0, 3.0, 0], "out"), (0.8, [0, 3.0, 0]), (1.0, Z)])},
        "body": R((0, Z), (0.3, [-22, 0, 0], "out"), (0.45, [-26, 0, 2]), (0.55, [-24, 0, -2]), (0.65, [-26, 0, 2]), (0.8, [-22, 0, 0]), (1.0, Z)),
        "head": R((0, Z), (0.3, [-34, 0, 0], "out"), (0.45, [-38, 4, 0]), (0.6, [-36, -4, 0]), (0.8, [-34, 0, 0]), (1.0, Z)),
        "jaw": R((0, Z), (0.3, [52, 0, 0], "out"), (0.8, [52, 0, 0]), (1.0, Z)),
        "hair": R((0, Z), (0.3, [-20, 0, 0]), (0.45, [-14, 0, 6]), (0.6, [-20, 0, -6]), (1.0, Z)),
        "rightArm": R((0, Z), (0.3, [-40, 0, 80], "out"), (0.8, [-44, 0, 84]), (1.0, Z)),
        "leftArm": R((0, Z), (0.3, [-40, 0, -80], "out"), (0.8, [-44, 0, -84]), (1.0, Z)),
        "rightFore": R((0, Z), (0.3, [-30, 0, 0]), (0.8, [-34, 0, 0]), (1.0, Z)),
        "leftFore": R((0, Z), (0.3, [-30, 0, 0]), (0.8, [-34, 0, 0]), (1.0, Z)),
        "tail": R((0, Z), (0.3, [-16, 0, 0]), (0.8, [-14, 0, 0]), (1.0, Z)),
        "tail2": R((0, Z), (0.3, [30, 0, 0]), (0.5, [30, 14, 0]), (0.7, [30, -14, 0]), (1.0, Z)),
    })
    appear = anim(0.9, {
        "pool": {"scale": track([(0, 0.0), (0.2, 1.1, "out"), (0.3, 1.0), (0.7, 1.0), (0.9, 0.0, "in")])},
        "root": {"position": track([(0, [0, -40, 0]), (0.1, [0, -40, 0]), (0.75, [0, 2.0, 0], "out"), (0.9, [0, 1.2, 0])])},
        "body": R((0, [40, 0, 0]), (0.35, [40, 0, 0]), (0.85, [14, 0, 0])),
        "head": R((0, [30, 0, 0]), (0.5, [30, 0, 0]), (0.9, [-10, 0, 0])),
        "jaw": R((0, Z), (0.6, [40, 0, 0]), (0.9, [6, 0, 0])),
    })
    vanish = anim(0.5, {
        "pool": {"scale": track([(0, 0.0), (0.1, 1.0, "out"), (0.45, 1.0), (0.5, 0.0)])},
        "root": {"position": track([(0, [0, 1.2, 0]), (0.08, [0, 2.0, 0]), (0.45, [0, -40, 0], "in"), (0.5, [0, -40, 0])])},
        "body": R((0, Z), (0.45, [30, 0, 0])),
    })
    return {"idle": anim(None, _cyc(3.0, idle), True), "walk": anim(None, _cyc(1.2, walk), True), "atk1": atk1, "atk2": atk2,
            "special": special, "appear": appear, "vanish": vanish}


def _arm_anims():
    """The arm: it rises out of the pool behind Yuta (0.3 s), sways, then pose 1 - drawn back and brought down over
    his shoulder onto the enemy (the blow lands at 0.3 s, tick 6)."""
    def idle(ph):
        return {"arm": {"rotation": [sinw(ph, 4), 0, sinw(ph, 3, 1, 0.2)]}, "fore": {"rotation": [-10 + sinw(ph, 5, 1, 0.3), 0, 0]},
                "hand": {"rotation": [sinw(ph, 8, 2), 0, 0]}}
    atk1 = anim(0.6, {
        "arm": R((0, Z), (0.15, [24, 0, 0], "out"), (0.3, [-100, 0, 0], "in"), (0.45, [-96, 0, 0]), (0.6, [-60, 0, 0])),
        "fore": R((0, Z), (0.15, [30, 0, 0]), (0.3, [-20, 0, 0], "in"), (0.6, [-10, 0, 0])),
        "hand": R((0, Z), (0.15, [-30, 0, 0]), (0.3, [40, 0, 0], "in"), (0.6, [20, 0, 0])),
    })
    appear = anim(0.35, {
        "pool": {"scale": track([(0, 0.0), (0.12, 1.1, "out"), (0.35, 1.0)])},
        "root": {"position": track([(0, [0, -36, 0]), (0.3, [0, 0, 0], "out"), (0.35, Z)])},
        "hand": R((0, [50, 0, 0]), (0.35, Z)),
    })
    vanish = anim(0.4, {
        "root": {"position": track([(0, Z), (0.4, [0, -36, 0], "in")])},
        "pool": {"scale": track([(0, 1.0), (0.35, 1.0), (0.4, 0.0)])},
    })
    return {"idle": anim(None, _cyc(2.0, idle), True), "atk1": atk1, "appear": appear, "vanish": vanish}


OWN_FILE = ("rika", "rika_arm")   # their animations / controllers: RP/animations/yuta_rika.animation.json (own files)
CREATURES = {
    "rika": dict(fn=rika, glow_fn=rika_glow, size=1.8, loops=["idle"], anims=_rika_anims(), poses={1: "atk1", 2: "atk2", 3: "special"},
                 walk="walk", label="Rika"),
    "rika_arm": dict(fn=rika_arm, glow_fn=rika_arm_glow, size=1.5, loops=["idle"], anims=_arm_anims(), poses={1: "atk1"},
                     label="Rika (Partial Manifestation)"),
}
