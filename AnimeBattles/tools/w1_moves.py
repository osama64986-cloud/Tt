"""W1: new punch and kick combo poses, shared by every fighter (ab:pose 230..244, their own controller
controller.animation.ab.w1, added after the MOVES-C controller so it wins while one of its poses is set).

Every pose starts from the guard G (or the two-handed grip G2), winds up, lands on the tick the script deals the
blow (MOVES[...].at ticks after the pose is set: contact = at * 0.05 s), follows through and settles back into the
guard, so a string of them chains with no pop. recover_<pose> eases back if the pose is cleared mid-move.

  w1_straight     230  power cross: the rear shoulder loads far back, the hips turn over, the fist drives through (0.10 s)
  w1_hook         231  lead left hook: the arm swings in flat from the outside, the hips whip round (0.10 s)
  w1_body         232  left body blow: dips under, the fist digs up into the liver (0.10 s)
  w1_launch       233  launcher: a deep crouch, then a jumping right uppercut that leaves the ground (0.15 s)
  w1_hammer       234  air finisher: a jump, both fists clasped overhead, driven down on the target (0.20 s)
  w1_spinback     235  spinning back kick: a full turn, the heel driven straight back at the target (0.20 s)
  w1_axe          236  axe kick: the straight leg swung up from the outside to the apex, the heel hammered down (0.20 s)
  w1_sweep        237  low spinning sweep: dropped to the floor, the straight leg scythes round at the ankles (0.15 s)
  w1_knee         238  rising knee: both hands clinch and pull the head down into the knee (0.15 s)
  w1_double       239  double kick: the same leg snaps twice, a low front kick then a high roundhouse (0.15 / 0.25 s)
  w1_launchkick   240  rising crescent launcher: the leg swept from low to overhead, the body leaning back (0.15 s)
  w1_airkick      241  jumping drive-down kick: a tucked jump, the leg shot out and down at the target (0.20 s)
  w1_knee_2h      242  the rising knee with both hands staying on the hilt (two-handed wielders)
  w1_spinback_2h  243  the spinning back kick with both hands on the hilt
  w1_axe_2h       244  the axe kick with both hands on the hilt

Files of their own: RP/animations/w1_moves.animation.json, RP/animation_controllers/w1.animation_controllers.json.
client(name, desc) adds them to a fighter's client entity (called through w1.client from build.client_entity)."""
import json
import os

import combat_anims as ca
from combat_anims import P, G, SMEAR, strike

Q = "query.property('ab:pose')"
CTRL = "controller.animation.ab.w1"
BASE = 230
SKIP = {"mahoraga_general", "rimuru_slime"}   # rigs of their own
G2 = P(G, rightArm=(-44, -28, 0), leftArm=(-44, 40, 0))   # both hands on the hilt (moves_c.G2)
ARMS2 = dict(rightArm=(-50, -28, 0), leftArm=(-50, 40, 0))


def straight():
    load = P(root=(0, 34, 0), body=(2, 30, 0), rightArm=(-44, -30, 10), leftArm=(-98, 22, 0), rightLeg=(16, 0, 4),
             leftLeg=(-18, 0, -4))
    deep = P(load, root=(0, 42, 0), body=(0, 38, 0), rightArm=(-36, -36, 12))
    drive = P(load, root=(2, 10, 0), body=(6, 4, 0), rightArm=(-84, -6, 0), leftArm=(-100, 26, 0), scale={"rightArm": SMEAR})
    hit = P(root=(4, -14, 0), body=(12, -30, 0), rightArm=(-94, 30, 0), leftArm=(-72, 30, -10), leftLeg=(-28, 0, -4),
            rightLeg=(22, 0, 4), step=(0, 1.4), scale={"rightArm": (1, 1.14, 1)})
    over = P(hit, root=(5, -18, 0), body=(13, -36, 0), rightArm=(-96, 34, 0), scale={"rightArm": (1, 1.05, 1)})
    back = P(root=(2, 4, 0), body=(6, -4, 0), rightArm=(-80, -14, 0), leftArm=(-90, 22, 0), step=(0, 0.5), scale={})
    return strike([(0.0, G, "lin"), (0.05, load, "out"), (0.07, deep, "io"), (0.085, drive, "in"), (0.1, hit, "in"),
                   (0.13, over, "out"), (0.22, back, "io"), (0.32, G, "io")], 0.32)


