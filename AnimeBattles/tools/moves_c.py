"""Combat feel (MOVES-C): the charged heavy strike, two-handed weapon grips and proper kicks, shared by every fighter.

Poses (ab:pose 200..212, their own controller controller.animation.ab.moves_c, after the shared pose controller):
  heavy_punch   the fist drawn far back, held ~0.7 s trembling with power, then a huge straight (contact at 1.0 s)
  heavy_1h      the sword cocked high over the right shoulder, held, then one big diagonal cut (contact at 1.0 s)
  heavy_2h      the weapon raised overhead in both hands, held, then crashed straight down (contact at 1.0 s)
  kick_front    front kick: lean back, the straight leg comes up and drives forward, retracts, lands (contact 0.15 s)
  kick_side     side kick: pivot on the lead foot, hips turn side-on, the leg drives out sideways (contact 0.15 s)
  kick_front_2h / kick_side_2h   the same kicks with both hands staying on the hilt
  cut_2h / rising_2h / sweep_2h / thrust_2h / cleave_2h / rush_2h   two-handed sword work (both hands on the hilt)
Two-handed fighters (TWO_HANDED) also get their own guard: `stance` and the plain `attack` swing are swapped for
mc_stance_2h / mc_attack_2h, both hands on the hilt. Their 2H moves recover to that grip (G2); after any other pose the
grip eases back on (variable.mc_g2t, set in their pre_animation) so the hands never pop.

Everything lives in files of its own: RP/animations/moves_c.animation.json, RP/animation_controllers/
moves_c.animation_controllers.json. client(name, desc) is called by build.client_entity; apply_existing() patches the
already built client entities the same way (no full rebuild needed)."""
import json
import os

import combat_anims as ca
from combat_anims import P, G, SMEAR, strike, looped

Q = "query.property('ab:pose')"
CTRL = "controller.animation.ab.moves_c"
BASE = 200
# two-handed weapon wielders (as the anime draws them): Tanjiro's nichirin sword (Water Breathing / Hinokami Kagura),
# Rengoku's flame sword, Yoriichi's sun sword, Yuta's katana (kendo grip), Kaido's kanabo (Thunder Bagua), Gyomei's
# flail-and-axe chain, Power's blood hammer. They never punch; they may kick.
TWO_HANDED = ["tanjiro", "rengoku", "yoriichi", "yuta", "kaido", "gyomei", "power"]
SKIP = {"mahoraga_general", "rimuru_slime"}   # rigs of their own

# both hands on the hilt in front of the belly (the guard G with the arms of combat_anims.READY2H)
G2 = P(G, rightArm=(-44, -28, 0), leftArm=(-44, 40, 0))
LUNGE = dict(leftLeg=(-32, 0, -4), rightLeg=(26, 0, 4))
WIDE = dict(rightLeg=(24, 0, 6), leftLeg=(-26, 0, -6))
HIT_T = 1.0   # the heavy strikes land 20 ticks after the pose is set


def heavy_punch():
    cock = P(root=(0, 40, 0), body=(2, 32, 0), rightArm=(34, 18, 24), leftArm=(-82, 28, -10), look=(0, 0, 0), **WIDE)
    deep = P(cock, root=(0, 46, 0), body=(5, 38, 0), rightArm=(42, 22, 26), leftArm=(-86, 32, -12))
    drive = P(cock, root=(2, 10, 0), body=(6, 0, 0), rightArm=(-70, 0, 6), leftArm=(-60, 20, -20), scale={"rightArm": SMEAR})
    hit = P(root=(4, -14, 0), body=(12, -30, 0), rightArm=(-94, 30, 0), leftArm=(-36, 20, -32), step=(0, 1.5),
            look=(2, 0, 0), scale={"rightArm": (1, 1.16, 1)}, **LUNGE)
    over = P(hit, body=(14, -36, 0), rightArm=(-96, 34, 0), scale={"rightArm": (1, 1.06, 1)})
    hold = P(hit, body=(10, -26, 0), rightArm=(-88, 24, 0), scale={})
    return strike([(0.0, G, "lin"), (0.22, cock, "out"), (0.9, deep, "io"), (0.96, drive, "in"), (HIT_T, hit, "in"),
                   (1.08, over, "out"), (1.3, hold, "io"), (1.55, G, "io")], 1.55)


