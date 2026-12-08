"""The staged Susanoo (Sasuke, Madara, Itachi, Kakashi): one model per owner, built in stages that appear one after
the other as the fight goes on (main.js: the int property ab:sus holds the current stage).

  1  ribcage: spine, ribs, sternum, collar bones and shoulder blades round the owner (he stands on the ground)
  2  skeleton: + the skull and the right skeletal arm
  3  full skeleton: + the left skeletal arm
  4  armoured upper body (half Susanoo): cuirass, shoulder guards, armoured arms with hands, helmet; a short skirt of
     plates ends it cleanly at the waist; the owner floats in its chest and is seen through it
  5  complete armoured body: + the long plated skirt, legs and boots (Itachi: Totsuka sword and Yata mirror;
     Kakashi: the giant shuriken on its back; Madara: the tengu nose)
  6  Perfect Susanoo (Sasuke war / adult, Madara): + the wings and the perfect helmet; the owner is hidden inside

Every cube hangs from a leaf bone named g<first><last><part> (for example g13spine: stages 1 to 3), so the render
controller shows a stage with wildcards on those names. The animated bones (root, grow, body, head, arms, wings) carry
no cubes. The model is drawn in one frame (feet at y 0, chest at CHEST); the stages are the same model scaled and
moved by an animation on its root (constructs.py stage_frames)."""
import math

import models as M
import sculpt as S
from sculpt import box_at, tube, curve_tube, blade, obox, spline, norm, add, mul

CHEST = 38.0    # model y of the middle of the chest, where the owner floats

LINES = {   # owner -> chakra colours (body, armour, trim)
    "sasuke": ((150, 84, 232), (84, 40, 162), (226, 204, 255)),
    "madara": ((64, 100, 228), (30, 48, 150), (178, 204, 255)),
    "itachi": ((236, 78, 48), (150, 34, 26), (255, 196, 150)),
    "kakashi": ((66, 196, 224), (24, 110, 152), (200, 246, 255)),
}


def _mix(a, b, t):
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


class Paints:
    def __init__(self, line):
        base, dark, light = LINES[line]
        sw = S.swatch
        self.core = sw(base, 64)                        # the chakra body inside the armour: faint, the owner shows through
        self.flesh = sw(base, 150)                      # arms and legs
        self.bone = sw(_mix(base, light, 0.55), 178)    # the skeleton
        self.joint = sw(_mix(base, light, 0.25), 186)
        self.plate = sw(dark, 196)                      # armour plates
        self.front = sw(_mix(dark, base, 0.25), 140)    # the breastplate: thinner, the owner shows through it
        self.plate2 = sw(_mix(dark, base, 0.45), 190)   # second armour tone (lames, the inside of the skirt)
        self.trim = sw(light, 214)                      # bright edges that draw the shapes
        self.glow = sw(_mix(light, (255, 255, 255), 0.6), 240)   # eyes, jewel
        self.socket = sw(_mix(dark, (10, 4, 24), 0.6), 214)       # dark eye sockets, mouth
        self.feather = sw(_mix(base, light, 0.2), 150)
        self.feather2 = sw(dark, 168)
        self.edge = sw(_mix(light, (255, 255, 255), 0.3), 190)    # sword edge
        self.blade = sw(_mix(base, light, 0.5), 168)


# ------------------------------------------------------------------ bones
ANIMATED = {"root": [0, 0, 0], "grow": [0, CHEST, 0], "body": [0, 30, 0], "head": [0, 50, 0],
            "rightArm": [14, 46, 0], "leftArm": [-14, 46, 0], "rightWing": [6, 45, 6], "leftWing": [-6, 45, 6]}
PARENT = {"grow": "root", "body": "grow", "head": "body", "rightArm": "body", "leftArm": "body",
          "rightWing": "body", "leftWing": "body"}