def hook():
    load = P(root=(0, 4, 0), body=(2, -10, 0), leftArm=(-84, -60, -22), rightArm=(-100, -30, 0), leftLeg=(-20, 0, -4),
             rightLeg=(16, 0, 4))
    drive = P(load, root=(1, 20, 0), body=(4, 16, 0), leftArm=(-90, -20, -8), scale={"leftArm": SMEAR})
    hit = P(root=(2, 40, 0), body=(6, 44, 0), leftArm=(-92, 34, 0), rightArm=(-100, -34, 0), leftLeg=(-24, 0, -4),
            rightLeg=(18, 0, 4), step=(0, 0.8), scale={"leftArm": (1, 1.08, 1)})
    over = P(hit, root=(3, 46, 0), body=(7, 52, 0), leftArm=(-92, 44, 0), scale={})
    back = P(root=(1, 22, 0), body=(5, 18, 0), leftArm=(-70, 6, -6), rightArm=(-90, -24, 0), step=(0, 0.4))
    return strike([(0.0, G, "lin"), (0.05, load, "out"), (0.08, drive, "in"), (0.1, hit, "in"), (0.13, over, "out"),
                   (0.22, back, "io"), (0.32, G, "io")], 0.32)


def body_blow():
    load = P(root=(6, 4, 0), body=(24, -8, 0), leftArm=(-16, -30, -12), rightArm=(-108, -30, 0), leftLeg=(-28, 0, -6),
             rightLeg=(24, 0, 6), look=(-14, 0, 0))
    drive = P(load, body=(26, 14, 0), leftArm=(-40, 0, -6), scale={"leftArm": SMEAR})
    hit = P(load, root=(8, 30, 0), body=(30, 36, 0), leftArm=(-66, 22, 0), step=(0, 1.0), look=(-18, 0, 0),
            scale={"leftArm": (1, 1.1, 1)})
    over = P(hit, body=(31, 42, 0), leftArm=(-72, 28, 0), scale={})
    back = P(root=(3, 14, 0), body=(12, 12, 0), leftArm=(-50, 6, -6), rightArm=(-90, -24, 0), step=(0, 0.4), look=(-4, 0, 0))
    return strike([(0.0, G, "lin"), (0.05, load, "out"), (0.08, drive, "in"), (0.1, hit, "in"), (0.13, over, "out"),
                   (0.23, back, "io"), (0.34, G, "io")], 0.34)


def launch():
    dip = P(root=(6, 26, 0), body=(24, 26, 0), rightArm=(16, -10, 14), leftArm=(-104, 24, 0), leftLeg=(-30, 0, -5),
            rightLeg=(28, 0, 5), look=(-8, 0, 0))
    deep = P(dip, root=(8, 28, 0), body=(28, 28, 0))
    drive = P(dip, root=(2, 6, 0), body=(6, 4, 0), rightArm=(-80, -6, 4), air=2, scale={"rightArm": SMEAR})
    hit = P(root=(-4, -10, 0), body=(-14, -24, 0), rightArm=(-166, 10, 0), leftArm=(-60, 20, -20), leftLeg=(-6, 0, -3),
            rightLeg=(20, 0, 3), air=8, step=(0, 0.8), look=(-20, 0, 0), scale={"rightArm": (1, 1.1, 1)})
    apex = P(hit, rightArm=(-176, 6, 0), body=(-18, -28, 0), air=11, scale={})
    fall = P(apex, air=4, rightArm=(-120, -10, 0), body=(-4, -10, 0), rightLeg=(-10, 0, 3), leftLeg=(-16, 0, -3))
    land = P(root=(4, 8, 0), body=(12, 6, 0), rightArm=(-70, -20, 4), leftArm=(-80, 20, -4), leftLeg=(-22, 0, -4),
             rightLeg=(18, 0, 4), air=0)
    return strike([(0.0, G, "lin"), (0.07, dip, "out"), (0.1, deep, "io"), (0.125, drive, "in"), (0.15, hit, "in"),
                   (0.2, apex, "out"), (0.3, fall, "io"), (0.36, land, "in"), (0.45, G, "io")], 0.45)