def heavy_1h():
    cock = P(root=(0, 36, 0), body=(-8, 30, 0), rightArm=(-165, 20, 26), leftArm=(-58, 34, -22), look=(-2, 0, 0), **WIDE)
    deep = P(cock, body=(-12, 34, 0), rightArm=(-176, 24, 28))
    drive = P(cock, root=(1, 8, 0), body=(2, 4, 0), rightArm=(-125, -4, 12), scale={"rightArm": SMEAR})
    hit = P(root=(4, -16, 0), body=(18, -30, 0), rightArm=(-42, -40, 0), leftArm=(-24, 10, -40), step=(0, 1.3),
            look=(6, 0, 0), scale={"rightArm": (1, 1.06, 1)}, **LUNGE)
    over = P(hit, body=(20, -38, 0), rightArm=(-22, -50, 0), scale={})
    hold = P(over, body=(16, -32, 0), rightArm=(-32, -44, 0))
    return strike([(0.0, G, "lin"), (0.22, cock, "out"), (0.9, deep, "io"), (0.96, drive, "in"), (HIT_T, hit, "in"),
                   (1.08, over, "out"), (1.3, hold, "io"), (1.55, G, "io")], 1.55)


def heavy_2h():
    up = P(G2, root=(-2, 8, 0), body=(-16, 4, 0), rightArm=(-182, -8, 0), leftArm=(-182, 12, 0), look=(-8, 0, 0), **WIDE)
    deep = P(up, body=(-20, 4, 0), rightArm=(-194, -6, 0), leftArm=(-194, 9, 0))
    drive = P(up, root=(2, 4, 0), body=(6, 2, 0), rightArm=(-115, -18, 0), leftArm=(-115, 24, 0),
              scale={"rightArm": SMEAR, "leftArm": SMEAR})
    hit = P(G2, root=(3, 2, 0), body=(32, 0, 0), rightArm=(-48, -24, 0), leftArm=(-48, 32, 0), rightLeg=(30, 0, 7),
            leftLeg=(-34, 0, -7), step=(0, 1.1), look=(10, 0, 0), scale={"rightArm": (1, 1.04, 1), "leftArm": (1, 1.04, 1)})
    crush = P(hit, body=(36, 0, 0), rightArm=(-40, -24, 0), leftArm=(-40, 32, 0), scale={})
    hold = P(crush, body=(32, 0, 0))
    return strike([(0.0, G2, "lin"), (0.25, up, "out"), (0.9, deep, "io"), (0.96, drive, "in"), (HIT_T, hit, "in"),
                   (1.1, crush, "out"), (1.32, hold, "lin"), (1.6, G2, "io")], 1.6)


def _front(arms_g, two):
    """Front kick: contact at 0.15 s (the script deals the blow 3 ticks after the pose)."""
    a = arms_g if two else dict(rightArm=(-10, 0, 30), leftArm=(-86, 24, -14))
    chamber = P(G2 if two else G, root=(-2, 8, 0), body=(-5, 6, 0), rightLeg=(-58, 0, 3), leftLeg=(4, 0, -3), **a)
    a2 = arms_g if two else dict(rightArm=(18, 0, 30), leftArm=(-92, 30, -18))
    hit = P(chamber, root=(-4, 2, 0), body=(-16, 2, 0), rightLeg=(-100, 0, 0), leftLeg=(8, 0, -3), step=(0, 0.5),
            look=(6, 0, 0), scale={"rightLeg": (1, 1.1, 1)}, **a2)
    over = P(hit, rightLeg=(-106, 0, 0), body=(-18, 2, 0), scale={})
    retract = P(chamber, rightLeg=(-52, 0, 3), body=(-6, 6, 0), step=(0, 0.7))
    land = P(G2 if two else G, root=(2, 10, 0), body=(6, 8, 0), rightLeg=(16, 0, 3), leftLeg=(-20, 0, -3), step=(0, 0.7))
    end = G2 if two else G
    return strike([(0.0, end, "lin"), (0.1, chamber, "io"), (0.15, hit, "in"), (0.21, over, "out"), (0.33, retract, "io"),
                   (0.43, land, "io"), (0.52, end, "io")], 0.52)


