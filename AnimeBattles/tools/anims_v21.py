"""v2.1 fighters' own animations: Gogeta, Jiren, Goku Black, Saitama, Rimuru (human / Demon Lord), Sung Jinwoo,
Eren, Yoriichi, Kokushibo, Whitebeard. Built with the rig and baking tools of combat_anims (straight limbs, feet on the
floor, contact at ~0.05 s for strikes, held technique poses with Molang life).

These poses live in their own number range (ab:pose >= BASE) and play from their own animation controller
(controller.animation.ab.pose21), added only to the v2.1 fighters' client entities after the shared pose controller,
so the old pose table, its controller and every older fighter are untouched. The shared controller is only told to
step aside (go to its default state) while a pose >= BASE is set.

build.py calls: add_animations(animations) after the shared poses are built, add_controller(ac) after
pose_controller(), and client(name, description) for each fighter's client entity. main.js mirrors POSE_IDS in its
`// ===== v2.1 anims =====` block (check_script.py checks the two agree)."""
import combat_anims as ca
from combat_anims import P, G, N, strike, looped, mirrored, tremble, breathe, SMEAR, WIDE, READY1H, READY2H

BASE = 100
FIGHTERS = ["gogeta", "jiren", "goku_black", "saitama", "rimuru_human", "rimuru_demon_lord", "jinwoo", "eren", "yuta",
            "yoriichi", "kokushibo", "whitebeard"]
CTRL = "controller.animation.ab.pose21"
Q = "query.property('ab:pose')"


def _st(frames, length, **kw):
    return strike(frames, length, **kw)


def _mol(**kw):
    out = {}
    for k, v in kw.items():
        out.update(v)
    return out


def _arm_shake(bone, amp=1.5, f=2300.0):
    return {(bone, "rotation"): [f"math.sin(query.life_time * {f}) * {amp}", None, None]}


# ===================================================================================================== Eren
def er_bite():
    """Titan shift: the right hand comes up to the mouth, the head bows into it and he BITES; then the hand is flung
    down and away, the head snaps back and he screams as the lightning strikes (held, shaking)."""
    lift = P(N, body=(6, 0, 0), rightArm=(-120, -30, 0), leftArm=(-8, 0, -12), rightLeg=(6, 0, 5), leftLeg=(-6, 0, -5), look=(4, 0, 0))
    mouth = P(lift, body=(10, 0, 0), rightArm=(-146, -40, 0), look=(12, 0, 0))
    bite = P(mouth, body=(14, 0, 0), rightArm=(-150, -42, 0), leftArm=(-14, 0, -18), look=(18, 0, 0))
    tug = P(bite, body=(16, 0, 0), rightArm=(-140, -44, 0), look=(22, 0, 4))
    fling = P(N, body=(-14, 0, 0), rightArm=(-26, 0, 48), leftArm=(-20, 0, -40), rightLeg=(14, 0, 14), leftLeg=(-14, 0, -14),
              look=(-26, 0, 0), air=0.5, scale={"rightArm": SMEAR})
    scream = P(fling, body=(-18, 0, 0), rightArm=(-18, 0, 40), leftArm=(-18, 0, -40), look=(-30, 0, 0), air=0.8, scale={})
    hold = P(scream, body=(-14, 0, 0), air=0.6)
    mol = {**tremble(0.35, 3100, 2700), ("rightArm", "rotation"): [None, None, "math.sin(query.life_time * 2500.0) * 3"],
           ("leftArm", "rotation"): [None, None, "-math.sin(query.life_time * 2300.0) * 3"]}
    return _st([(0.0, P(N), "lin"), (0.12, lift, "out"), (0.22, mouth, "io"), (0.3, bite, "in"), (0.4, tug, "io"),
                (0.46, fling, "in3"), (0.56, scream, "out"), (0.75, hold, "io")], 0.75, hold_molang=mol)


def er_odm():
    """ODM flight: pitched forward like a diver, both blades trailing back and out, legs together behind."""
    fly = P(root=(38, 0, 0), body=(16, 0, 0), rightArm=(48, 0, 26), leftArm=(48, 0, -26), rightLeg=(14, 0, 3), leftLeg=(20, 0, -3),
            air=1.2, look=(-30, 0, 0))
    return _st([(0.0, G, "lin"), (0.1, fly, "out3"), (0.2, P(fly, rightArm=(52, 0, 30), leftArm=(52, 0, -30)), "io")], 0.2,
               hold_molang={("rightArm", "rotation"): [None, None, "math.sin(query.life_time * 900.0) * 4"],
                            ("leftArm", "rotation"): [None, None, "-math.sin(query.life_time * 900.0) * 4"]})


def er_spin():
    """ODM spin cut: a full turn in the air, both blades held out at the sides, carving through the nape."""
    out = dict(rightArm=(-70, 0, 78), leftArm=(-70, 0, -78))
    a = P(root=(10, 40, 0), body=(10, 10, 0), rightLeg=(18, 0, 6), leftLeg=(-10, 0, -6), air=1.0, head=(0, 0, 0), **out)
    b = P(a, root=(14, -80, 0), air=1.1, scale={"rightArm": SMEAR, "leftArm": SMEAR})
    c = P(a, root=(12, -200, 0), air=0.9, scale={})
    d = P(a, root=(6, -320, 0), body=(6, 10, 0), air=0.3)
    return _st([(0.0, a, "lin"), (0.05, b, "in"), (0.12, c, "lin"), (0.22, d, "out"), (0.3, P(G, head=(0, 0, 0)), "io")], 0.3)


def er_blades_x():
    """Dual blades: both swords raised high and wide, then scissored down across each other in front (an X)."""
    up = P(root=(0, 4, 0), body=(-8, 0, 0), rightArm=(-160, 0, 40), leftArm=(-160, 0, -40), **WIDE, look=(-4, 0, 0))
    hit = P(up, root=(3, 0, 0), body=(16, 0, 0), rightArm=(-60, -42, 0), leftArm=(-56, 42, 0), step=(0, 0.9),
            scale={"rightArm": SMEAR, "leftArm": SMEAR})
    over = P(hit, body=(18, 0, 0), rightArm=(-46, -48, 0), leftArm=(-42, 48, 0), scale={})
    return _st([(0.0, up, "lin"), (0.05, hit, "in"), (0.09, over, "out"), (0.2, P(over, body=(12, 0, 0)), "io")], 0.2)


def er_roar():
    """Titan roar: a breath drawn in, then the whole body thrown forward, arms swept back, jaw at the sky's edge."""
    inhale = P(N, body=(-12, 0, 0), rightArm=(-30, 0, 20), leftArm=(-30, 0, -20), rightLeg=(10, 0, 10), leftLeg=(-10, 0, -10), look=(-10, 0, 0))
    roar = P(N, root=(2, 0, 0), body=(26, 0, 0), rightArm=(34, 0, 26), leftArm=(34, 0, -26), rightLeg=(26, 0, 12), leftLeg=(-28, 0, -12),
             look=(-34, 0, 0), step=(0, 0.4))
    hold = P(roar, body=(23, 0, 0))
    return _st([(0.0, P(N), "lin"), (0.12, inhale, "out"), (0.2, roar, "in"), (0.35, hold, "io")], 0.35,
               hold_molang={**tremble(0.3), ("body", "rotation"): ["math.sin(query.life_time * 2800.0) * 1.5", None, None]})


def er_harden():
    """Hardened fist: the crystal fist raised high behind the shoulder, then hammered down and through."""
    up = P(root=(0, 30, 0), body=(-10, 26, 0), rightArm=(-176, 30, 24), leftArm=(-70, 30, -16), rightLeg=(14, 0, 5), leftLeg=(-16, 0, -5),
           look=(-4, 0, 0))
    hit = P(root=(3, -18, 0), body=(22, -26, 0), rightArm=(-76, 26, 0), leftArm=(16, 0, -28), leftLeg=(-38, 0, -6), rightLeg=(32, 0, 6),
            step=(0, 1.4), look=(6, 0, 0), scale={"rightArm": (1.15, 1.15, 1.15)})
    over = P(hit, body=(26, -30, 0), rightArm=(-66, 28, 0), scale={"rightArm": (1.1, 1.1, 1.1)})
    return _st([(0.0, up, "lin"), (0.05, hit, "in"), (0.09, over, "out"), (0.22, P(over, body=(20, -26, 0), scale={}), "io")], 0.22)