class Builder:
    def __init__(self, line, top):
        self.m = M.Model()
        self.p = Paints(line)
        self.top = top          # the highest stage this owner reaches: groups above it are left out
        self.leaves = {}        # leaf bone -> parent

    def g(self, lo, hi, part, parent):
        """The leaf bone for the cubes of one part shown from stage lo to stage hi (None if the owner never gets it)."""
        if lo > self.top:
            return None
        name = f"g{lo}{min(hi, 6)}{part}"
        self.leaves.setdefault(name, parent)
        return name

    def finish(self):
        pivots = dict(ANIMATED)
        parents = dict(PARENT)
        for leaf, par in self.leaves.items():
            pivots[leaf] = ANIMATED[par]
            parents[leaf] = par
        self.m.bones = S.bones_from(pivots, parents)
        self.m.cubes = [c for c in self.m.cubes if c["bone"] is not None]   # parts of stages this owner never reaches
        return self.m


def bar(m, bone, a, b, r, paint):
    """A square bar from a to b (bones, hilts): one box, no overlapping slabs."""
    tube(m, bone, [a, b], [r, r], paint, knuckles=False, spins=(0,))


def bent(m, bone, ctrl, r0, r1, paint, n=2):
    pts = spline(ctrl, n)
    radii = [r0 + (r1 - r0) * i / max(1, len(pts) - 1) for i in range(len(pts))]
    tube(m, bone, pts, radii, paint, knuckles=False, spins=(0,))
    return pts


def panel(m, bone, c, up, across, size, paint, trims=()):
    """A flat armour plate centred on c, its height along `up`, its width along `across`; trims are bright strips
    (offset along up, height, paint, grow) fixed to it in the same frame."""
    obox(m, bone, c, size, paint, up, 0, across)
    Y = norm(up)
    for dy, h, tp, grow in trims:
        obox(m, bone, add(c, mul(Y, dy)), [size[0] + grow, h, size[2] + grow], tp, up, 0, across)