def _side(arms_g, two):
    """Side kick: the lead foot pivots, the hips turn side-on, the straight leg drives out sideways (contact 0.15 s)."""
    a = arms_g if two else dict(rightArm=(-20, 0, 22), leftArm=(-74, 20, -30))
    chamber = P(G2 if two else G, root=(0, -38, 4), body=(0, -16, 12), rightLeg=(-30, 0, 42), leftLeg=(0, 0, -4), **a)
    a2 = arms_g if two else dict(rightArm=(8, 0, 26), leftArm=(-62, 30, -40))
    hit = P(chamber, root=(0, -78, 8), body=(0, -10, 28), rightLeg=(-6, 0, 88), leftLeg=(2, 0, -8), step=(0, 0.5),
            scale={"rightLeg": (1, 1.1, 1)}, **a2)
    over = P(hit, root=(0, -82, 8), rightLeg=(-6, 0, 93), scale={})
    retract = P(chamber, root=(0, -50, 4), rightLeg=(-18, 0, 46), step=(0, 0.6))
    land = P(G2 if two else G, root=(0, -8, 0), body=(4, 2, 0), rightLeg=(12, 0, 6), step=(0, 0.6))
    end = G2 if two else G
    return strike([(0.0, end, "lin"), (0.1, chamber, "io"), (0.15, hit, "in"), (0.21, over, "out"), (0.33, retract, "io"),
                   (0.45, land, "io"), (0.55, end, "io")], 0.55)


def _hands(r, dy=66):
    """Both hands on the hilt: the left arm mirrors the right toward it (dy: how far the two arms turn in)."""
    return dict(rightArm=r, leftArm=(r[0], r[1] + dy, -r[2]))


def cut_2h():
    wind = P(G2, root=(0, 24, 0), body=(-6, 22, 0), look=(-2, 0, 0), **_hands((-158, -8, 6), 30))
    drive = P(wind, root=(1, 6, 0), body=(2, 4, 0), scale={"rightArm": SMEAR, "leftArm": SMEAR}, **_hands((-112, -22, 0), 54))
    hit = P(G2, root=(3, -12, 0), body=(14, -24, 0), step=(0, 0.8), look=(4, 0, 0), **LUNGE, **_hands((-50, -46, 0)))
    through = P(hit, root=(4, -16, 0), body=(16, -30, 0), **_hands((-36, -52, 0), 70))
    settle = P(through, root=(3, -8, 0), body=(10, -18, 0), **_hands((-44, -40, 0)))
    return strike([(0.0, wind, "lin"), (0.022, drive, "in"), (0.045, hit, "in"), (0.07, through, "out"),
                   (0.12, settle, "out"), (0.25, G2, "io")], 0.25)


def rising_2h():
    low = P(G2, root=(2, -22, 0), body=(16, -24, 0), look=(-2, 0, 0), **WIDE, **_hands((-18, -56, 0), 70))
    drive = P(low, root=(0, -4, 0), body=(4, -4, 0), scale={"rightArm": SMEAR, "leftArm": SMEAR}, **_hands((-80, -26, 0), 60))
    hit = P(low, root=(-2, 14, 0), body=(-10, 22, 0), air=0.7, step=(0, 0.6), look=(-10, 0, 0), **_hands((-150, 2, 0), 32))
    over = P(hit, root=(-3, 18, 0), body=(-14, 26, 0), air=1.0, **_hands((-166, 6, 0), 28))
    settle = P(hit, root=(0, 10, 0), body=(-2, 12, 0), air=0.2, **_hands((-110, -14, 0), 50))
    return strike([(0.0, low, "lin"), (0.025, drive, "in"), (0.05, hit, "in"), (0.09, over, "out"),
                   (0.16, settle, "io"), (0.27, G2, "io")], 0.27)