def _hook_frames():
    """Titan hook: the right arm swung wide from the side and round into the target, the whole trunk turning."""
    wide = P(root=(0, 34, 0), body=(4, 22, 0), rightArm=(-70, 60, 50), leftArm=(-60, 20, -20), **WIDE)
    hit = P(wide, root=(3, -24, 0), body=(14, -32, 0), rightArm=(-90, -14, 4), leftArm=(-20, 0, -30), step=(0, 1.0),
            scale={"rightArm": SMEAR})
    over = P(hit, root=(3, -30, 0), body=(16, -38, 0), rightArm=(-88, -24, 4), scale={})
    return [(0.0, wide, "lin"), (0.05, hit, "in"), (0.09, over, "out"), (0.15, P(over, body=(10, -30, 0)), "io"), (0.2, G, "io")]


def er_rumble():
    """The Rumbling: the Founding Titan stands tall, arms spread down and out, head raised: the walls answer."""
    up = P(N, body=(-8, 0, 0), rightArm=(-24, 0, 46), leftArm=(-24, 0, -46), rightLeg=(10, 0, 10), leftLeg=(-10, 0, -10), look=(-24, 0, 0))
    return _st([(0.0, P(N), "lin"), (0.25, up, "io"), (0.5, P(up, body=(-10, 0, 0)), "io")], 0.5, hold_molang={**breathe(2.0, 120), **tremble(0.12)})


# =================================================================================================== Gogeta
def gg_bbk():
    """Big Bang Kamehameha charge: side-on in a deep lunge, the right palm thrust out holding the Big Bang, the
    left hand cupped back at the left hip gathering the Kamehameha (shaking with power)."""
    base = P(root=(0, -28, 0), body=(2, -18, 0), rightArm=(-90, 34, 0), leftArm=(30, 18, -12), rightLeg=(28, 0, 8), leftLeg=(-30, 0, -8),
             look=(-2, 0, 0))
    return _st([(0.0, G, "lin"), (0.12, base, "out3"), (0.25, P(base, body=(3, -20, 0)), "io")], 0.25,
               hold_molang={**tremble(0.25), **_arm_shake("rightArm", 1.5), **_arm_shake("leftArm", 2, 2100.0)})


def gg_bbk_fire():
    """Big Bang Kamehameha release: the left hand swings up to join the right, both palms stacked, a long lunge."""
    start = P(root=(0, -28, 0), body=(2, -18, 0), rightArm=(-90, 34, 0), leftArm=(30, 18, -12), rightLeg=(28, 0, 8), leftLeg=(-30, 0, -8))
    shove = P(root=(3, -4, 0), body=(12, -4, 0), rightArm=(-98, 4, 0), leftArm=(-84, 18, 0), rightLeg=(34, 0, 9), leftLeg=(-36, 0, -9),
              step=(0, 1.2), look=(-4, 0, 0), scale={"rightArm": SMEAR, "leftArm": SMEAR})
    brace = P(shove, body=(8, -4, 0), step=(0, 0.9), scale={})
    return _st([(0.0, start, "lin"), (0.06, shove, "in"), (0.14, brace, "out"), (0.5, P(brace, body=(10, -4, 0)), "io")], 0.5, hold_molang=tremble(0.25))


def gg_stardust():
    """Stardust Breaker: both hands raised overhead turning the rainbow orb between them, then flung at the target
    (the throw lands as the orb leaves, 0.5 s in)."""
    up = P(N, body=(-8, 0, 0), rightArm=(-166, -6, -10), leftArm=(-166, 6, 10), rightLeg=(12, 0, 9), leftLeg=(-12, 0, -9), look=(-18, 0, 0))
    turn_a = P(up, rightArm=(-158, -16, 2), leftArm=(-172, 4, 18), body=(-10, 0, 4))
    turn_b = P(up, rightArm=(-172, -4, -18), leftArm=(-158, 16, -2), body=(-10, 0, -4))
    arch = P(up, body=(-16, 0, 0), rightArm=(-188, -6, -8), leftArm=(-188, 6, 8), look=(-22, 0, 0))
    throw = P(N, root=(3, 0, 0), body=(18, 0, 0), rightArm=(-84, -10, 0), leftArm=(-84, 10, 0), rightLeg=(26, 0, 8), leftLeg=(-30, 0, -8),
              step=(0, 1.0), look=(-6, 0, 0), scale={"rightArm": SMEAR, "leftArm": SMEAR})
    hold = P(throw, body=(12, 0, 0), rightArm=(-78, -10, 0), leftArm=(-78, 10, 0), scale={})
    return _st([(0.0, P(N), "lin"), (0.12, up, "out3"), (0.22, turn_a, "io"), (0.32, turn_b, "io"), (0.42, arch, "io"),
                (0.5, throw, "in"), (0.65, hold, "out")], 0.65, hold_molang=tremble(0.12))


def gg_soul():
    """Soul Punisher: both palms held up before the chest, cradling a sphere of light, then pushed out together."""
    cradle = P(N, body=(-4, 0, 0), rightArm=(-62, -22, 0), leftArm=(-62, 22, 0), rightLeg=(12, 0, 8), leftLeg=(-12, 0, -8), look=(6, 0, 0))
    push = P(cradle, root=(2, 0, 0), body=(10, 0, 0), rightArm=(-100, -12, 0), leftArm=(-100, 12, 0), rightLeg=(26, 0, 8), leftLeg=(-28, 0, -8),
             step=(0, 0.8), look=(-6, 0, 0), scale={"rightArm": SMEAR, "leftArm": SMEAR})
    hold = P(push, body=(7, 0, 0), rightArm=(-94, -12, 0), leftArm=(-94, 12, 0), scale={})
    return _st([(0.0, P(N), "lin"), (0.15, cradle, "out3"), (0.6, P(cradle, rightArm=(-66, -22, 0), leftArm=(-66, 22, 0)), "io"),
                (0.68, push, "in"), (0.85, hold, "out")], 0.85, hold_molang=tremble(0.15))


def gg_knee():
    """Punisher Drive: a flying knee driven in off the dash, body leaning back over it, arms flung back."""
    chamber = P(root=(-4, 10, 0), body=(-6, 6, 0), rightLeg=(-50, 0, 4), leftLeg=(18, 0, -3), rightArm=(20, 0, 26), leftArm=(-60, 20, -20), air=0.6)
    hit = P(chamber, root=(-8, 4, 0), body=(-14, 2, 0), rightLeg=(-96, 0, 0), leftLeg=(26, 0, -3), rightArm=(36, 0, 30), leftArm=(30, 0, -30),
            air=1.0, step=(0, 1.2), look=(10, 0, 0), scale={"rightLeg": (1, 1.1, 1)})
    over = P(hit, rightLeg=(-104, 0, 0), air=1.1, scale={})
    return _st([(0.0, chamber, "lin"), (0.05, hit, "in"), (0.08, over, "out"), (0.2, P(hit, air=0.4, scale={}), "io")], 0.2)


def gg_hammer():
    """Punisher Drive finisher: both fists clasped high overhead, then hammered down on the target from the air."""
    up = P(root=(-2, 0, 0), body=(-14, 0, 0), rightArm=(-176, -10, -8), leftArm=(-176, 10, 8), rightLeg=(14, 0, 5), leftLeg=(-14, 0, -5),
           air=1.4, look=(4, 0, 0))
    hit = P(up, root=(4, 0, 0), body=(28, 0, 0), rightArm=(-62, -16, 0), leftArm=(-62, 16, 0), rightLeg=(26, 0, 6), leftLeg=(-28, 0, -6),
            air=0.6, step=(0, 0.8), look=(14, 0, 0), scale={"rightArm": SMEAR, "leftArm": SMEAR})
    over = P(hit, body=(32, 0, 0), rightArm=(-52, -16, 0), leftArm=(-52, 16, 0), air=0.2, scale={})
    return _st([(0.0, up, "lin"), (0.05, hit, "in"), (0.1, over, "out"), (0.25, P(over, air=0), "io")], 0.25)