# ------------------------------------------------------------------ stages 1-3: the skeleton
def skeleton(B):
    m, p = B.m, B.p
    sp = B.g(1, 3, "spine", "body")
    for i in range(10):                                   # vertebrae and their spines, from the ground to the neck
        y = 24.5 + i * 2.5
        box_at(m, sp, [0, y, 5.2], [3.0, 1.7, 2.6], p.joint)
        box_at(m, sp, [0, y - 0.2, 7.0], [1.0, 1.1, 1.6], p.bone)
    ribs = ((45.0, 9.2, True), (42.4, 10.4, True), (39.8, 11.0, True), (37.2, 11.0, True), (34.6, 10.4, False), (32.0, 9.4, False))
    for y, w, whole in ribs:                              # six pairs, curving from the spine round to the sternum
        for s in (1, -1):
            end = [s * 2.2, y - 2.4, -6.8] if whole else [s * w * 0.62, y - 1.8, -4.6]
            bent(m, sp, [[s * 1.7, y, 5.0], [s * w * 0.78, y + 0.5, 4.0], [s * w, y - 0.2, -0.6], [s * w * 0.74, y - 1.2, -5.2], end],
                 0.72, 0.5, p.bone)
    box_at(m, sp, [0, 39.6, -7.2], [2.2, 10.4, 1.3], p.bone)            # sternum
    box_at(m, sp, [0, 45.4, -7.0], [3.6, 2.2, 1.4], p.joint)            # manubrium
    box_at(m, sp, [0, 33.6, -7.0], [1.2, 1.8, 1.0], p.bone)             # xiphoid
    for s in (1, -1):
        bent(m, sp, [[s * 1.6, 46.6, -6.6], [s * 7.5, 47.6, -3.4], [s * 12.8, 47.0, 0.2]], 0.85, 0.7, p.bone)   # collar bones
        panel(m, sp, [s * 6.6, 41.6, 6.9], [s * 0.15, 1, 0.12], [1, 0, s * -0.35], [6.2, 7.6, 0.8], p.bone,
              [(3.4, 0.9, p.joint, 0.2)])                                 # shoulder blades
    box_at(m, sp, [0, 23.6, 5.0], [5.2, 1.0, 4.2], p.joint)             # where the spine rises from the ground
    for i in range(2):                                                    # neck
        box_at(m, sp, [0, 48.6 + i * 1.6, 3.6 - i * 1.2], [2.4, 1.2, 2.2], p.joint)

    sk = B.g(2, 3, "skull", "head")
    box_at(m, sk, [0, 57.2, 0.6], [9.6, 7.2, 10.2], p.bone)             # cranium
    box_at(m, sk, [0, 61.4, 0.6], [8.0, 1.4, 8.6], p.bone)              # dome
    box_at(m, sk, [0, 56.4, -4.9], [10.0, 1.3, 1.2], p.joint)           # brow ridge
    for s in (1, -1):
        box_at(m, sk, [s * 2.4, 54.6, -4.95], [3.0, 2.6, 0.6], p.socket)  # eye sockets
        box_at(m, sk, [s * 2.4, 54.6, -5.35], [1.1, 1.1, 0.4], p.glow)    # the eyes burning in them
        box_at(m, sk, [s * 4.6, 53.4, -3.2], [1.6, 2.0, 3.0], p.bone)     # cheekbones
        box_at(m, sk, [s * 3.7, 51.2, 0.8], [1.2, 3.4, 2.2], p.bone)      # the jaw's hinges
    box_at(m, sk, [0, 53.0, -4.95], [1.4, 1.6, 0.6], p.socket)          # nose
    box_at(m, sk, [0, 52.1, -2.0], [7.2, 1.8, 6.0], p.bone)             # upper jaw
    box_at(m, sk, [0, 49.7, -1.8], [7.4, 1.5, 6.4], p.bone)             # lower jaw
    for i in range(6):
        x = -2.75 + i * 1.1
        box_at(m, sk, [x, 51.0, -4.85], [0.8, 1.1, 0.5], p.trim)        # teeth
        box_at(m, sk, [x, 50.6, -4.75], [0.8, 0.9, 0.5], p.trim)

    for s, arm, lo in ((1, "rightArm", 2), (-1, "leftArm", 3)):         # skeletal arms with five-fingered hands
        a = B.g(lo, 3, "bones", arm)
        box_at(m, a, [s * 14.0, 46.0, 0.4], [3.0, 3.0, 3.0], p.joint)   # shoulder
        bar(m, a, [s * 14.4, 44.8, 0.4], [s * 16.0, 35.2, -1.0], 0.95, p.bone)      # upper arm
        box_at(m, a, [s * 16.0, 34.8, -1.0], [2.4, 2.2, 2.4], p.joint)  # elbow
        bar(m, a, [s * 15.3, 34.2, -1.6], [s * 15.2, 25.2, -4.4], 0.55, p.bone)     # the two forearm bones
        bar(m, a, [s * 16.7, 34.2, -0.8], [s * 16.6, 25.2, -3.8], 0.55, p.bone)
        box_at(m, a, [s * 15.9, 24.4, -4.2], [3.2, 1.4, 2.4], p.joint)  # wrist
        box_at(m, a, [s * 15.9, 22.3, -4.6], [3.8, 3.0, 1.1], p.bone)   # palm
        for f in range(4):
            x = s * (14.6 + f * 0.9)
            bar(m, a, [x, 20.9, -4.8], [x, 18.8, -6.0], 0.42, p.bone)
            bar(m, a, [x, 18.8, -6.0], [x, 17.4, -7.6], 0.36, p.joint)
        bar(m, a, [s * 13.9, 22.6, -4.8], [s * 13.0, 21.0, -6.6], 0.45, p.bone)     # thumb
        bar(m, a, [s * 13.0, 21.0, -6.6], [s * 13.2, 20.0, -8.0], 0.38, p.joint)