def hammer():
    wide = dict(rightLeg=(22, 0, 6), leftLeg=(-24, 0, -6))
    crouch = P(root=(6, 10, 0), body=(18, 8, 0), rightArm=(10, -10, 10), leftArm=(10, 10, -10), **wide)
    jump = P(root=(-4, 6, 0), body=(-12, 4, 0), rightArm=(-176, -10, 0), leftArm=(-176, 10, 0), air=10, look=(-6, 0, 0),
             rightLeg=(-20, 0, 3), leftLeg=(10, 0, -3))
    apex = P(jump, rightArm=(-196, -8, 0), leftArm=(-196, 8, 0), body=(-18, 4, 0), air=13)
    drive = P(apex, body=(10, 4, 0), rightArm=(-120, -14, 0), leftArm=(-120, 14, 0), air=10,
              scale={"rightArm": SMEAR, "leftArm": SMEAR})
    hit = P(root=(6, 4, 0), body=(34, 4, 0), rightArm=(-46, -16, 0), leftArm=(-46, 16, 0), air=6, step=(0, 0.8),
            look=(14, 0, 0), rightLeg=(-30, 0, 3), leftLeg=(14, 0, -3), scale={"rightArm": (1, 1.06, 1), "leftArm": (1, 1.06, 1)})
    over = P(hit, body=(38, 4, 0), rightArm=(-34, -16, 0), leftArm=(-34, 16, 0), air=2, scale={})
    land = P(root=(4, 10, 0), body=(20, 8, 0), rightArm=(-30, -20, 6), leftArm=(-30, 20, -6), air=0, look=(6, 0, 0), **wide)
    return strike([(0.0, G, "lin"), (0.08, crouch, "out"), (0.14, jump, "out"), (0.17, apex, "out"), (0.19, drive, "in"),
                   (0.2, hit, "in"), (0.24, over, "out"), (0.32, land, "in"), (0.45, G, "io")], 0.45)


def spinback(arms=None, end=G):
    a = arms or {}
    load = P(end, root=(0, 40, 0), body=(4, 20, 0), rightLeg=(10, 0, 4), leftLeg=(-14, 0, -3),
             **(a or dict(rightArm=(-60, -20, 10), leftArm=(-90, 24, -6))))
    turn = P(load, root=(2, 120, 0), body=(8, 30, 0), rightLeg=(18, 0, 6), leftLeg=(-4, 0, -3),
             **(a or dict(rightArm=(-30, 0, 30), leftArm=(-40, 0, -30))))
    chamber = P(turn, root=(4, 170, 0), body=(16, 10, 0), rightLeg=(40, 0, 4))
    hit = P(chamber, root=(6, 196, 0), body=(30, 4, 0), rightLeg=(96, 0, 0), leftLeg=(-12, 0, -3), step=(0, 0.8),
            scale={"rightLeg": (1, 1.1, 1)}, **(a or dict(rightArm=(-20, 0, 40), leftArm=(-30, 0, -40))))
    over = P(hit, root=(6, 204, 0), body=(32, 4, 0), rightLeg=(102, 0, 0), scale={})
    retract = P(hit, root=(2, 250, 0), body=(10, 10, 0), rightLeg=(30, 0, 4), leftLeg=(-6, 0, -3), step=(0, 0.6), scale={})
    land = P(end, root=(2, 330, 0), body=(6, 12, 0), rightLeg=(14, 0, 4), leftLeg=(-18, 0, -3),
             **(a or dict(rightArm=(-60, -20, 6), leftArm=(-80, 16, -6))))
    fin = P(end, root=(end["rot"]["root"][0], end["rot"]["root"][1] + 360, end["rot"]["root"][2]))
    return strike([(0.0, end, "lin"), (0.06, load, "io"), (0.12, turn, "in"), (0.17, chamber, "in"), (0.2, hit, "in"),
                   (0.24, over, "out"), (0.34, retract, "io"), (0.44, land, "io"), (0.52, fin, "io")], 0.52)