def sweep_2h():
    draw = P(G2, root=(2, 34, 0), body=(6, 38, 0), **WIDE, **_hands((-40, -50, 0), 72))
    drive = P(draw, root=(2, 14, 0), body=(5, 16, 0), scale={"rightArm": SMEAR, "leftArm": SMEAR})
    hit = P(draw, root=(2, -8, 0), body=(4, -22, 0), step=(0, 0.6), **_hands((-46, -20, 0), 64))
    over = P(hit, root=(2, -22, 0), body=(4, -40, 0), **_hands((-46, -10, 0), 64))
    settle = P(over, root=(2, -12, 0), body=(4, -24, 0))
    return strike([(0.0, draw, "lin"), (0.025, drive, "in"), (0.05, hit, "in"), (0.09, over, "out"),
                   (0.16, settle, "io"), (0.27, G2, "io")], 0.27)


def thrust_2h():
    chamber = P(G2, root=(0, 26, 0), body=(-4, 14, 0), rightLeg=(14, 0, 4), leftLeg=(-12, 0, -4), **_hands((8, -30, 0), 76))
    mid = P(chamber, root=(2, 8, 0), body=(8, 0, 0), scale={"rightArm": SMEAR, "leftArm": SMEAR}, **_hands((-14, -26, 0), 72))
    hit = P(G2, root=(2, -6, 0), body=(20, -8, 0), leftLeg=(-44, 0, -4), rightLeg=(38, 0, 4), step=(0, 1.8), look=(4, 0, 0),
            scale={"rightArm": (1, 1.06, 1), "leftArm": (1, 1.06, 1)}, **_hands((-28, -24, 0), 68))
    over = P(hit, root=(3, -8, 0), body=(24, -10, 0), step=(0, 2.0), scale={})
    hold = P(hit, body=(16, -6, 0), scale={})
    return strike([(0.0, chamber, "lin"), (0.025, mid, "in"), (0.05, hit, "in"), (0.08, over, "out"),
                   (0.14, hold, "out"), (0.27, G2, "io")], 0.27)


def cleave_2h():
    a = ca.cleave()
    return a


def rush_2h():
    hr = P(G2, root=(2, 16, 0), body=(-4, 22, 0), **WIDE, **_hands((-150, -6, 4), 34))
    ll = P(hr, root=(4, -10, 0), body=(14, -24, 0), **_hands((-46, -48, 0)))
    hl = P(hr, root=(2, -10, 0), body=(-4, -18, 0), **_hands((-150, 10, 0), 34))
    lr = P(hr, root=(4, 12, 0), body=(14, 22, 0), **_hands((-46, -36, 0), 70))
    return looped([(0.0, hr, "lin"), (0.05, ll, "in"), (0.1, hl, "out"), (0.15, lr, "in"), (0.2, hr, "out")], 0.2)


ARMS2 = dict(rightArm=(-50, -28, 0), leftArm=(-50, 40, 0))
POSES = [  # name, maker, two-handed (recovers to the grip)
    ("heavy_punch", heavy_punch, False), ("heavy_1h", heavy_1h, False), ("heavy_2h", heavy_2h, True),
    ("kick_front", lambda: _front(None, False), False), ("kick_side", lambda: _side(None, False), False),
    ("kick_front_2h", lambda: _front(ARMS2, True), True), ("kick_side_2h", lambda: _side(ARMS2, True), True),
    ("cut_2h", cut_2h, True), ("rising_2h", rising_2h, True), ("sweep_2h", sweep_2h, True), ("thrust_2h", thrust_2h, True),
    ("cleave_2h", cleave_2h, True), ("rush_2h", rush_2h, True),
]
NAMES = [n for n, _, _ in POSES]
POSE_IDS = {n: BASE + i for i, n in enumerate(NAMES)}
TWO = {n for n, _, t in POSES if t}
HEAVY = {"heavy_punch", "heavy_1h", "heavy_2h"}
AN = lambda n: f"animation.ab.mc_{n}"   # noqa: E731