# ------------------------------------------------------------------ stage 4+: the armoured upper body
def upper(B, line):
    m, p = B.m, B.p
    t = B.g(4, 6, "torso", "body")
    box_at(m, t, [0, 38.4, 0.2], [16.4, 17.6, 11.0], p.core)              # the chakra body (the owner floats in it)
    box_at(m, t, [0, 49.4, 0.2], [5.0, 3.4, 5.0], p.core)                 # neck
    for s in (1, -1):                                                     # breastplate: two chest plates and a ridge
        panel(m, t, [s * 4.4, 42.2, -6.1], [0, 1, 0.12], [1, 0, s * 0.18], [8.4, 7.4, 1.2], p.front,
              [(3.4, 0.6, p.trim, 0.15), (-3.5, 0.6, p.trim, 0.15)])
    box_at(m, t, [0, 41.6, -6.9], [1.4, 8.6, 1.2], p.trim)
    for i, (y, w) in enumerate(((36.4, 15.6), (33.6, 14.8), (30.8, 14.0))):   # abdomen lames
        box_at(m, t, [0, y, -6.0], [w, 2.6, 1.2], p.front)
        box_at(m, t, [0, y - 1.25, -6.25], [w + 0.2, 0.5, 1.0], p.trim)
    box_at(m, t, [0, 38.6, 6.1], [15.6, 17.0, 1.2], p.plate)              # back plate and its ridge
    box_at(m, t, [0, 38.6, 6.9], [1.4, 17.0, 0.6], p.trim)
    for s in (1, -1):
        box_at(m, t, [s * 8.6, 37.6, 0.2], [1.2, 14.8, 10.6], p.plate2)   # side plates
        box_at(m, t, [s * 5.4, 48.6, 0.4], [3.4, 3.0, 8.6], p.plate, rot=[0, 0, s * -14])   # raised collar
    box_at(m, t, [0, 47.4, 0.2], [12.4, 1.8, 10.0], p.plate)              # gorget
    box_at(m, t, [0, 28.4, 0.2], [16.6, 2.8, 11.8], p.plate)              # belt
    box_at(m, t, [0, 28.4, -5.6], [16.8, 0.6, 1.0], p.trim)
    box_at(m, t, [0, 28.4, -6.4], [2.8, 2.8, 0.8], p.trim)                # its knot

    base = B.g(4, 4, "base", "body")                                       # half Susanoo: a short skirt of plates ends
    if base:                                                               # the body cleanly at the waist
        _skirt(m, base, p, 27.4, 5.2)

    for s, arm in ((1, "rightArm"), (-1, "leftArm")):
        a = B.g(4, 6, "arm", arm)
        for i in range(3):                                                 # shoulder guards: three stacked lames
            w, d, y = 7.0 + i * 0.7, 9.4 + i * 0.5, 47.0 - i * 3.1
            panel(m, a, [s * (16.0 + i * 0.7), y, 0.3], [s * 0.34, 1, 0], [0, 0, 1], [w, 2.9, d],
                  p.plate if i != 1 else p.plate2, [(-1.3, 0.5, p.trim, 0.1)])
        box_at(m, a, [s * 15.2, 48.6, 0.3], [6.6, 1.2, 8.4], p.plate)      # the cap over the shoulder
        box_at(m, a, [s * 15.6, 39.6, -0.2], [5.2, 9.6, 5.2], p.flesh)     # upper arm
        box_at(m, a, [s * 15.8, 34.4, -0.8], [4.4, 2.8, 4.4], p.plate2)    # elbow
        box_at(m, a, [s * 15.8, 29.4, -1.4], [5.8, 8.4, 5.8], p.plate)     # gauntlet
        box_at(m, a, [s * 15.8, 33.2, -1.4], [6.2, 0.7, 6.2], p.trim)
        box_at(m, a, [s * 15.8, 25.6, -1.4], [6.2, 0.7, 6.2], p.trim)
        if s == 1:                                                         # right hand: a fist (it grips the weapon)
            box_at(m, a, [s * 15.8, 22.6, -1.2], [4.6, 4.4, 3.6], p.flesh)
            for f in range(4):
                box_at(m, a, [s * (14.3 + f * 1.0), 22.0, -3.5], [0.9, 3.2, 1.3], p.flesh)
                box_at(m, a, [s * (14.3 + f * 1.0), 23.5, -3.0], [0.95, 0.6, 1.0], p.trim)   # knuckles
            box_at(m, a, [s * 13.3, 23.4, -2.4], [1.2, 1.2, 3.0], p.flesh)  # thumb across the fingers
        else:                                                              # left hand: open, fingers slightly curled
            box_at(m, a, [s * 15.8, 22.6, -1.6], [2.0, 4.6, 4.4], p.flesh)
            for f in range(4):
                z = -3.3 + f * 1.15
                bar(m, a, [s * 15.9, 20.6, z], [s * 15.6, 18.0, z - 0.6], 0.48, p.flesh)
                bar(m, a, [s * 15.6, 18.0, z - 0.6], [s * 15.0, 16.6, z - 1.4], 0.42, p.flesh)
            bar(m, a, [s * 14.8, 22.4, -3.6], [s * 14.0, 20.6, -5.4], 0.5, p.flesh)
            bar(m, a, [s * 14.0, 20.6, -5.4], [s * 14.2, 19.4, -6.6], 0.42, p.flesh)

    h = B.g(4, 6, "helm", "head")
    box_at(m, h, [0, 55.2, 0.3], [9.0, 8.6, 9.6], p.core)                  # the head inside
    box_at(m, h, [0, 59.8, 0.3], [10.6, 3.2, 11.0], p.plate)               # helmet bowl
    box_at(m, h, [0, 62.0, 0.3], [8.0, 1.2, 8.6], p.plate)
    box_at(m, h, [0, 58.2, -5.2], [11.0, 1.4, 1.4], p.trim)                # brow band
    for i in range(3):                                                     # neck guard: lames at the back and sides
        y = 56.6 - i * 2.2
        panel(m, h, [0, y, 6.1 + i * 0.6], [0, 1, -0.28], [1, 0, 0], [11.2 + i * 1.4, 2.2, 1.0], p.plate if i % 2 == 0 else p.plate2)
        for s in (1, -1):
            panel(m, h, [s * (5.9 + i * 0.6), y, 1.8], [s * -0.28, 1, 0], [0, 0, 1], [1.0, 2.2, 7.6 + i], p.plate if i % 2 == 0 else p.plate2)
    box_at(m, h, [0, 52.2, 6.8], [14.2, 0.6, 1.2], p.trim)
    for s in (1, -1):
        box_at(m, h, [s * 6.4, 58.2, -3.4], [1.2, 4.0, 3.4], p.plate2, rot=[0, s * -30, 0])   # turned-back ear flaps
    face(B, h, line)
    if line in ("sasuke", "madara"):                                       # the great sword in the right fist
        sw = B.g(4, 6, "sword", "rightArm")
        _sword(m, sw, p, 1)