# ==================================================================================================== Jiren
CROSSED = dict(rightArm=(-62, -50, 0), leftArm=(-54, 50, 0))


def jr_meditate():
    """Meditation: arms folded on the chest, feet together, head bowed, eyes shut; perfectly still but breathing."""
    sit = P(N, body=(2, 0, 0), rightLeg=(2, 0, 2), leftLeg=(-2, 0, -2), look=(16, 0, 0), **CROSSED)
    return _st([(0.0, P(N), "lin"), (0.2, sit, "io"), (0.4, P(sit, look=(18, 0, 0)), "io")], 0.4, hold_molang=breathe(1.0, 90))


def jr_glare():
    """Power Impact: no gesture at all - just a glare. The head jolts forward, the chest swells, the air explodes."""
    st = P(N, rightArm=(-4, 0, 6), leftArm=(-4, 0, -6), rightLeg=(4, 0, 5), leftLeg=(-4, 0, -5))
    jolt = P(st, body=(5, 0, 0), look=(10, 0, 0))
    snap = P(st, body=(-3, 0, 0), look=(-6, 0, 0), rightArm=(-2, 0, 9), leftArm=(-2, 0, -9))
    return _st([(0.0, st, "lin"), (0.06, jolt, "in3"), (0.12, snap, "out3"), (0.3, P(st, look=(2, 0, 0)), "io")], 0.3)


def jr_punch():
    """Point-blank punch: no wind-up, no lunge - the right fist simply arrives, the body barely turning."""
    load = P(N, root=(0, 8, 0), rightArm=(-30, -10, 10), leftArm=(-6, 0, -8), rightLeg=(6, 0, 5), leftLeg=(-8, 0, -5))
    hit = P(load, root=(1, -8, 0), body=(4, -12, 0), rightArm=(-93, 22, 0), step=(0, 0.3), scale={"rightArm": (1, 1.14, 1)})
    over = P(hit, rightArm=(-94, 24, 0), body=(5, -14, 0), scale={"rightArm": (1, 1.05, 1)})
    return [(0.0, load, "lin"), (0.045, hit, "in"), (0.065, over, "out"), (0.11, P(load, step=(0, 0.3)), "io"), (0.15, G, "io")]


def jr_guard():
    """Unbreakable guard: arms locked across the chest, feet planted wide, chin down, glaring over the forearms."""
    hold = P(root=(1, 0, 0), body=(6, 0, 0), rightArm=(-84, -50, 0), leftArm=(-78, 50, 0), rightLeg=(18, 0, 12), leftLeg=(-18, 0, -12),
             look=(8, 0, 0))
    return _st([(0.0, P(N), "lin"), (0.08, hold, "out3"), (0.2, P(hold, body=(7, 0, 0)), "io")], 0.2, hold_molang=tremble(0.1))


def jr_blast():
    """Full Power Blast: fists pulled to the hips in a low crouch, the power gathering, then the right palm shoved
    straight out at the target (released 0.6 s in, as the beam fires)."""
    crouch = P(N, root=(0, 0, 0), body=(14, 0, 0), rightArm=(18, 0, 20), leftArm=(18, 0, -20), rightLeg=(18, 0, 13), leftLeg=(-18, 0, -13),
               look=(10, 0, 0))
    push = P(crouch, root=(2, -16, 0), body=(10, -18, 0), rightArm=(-94, 26, 0), leftArm=(20, 0, -22), rightLeg=(26, 0, 9), leftLeg=(-30, 0, -9),
             step=(0, 0.8), look=(-4, 0, 0), scale={"rightArm": SMEAR})
    hold = P(push, body=(8, -16, 0), scale={})
    return _st([(0.0, P(N), "lin"), (0.15, crouch, "out3"), (0.55, P(crouch, body=(16, 0, 0)), "io"), (0.62, push, "in"), (0.8, hold, "out")],
               0.8, hold_molang=tremble(0.2))


# =============================================================================================== Goku Black
def gb_lasso():
    """Divine Lasso (loop 0.2 s): the ki lash whirled up over the head and cracked down at the target, again and
    again; the left hand rests at the small of his back."""
    back = dict(leftArm=(24, 18, -4), rightLeg=(10, 0, 6), leftLeg=(-12, 0, -6))
    up = P(root=(0, 20, 0), body=(-6, 14, 0), rightArm=(-170, 16, 30), **back, look=(-6, 0, 0))
    over = P(up, rightArm=(-178, -10, 10), body=(-8, 6, 0))
    crack = P(up, root=(1, -8, 0), body=(10, -12, 0), rightArm=(-78, 16, 4), scale={"rightArm": SMEAR}, look=(2, 0, 0))
    follow = P(crack, rightArm=(-60, 12, 6), scale={})
    return looped([(0.0, up, "lin"), (0.05, over, "io"), (0.09, crack, "in"), (0.13, follow, "out"), (0.2, up, "io")], 0.2)


def gb_scythe():
    """Holy Wrath: the rose scythe of ki swung from far back on the right round to the left at head height, a hop
    carrying him through it."""
    wind = P(root=(0, 46, 0), body=(-4, 34, 0), rightArm=(-100, 66, 40), leftArm=(-30, 0, -30), rightLeg=(20, 0, 7), leftLeg=(-18, 0, -7))
    hit = P(wind, root=(2, -16, 0), body=(10, -30, 6), rightArm=(-112, -10, 10), leftArm=(10, 0, -36), air=0.6, step=(0, 1.0),
            scale={"rightArm": SMEAR})
    over = P(hit, root=(2, -36, 0), body=(12, -44, 8), rightArm=(-104, -34, 10), air=0.4, scale={})
    return _st([(0.0, wind, "lin"), (0.05, hit, "in"), (0.1, over, "out"), (0.22, P(over, air=0, body=(8, -36, 4)), "io")], 0.22)


def gb_scythe_back():
    """Rose blade backhand: from across the chest the knife-hand blade whips out to the right."""
    wind = P(root=(0, -34, 0), body=(6, -26, 0), rightArm=(-92, -58, 0), leftArm=(20, 10, -16), rightLeg=(20, 0, 6), leftLeg=(-22, 0, -6))
    hit = P(wind, root=(1, 12, 0), body=(6, 18, 0), rightArm=(-96, 56, 16), step=(0, 0.6), scale={"rightArm": SMEAR})
    over = P(hit, root=(1, 22, 0), body=(6, 26, 0), rightArm=(-90, 70, 24), scale={})
    return _st([(0.0, wind, "lin"), (0.05, hit, "in3"), (0.09, over, "out"), (0.2, P(over, rightArm=(-80, 56, 20)), "io")], 0.2)


def gb_kame():
    """Black Kamehameha charge: the cup at the right hip, but standing tall and unhurried, chin raised in contempt."""
    base = P(root=(0, 24, 0), body=(-6, 16, 0), rightArm=(26, -14, 10), leftArm=(-16, 56, 0), rightLeg=(14, 0, 5), leftLeg=(-12, 0, -5),
             look=(-10, 0, 0))
    return _st([(0.0, P(N), "lin"), (0.15, base, "out3"), (0.3, P(base, body=(-7, 17, 0)), "io")], 0.3,
               hold_molang={**breathe(1.0), **tremble(0.08)})