def _recovery(anim, two):
    if not two:
        return ca.recovery(anim)
    keep = ca.G
    ca.G = G2   # recovery() aims at combat_anims.G: for a two-handed move, the grip
    try:
        return ca.recovery(anim)
    finally:
        ca.G = keep


def _shake():
    """Added on top of a heavy strike: the body trembles with power while the blow is held back (0.22 .. 0.92 s)."""
    on = "(query.anim_time > 0.22 && query.anim_time < 0.92 ? 1.0 : 0.0)"
    return {"loop": "hold_on_last_frame", "animation_length": 1.6, "bones": {
        "root": {"position": [f"math.sin(query.life_time * 2900.0) * 0.28 * {on}", 0, f"math.cos(query.life_time * 2300.0) * 0.28 * {on}"]}}}


def _stance_2h():
    """The fighting stance with both hands on the hilt. The grip eases on from the plain guard after another pose
    (variable.mc_g2t: when to start, set by the moves_c controller); walking never swings the arms apart."""
    import build
    st = json.loads(json.dumps(build.base_animations()["animation.ab.stance"]))
    gv = ca._static_values(G)
    g2 = ca._static_values(G2)
    B = "math.clamp((query.life_time - variable.mc_g2t) / 0.25, 0.0, 1.0)"
    S = "math.min(query.modified_move_speed, 0.75)"
    D = "query.modified_distance_moved * 38.17"
    R = f"math.clamp(({S} - 0.3) * 3.0, 0.0, 1.0)"
    br = "math.sin(query.life_time * 150.0)"
    swing = f"math.cos({D}) * 28.0 * {S} * (1.0 + {R} * 0.25)"   # the walk's arm swing (build.base_animations "move")
    idz = "(math.cos(query.life_time * 90.0) * 2.5 + 3.0)"       # the idle's outward arm sway

    def arm(bone, sign):
        a, b = gv[(bone, "rotation")], g2[(bone, "rotation")]
        ax = f"{ca._num(a[0])} + ({ca._num(b[0] - a[0])}) * {B}"
        ay = f"{ca._num(a[1])} + ({ca._num(b[1] - a[1])}) * {B}"
        return {"rotation": [f"{ax} + {br} * 2.0 {'-' if sign > 0 else '+'} {swing}", f"{ay} + math.cos(query.life_time * 190.0) * 1.5",
                             f"{'-' if sign > 0 else ''}{idz} * {B}"]}
    st["bones"]["rightArm"] = arm("rightArm", 1)
    st["bones"]["leftArm"] = arm("leftArm", -1)
    return st


def _attack_2h():
    """The plain melee swing with both hands: a short chop, the two arms together so the grip holds."""
    at = "math.sin(variable.attack_time * 180.0)"
    at2 = f"math.pow({at}, 2)"
    return {"loop": True, "bones": {
        "root": {"rotation": [0, f"-{at} * 14", 0]},
        "body": {"rotation": [f"{at} * 10", f"-{at} * 20", 0]},
        "rightArm": {"rotation": [f"-{at2} * 60 + {at} * 30", 0, 0]},
        "leftArm": {"rotation": [f"-{at2} * 60 + {at} * 30", 0, 0]}}}


def animations():
    out = {}
    for name, make, two in POSES:
        a = make()
        out[AN(name)] = a
        out[AN(f"recover_{name}")] = _recovery(a, two)
    out[AN("shake")] = _shake()
    out[AN("stance_2h")] = _stance_2h()
    out[AN("attack_2h")] = _attack_2h()
    return out