def face(B, h, line):
    """Face plate, eyes and the crest that tells the four Susanoo apart."""
    m, p = B.m, B.p
    box_at(m, h, [0, 54.2, -5.1], [8.4, 6.4, 1.2], p.plate)
    for s in (1, -1):
        box_at(m, h, [s * 2.2, 55.6, -5.8], [2.6, 0.8, 0.4], p.glow, rot=[0, 0, s * -12])    # slanted glowing eyes
    if line == "sasuke":
        box_at(m, h, [0, 51.8, -5.5], [5.6, 1.2, 0.8], p.socket)          # the jaw guard's fanged mouth
        for s in (1, -1):
            box_at(m, h, [s * 1.6, 51.4, -5.9], [0.7, 1.4, 0.4], p.trim)
            bent(m, h, [[s * 2.2, 60.2, -5.4], [s * 5.0, 63.8, -6.4], [s * 6.6, 68.6, -5.2], [s * 5.6, 72.4, -2.6]], 1.15, 0.45, p.trim)   # horns
        box_at(m, h, [0, 59.4, -6.1], [1.6, 1.6, 0.6], p.glow)            # forehead jewel
    elif line == "madara":
        box_at(m, h, [0, 51.8, -5.5], [5.6, 1.2, 0.8], p.socket)
        for s in (1, -1):
            bent(m, h, [[s * 3.0, 60.6, -4.6], [s * 6.0, 63.0, -3.6], [s * 7.6, 66.4, 0.0]], 1.1, 0.45, p.trim)   # swept-back horns
        box_at(m, h, [0, 59.4, -6.1], [1.6, 1.6, 0.6], p.glow)
        n = B.g(5, 6, "nose", "head")                                      # the long tengu nose
        if n:
            tube(m, n, [[0, 55.2, -5.4], [0, 54.0, -10.0], [0, 52.8, -15.0]], [1.5, 0.95, 0.4], p.plate2, knuckles=False, spins=(0, 45))
    elif line == "itachi":
        box_at(m, h, [0, 51.6, -5.4], [4.8, 1.0, 0.8], p.socket)
        bent(m, h, [[0, 51.0, -5.6], [0, 48.4, -7.6], [0, 45.8, -8.2]], 1.4, 0.35, p.plate2)    # the long pointed chin
        for s in (1, -1):                                                  # the hat's horn-like corners
            bent(m, h, [[s * 4.6, 61.0, -3.0], [s * 7.8, 62.6, -5.6], [s * 9.6, 65.4, -7.6]], 1.0, 0.4, p.trim)
        box_at(m, h, [0, 63.2, 0.3], [12.4, 0.8, 12.6], p.plate2)          # flat brim on the helmet
    elif line == "kakashi":
        box_at(m, h, [0, 52.6, -5.5], [8.6, 4.2, 1.0], p.plate2)          # the mask over the lower face
        box_at(m, h, [0, 58.6, -6.0], [10.4, 2.2, 0.8], p.trim)           # forehead protector
        box_at(m, h, [0, 58.6, -6.5], [2.0, 1.4, 0.4], p.socket)
        box_at(m, h, [0, 64.4, -0.4], [1.0, 6.2, 6.0], p.trim, rot=[-18, 0, 0])   # a single blade crest


