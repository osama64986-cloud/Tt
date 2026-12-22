"""Nue: Totality - Merged Beast Agito (Jujutsu Kaisen ch. 233-234): Sukuna's fused shikigami. Nue with the powers of
the Great Serpent, Tiger Funeral and Round Deer merged into it (the fandom wiki, "Merged Beast Agito").

Canon look: a towering, muscular humanoid with a feathered mane, a mask over its face like Nue's, feathered arms that
end in claws, black antlers out of its head, a torso with black stripes, tiger-like feet, a tail that ends in a
snake's head, and black hakama bottoms. It follows up Mahoraga's blows, tries to grab its prey, runs Nue's
electricity between its palms and into its punches, and regenerates its wounds with Round Deer's reverse cursed
technique.

Built in the clean block style of the Ten Shadows (ten_shadows.py): the fighters' humanoid bones (so it reads as a
man-shaped shikigami like Mahoraga), a pool of shadow it rises out of, eased keyframe clips. ab:pose 1 claws (a grab
and a raking swipe), 2 an electrified punch, 3 the current between its palms, 4 hit (it regenerates). Faces -z.
"""
import math

import models as M
import sculpt as S
import ten_shadows as TS
from ten_shadows import P, decal, bx, bxp, clip, K, wave, INK

SIZE = 2.0
LEG = 17.0
PIV = {"root": [0, 0, 0], "pool": [0, 0, 0], "body": [0, 39, 0], "head": [0, 40, 0], "rightArm": [10.6, 37, 0],
       "leftArm": [-10.6, 37, 0], "rightLeg": [3.3, 17, 0], "leftLeg": [-3.3, 17, 0], "tail": [0, 18, 3.6],
       "tail2": [0, 8.5, 12.5], "snake": [0, 9.5, 21.0], "spark": [0, 30, -2.0]}
PAR = {"body": "root", "head": "body", "rightArm": "body", "leftArm": "body", "rightLeg": "root", "leftLeg": "root",
       "tail": "body", "tail2": "tail", "snake": "tail2", "spark": "body"}

WHITE, STRIPE, BLACK, FEATHER, LINE = (238, 236, 232), (26, 24, 30), (28, 28, 36), (40, 40, 52), (92, 94, 116)
HAKAMA, HAK2, CLAW, ANTLER, MASK = (24, 24, 30), (40, 40, 48), (30, 28, 34), (30, 28, 32), (238, 236, 228)
SPARK = (255, 196, 244)   # Nue's pink-white lightning


def stripes(faces=("north", "east", "west", "south"), n=4, slant=0.25, w=0.1):
    """Tiger stripes: tapered dark bands from the sides in toward the middle."""
    def f(face, u, v):
        if face not in faces:
            return None
        for k in range(n):
            c = (k + 0.5) / n
            if face == "north" or face == "south":
                side = min(u, 1 - u)                     # 0 at the edge, 0.5 in the middle
                if side > 0.3:
                    continue
                vv = c + slant * side
                if abs(v - vv) < w * (1 - side / 0.3):
                    return STRIPE
            else:
                vv = c + slant * (u - 0.5)
                if abs(v - vv) < w * (0.4 + 0.6 * abs(u - 0.5) * 2):
                    return STRIPE
        return None
    return f


def feathers(base=FEATHER, line=LINE):
    def f(face, u, v):
        if face in ("up", "down"):
            return None
        row = int(v * 6)
        fu = (u * 3 + (row % 2) * 0.5) % 1
        if abs((v * 6) % 1 - (0.25 + abs(fu - 0.5) * 0.9)) < 0.08:
            return line
        return None
    return P(base, decal(("north", "south", "east", "west"), f))