def axe(arms=None, end=G):
    a = arms or {}
    raise_ = P(end, root=(-2, 10, 0), body=(-6, 6, 0), rightLeg=(-60, 0, 22), **(a or dict(rightArm=(-30, 0, 40), leftArm=(-60, 20, -36))))
    high = P(raise_, root=(-4, 4, 0), body=(-16, 4, 0), rightLeg=(-160, 0, 14), leftLeg=(4, 0, -3), air=1,
             **(a or dict(rightArm=(-40, 0, 50), leftArm=(-60, 20, -44))))
    apex = P(high, rightLeg=(-178, 0, 4), body=(-20, 4, 0), air=2)
    drop = P(apex, rightLeg=(-110, 0, 0), body=(4, 4, 0), scale={"rightLeg": (1, 1.12, 1)})
    hit = P(high, root=(4, 4, 0), body=(22, 4, 0), rightLeg=(-44, 0, 0), leftLeg=(20, 0, -3), air=0, step=(0, 0.8),
            look=(12, 0, 0), scale={}, **(a or dict(rightArm=(20, 0, 30), leftArm=(-40, 16, -30))))
    crush = P(hit, body=(26, 4, 0), rightLeg=(-36, 0, 0), leftLeg=(24, 0, -3))
    hold = P(crush, body=(24, 4, 0))
    rise = P(end, root=(2, 10, 0), body=(8, 10, 0), rightLeg=(-12, 0, 3), leftLeg=(16, 0, -3), step=(0, 0.6), look=(4, 0, 0),
             **(a or dict(rightArm=(-60, -26, 6), leftArm=(-86, 14, -6))))
    return strike([(0.0, end, "lin"), (0.07, raise_, "in"), (0.13, high, "out"), (0.16, apex, "out"), (0.185, drop, "in"),
                   (0.2, hit, "in"), (0.24, crush, "out"), (0.32, hold, "lin"), (0.42, rise, "io"), (0.52, end, "io")], 0.52)


def sweep():
    low = P(root=(10, 70, 0), body=(40, 0, 0), rightLeg=(-6, 0, 84), leftLeg=(-20, 0, -40), leftArm=(-40, 0, -20),
            rightArm=(-30, 0, 40), look=(-20, 0, 0))
    drive = P(low, root=(10, -20, 0), scale={"rightLeg": (1, 1.1, 1)})
    hit = P(low, root=(10, -90, 0), scale={"rightLeg": (1, 1.08, 1)})
    over = P(low, root=(10, -125, 0), scale={})
    rise = P(root=(4, -250, 0), body=(14, 0, 0), rightLeg=(10, 0, 20), leftLeg=(-14, 0, -10), rightArm=(-50, -10, 10),
             leftArm=(-60, 10, -10))
    fin = P(G, root=(0, 16 - 360, 0))
    return strike([(0.0, G, "lin"), (0.08, low, "io"), (0.125, drive, "in"), (0.15, hit, "in"), (0.19, over, "out"),
                   (0.32, rise, "io"), (0.42, fin, "io")], 0.42)


def knee(arms=None, end=G):
    a = arms or {}
    load = P(end, root=(0, 20, 0), body=(4, 14, 0), **(a or dict(rightArm=(-104, -14, 0), leftArm=(-104, 14, 0))))
    pull = P(load, body=(14, 10, 0), rightLeg=(30, 0, 3), **(a or dict(rightArm=(-70, -14, 0), leftArm=(-70, 14, 0))))
    hit = P(pull, root=(-4, 10, 0), body=(-6, 8, 0), rightLeg=(-110, 0, 0), leftLeg=(6, 0, -3), air=4, step=(0, 0.8),
            scale={"rightLeg": (1, 0.62, 1)}, **(a or dict(rightArm=(-60, -18, 0), leftArm=(-60, 18, 0))))
    over = P(hit, rightLeg=(-118, 0, 0), air=6)
    down = P(end, root=(2, 12, 0), body=(6, 10, 0), rightLeg=(-20, 0, 3), leftLeg=(-8, 0, -3), air=1,
             scale={"rightLeg": (1, 0.9, 1)})
    return strike([(0.0, end, "lin"), (0.06, load, "out"), (0.11, pull, "io"), (0.15, hit, "in"), (0.19, over, "out"),
                   (0.3, down, "io"), (0.4, end, "io")], 0.4)