def _skirt(m, bone, p, top, length):
    """Plates hanging from the belt all round, each ending in a bright hem (a clean edge, nothing melts into the floor)."""
    c = top - length / 2
    for s in (1, -1):
        for z, up in ((-6.6, [0, 1, 0.16]), (6.6, [0, 1, -0.16])):        # front and back pairs, flared out at the hem
            panel(m, bone, [s * 3.7, c, z], up, [1, 0, 0], [7.0, length, 1.1], p.plate,
                  [(-length / 2 + 0.4, 0.8, p.trim, 0.2)] + [(length / 2 - k * 4.6, 0.45, p.trim, 0.12) for k in range(1, int(length / 4.6) + 1) if length / 2 - k * 4.6 > -length / 2 + 2])
        panel(m, bone, [s * 9.0, c, 0.2], [s * -0.16, 1, 0], [0, 0, 1], [1.1, length, 10.4], p.plate2,
              [(-length / 2 + 0.4, 0.8, p.trim, 0.2)])


def _sword(m, bone, p, s):
    box_at(m, bone, [s * 15.8, 22.2, -3.0], [1.4, 1.4, 8.0], p.plate)       # hilt through the fist
    box_at(m, bone, [s * 15.8, 22.2, 1.4], [1.8, 1.8, 0.8], p.trim)         # pommel
    d = norm([0, -0.22, -1])
    box_at(m, bone, [s * 15.8, 22.2, -7.4], [4.4, 4.4, 0.6], p.trim)        # guard
    g = [s * 15.8, 22.2, -7.8]
    blade(m, bone, g, d, 44, 3.6, 0.9, p.blade, width_dir=[0, 1, 0])
    blade(m, bone, add(g, [0, -1.0, 0]), d, 43, 1.2, 1.0, p.edge, width_dir=[0, 1, 0])