def nue_mask(face, u, v):   # the heart-shaped white mask of Nue: deep black eyes, a row of teeth along the bottom
    if face != "north":
        return None
    cx = abs(u - 0.5)
    top = 0.08 + 0.18 * math.cos(cx * math.pi * 2) if cx < 0.5 else 1
    if v < top or v > 0.98 - cx * 0.6:
        return BLACK
    for ex in (0.27, 0.73):
        d = math.hypot((u - ex) * 1.2, v - 0.45)
        if d < 0.08:
            return (230, 230, 236) if d < 0.025 else INK
        if d < 0.14:
            return INK if v < 0.42 else (60, 60, 70)
    if 0.7 < v < 0.9 and cx < 0.3:
        if abs(v - 0.8) < 0.012 or (abs((u * 10) % 1 - 0.5) > 0.42):
            return (120, 116, 110)
        return (252, 250, 244)
    return None


def model():
    m = M.Model()
    m.bones = S.bones_from(PIV, PAR)
    skin = P(WHITE, decal(("north", "east", "west", "south"), stripes()))
    # tiger feet (white, black stripes, black claws) under black hakama that flare toward the hem
    for sx, leg in ((1, "rightLeg"), (-1, "leftLeg")):
        x = sx * 3.3
        bx(m, leg, [x, 12.6, 0], [6.4, 9.2, 6.4], P(HAKAMA, decal(("north", "south", "east", "west"), lambda f, u, v: HAK2 if abs((u * 3) % 1 - 0.5) < 0.05 else None)))
        bx(m, leg, [x, 5.4, 0], [7.4, 6.0, 7.2], P(HAKAMA, decal(("north", "south", "east", "west"), lambda f, u, v: HAK2 if abs((u * 3) % 1 - 0.5) < 0.05 else None)))
        bx(m, leg, [x, 1.3, -0.6], [5.6, 2.6, 7.6], P(WHITE, decal(("north", "east", "west", "up"), stripes(("north", "east", "west", "up"), n=2, w=0.14))))
        for k in (-1, 0, 1):
            bxp(m, leg, [x + k * 1.6, 0.6, -4.8], [0.9, 0.9, 1.8], P(CLAW), [24, 0, 0], [x + k * 1.6, 0.8, -4.2])
    # the waist of the hakama and its ties
    bx(m, "body", [0, 18.4, 0], [13.6, 5.6, 7.8], P(HAKAMA, decal(("north", "south"), lambda f, u, v: HAK2 if abs((u * 4) % 1 - 0.5) < 0.04 else None)))
    bx(m, "body", [0, 21.4, 0], [13.8, 1.4, 8.0], P((54, 54, 62)))
    bx(m, "body", [-2.4, 19.0, -4.1], [1.0, 3.6, 0.4], P((54, 54, 62)))
    # the striped torso: narrow waist, broad chest, traps, neck
    bx(m, "body", [0, 23.6, 0], [10.4, 4.6, 6.0], skin)
    bx(m, "body", [0, 31.4, 0], [15.0, 11.6, 7.2], skin)
    bx(m, "body", [0, 38.0, 0], [10.0, 2.0, 5.8], P(WHITE))
    bx(m, "body", [0, 39.6, 0], [5.0, 3.0, 5.0], P(BLACK))
    # the feathered mane: dark feathers fanning out round the neck and over the shoulders
    for k in range(13):
        a = math.radians(-150 + k * 25)
        cx, cz = math.sin(a) * 4.6, -math.cos(a) * 3.6
        bxp(m, "body", [cx, 41.0, cz], [2.6, 7.4, 1.0], feathers(), [-28 * math.cos(a), math.degrees(-a), 0], [cx, 38.0, cz])
    for sx in (1, -1):
        for k in range(3):
            bxp(m, "body", [sx * (5.2 + k * 1.6), 38.4, 0.4 + k * 0.6], [2.4, 5.0, 1.0], feathers(), [0, 0, sx * (60 + k * 10)], [sx * (4.4 + k * 1.6), 37.6, 0.4 + k * 0.6])
    # the head: dark, with Nue's white mask, a small beak and two black branching antlers
    bx(m, "head", [0, 44.4, 0], [7.4, 8.4, 7.2], P(BLACK))
    bx(m, "head", [0, 44.2, -3.9], [7.2, 7.4, 0.6], P(MASK, decal(("north",), nue_mask)), hires=4)
    bx(m, "head", [0, 43.0, -4.5], [1.1, 1.7, 1.1], P((70, 70, 80)), rot=[20, 0, 0])
    for sx in (1, -1):
        S.obox(m, "head", [sx * 4.2, 51.0, -0.4], [1.2, 7.0, 1.2], P(ANTLER), [sx * 0.55, 1, 0.1])        # beam
        S.obox(m, "head", [sx * 7.4, 56.0, 0.0], [1.0, 5.2, 1.0], P(ANTLER), [sx * 0.35, 1, 0.15])        # beam, upper
        S.obox(m, "head", [sx * 4.6, 55.4, -1.2], [0.8, 4.0, 0.8], P(ANTLER), [-sx * 0.15, 1, -0.3])      # brow tine
        S.obox(m, "head", [sx * 9.6, 54.6, 0.6], [0.8, 3.6, 0.8], P(ANTLER), [sx * 1, 0.6, 0.1])          # outer tine
        S.obox(m, "head", [sx * 8.4, 59.4, 0.2], [0.7, 3.0, 0.7], P(ANTLER), [sx * 0.1, 1, 0.2])          # crown tine
    # feathered arms ending in claws (Nue's), white skin at the shoulder
    for sx, arm in ((1, "rightArm"), (-1, "leftArm")):
        cx = sx * 10.6
        bx(m, arm, [cx, 35.4, 0], [6.4, 4.8, 6.4], P(WHITE, decal(("north", "east", "west", "south"), stripes(n=2, w=0.12))))
        bx(m, arm, [cx, 29.6, 0], [5.6, 7.0, 5.6], feathers())
        bx(m, arm, [cx, 22.6, 0], [5.2, 7.2, 5.2], feathers())
        for k in range(4):   # long feathers trailing off the back of the forearm
            bxp(m, arm, [cx + sx * 1.6 - sx * k * 1.0, 21.6, 3.0], [1.4, 6.4, 0.5], feathers(BLACK), [14, 0, 0], [cx, 25.0, 2.6])
        bx(m, arm, [cx, 17.4, -0.2], [4.6, 3.4, 4.8], P(BLACK))                                           # the hand
        for k in (-1, 0, 1):   # three hooked claws
            bxp(m, arm, [cx + k * 1.4, 14.0, -1.6], [0.8, 3.6, 0.8], P(CLAW, decal(("north",), lambda f, u, v: (90, 88, 100) if u < 0.3 else None)), [-18, 0, 0], [cx + k * 1.4, 15.8, -1.2])
    # the tail: the Great Serpent's white body with black bands, ending in a snake's head
    band = P((236, 236, 236), decal(("north", "south", "east", "west", "up"), lambda f, u, v: STRIPE if (v * 3) % 1 < 0.22 else None))
    S.obox(m, "tail", [0, 13.4, 7.6], [3.2, 11.0, 3.2], band, [0, -0.55, 0.85])
    S.obox(m, "tail2", [0, 8.6, 16.6], [2.8, 9.0, 2.8], band, [0, 0.12, 1])
    bx(m, "snake", [0, 10.0, 22.4], [3.6, 3.0, 4.6], P((236, 236, 236), decal(("up",), lambda f, u, v: STRIPE if abs(v - 0.5) < 0.12 else None)))
    bx(m, "snake", [0, 9.2, 25.4], [3.0, 1.6, 2.4], P((236, 236, 236)))                                # the snout
    bx(m, "snake", [0, 8.2, 24.0], [2.8, 1.0, 4.4], P((220, 220, 222)))                                # the lower jaw
    for sx in (1, -1):
        bx(m, "snake", [sx * 1.5, 10.8, 24.0], [0.6, 0.8, 0.8], P((150, 20, 30)))                      # red eyes
    # Nue's lightning: a small knot of light hidden inside the chest; the special draws it out between the palms
    bx(m, "spark", [0, 30, -1.0], [3.0, 3.0, 0.4], P(SPARK))
    S.obox(m, "spark", [0, 30, -1.0], [0.6, 4.6, 0.4], P((255, 255, 255)), [1, 0.4, 0], 0)
    TS.pool_parts(m)
    return m