def gb_kame_fire():
    """Black Kamehameha release: both palms forward, but upright, leaning back a touch: no effort needed."""
    start = P(root=(0, 24, 0), body=(-6, 16, 0), rightArm=(26, -14, 10), leftArm=(-16, 56, 0), rightLeg=(14, 0, 5), leftLeg=(-12, 0, -5))
    out = P(root=(0, -4, 0), body=(-4, -4, 0), rightArm=(-92, -6, 0), leftArm=(-92, 18, 0), rightLeg=(16, 0, 6), leftLeg=(-18, 0, -6),
            step=(0, 0.3), look=(-10, 0, 0), scale={"rightArm": SMEAR, "leftArm": SMEAR})
    hold = P(out, body=(-5, -4, 0), scale={})
    return _st([(0.0, start, "lin"), (0.06, out, "in"), (0.14, hold, "out"), (0.5, P(hold, body=(-3, -4, 0)), "io")], 0.5, hold_molang=tremble(0.1))


def gb_blade():
    """Ki blade thrust: the knife-hand drawn back at the hip, then driven straight through; the other hand stays
    behind his back."""
    load = P(root=(0, 30, 0), body=(2, 22, 0), rightArm=(24, -10, 12), leftArm=(24, 18, -4), rightLeg=(14, 0, 5), leftLeg=(-14, 0, -5))
    hit = P(load, root=(2, -14, 0), body=(10, -20, 0), rightArm=(-92, 22, 0), leftLeg=(-30, 0, -5), rightLeg=(24, 0, 5), step=(0, 1.2),
            scale={"rightArm": (1, 1.15, 1)})
    over = P(hit, body=(12, -24, 0), rightArm=(-93, 26, 0), step=(0, 1.4), scale={"rightArm": (1, 1.05, 1)})
    return _st([(0.0, load, "lin"), (0.05, hit, "in"), (0.08, over, "out"), (0.2, P(over, body=(8, -18, 0), scale={}), "io")], 0.2)


# ================================================================================================== Saitama
def st_punch():
    """Normal Punch: no stance, no wind-up, deadpan - he just puts his right fist out, straight. The left arm hangs."""
    load = P(N, rightArm=(-24, 0, 6), leftArm=(0, 0, -5))
    hit = P(load, body=(2, -6, 0), rightArm=(-92, 6, 0), scale={"rightArm": (1, 1.08, 1)})
    over = P(hit, rightArm=(-93, 6, 0), scale={})
    return [(0.0, load, "lin"), (0.05, hit, "in"), (0.07, over, "out"), (0.2, P(over), "lin"), (0.3, P(N), "io")]


def st_cnp():
    """Consecutive Normal Punches (loop 0.12 s): both arms a blur of straight punches, stretched by the speed,
    while the rest of him stands there."""
    st = dict(rightLeg=(8, 0, 6), leftLeg=(-8, 0, -6), body=(3, 0, 0))
    k = [((-96, 14, 0), (-70, -4, 0)), ((-82, -6, 6), (-98, -18, 0)), ((-102, 0, 0), (-80, 6, 0)), ((-76, 10, 4), (-104, -6, 0))]
    fr = []
    for i, (r, l) in enumerate(k):
        fr.append((i * 0.03, P(N, rightArm=r, leftArm=l, scale={"rightArm": (1.3, 1.35, 1.3), "leftArm": (1.3, 1.35, 1.3)}, **st), "lin"))
    fr.append((0.12, fr[0][1], "lin"))
    return looped(fr, 0.12)


def st_windup():
    """Serious Punch wind-up: the right fist drawn back at shoulder height, the left arm out low to aim, the face
    serious for once; shaking with the effort of holding it."""
    base = P(root=(2, 40, 0), body=(6, 30, 0), rightArm=(-62, 72, 26), leftArm=(-46, 26, -10), rightLeg=(24, 0, 7), leftLeg=(-26, 0, -7),
             look=(6, 0, 0))
    return _st([(0.0, P(N), "lin"), (0.15, base, "out3"), (0.3, P(base, body=(7, 32, 0)), "io")], 0.3,
               hold_molang={**tremble(0.3), **_arm_shake("rightArm", 2.5, 2600.0)})


def st_serious():
    """Serious Punch: the fist driven out at full stretch, everything behind it, and held while the sky splits."""
    load = P(root=(2, 40, 0), body=(6, 30, 0), rightArm=(-62, 72, 26), leftArm=(-46, 26, -10), rightLeg=(24, 0, 7), leftLeg=(-26, 0, -7))
    hit = P(root=(4, -18, 0), body=(14, -30, 0), rightArm=(-96, 26, 0), leftArm=(24, 0, -26), leftLeg=(-40, 0, -6), rightLeg=(34, 0, 6),
            step=(0, 1.4), look=(2, 0, 0), scale={"rightArm": (1, 1.2, 1)})
    over = P(hit, body=(16, -34, 0), rightArm=(-97, 30, 0), scale={"rightArm": (1, 1.05, 1)})
    return _st([(0.0, load, "lin"), (0.04, hit, "in3"), (0.08, over, "out"), (0.3, P(over, body=(13, -30, 0), scale={}), "io")], 0.3,
               hold_molang=tremble(0.15))


def st_table():
    """Serious Table Flip: he crouches, grips the ground with both hands like a table edge, and heaves it up
    over his head."""
    grip = P(N, root=(2, 0, 0), body=(40, 0, 0), rightArm=(-44, -12, 8), leftArm=(-44, 12, -8), rightLeg=(18, 0, 13), leftLeg=(-18, 0, -13),
             look=(-30, 0, 0))
    heave = P(N, body=(-14, 0, 0), rightArm=(-168, -6, 14), leftArm=(-168, 6, -14), rightLeg=(12, 0, 10), leftLeg=(-12, 0, -10),
              look=(-16, 0, 0), air=0.4, scale={"rightArm": SMEAR, "leftArm": SMEAR})
    hold = P(heave, body=(-10, 0, 0), rightArm=(-160, -6, 16), leftArm=(-160, 6, -16), air=0, scale={})
    return _st([(0.0, P(N), "lin"), (0.12, grip, "out"), (0.28, P(grip, body=(44, 0, 0)), "io"), (0.36, heave, "in3"), (0.55, hold, "out")],
               0.55, hold_molang=tremble(0.12))


def st_hop():
    """Serious Side Hops (loop 0.3 s): little hops left and right, arms loose, faster than the eye."""
    mid = P(N, rightArm=(-8, 0, 16), leftArm=(-8, 0, -16), rightLeg=(4, 0, 6), leftLeg=(-4, 0, -6))
    left = P(mid, body=(2, 0, 8), rightLeg=(4, 0, 14), leftLeg=(-4, 0, -2), step=(-1.6, 0), air=0.0)
    right = P(mid, body=(2, 0, -8), rightLeg=(4, 0, 2), leftLeg=(-4, 0, -14), step=(1.6, 0), air=0.0)
    return looped([(0.0, left, "lin"), (0.075, P(mid, air=1.2), "out"), (0.15, right, "in"), (0.225, P(mid, air=1.2), "out"), (0.3, left, "in")], 0.3)


def st_ok():
    """'Ok.': he stands there, arms hanging, and tilts his head. That is all."""
    tilt = P(N, rightArm=(-2, 0, 4), leftArm=(-2, 0, -4), look=(4, 0, 12))
    return _st([(0.0, P(N), "lin"), (0.2, tilt, "io"), (0.4, P(tilt, look=(4, 0, 10)), "io")], 0.4, hold_molang=breathe(0.6, 80))


# ================================================================================================== Rimuru
def rm_iaido():
    """Iaido: crouched with the right hand on the hilt at the left hip, then the draw - one flat cut out to the
    right, the left hand pulling the scabbard back."""
    draw = P(root=(2, 24, 0), body=(14, 14, 0), rightArm=(-38, -42, -14), leftArm=(-26, 24, -2), rightLeg=(24, 0, 7), leftLeg=(-26, 0, -7),
             look=(-6, 0, 0))
    hit = P(draw, root=(2, -16, 0), body=(8, -26, 0), rightArm=(-20, 20, 82), leftArm=(14, 0, -18), step=(0, 1.0), scale={"rightArm": SMEAR})
    over = P(hit, root=(2, -24, 0), body=(8, -32, 0), rightArm=(-18, 44, 88), scale={})
    return _st([(0.0, draw, "lin"), (0.05, hit, "in3"), (0.09, over, "out"), (0.22, P(over, rightArm=(-26, 36, 76)), "io")], 0.22)