# ------------------------------------------------------------------ stage 5+: the complete body
def lower(B, line):
    m, p = B.m, B.p
    sk = B.g(5, 6, "skirt", "body")
    _skirt(m, sk, p, 27.4, 15.0)
    lg = B.g(5, 6, "legs", "body")
    for s in (1, -1):
        box_at(m, lg, [s * 5.0, 15.4, 0.2], [6.0, 9.0, 6.4], p.flesh)       # thigh
        box_at(m, lg, [s * 5.2, 10.2, -3.0], [5.0, 3.6, 1.8], p.plate2)     # knee guard
        box_at(m, lg, [s * 5.2, 6.0, -0.2], [5.6, 7.6, 5.8], p.plate)       # greave
        box_at(m, lg, [s * 5.2, 9.6, -0.2], [6.0, 0.6, 6.2], p.trim)
        box_at(m, lg, [s * 5.2, 1.4, -1.4], [6.0, 2.8, 8.6], p.plate)       # boot
        box_at(m, lg, [s * 5.2, 1.0, -5.9], [6.2, 2.0, 1.0], p.trim)        # toe cap
    if line == "itachi":
        _totsuka(B)
        _yata(B)
    if line == "kakashi":
        _shuriken(B)


def _totsuka(B):
    m, p = B.m, B.p
    b = B.g(5, 6, "totsuka", "rightArm")
    box_at(m, b, [15.8, 22.2, -3.0], [1.6, 1.6, 7.0], p.plate)              # the gourd-neck hilt
    blob = S.blob
    blob(m, b, [15.8, 22.2, 2.4], [2.2, 2.2, 2.4], p.plate2, slices=2)      # the gourd
    d = norm([0, -0.12, -1])
    g = [15.8, 22.2, -6.6]
    blade(m, b, g, d, 40, 3.0, 1.0, p.glow, width_dir=[0, 1, 0])            # the blade of liquid spirit-fire
    for k in range(5):                                                      # its flowing, dripping edge
        q = add(g, mul(d, 6 + k * 7))
        box_at(m, b, add(q, [0, -1.8 - (k % 2) * 0.6, 0]), [0.8, 1.6, 1.6], p.blade)


def _yata(B):
    m, p = B.m, B.p
    b = B.g(5, 6, "yata", "leftArm")
    c, n = [-19.4, 30.0, -2.6], norm([-1, 0, -0.35])        # a round mirror strapped to the left forearm, facing out
    for sp in (0, 45):
        obox(m, b, c, [12.0, 0.8, 12.0], p.plate, n, sp)                    # the disc (an octagon)
    for sp in (0, 45):
        obox(m, b, add(c, mul(n, 0.3)), [8.6, 0.8, 8.6], p.trim, n, sp)     # bright inner face
    obox(m, b, add(c, mul(n, 0.7)), [3.0, 0.6, 3.0], p.glow, n, 45)         # centre
    for k in range(3):                                                      # three tomoe round the centre
        a = math.radians(90 + k * 120)
        w = norm([n[2], 0, -n[0]])                         # across the disc, level
        q = add(add(c, mul(n, 0.7)), add(mul([0, 1, 0], math.sin(a) * 2.6), mul(w, math.cos(a) * 2.6)))
        obox(m, b, q, [1.2, 0.5, 1.2], p.socket, n, 0)