def double():
    arms = dict(rightArm=(-10, 0, 34), leftArm=(-86, 24, -14))
    chamber = P(root=(-2, 8, 0), body=(-4, 6, 0), rightLeg=(-50, 0, 3), leftLeg=(4, 0, -3), **arms)
    low = P(chamber, body=(-10, 4, 0), rightLeg=(-84, 0, 0), step=(0, 0.4), scale={"rightLeg": (1, 1.08, 1)})
    re = P(chamber, rightLeg=(-56, 0, 8), scale={})
    high = P(chamber, root=(-4, -40, 6), body=(-6, 6, 10), rightLeg=(-60, 0, 70), air=3, rightArm=(18, 0, 30),
             scale={"rightLeg": (1, 1.08, 1)})
    over = P(high, root=(-4, -50, 6), rightLeg=(-58, 0, 76), scale={})
    retract = P(chamber, root=(0, -10, 0), rightLeg=(-40, 0, 10), air=1)
    land = P(root=(2, 10, 0), body=(6, 8, 0), rightLeg=(16, 0, 3), leftLeg=(-20, 0, -3))
    return strike([(0.0, G, "lin"), (0.1, chamber, "io"), (0.15, low, "in"), (0.19, re, "out"), (0.25, high, "in"),
                   (0.29, over, "out"), (0.38, retract, "io"), (0.46, land, "io"), (0.54, G, "io")], 0.54)


def launch_kick():
    arms = dict(rightArm=(-20, 0, 30), leftArm=(-70, 20, -30))
    load = P(root=(2, 20, 0), body=(10, 12, 0), rightLeg=(20, 0, 10), leftLeg=(-18, 0, -3), **arms)
    swing = P(load, root=(-2, 0, 0), body=(-6, 6, 0), rightLeg=(-70, 0, 30), air=1, scale={"rightLeg": SMEAR})
    hit = P(swing, root=(-6, -10, 0), body=(-22, 4, 0), rightLeg=(-150, 0, 10), leftLeg=(6, 0, -3), rightArm=(10, 0, 40),
            leftArm=(-50, 20, -40), air=3, look=(-14, 0, 0), scale={"rightLeg": (1, 1.08, 1)})
    over = P(hit, rightLeg=(-176, 0, 6), body=(-26, 4, 0), air=5, scale={})
    fall = P(over, rightLeg=(-80, 0, 4), body=(-6, 6, 0), air=2)
    land = P(root=(4, 10, 0), body=(10, 8, 0), rightLeg=(14, 0, 4), leftLeg=(-20, 0, -3), air=0)
    return strike([(0.0, G, "lin"), (0.08, load, "io"), (0.12, swing, "in"), (0.15, hit, "in"), (0.2, over, "out"),
                   (0.3, fall, "io"), (0.38, land, "in"), (0.5, G, "io")], 0.5)