def rm_kesa():
    """Two-handed kesa-giri: the katana raised high over the right shoulder, then down across to the left hip."""
    up = P(READY2H, root=(0, 12, 0), body=(-8, 8, 0), rightArm=(-135, 15, 10), leftArm=(-135, 36, 2), look=(-4, 0, 0))
    hit = P(READY2H, root=(3, -14, 0), body=(18, -20, 0), rightArm=(-52, -30, 0), leftArm=(-54, -4, 0), step=(0, 0.9),
            scale={"rightArm": SMEAR, "leftArm": SMEAR})
    over = P(hit, body=(20, -24, 0), rightArm=(-40, -36, 0), leftArm=(-42, -10, 0), scale={})
    return _st([(0.0, up, "lin"), (0.05, hit, "in"), (0.09, over, "out"), (0.22, P(over, body=(14, -20, 0)), "io")], 0.22)


SWORD_DOWN = (16, 0, 12)   # the katana hand held low at his side, the blade sloping down and forward, out of the way


def rm_predator():
    """Predator: the free left arm stretched out with the hand spread open, the body leaning into it as everything
    in front is swallowed; the katana stays low in the right hand."""
    reach = P(N, root=(0, 14, 0), body=(6, 10, 0), leftArm=(-104, -18, 0), rightArm=SWORD_DOWN, rightLeg=(18, 0, 6), leftLeg=(-20, 0, -6),
              look=(-2, 0, 0), scale={"leftArm": (1.08, 1.08, 1.08)})
    pull = P(reach, body=(10, 10, 0), leftArm=(-100, -18, 0), step=(0, 0.3))
    return _st([(0.0, P(N), "lin"), (0.1, reach, "out3"), (0.3, pull, "io")], 0.3,
               hold_molang={**tremble(0.12), ("leftArm", "rotation"): [None, "math.sin(query.life_time * 700.0) * 4", None]})


def rm_cast():
    """Magic cast (Disintegration, Black Lightning, Hell Flare): calm and upright, the free left hand raised forward
    above the head, palm out to the target; the katana held low at his right side."""
    up = P(N, body=(-3, 6, 0), leftArm=(-138, -18, 0), rightArm=SWORD_DOWN, rightLeg=(6, 0, 5), leftLeg=(-8, 0, -5), look=(-6, 0, 0))
    return _st([(0.0, P(N), "lin"), (0.14, up, "out3"), (0.3, P(up, leftArm=(-136, -18, 0)), "io")], 0.3,
               hold_molang={**breathe(0.8), ("leftArm", "rotation"): ["math.sin(query.life_time * 1900.0) * 0.8", None, None]})


def rm_water():
    """Water Cutter: the free left hand swept flat out from across the chest, flinging the blade of water; the
    katana stays low in the right."""
    load = P(N, root=(0, 16, 0), body=(2, 14, 0), leftArm=(-80, 56, 0), rightArm=SWORD_DOWN, rightLeg=(10, 0, 5), leftLeg=(-12, 0, -5))
    hit = P(load, root=(0, -10, 0), body=(4, -14, 0), leftArm=(-84, -52, -10), step=(0, 0.4), scale={"leftArm": SMEAR})
    over = P(hit, leftArm=(-80, -64, -16), body=(4, -18, 0), scale={})
    return [(0.0, load, "lin"), (0.05, hit, "in3"), (0.08, over, "out"), (0.16, P(over, leftArm=(-60, -50, -12)), "io"), (0.25, G, "io")]


def rm_water_back():
    """Water Cutter, the return: the left hand whips back across from out wide - a second blade of water."""
    load = P(N, root=(0, -14, 0), body=(2, -16, 0), leftArm=(-82, -60, -14), rightArm=SWORD_DOWN, rightLeg=(10, 0, 5), leftLeg=(-12, 0, -5))
    hit = P(load, root=(0, 12, 0), body=(4, 14, 0), leftArm=(-86, 40, 0), step=(0, 0.4), scale={"leftArm": SMEAR})
    over = P(hit, leftArm=(-82, 52, 0), body=(4, 18, 0), scale={})
    return [(0.0, load, "lin"), (0.05, hit, "in3"), (0.08, over, "out"), (0.16, P(over, leftArm=(-62, 40, 0)), "io"), (0.25, G, "io")]


def rm_wing():
    """Demon Lord's wings: the wings thrown wide in one great beat, arms opened at his sides, lifting off."""
    open_ = P(N, body=(-6, 0, 0), rightArm=(-16, 0, 30), leftArm=(-16, 0, -30), rightLeg=(6, 0, 4), leftLeg=(-6, 0, -4), look=(-6, 0, 0), air=0.6)
    a = _st([(0.0, P(N), "lin"), (0.15, open_, "out3"), (0.4, P(open_, air=1.0), "io")], 0.4, hold_molang=breathe(1.2))
    a["bones"]["wings"] = {
        "rotation": {"0.0": [0, 0, 0], "0.1": [-22, 0, 0], "0.2": [18, 0, 0], "0.3": [-10, 0, 0],
                     "0.4": ["math.sin(query.life_time * 400.0) * 12", 0, 0]},
        "scale": {"0.0": [1, 1, 1], "0.15": [1.35, 1.15, 1], "0.4": ["1.25 + math.sin(query.life_time * 400.0) * 0.08", 1.1, 1]}}
    return a


# ================================================================================================== Jinwoo
def jw_x():
    """Dual daggers X-slash: both reverse-grip blades raised high and wide, then crossed down through the target."""
    up = P(root=(0, 6, 0), body=(-8, 2, 0), rightArm=(-150, 0, 46), leftArm=(-150, 0, -46), rightLeg=(18, 0, 6), leftLeg=(-20, 0, -6))
    hit = P(up, root=(4, 0, 0), body=(20, 0, 0), rightArm=(-58, -40, 0), leftArm=(-58, 40, 0), rightLeg=(28, 0, 7), leftLeg=(-32, 0, -7),
            step=(0, 1.2), scale={"rightArm": SMEAR, "leftArm": SMEAR})
    over = P(hit, body=(22, 0, 0), rightArm=(-44, -48, 0), leftArm=(-44, 48, 0), scale={})
    return _st([(0.0, up, "lin"), (0.05, hit, "in3"), (0.08, over, "out"), (0.18, P(over, body=(16, 0, 0)), "io")], 0.18)


def jw_open():
    """Dual daggers outward slash: the crossed blades torn apart and flung out wide to either side."""
    cross_ = P(root=(2, 0, 0), body=(12, 0, 0), rightArm=(-86, -46, 0), leftArm=(-86, 46, 0), rightLeg=(22, 0, 7), leftLeg=(-24, 0, -7))
    hit = P(cross_, body=(16, 0, 0), rightArm=(-52, 6, 76), leftArm=(-52, -6, -76), step=(0, 0.8), scale={"rightArm": SMEAR, "leftArm": SMEAR})
    over = P(hit, rightArm=(-40, 20, 84), leftArm=(-40, -20, -84), scale={})
    return _st([(0.0, cross_, "lin"), (0.05, hit, "in3"), (0.08, over, "out"), (0.18, P(over, rightArm=(-34, 14, 60), leftArm=(-34, -14, -60)), "io")], 0.18)


def jw_arise():
    """ARISE: standing still, the right hand stretched out low and slowly lifted, palm down, as the shadows climb
    out of the ground; head lowered, eyes on the dead."""
    out = P(N, root=(0, -8, 0), body=(2, -6, 0), rightArm=(-62, 18, 0), leftArm=(-4, 0, -8), rightLeg=(8, 0, 5), leftLeg=(-10, 0, -5), look=(10, 0, 0))
    lift = P(out, rightArm=(-112, 18, 0), body=(-2, -6, 0), look=(4, 0, 0))
    return _st([(0.0, P(N), "lin"), (0.15, out, "out3"), (0.55, lift, "io"), (0.7, P(lift, rightArm=(-116, 18, 0)), "io")], 0.7,
               hold_molang={**breathe(0.8), **tremble(0.06)})