def controller():
    """Like the v2.1 pose controller: a pose hands over through the default state; recover_<pose> when it is cleared."""
    mine = lambda skip=None: [{n: f"{Q} == {POSE_IDS[n]}"} for n in NAMES if n != skip]   # noqa: E731
    states = {"default": {"transitions": mine()}}
    for n in NAMES:
        anims = [n, "shake"] if n in HEAVY else [n]
        states[n] = {"animations": anims, "transitions": [{f"r_{n}": f"{Q} == 0"}] + mine(n) + [{"default": f"{Q} != {POSE_IDS[n]}"}]}
        states[f"r_{n}"] = {"animations": [f"recover_{n}"],
                            "transitions": [{"default": f"{Q} != 0 || query.all_animations_finished || query.anim_time > 0.25"}]}
    return {"format_version": "1.10.0", "animation_controllers": {CTRL: {"initial_state": "default", "states": states}}}


def grip_clock():
    """pre_animation of a two-handed wielder: variable.mc_g2t is when the grip may close again. While one of its own
    two-handed moves plays (they recover onto the grip) it is already closed; during any other pose it waits until
    0.2 s after that pose is cleared (the shared recovery is going back to the plain guard meanwhile)."""
    two = " || ".join(f"{Q} == {POSE_IDS[n]}" for n in NAMES if n in TWO)
    return f"variable.mc_g2t = ({Q} == 0) ? variable.mc_g2t : (({two}) ? query.life_time - 1.0 : query.life_time + 0.2);"


def client(name, desc):
    """Adds the MOVES-C poses and controller to a fighter's client entity; a two-handed wielder gets its grip."""
    if name in SKIP or "pose_ctrl" not in desc.get("animations", {}):
        return
    an = desc["animations"]
    for n in NAMES:
        an[n] = AN(n)
        an[f"recover_{n}"] = AN(f"recover_{n}")
    an["shake"] = AN("shake")
    an["mc_ctrl"] = CTRL
    if "mc_ctrl" not in desc["scripts"]["animate"]:
        desc["scripts"]["animate"].append("mc_ctrl")
    if name in TWO_HANDED:
        pre = desc["scripts"].setdefault("pre_animation", [])
        pre[:] = [x for x in pre if "variable.mc_g2t" not in x] + [grip_clock()]
        an["stance"] = AN("stance_2h")
        an["attack"] = AN("attack_2h")


def build(RP):
    with open(os.path.join(RP, "animations", "moves_c.animation.json"), "w") as f:
        json.dump({"format_version": "1.10.0", "animations": animations()}, f, indent=1)
    with open(os.path.join(RP, "animation_controllers", "moves_c.animation_controllers.json"), "w") as f:
        json.dump(controller(), f, indent=1)


def apply_existing(RP, BP):
    """Patch the built packs in place: client entities (as build.client_entity would) and the ab:pose range."""
    for fn in sorted(os.listdir(os.path.join(RP, "entity"))):
        name = fn[:-len(".entity.json")]
        p = os.path.join(RP, "entity", fn)
        d = json.load(open(p))
        desc = d["minecraft:client_entity"]["description"]
        if desc.get("identifier", "").startswith("ab:") and "pose_ctrl" in desc.get("animations", {}):
            before = json.dumps(d)
            client(name, desc)
            if json.dumps(d) != before:
                with open(p, "w") as f:
                    json.dump(d, f, indent=1)
    for fn in sorted(os.listdir(os.path.join(BP, "entities"))):
        p = os.path.join(BP, "entities", fn)
        s = open(p).read()
        d = json.loads(s)
        pr = d["minecraft:entity"]["description"].get("properties", {}).get("ab:pose")
        if pr and pr["range"] == [0, 180]:
            import re
            s2, n = re.subn(r'("ab:pose": \{\s*"type": "int",\s*"range": \[\s*0,\s*)180(\s*\])', r"\g<1>255\g<2>", s)
            assert n == 1, fn
            open(p, "w").write(s2)


def js_block():
    return "{ " + ", ".join(f"{n.upper()}: {i}" for n, i in POSE_IDS.items()) + " }"


if __name__ == "__main__":
    import sys
    here = os.path.dirname(os.path.abspath(__file__))
    RP, BP = os.path.join(here, "..", "RP"), os.path.join(here, "..", "BP")
    build(RP)
    if "--patch" in sys.argv:
        apply_existing(RP, BP)
    print(len(NAMES), "poses", BASE, "..", BASE + len(NAMES) - 1, js_block())