def air_kick():
    crouch = P(root=(6, 10, 0), body=(16, 8, 0), rightArm=(10, -10, 16), leftArm=(10, 10, -16), rightLeg=(22, 0, 6),
               leftLeg=(-24, 0, -6))
    tuck = {"rightLeg": (1, 0.7, 1), "leftLeg": (1, 0.6, 1)}
    jump = P(root=(-4, 20, 0), body=(-8, 10, 0), rightLeg=(-70, 0, 0), leftLeg=(-50, 0, 0), rightArm=(-120, -10, 20),
             leftArm=(-100, 10, -20), air=12, scale=tuck)
    apex = P(jump, air=14, rightLeg=(-80, 0, 0), leftLeg=(-70, 0, 0))
    hit = P(root=(-6, 30, 0), body=(-14, 16, 0), rightLeg=(-62, 0, 0), leftLeg=(-84, 0, 0), rightArm=(-20, 0, 40),
            leftArm=(-110, 20, -20), air=8, step=(0, 1.2), look=(10, 0, 0), scale={"rightLeg": (1, 1.12, 1), "leftLeg": (1, 0.6, 1)})
    over = P(hit, air=6, rightLeg=(-56, 0, 0), scale={"rightLeg": (1, 1.04, 1), "leftLeg": (1, 0.7, 1)})
    land = P(root=(6, 12, 0), body=(18, 8, 0), rightLeg=(-16, 0, 4), leftLeg=(20, 0, -4), rightArm=(-40, -20, 20),
             leftArm=(-60, 20, -20), air=0, scale={})
    return strike([(0.0, G, "lin"), (0.07, crouch, "out"), (0.13, jump, "out"), (0.17, apex, "out"), (0.2, hit, "in"),
                   (0.25, over, "out"), (0.34, land, "in"), (0.45, G, "io")], 0.45)


POSES = [  # name, maker, two-handed (recovers to the grip)
    ("w1_straight", straight, False), ("w1_hook", hook, False), ("w1_body", body_blow, False), ("w1_launch", launch, False),
    ("w1_hammer", hammer, False), ("w1_spinback", spinback, False), ("w1_axe", axe, False), ("w1_sweep", sweep, False),
    ("w1_knee", knee, False), ("w1_double", double, False), ("w1_launchkick", launch_kick, False), ("w1_airkick", air_kick, False),
    ("w1_knee_2h", lambda: knee(ARMS2, G2), True), ("w1_spinback_2h", lambda: spinback(ARMS2, G2), True),
    ("w1_axe_2h", lambda: axe(ARMS2, G2), True),
]
NAMES = [n for n, _, _ in POSES]
POSE_IDS = {n: BASE + i for i, n in enumerate(NAMES)}
TWO = {n for n, _, t in POSES if t}
AN = lambda n: f"animation.ab.{n}"   # noqa: E731   (names are already prefixed w1_: unique ids)


def _recovery(anim, two):
    if not two:
        return ca.recovery(anim)
    keep = ca.G
    ca.G = G2
    try:
        return ca.recovery(anim)
    finally:
        ca.G = keep


def animations():
    out = {}
    for name, make, two in POSES:
        a = make()
        out[AN(name)] = a
        out[AN(f"recover_{name}")] = _recovery(a, two)
    return out


def controller():
    """As MOVES-C: a pose hands over through the default state; recover_<pose> when it is cleared."""
    mine = lambda skip=None: [{n: f"{Q} == {POSE_IDS[n]}"} for n in NAMES if n != skip]   # noqa: E731
    states = {"default": {"transitions": mine()}}
    for n in NAMES:
        states[n] = {"animations": [n], "transitions": [{f"r_{n}": f"{Q} == 0"}] + mine(n) + [{"default": f"{Q} != {POSE_IDS[n]}"}]}
        states[f"r_{n}"] = {"animations": [f"recover_{n}"],
                            "transitions": [{"default": f"{Q} != 0 || query.all_animations_finished || query.anim_time > 0.25"}]}
    return {"format_version": "1.10.0", "animation_controllers": {CTRL: {"initial_state": "default", "states": states}}}


def client(name, desc):
    if name in SKIP or "pose_ctrl" not in desc.get("animations", {}):
        return
    an = desc["animations"]
    for n in NAMES:
        an[n] = AN(n)
        an[f"recover_{n}"] = AN(f"recover_{n}")
    an["w1_ctrl"] = CTRL
    if "w1_ctrl" not in desc["scripts"]["animate"]:
        desc["scripts"]["animate"].append("w1_ctrl")


def build(RP):
    with open(os.path.join(RP, "animations", "w1_moves.animation.json"), "w") as f:
        json.dump({"format_version": "1.10.0", "animations": animations()}, f, indent=1)
    with open(os.path.join(RP, "animation_controllers", "w1.animation_controllers.json"), "w") as f:
        json.dump(controller(), f, indent=1)


if __name__ == "__main__":
    print({n: i for n, i in POSE_IDS.items()})