def jw_authority():
    """Ruler's Authority: the palm shoved out, then raised (the foe is lifted by the invisible hand), held, and
    brought down hard (the slam, 0.45 s in)."""
    st = P(N, rightLeg=(12, 0, 6), leftLeg=(-14, 0, -6), leftArm=(-6, 0, -10))
    push = P(st, root=(0, -10, 0), body=(6, -10, 0), rightArm=(-94, 20, 0), step=(0, 0.3), scale={"rightArm": SMEAR})
    lift = P(push, body=(-4, -10, 0), rightArm=(-150, 20, 0), scale={})
    slam = P(push, body=(14, -10, 0), rightArm=(-40, 20, 0), look=(10, 0, 0), scale={"rightArm": SMEAR})
    return _st([(0.0, st, "lin"), (0.06, push, "in"), (0.3, lift, "io"), (0.42, P(lift, rightArm=(-156, 20, 0)), "io"), (0.47, slam, "in3"),
                (0.6, P(slam, body=(10, -10, 0), scale={}), "out")], 0.6, hold_molang=breathe(1.0))


def jw_domain():
    """Monarch's Domain: arms spread low with the palms to the ground, head lowered, the shadows flooding out."""
    down = P(N, body=(4, 0, 0), rightArm=(-38, 22, 28), leftArm=(-38, -22, -28), rightLeg=(14, 0, 11), leftLeg=(-14, 0, -11), look=(12, 0, 0))
    return _st([(0.0, P(N), "lin"), (0.15, down, "out3"), (0.35, P(down, body=(6, 0, 0)), "io")], 0.35, hold_molang={**tremble(0.15), **breathe(1.2)})


# ================================================================================================ Yoriichi
def yr_calm():
    """See-Through World: the calm stance - upright, the sword hanging relaxed in front, feet close, breathing slow."""
    calm = P(N, rightArm=(-22, -4, 6), leftArm=(-2, 0, -6), rightLeg=(8, 0, 3), leftLeg=(-6, 0, -3), look=(4, 0, 0))
    return _st([(0.0, P(N), "lin"), (0.3, calm, "io5"), (0.5, P(calm, look=(3, 0, 0)), "io")], 0.5, hold_molang=breathe(0.8, 60))


def yr_dance():
    """Sun Breathing, Dance: a full turn on the spot with the blade held flat at arm's length - a ring of fire."""
    a = P(root=(0, 40, 0), body=(6, 16, 0), rightArm=(-20, 10, 84), leftArm=(-30, 0, -40), rightLeg=(20, 0, 7), leftLeg=(-22, 0, -7),
          head=(0, 0, 0))
    b = P(a, root=(2, -70, 0), scale={"rightArm": SMEAR})
    c = P(a, root=(2, -190, 0), scale={})
    d = P(a, root=(1, -320, 0), body=(4, 12, 0))
    return _st([(0.0, a, "lin"), (0.05, b, "in"), (0.13, c, "lin"), (0.23, d, "out"), (0.32, P(READY1H, head=(0, 0, 0)), "io")], 0.32)


def yr_circle():
    """Sun Breathing, Clear Blue Sky / Burning Bones: the blade carried up in front, over the head and round behind
    in one vertical circle of flame, rising off the floor with it."""
    a = P(READY1H, root=(0, 10, 0), body=(6, 6, 0), rightArm=(24, -6, 14), leftArm=(-40, 20, -24))
    b = P(a, body=(-4, 6, 0), rightArm=(-90, -6, 10), air=0.5, scale={"rightArm": SMEAR})
    c = P(a, body=(-10, 6, 0), rightArm=(-180, -6, 0), air=1.0, scale={})
    d = P(a, body=(4, 6, 0), rightArm=(-270, -6, 12), air=0.8)
    e = P(a, body=(10, 6, 0), rightArm=(-330, -6, 14), air=0.2)
    return _st([(0.0, a, "lin"), (0.05, b, "in"), (0.11, c, "lin"), (0.17, d, "lin"), (0.24, e, "out"), (0.32, P(READY1H, rightArm=(-400, -14, 0)), "io")], 0.32)


def yr_thrust():
    """Sun Breathing, Sunflower Thrust: both hands on the hilt at the right hip, then one long low lunge, the point
    driven straight ahead."""
    chamber = P(root=(0, 30, 0), body=(4, 20, 0), rightArm=(20, -18, 14), leftArm=(-4, 54, 0), rightLeg=(14, 0, 5), leftLeg=(-14, 0, -5))
    hit = P(root=(3, -6, 0), body=(26, -8, 0), rightArm=(-26, -2, 0), leftArm=(-30, 22, 0), leftLeg=(-46, 0, -5), rightLeg=(40, 0, 5),
            step=(0, 2.0), scale={"rightArm": SMEAR, "leftArm": SMEAR})
    over = P(hit, body=(28, -10, 0), step=(0, 2.3), scale={})
    return _st([(0.0, chamber, "lin"), (0.05, hit, "in3"), (0.09, over, "out"), (0.24, P(over, body=(22, -8, 0)), "io")], 0.24)


def yr_flow():
    """Sun Breathing flowing cut: from low on the left the blade climbs to high right while he turns through it."""
    low = P(READY1H, root=(2, -34, 0), body=(16, -28, 0), rightArm=(-14, -46, 0), leftArm=(-36, 30, -12), rightLeg=(26, 0, 6), leftLeg=(-28, 0, -6))
    hit = P(low, root=(-2, 14, 0), body=(-8, 10, 0), rightArm=(-120, 20, 20), leftArm=(-20, 0, -40), rightLeg=(14, 0, 5), leftLeg=(-16, 0, -5),
            air=0.6, step=(0, 0.8), look=(-8, 0, 0), scale={"rightArm": SMEAR})
    over = P(hit, root=(-2, 20, 0), body=(-10, 14, 0), rightArm=(-128, 20, 20), air=0.8, scale={})
    return _st([(0.0, low, "lin"), (0.05, hit, "in"), (0.1, over, "out"), (0.24, P(over, air=0, body=(-2, 8, 0), rightArm=(-110, 14, 20)), "io")], 0.24)


# =============================================================================================== Kokushibo
KWIDE = dict(rightLeg=(30, 0, 12), leftLeg=(-32, 0, -12))


def kk_sweep():
    """Moon Breathing: a huge flat sweep from the left hip right round to the right, the long blade at full
    stretch, the stance very wide and low."""
    draw = P(root=(2, -48, 0), body=(10, -40, 0), rightArm=(-40, -62, 0), leftArm=(-20, 20, -24), **KWIDE)
    hit = P(draw, root=(2, -6, 0), body=(6, -4, 0), rightArm=(-12, 0, 90), leftArm=(-30, 0, -50), step=(0, 0.8), scale={"rightArm": SMEAR})
    over = P(hit, root=(2, 32, 0), body=(6, 30, 0), rightArm=(-12, 30, 92), scale={})
    return _st([(0.0, draw, "lin"), (0.05, hit, "in"), (0.11, over, "out"), (0.24, P(over, rightArm=(-20, 24, 80)), "io")], 0.24)


def kk_sweep_back():
    """Moon Breathing return sweep: from far out on the right the blade comes back flat across to the left."""
    wind = P(root=(2, 40, 0), body=(6, 34, 0), rightArm=(-14, 34, 90), leftArm=(-30, 0, -46), **KWIDE)
    hit = P(wind, root=(2, -10, 0), body=(10, -10, 0), rightArm=(-60, -30, 20), step=(0, 0.6), scale={"rightArm": SMEAR})
    over = P(hit, root=(2, -36, 0), body=(10, -34, 0), rightArm=(-50, -58, 4), scale={})
    return _st([(0.0, wind, "lin"), (0.05, hit, "in"), (0.1, over, "out"), (0.22, P(over, body=(8, -28, 0)), "io")], 0.22)