def anims(k):
    p = lambda v: round(v * k, 3)  # noqa: E731
    Z = (0, 0, 0, 0)
    A = {}
    W = 1.0
    sw = f"math.sin({TS.LT} * {round(360 / W, 3)})"
    A["idle"] = clip(None, {   # a predator's crouch, breathing, the mask turning, the snake tail weaving
        "body": {"rotation": [wave(2.6, 2, 0, 6), wave(4.0, 4), 0]},
        "head": {"rotation": [wave(2.6, -2, 0, -4), wave(5.0, 18), 0]},
        "rightArm": {"rotation": [wave(2.6, -4, 0, -18), 0, wave(3.0, 3, 0, 10)]},
        "leftArm": {"rotation": [wave(2.6, -4, 0, -18), 0, wave(3.0, -3, 0, -10)]},
        "rightLeg": {"rotation": [-6, 0, 4]}, "leftLeg": {"rotation": [6, 0, -4]},
        "tail": {"rotation": [wave(2.0, 6), wave(3.0, 18), 0]}, "tail2": {"rotation": [wave(2.0, 10, 60), wave(3.0, 22, 60), 0]},
        "snake": {"rotation": [wave(2.0, 8, 120), wave(3.0, 20, 120), 0]}}, loop=True)
    A["walk"] = clip(W, {
        "rightLeg": {"rotation": [f"{sw} * 30.0", 0, 0]}, "leftLeg": {"rotation": [f"-{sw} * 30.0", 0, 0]},
        "rightArm": {"rotation": [f"-{sw} * 22.0 - 16.0", 0, 8]}, "leftArm": {"rotation": [f"{sw} * 22.0 - 16.0", 0, -8]},
        "root": {"position": [0, f"-{p(LEG)} * (1.0 - math.cos({sw} * 30.0))", 0]},
        "body": {"rotation": [8, f"-{sw} * 6.0", 0]},
        "tail": {"rotation": [0, f"{sw} * 16.0", 0]}, "tail2": {"rotation": [0, f"-{sw} * 18.0", 0]}}, loop=True)
    # ab:pose 1: it lunges to grab with both claws (0.3 s), then rakes across with the right (0.6 s)
    A["atk1"] = clip(1.0, {
        "rightArm": {"rotation": K(Z, (0.15, -60, -30, 30), (0.3, -95, 20, 10), (0.45, -130, 0, 40), (0.6, -40, 0, -30), (1.0, 0, 0, 0))},
        "leftArm": {"rotation": K(Z, (0.15, -60, 30, -30), (0.3, -95, -20, -10), (0.6, -60, 0, -10), (1.0, 0, 0, 0))},
        "body": {"rotation": K(Z, (0.15, -6, 0, 0), (0.3, 16, 0, 0), (0.6, 14, -14, 0), (1.0, 0, 0, 0))},
        "root": {"position": K(Z, (0.3, 0, 0, p(-3)), (0.6, 0, 0, p(-3.5)), (1.0, 0, 0, 0)),
                 "rotation": K(Z, (0.45, 0, 14, 0), (0.6, 0, -20, 0), (1.0, 0, 0, 0))},
        "rightLeg": {"rotation": K(Z, (0.3, 16, 0, 2), (0.6, 16, 0, 2), (1.0, 0, 0, 0))},
        "leftLeg": {"rotation": K(Z, (0.3, -20, 0, -2), (0.6, -20, 0, -2), (1.0, 0, 0, 0))}})
    # ab:pose 2: an electrified punch - the right fist drawn back crackling (0.35 s), driven straight in (0.5 s)
    A["atk2"] = clip(1.0, {
        "rightArm": {"rotation": K(Z, (0.35, 30, 0, 16), (0.5, -96, 0, 0), (0.7, -90, 0, 0), (1.0, 0, 0, 0)), "scale": K((0, 1, 1, 1), (0.5, 1, 1.12, 1), (0.7, 1, 1, 1))},
        "leftArm": {"rotation": K(Z, (0.35, -70, 0, -10), (0.5, -20, 0, -20), (1.0, 0, 0, 0))},
        "root": {"rotation": K(Z, (0.35, 0, -24, 0), (0.5, 0, 22, 0), (0.7, 0, 18, 0), (1.0, 0, 0, 0)),
                 "position": K(Z, (0.35, 0, 0, p(1)), (0.5, 0, 0, p(-4)), (0.7, 0, 0, p(-4)), (1.0, 0, 0, 0))},
        "body": {"rotation": K(Z, (0.5, 12, 0, 0), (1.0, 0, 0, 0))},
        "spark": {"position": K(Z, (0.2, p(-10.6), p(-10), p(10)), (0.35, p(-10.6), p(-10), p(10)), (0.5, p(-10.6), p(7), p(-21)), (0.7, p(-10.6), p(7), p(-21)), (0.74, 0, 0, 0), (1.0, 0, 0, 0)),
                  "scale": K((0, 1, 1, 1), (0.35, 1.6, 1.6, 1.6), (0.5, 2.4, 2.4, 2.4), (0.7, 1.6, 1.6, 1.6), (0.75, 1, 1, 1))},
        "rightLeg": {"rotation": K(Z, (0.5, 18, 0, 3), (1.0, 0, 0, 0))}, "leftLeg": {"rotation": K(Z, (0.5, -22, 0, -3), (1.0, 0, 0, 0))}})
    # ab:pose 3: Nue's current run between its palms (0.3-1.2 s) and loosed at the enemy (1.3 s)
    A["special"] = clip(1.8, {
        "rightArm": {"rotation": K(Z, (0.3, -70, -36, 0), (1.2, -70, -32, 0), (1.3, -96, 0, 0), (1.5, -92, 0, 0), (1.8, 0, 0, 0))},
        "leftArm": {"rotation": K(Z, (0.3, -70, 36, 0), (1.2, -70, 32, 0), (1.3, -96, 0, 0), (1.5, -92, 0, 0), (1.8, 0, 0, 0))},
        "body": {"rotation": K(Z, (0.3, -6, 0, 0), (1.2, -8, 0, 0), (1.3, 12, 0, 0), (1.8, 0, 0, 0))},
        "spark": {"position": K(Z, (0.2, 0, 0, 0), (0.35, 0, 0, p(-19)), (1.2, 0, 0, p(-19)), (1.3, 0, p(6), p(-28)), (1.45, 0, p(6), p(-34)), (1.5, 0, 0, 0)),
                  "scale": K((0, 1, 1, 1), (0.35, 2.2, 2.2, 2), (0.6, 3.0, 2.0, 2), (0.85, 2.0, 3.0, 2), (1.2, 3.2, 2.6, 2), (1.3, 4.0, 4.0, 2), (1.45, 2, 2, 2), (1.5, 1, 1, 1)),
                  "rotation": K(Z, (0.6, 0, 0, 90), (0.85, 0, 0, 180), (1.2, 0, 0, 300), (1.5, 0, 0, 360))},
        "head": {"rotation": K(Z, (0.3, 8, 0, 0), (1.3, -6, 0, 0), (1.8, 0, 0, 0))},
        "snake": {"rotation": K(Z, (0.3, -30, 0, 0), (1.3, 10, 0, 0), (1.8, 0, 0, 0))}})
    # ab:pose 4: hit - it reels, and the wound closes (Round Deer's reverse cursed technique)
    A["hurt"] = clip(0.7, {
        "body": {"rotation": K(Z, (0.08, -16, 6, 0), (0.3, -8, 0, 0), (0.7, 0, 0, 0)), "scale": K((0, 1, 1, 1), (0.08, 0.94, 1.02, 0.94), (0.4, 1.04, 1.0, 1.04), (0.7, 1, 1, 1))},
        "head": {"rotation": K(Z, (0.08, -20, 0, 0), (0.7, 0, 0, 0))},
        "root": {"position": K(Z, (0.08, 0, 0, p(2)), (0.7, 0, 0, 0))}})
    return A


def spec():
    return TS.spec_for(model, SIZE, "Merged Beast Agito", anims(SIZE), height=62 * SIZE, pool=34,
                       poses={1: "atk1", 2: "atk2", 3: "special", 4: "hurt"})


CREATURES = {"agito": spec()}
OWN_FILE = {"agito": "agito"}