def _shuriken(B):
    m, p = B.m, B.p
    b = B.g(5, 6, "shuriken", "body")                     # the giant four-bladed shuriken on its back
    c = [0, 41.0, 8.6]
    obox(m, b, c, [4.2, 1.0, 4.2], p.plate, [0, 0, 1], 45)
    obox(m, b, c, [2.0, 1.2, 2.0], p.glow, [0, 0, 1], 45)
    for k in range(4):
        a = math.radians(45 + k * 90)
        d = [math.cos(a), math.sin(a), 0]
        blade(m, b, add(c, mul(d, 1.6)), d, 13, 3.4, 0.7, p.trim, width_dir=[-d[1], d[0], 0])


# ------------------------------------------------------------------ stage 6: Perfect Susanoo
def perfect(B, line):
    m, p = B.m, B.p
    for s, bone in ((1, "rightWing"), (-1, "leftWing")):                   # wings: a long wing bone, broad feathers
        w = B.g(6, 6, "wing", bone)
        if not w:
            return
        bent(m, w, [[s * 6, 45, 6.6], [s * 14, 55, 12], [s * 24, 59, 14], [s * 33, 56, 12]], 2.0, 1.0, p.plate)
        for i in range(6):            # six broad flight feathers hanging from it, longest at the tip, overlapping
            t = i / 5
            top = [s * (9 + t * 23), 51 + 8 * math.sin(t * 2.6), 10 + t * 3.6]
            L = 15 + t * 17
            d = norm([s * (0.08 + 0.5 * t), -1, 0.2])
            c = add(top, mul(d, L / 2))
            panel(m, w, c, mul(d, -1), [s, 0.2 * t, 0.1], [6.8, L, 0.8], p.feather if i % 2 == 0 else p.feather2,
                  [(-L / 2 + 0.5, 1.0, p.trim, 0.1)])
        for i in range(4):            # coverts over the feathers' roots
            t = i / 3
            top = [s * (8 + t * 20), 53 + 6 * math.sin(t * 2.6), 9.2 + t * 3.2]
            panel(m, w, add(top, [0, -3.6, -0.6]), [0, 1, 0], [s, 0.1, 0.1], [7.2, 7.4, 0.9], p.plate2)
    h = B.g(6, 6, "crown", "head")
    if line == "sasuke":                                                   # the Perfect helmet: a tall crescent crest
        for s in (1, -1):
            bent(m, h, [[s * 1.4, 61.0, -5.8], [s * 4.4, 66.0, -7.0], [s * 5.4, 72.0, -6.0], [s * 3.4, 78.0, -3.6]], 0.9, 0.35, p.glow)
        box_at(m, h, [0, 50.6, -5.9], [3.6, 2.0, 1.6], p.plate, rot=[28, 0, 0])   # beaked jaw guard
    if line == "madara":                                                   # the second face under the first
        box_at(m, h, [0, 49.6, -6.0], [7.0, 3.6, 1.2], p.plate2)
        for s in (1, -1):
            box_at(m, h, [s * 1.8, 50.6, -6.7], [1.6, 0.6, 0.4], p.glow)
        for k in range(4):
            box_at(m, h, [-1.65 + k * 1.1, 48.4, -6.6], [0.7, 1.2, 0.4], p.trim)
        bd = B.g(6, 6, "katana", "body")                                   # two swords sheathed at the hips
        for s in (1, -1):
            bar(m, bd, [s * 9.8, 30.0, 4.0], [s * 10.6, 20.0, -14.0], 0.8, p.plate)
            box_at(m, bd, [s * 9.7, 30.6, 5.0], [1.8, 1.8, 1.0], p.trim)


def model(line, top):
    B = Builder(line, top)
    skeleton(B)
    upper(B, line)
    lower(B, line)
    perfect(B, line)
    return B.finish()