def kk_draw():
    """Moon Breathing draw-cut: crouched low with the hand on the hilt at the left hip, then the blade leaps out and
    up to high right in one stroke."""
    crouch = P(root=(2, -10, 0), body=(24, -6, 0), rightArm=(-34, -48, -14), leftArm=(-24, 26, 0), **KWIDE, look=(-12, 0, 0))
    hit = P(crouch, root=(-2, 12, 0), body=(-6, 10, 0), rightArm=(-110, 20, 20), leftArm=(10, 0, -30), step=(0, 1.0),
            look=(-6, 0, 0), scale={"rightArm": SMEAR})
    over = P(hit, rightArm=(-114, 20, 20), body=(-8, 12, 0), scale={})
    return _st([(0.0, crouch, "lin"), (0.05, hit, "in3"), (0.09, over, "out"), (0.24, P(over, body=(0, 8, 0), rightArm=(-100, 14, 20)), "io")], 0.24)


def kk_multi():
    """Moon Breathing, Perpetual Night (loop 0.15 s): the blade a fan of cuts at every height, the trunk
    whipping left and right behind it."""
    base = dict(**KWIDE, leftArm=(-30, 0, -40))
    a = P(root=(2, 14, 0), body=(4, 10, 0), rightArm=(-110, 20, 20), **base)
    b = P(root=(2, -24, 0), body=(10, -20, 0), rightArm=(-30, -50, 0), scale={"rightArm": SMEAR}, **base)
    c = P(root=(2, 20, 0), body=(6, 18, 0), rightArm=(-14, 30, 88), scale={"rightArm": SMEAR}, **base)
    d = P(root=(2, -30, 0), body=(8, -24, 0), rightArm=(-100, -50, 0), scale={}, **base)
    return looped([(0.0, a, "lin"), (0.035, b, "in"), (0.075, c, "in"), (0.11, d, "in"), (0.15, a, "io")], 0.15)


def kk_big():
    """Moon Breathing, Tenman Crescent Moon / Moonbow: both hands on the long branching blade, raised high over the
    right shoulder, then one vast diagonal sweep down to the left."""
    up = P(root=(-2, 14, 0), body=(-14, 10, 0), rightArm=(-140, 20, 15), leftArm=(-140, 44, 4), rightLeg=(18, 0, 9), leftLeg=(-20, 0, -9),
           look=(-6, 0, 0))
    hit = P(up, root=(4, -20, 0), body=(24, -26, 0), rightArm=(-50, -40, 0), leftArm=(-52, -12, 0), **KWIDE, step=(0, 1.2),
            scale={"rightArm": SMEAR, "leftArm": SMEAR})
    over = P(hit, root=(4, -30, 0), body=(28, -32, 0), rightArm=(-36, -50, 0), leftArm=(-38, -22, 0), scale={})
    return _st([(0.0, up, "lin"), (0.06, hit, "in"), (0.12, over, "out"), (0.3, P(over, body=(22, -28, 0)), "io")], 0.3)


def kk_stance():
    """See-Through World: the six eyes open; one hand on the hilt with the blade low and forward, a wide still stance."""
    st = P(N, root=(0, -12, 0), body=(6, -6, 0), rightArm=(-26, -14, 4), leftArm=(-6, 0, -14), rightLeg=(16, 0, 9), leftLeg=(-18, 0, -9),
           look=(2, 0, 0))
    return _st([(0.0, P(N), "lin"), (0.25, st, "io5"), (0.45, P(st, body=(5, -6, 0)), "io")], 0.45, hold_molang=breathe(0.8, 70))


# =============================================================================================== Whitebeard
def wb_grab():
    """Quake: the left hand reaches out and clutches the air itself, the right fist cocked back at the hip."""
    base = P(root=(2, 24, 0), body=(8, 20, 0), leftArm=(-96, -34, 0), rightArm=(34, -8, 20), rightLeg=(24, 0, 8), leftLeg=(-26, 0, -8),
             look=(-2, 0, 0))
    return _st([(0.0, G, "lin"), (0.1, base, "out3"), (0.22, P(base, leftArm=(-98, -32, 0)), "io")], 0.22,
               hold_molang={**tremble(0.25), ("leftArm", "rotation"): [None, None, "math.sin(query.life_time * 2700.0) * 2"]})


def wb_quake():
    """Quake punch: the right fist driven into the air beside the clutching left hand - the air cracks like glass."""
    load = P(root=(2, 24, 0), body=(8, 20, 0), leftArm=(-96, -34, 0), rightArm=(34, -8, 20), rightLeg=(24, 0, 8), leftLeg=(-26, 0, -8))
    hit = P(load, root=(3, -10, 0), body=(14, -18, 0), rightArm=(-94, 22, 0), leftArm=(-90, -14, -4), leftLeg=(-36, 0, -8), rightLeg=(30, 0, 8),
            step=(0, 1.0), scale={"rightArm": (1.12, 1.12, 1.12)})
    over = P(hit, body=(16, -22, 0), rightArm=(-95, 26, 0), scale={"rightArm": (1.05, 1.05, 1.05)})
    return _st([(0.0, load, "lin"), (0.05, hit, "in3"), (0.09, over, "out"), (0.3, P(over, body=(13, -18, 0), scale={}), "io")], 0.3,
               hold_molang=tremble(0.2))


def wb_bubble():
    """Quake Bubble: the right fist raised before his face, the white bubble of vibration swelling round it."""
    up = P(root=(0, 14, 0), body=(2, 10, 0), rightArm=(-124, -10, 8), leftArm=(-10, 0, -18), rightLeg=(18, 0, 7), leftLeg=(-20, 0, -7), look=(2, 0, 0))
    return _st([(0.0, G, "lin"), (0.12, up, "out3"), (0.25, P(up, rightArm=(-128, -10, 8)), "io")], 0.25,
               hold_molang={**tremble(0.2), **_arm_shake("rightArm", 2.0, 2900.0)})


def wb_twohand():
    """Sea-Quake: both hands seize the air in front of him and wrench it down and round - the whole world tilts."""
    grab = P(root=(0, 0, 0), body=(6, 0, 0), rightArm=(-100, -14, 0), leftArm=(-100, 14, 0), rightLeg=(22, 0, 12), leftLeg=(-22, 0, -12),
             look=(-4, 0, 0))
    wrench = P(grab, root=(2, -24, 0), body=(20, -20, 8), rightArm=(-50, -10, 0), leftArm=(-64, 30, 0), look=(6, 0, 0),
               scale={"rightArm": SMEAR, "leftArm": SMEAR})
    hold = P(wrench, body=(17, -20, 6), scale={})
    return _st([(0.0, G, "lin"), (0.1, grab, "out3"), (0.22, P(grab, rightArm=(-104, -16, 0), leftArm=(-104, 16, 0)), "io"),
                (0.3, wrench, "in3"), (0.5, hold, "out")], 0.5, hold_molang=tremble(0.3))


def wb_sweep():
    """Bisento sweep: the great blade swung round flat from his right side, both shoulders turning behind it."""
    wind = P(root=(0, 40, 0), body=(4, 30, 0), rightArm=(-30, 30, 64), leftArm=(-50, 30, -10), rightLeg=(22, 0, 8), leftLeg=(-24, 0, -8))
    hit = P(wind, root=(2, -10, 0), body=(8, -14, 0), rightArm=(-60, -10, 40), leftArm=(-40, 0, -30), step=(0, 0.8), scale={"rightArm": SMEAR})
    over = P(hit, root=(2, -30, 0), body=(10, -32, 0), rightArm=(-66, -30, 30), scale={})
    return _st([(0.0, wind, "lin"), (0.05, hit, "in"), (0.11, over, "out"), (0.26, P(over, body=(8, -26, 0)), "io")], 0.26)


def wb_chop():
    """Bisento chop (Gekishin): the bisento raised high in both hands and brought straight down, a hop behind it."""
    up = P(root=(-2, 10, 0), body=(-14, 6, 0), rightArm=(-172, -8, 0), leftArm=(-164, 20, 0), rightLeg=(14, 0, 6), leftLeg=(-16, 0, -6),
           air=0.6, look=(-6, 0, 0))
    hit = P(up, root=(3, 2, 0), body=(26, 0, 0), rightArm=(-56, -14, 0), leftArm=(-56, 16, 0), rightLeg=(30, 0, 8), leftLeg=(-34, 0, -8),
            air=0, step=(0, 1.0), look=(10, 0, 0), scale={"rightArm": SMEAR, "leftArm": SMEAR})
    crush = P(hit, body=(30, 0, 0), rightArm=(-48, -14, 0), leftArm=(-48, 16, 0), scale={})
    return _st([(0.0, up, "lin"), (0.06, hit, "in"), (0.1, crush, "out"), (0.3, P(crush, body=(26, 0, 0)), "io")], 0.3)


# ============================================================================================= registry
# name -> (maker, hold seconds before easing back to the guard; None = loop / held until the script clears it)
QH = ca.QUICK_HOLD
POSES = [
    # Eren
    ("er_bite", er_bite, 1.6), ("er_odm", er_odm, 1.0), ("er_spin", er_spin, QH), ("er_blades_x", er_blades_x, QH),
    ("er_roar", er_roar, 1.0), ("er_harden", er_harden, 0.2), ("er_hook", lambda: _st(_hook_frames(), 0.2), QH),
    ("er_hook_l", lambda: _st(mirrored(_hook_frames()), 0.2), QH), ("er_rumble", er_rumble, 1.4),
    # Gogeta
    ("gg_bbk", gg_bbk, 1.4), ("gg_bbk_fire", gg_bbk_fire, 0.6), ("gg_stardust", gg_stardust, 0.6), ("gg_soul", gg_soul, 0.6),
    ("gg_knee", gg_knee, QH), ("gg_hammer", gg_hammer, QH),
    # Jiren
    ("jr_meditate", jr_meditate, 2.4), ("jr_glare", jr_glare, 0.3), ("jr_punch_r", lambda: _st(jr_punch(), 0.15), QH),
    ("jr_punch_l", lambda: _st(mirrored(jr_punch()), 0.15), QH), ("jr_guard", jr_guard, 1.8), ("jr_blast", jr_blast, 0.6),
    # Goku Black
    ("gb_lasso", gb_lasso, None), ("gb_scythe", gb_scythe, QH), ("gb_scythe_back", gb_scythe_back, QH), ("gb_kame", gb_kame, 1.2),
    ("gb_kame_fire", gb_kame_fire, 0.6), ("gb_blade", gb_blade, QH),
    # Saitama
    ("st_punch", lambda: _st(st_punch(), 0.3), QH), ("st_punch_l", lambda: _st(mirrored(st_punch(), keep_last_guard=False), 0.3), QH),
    ("st_cnp", st_cnp, None), ("st_windup", st_windup, 1.0), ("st_serious", st_serious, 0.6), ("st_table", st_table, 0.6),
    ("st_hop", st_hop, None), ("st_ok", st_ok, 0.6),
    # Rimuru
    ("rm_iaido", rm_iaido, QH), ("rm_kesa", rm_kesa, QH), ("rm_predator", rm_predator, 0.6), ("rm_cast", rm_cast, 1.2),
    ("rm_water", lambda: _st(rm_water(), 0.25), QH), ("rm_water_l", lambda: _st(rm_water_back(), 0.25), QH), ("rm_wing", rm_wing, 0.8),
    # Jinwoo
    ("jw_x", jw_x, QH), ("jw_open", jw_open, QH), ("jw_arise", jw_arise, 0.8), ("jw_authority", jw_authority, 0.4), ("jw_domain", jw_domain, 0.4),
    # Yoriichi
    ("yr_calm", yr_calm, 3.0), ("yr_dance", yr_dance, QH), ("yr_circle", yr_circle, QH), ("yr_thrust", yr_thrust, QH), ("yr_flow", yr_flow, QH),
    # Kokushibo
    ("kk_sweep", kk_sweep, QH), ("kk_sweep_back", kk_sweep_back, QH), ("kk_draw", kk_draw, QH), ("kk_multi", kk_multi, None),
    ("kk_big", kk_big, 0.2), ("kk_stance", kk_stance, 3.0),
    # Whitebeard
    ("wb_grab", wb_grab, 0.6), ("wb_quake", wb_quake, 0.3), ("wb_bubble", wb_bubble, 0.6), ("wb_twohand", wb_twohand, 0.4),
    ("wb_sweep", wb_sweep, QH), ("wb_chop", wb_chop, 0.2),
]


def _unwrap(anim):
    """A spin ends a whole turn round (root yaw -320, an arm at -330): wrap the last key back into -180..180 a hair
    after the unwrapped one, so the hold and the return to the guard take the short way (no reverse whirl)."""
    for bone, ch, i in (("root", "rotation", 1), ("rightArm", "rotation", 0), ("leftArm", "rotation", 0)):
        keys = anim["bones"].get(bone, {}).get(ch)
        if not isinstance(keys, dict):
            continue
        last = max(keys, key=float)
        v = keys[last]
        if isinstance(v, list) and isinstance(v[i], (int, float)) and abs(v[i]) > 180:
            w = list(v)
            w[i] = ca._num((v[i] + 180) % 360 - 180)
            t = float(last)
            keys[ca._key(t - 0.002)] = v
            keys[last] = w
            anim["bones"][bone][ch] = dict(sorted(keys.items(), key=lambda kv: float(kv[0])))
    return anim


NAMES = [n for n, _, _ in POSES]
POSE_IDS = {n: BASE + i for i, n in enumerate(NAMES)}
MELEE = [n for n, _, h in POSES if h == QH]


def add_animations(animations):
    """animation.ab.<pose> (settled back to the guard after its hold) and animation.ab.recover_<pose> for every v2.1 pose."""
    for name, make, hold in POSES:
        a = _unwrap(make())
        if hold is not None and a.get("loop") == "hold_on_last_frame":
            a = ca.settle(a, hold)
        animations[f"animation.ab.{name}"] = a
        animations[f"animation.ab.recover_{name}"] = ca.recovery(a)


def add_controller(ac):
    """The v2.1 pose controller, and the shared one told to stand aside while a v2.1 pose is set."""
    main = ac["animation_controllers"]["controller.animation.ab.pose"]["states"]
    for sn, st in main.items():
        if sn != "default":
            st["transitions"].append({"default": f"{Q} >= {BASE}"})
    # O(n): a pose hands over through the default state (one frame) instead of listing every other pose
    states = {"default": {"transitions": [{n: f"{Q} == {POSE_IDS[n]}"} for n in NAMES]}}
    for n in NAMES:
        states[n] = {"animations": [n], "transitions": [{f"r_{n}": f"{Q} == 0"}, {"default": f"{Q} != {POSE_IDS[n]}"}]}
        states[f"r_{n}"] = {"animations": [f"recover_{n}"],
                            "transitions": [{"default": f"{Q} != 0 || query.all_animations_finished || query.anim_time > 0.25"}]}
    ac["animation_controllers"][CTRL] = {"initial_state": "default", "states": states}


def client(name, desc):
    """Adds the v2.1 poses and their controller to a v2.1 fighter's client entity (after the shared pose controller)."""
    if name not in FIGHTERS:
        return
    an = desc["animations"]
    for n in NAMES:
        an[n] = f"animation.ab.{n}"
        an[f"recover_{n}"] = f"animation.ab.recover_{n}"
    an["pose21"] = CTRL
    desc["scripts"]["animate"].append("pose21")


def js_block():
    """The POSE ids as main.js declares them (Object.assign(POSE, {...}) in the v2.1 anims block)."""
    return "Object.assign(POSE, { " + ", ".join(f"{n.upper()}: {i}" for n, i in POSE_IDS.items()) + " });"


if __name__ == "__main__":
    d = {}
    add_animations(d)
    print(len(NAMES), "poses", BASE, "..", BASE + len(NAMES) - 1)
    print(js_block())
