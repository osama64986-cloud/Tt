"""Mahoraga's own animations: the Divine General as a fighter (ab:mahoraga_general) and as the shikigami Sukuna and
Megumi summon (ab:mahoraga, a creature: constructs.CREATURES["mahoraga"]).

The model (summons.mahoraga) has a rig of its own, not the fighters' player rig: hips (carrying the legs and the
torso), a torso that bends at the waist, arms that bend at the elbow (rightFore / leftFore; the Sword of
Extermination grows out of the right forearm, bone "sword") and legs that bend at the knee (rightShin / leftShin).
So it gets its own set: a heavy walk / run, an idle with the wheel, a boxer's guard, jab, cross, hooks, uppercut,
body blow, a two-handed hammer and a barrage, the sword drawn (it slides out of the forearm) and sheathed, a
horizontal cleave, a backhand cleave, an overhead cleave and a thrust, the wheel turning as it adapts, a block and
hit reactions.

How it fights (Jujutsu Kaisen, Shibuya: against Sukuna, and summoned against Megumi): a hulking boxer that walks
straight through attacks; huge straight punches and hooks that send Sukuna through buildings, a hammering two-hand
blow from above, a storm of blows; the Sword of Extermination on its right forearm for a cleaving, positive-energy
cut when blows are not enough; and the wheel above its head turning with a heavy clang each time it adapts.

FIGHTER (ab:mahoraga_general): its client entity (build.client_entity -> client()) drops the shared pose controller
and plays these instead: a locomotion layer (idle <-> guard by ab:stance, walk / run by speed, smoothed in
pre_animation), and its own pose controller (controller.animation.ab.maho, crossfading every pose in and out) that
reads the SAME ab:pose numbers the script sets for every fighter (5 jab, 6 cross, 8 hook, 9 uppercut, 7 body blow,
10 hammer, 11 barrage, 37 overhead cleave, 45 / 60 horizontal cleave, 28 backhand cleave, 38 thrust, 22 wheel ...)
plus two of its own, MAHO_DRAW and MAHO_SHEATH (POSE_IDS). Any other pose falls back to a neutral power stance.
The sword is out after a sword pose or the draw, and back in the arm after a fist pose or the sheath
(variable.maho_want, pre_animation): it extends out of the forearm with an overshoot, or slides back in.

CREATURE (ab:mahoraga): creature_spec() gives constructs.CREATURES its anims / poses / walk: "idle" (always on, the
stance the walk and the poses are laid over), "walk", "atk1" (jab - cross - hook), "atk2" (hammer then uppercut),
"special" (the sword drawn, an overhead cleave, the sword back in), "barrage"; ab:pose 1 atk1, 2 atk2, 3 special,
7 barrage. Its sword grows out as it appears and slides back in a moment later.
"""
import math

FPS = 30.0
BONES = ["root", "hips", "body", "head", "rightArm", "leftArm", "rightFore", "leftFore",
         "rightLeg", "leftLeg", "rightShin", "leftShin"]
# model-space pivots (summons.mahoraga), +x is Mahoraga's right, it faces -z
PIV = {"root": (0, 0, 0), "hips": (0, 17.5, 0), "body": (0, 20, 0), "head": (0, 41, 0),
       "rightArm": (10.6, 37, 0), "leftArm": (-10.6, 37, 0), "rightFore": (10.6, 27, 0), "leftFore": (-10.6, 27, 0),
       "rightLeg": (3.1, 17, 0), "leftLeg": (-3.1, 17, 0), "rightShin": (3.1, 9.5, 0), "leftShin": (-3.1, 9.5, 0)}
PARENT = {"hips": "root", "body": "hips", "head": "body", "rightArm": "body", "leftArm": "body", "rightFore": "rightArm",
          "leftFore": "leftArm", "rightLeg": "hips", "leftLeg": "hips", "rightShin": "rightLeg", "leftShin": "leftLeg"}
CREATURE_K = 2.1     # the shikigami's size (constructs.CREATURES["mahoraga"]["size"])
P_ = "query.property('ab:pose')"
LT = "query.life_time"

EASE = {
    "lin": lambda u: u,
    "in": lambda u: u * u,
    "in3": lambda u: u * u * u,
    "out": lambda u: 1 - (1 - u) ** 2,
    "out3": lambda u: 1 - (1 - u) ** 3,
    "io": lambda u: u * u * (3 - 2 * u),
    "io5": lambda u: u * u * u * (u * (u * 6 - 15) + 10),
    "back": lambda u: 1 + 2.70158 * (u - 1) ** 3 + 1.70158 * (u - 1) ** 2,
}


# ------------------------------------------------------------------------------------------------- poses
def _pose(rot, step=0.0, side=0.0, air=0.0, head=None, scale=None):
    return {"rot": {b: tuple(float(x) for x in rot.get(b, (0, 0, 0))) for b in BONES if b != "head"},
            "step": float(step), "side": float(side), "air": float(air), "head": head, "scale": dict(scale or {})}


def P(base, step=None, side=None, air=None, head=False, scale=None, **rot):
    """A full-body pose from `base` with some bones changed. step: forward (model units), air: lift above the floor
    (the feet are kept on the floor otherwise), head: an absolute head rotation (default: counter-turned so the
    face stays on the target), scale: {bone: (x, y, z)}."""
    r = dict(base["rot"])
    for k, v in rot.items():
        assert k in BONES and k != "head", k
        r[k] = tuple(float(x) for x in v)
    return {"rot": r, "step": base["step"] if step is None else float(step), "side": base["side"] if side is None else float(side),
            "air": base["air"] if air is None else float(air), "head": base["head"] if head is False else head,
            "scale": dict(base["scale"] if scale is None else scale)}


# Relaxed standing (out of combat): tall, a little forward, arms hanging with a slight bend, fists loose.
IDLE = _pose({"body": (4, 0, 0), "rightArm": (-6, -4, 7), "leftArm": (-6, 4, -7), "rightFore": (-14, 0, 0), "leftFore": (-14, 0, 0),
              "rightLeg": (-2, 0, 3), "leftLeg": (2, 0, -3), "rightShin": (3, 0, 0), "leftShin": (3, 0, 0)})
# The boxer's guard (orthodox: left side leading, the sword arm behind): bladed, knees bent, chin down, both forearms
# up so the fists sit before the chest and chin - the upper arms hang down and forward, never held out level.
GUARD = _pose({"root": (0, 20, 0), "hips": (0, 0, 0), "body": (9, 6, 0),
               "leftArm": (-34, 16, -6), "leftFore": (-92, 0, 0), "rightArm": (-22, -20, 8), "rightFore": (-108, 0, 0),
               "leftLeg": (-18, 0, -4), "leftShin": (14, 0, 0), "rightLeg": (12, 0, 5), "rightShin": (12, 0, 0)})
# The same guard with the blade out: the sword arm lower, the forearm forward so the blade points at the enemy.
GUARD_SW = P(GUARD, rightArm=(-14, -6, 14), rightFore=(-62, 0, 0))


# ------------------------------------------------------------------------------------------------- rig math
def _mat(rx, ry, rz):
    """Bone rotation as the preview renders it (three.js, Euler ZYX of (-x, -y, z) degrees)."""
    a, b, c = math.radians(-rx), math.radians(-ry), math.radians(rz)
    ca, sa, cb, sb, cc, sc = math.cos(a), math.sin(a), math.cos(b), math.sin(b), math.cos(c), math.sin(c)
    Rx = ((1, 0, 0), (0, ca, -sa), (0, sa, ca))
    Ry = ((cb, 0, sb), (0, 1, 0), (-sb, 0, cb))
    Rz = ((cc, -sc, 0), (sc, cc, 0), (0, 0, 1))
    return _mm(_mm(Rz, Ry), Rx)


def _mm(A, B):
    return tuple(tuple(sum(A[i][k] * B[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def _mv(A, v):
    return tuple(sum(A[i][k] * v[k] for k in range(3)) for i in range(3))


def world(rot, root_pos=(0, 0, 0)):
    """{bone: (R, origin)}: world rotation and the world position of the bone's pivot."""
    out = {}
    for b in BONES:
        r = rot.get(b, (0, 0, 0))
        M = _mat(*r)
        if b == "root":
            out[b] = (M, (PIV[b][0] + root_pos[0], PIV[b][1] + root_pos[1], PIV[b][2] + root_pos[2]))
            continue
        pr = PARENT[b]
        PM, po = out[pr]
        off = tuple(PIV[b][i] - PIV[pr][i] for i in range(3))
        w = _mv(PM, off)
        out[b] = (_mm(PM, M), tuple(po[i] + w[i] for i in range(3)))
    return out


def point(W, bone, p):
    M, o = W[bone]
    v = _mv(M, tuple(p[i] - PIV[bone][i] for i in range(3)))
    return tuple(o[i] + v[i] for i in range(3))


FOOT = {s: [(x, y, z) for x in (sx - 2.7, sx + 2.7) for y in (0.0,) for z in (-3.9, 2.9)]
        for s, sx in (("right", 3.1), ("left", -3.1))}


def lowest_foot(rot):
    W = world(rot)
    return min(point(W, f"{s}Shin", p)[1] for s in ("right", "left") for p in FOOT[s])


# ------------------------------------------------------------------------------------------------- baking
def _num(x, nd=2):
    v = round(float(x), nd)
    return int(v) if v == int(v) else v


def _key(t):
    return str(round(t, 4))


def _interp(seq, t, loop_len=None):
    """seq: [(time, values, ease)] -> values at t (eased toward each key by that key's ease)."""
    if loop_len is not None:
        t = t % loop_len if t < loop_len else loop_len
    if t <= seq[0][0]:
        return seq[0][1]
    for (t0, v0, _), (t1, v1, e) in zip(seq, seq[1:]):
        if t <= t1:
            u = 0.0 if t1 <= t0 else (t - t0) / (t1 - t0)
            k = EASE[e](u)
            return tuple(a + (b - a) * k for a, b in zip(v0, v1))
    return seq[-1][1]


def _simplify(samples, tol):
    if len(samples) <= 2:
        return samples
    keep, a, j = [samples[0]], 0, 2
    while j < len(samples):
        ta, va = samples[a]
        tj, vj = samples[j]
        ok = True
        for k in range(a + 1, j):
            tk, vk = samples[k]
            u = (tk - ta) / (tj - ta)
            if any(abs(x0 + (x1 - x0) * u - xk) > tol for x0, x1, xk in zip(va, vj, vk)):
                ok = False
                break
        if not ok:
            keep.append(samples[j - 1])
            a = j - 1
        j += 1
    keep.append(samples[-1])
    return keep


def bake(frames, length, loop=False, k=1.0, molang=None, head=True, sword=None):
    """frames: [(time, pose, ease)] -> Bedrock bones. The feet are solved onto the floor every frame (plus `air`),
    the head is counter-turned so the face stays on the target (head=False leaves the head alone), k scales the
    positions (the creature is 2.1x). molang: {(bone, channel): [expr|None]*3} added on top of every key (held life).
    sword: [(time, scale, ease)] for the sword bone's length (the blade sliding out of / into the forearm)."""
    assert frames[0][0] == 0.0 and abs(frames[-1][0] - length) < 1e-9, (frames[0][0], frames[-1][0], length)
    n = int(round(length * FPS))
    times = sorted({round(i / FPS, 4) for i in range(n + 1) if i / FPS < length - 1e-6} | {round(f[0], 4) for f in frames})
    LL = length if loop else None
    rseq = {b: [(t, p["rot"][b], e) for t, p, e in frames] for b in BONES if b != "head"}
    oseq = [(t, (p["step"], p["side"], p["air"]), e) for t, p, e in frames]
    habs = any(p["head"] is not None for _, p, _ in frames)
    hseq = [(t, tuple(p["head"] or (0, 0, 0)), e) for t, p, e in frames]
    sbones = sorted({b for _, p, _ in frames for b in p["scale"]})
    sseq = {b: [(t, p["scale"].get(b, (1, 1, 1)), e) for t, p, e in frames] for b in sbones}
    tracks = {}
    for t in times:
        R = {b: _interp(rseq[b], t, LL) for b in rseq}
        step, side, air = _interp(oseq, t, LL)
        ground = -lowest_foot(R)
        vals = {(b, "rotation"): R[b] for b in R}
        vals[("root", "position")] = (-side * k, (ground + air) * k, -step * k)
        if head:
            if habs:
                vals[("head", "rotation")] = _interp(hseq, t, LL)
            else:
                ro, hi, bo = R["root"], R["hips"], R["body"]
                vals[("head", "rotation")] = (max(-35, min(35, -(ro[0] + hi[0] + bo[0]) * 0.8)),
                                              max(-70, min(70, -(ro[1] + hi[1] + bo[1]) * 0.85)), -(ro[2] + hi[2] + bo[2]) * 0.6)
        for b in sbones:
            vals[(b, "scale")] = _interp(sseq[b], t, LL)
        if sword:
            s = _interp([(a, (v,), e) for a, v, e in sword], t, LL)[0]
            vals[("sword", "scale")] = (0.25 + 0.75 * min(1.0, s), max(0.02, s), 0.25 + 0.75 * min(1.0, s))
        for kk, v in vals.items():
            tracks.setdefault(kk, []).append((t, v))
    bones = {}
    for (b, ch), smp in tracks.items():
        tol = 0.3 if ch == "rotation" else (0.03 if ch == "position" else 0.01)
        mol = (molang or {}).get((b, ch))
        if all(max(abs(x - y) for x, y in zip(v, smp[0][1])) < 1e-6 for _, v in smp) and not mol:
            bones.setdefault(b, {})[ch] = [_num(x) for x in smp[0][1]]  # (kept even at rest: the pose owns the bone)
            continue
        smp = _simplify(smp, tol)
        out = {}
        for t, v in smp:
            out[_key(t)] = [(f"{_num(x)} + {m}" if m else _num(x)) for x, m in zip(v, mol)] if mol else [_num(x) for x in v]
        bones.setdefault(b, {})[ch] = out
    return bones


def strike(frames, length, **kw):
    """A one-shot pose (held on its last frame, which is the guard it returns to)."""
    return {"loop": "hold_on_last_frame", "animation_length": length, "override_previous_animation": True,
            "bones": bake(frames, length, **kw)}


def looped(frames, length, **kw):
    return {"loop": True, "animation_length": length, "override_previous_animation": True,
            "bones": bake(frames, length, loop=True, **kw)}


SMEAR = (1.0, 1.1, 1.0)   # a fist stretched a touch along the punch at the instant of contact


# ================================================================================================ the moves
# Contact frames sit at the tick the script deals the blow (MOVES[..].at in main.js: Mahoraga's own timing, a heavier
# wind-up than the fighters' 1 tick): jab / cross 0.1 s, hook / body / uppercut 0.15 s, hammer 0.3 s, cuts 0.15-0.25 s.
def m_jab(g=GUARD):
    """Left jab: a short load, the lead fist snapped straight out at the head, the shoulder rolled over it, back."""
    load = P(g, root=(0, 24, 0), body=(10, 8, 0), leftArm=(-40, 18, -8), leftFore=(-100, 0, 0))
    hit = P(g, root=(0, 34, 0), body=(13, 10, 2), leftArm=(-88, 8, 0), leftFore=(-6, 0, 0), rightArm=(-26, -22, 6),
            rightFore=(-112, 0, 0), leftLeg=(-22, 0, -4), leftShin=(10, 0, 0), step=1.2, scale={"leftFore": SMEAR})
    over = P(hit, root=(0, 35, 0), leftArm=(-90, 7, 0), leftFore=(-4, 0, 0), scale={})
    return [(0.0, load, "lin"), (0.1, hit, "in"), (0.16, over, "out"), (0.42, P(g, step=0.0), "io")], 0.42


def m_cross(g=GUARD):
    """Right cross: the rear foot drives, hips and shoulders whip round, the right fist straight through the target."""
    load = P(g, root=(0, 28, 0), body=(10, 12, 0), rightArm=(-18, -18, 10), rightFore=(-118, 0, 0), rightLeg=(16, 0, 5))
    hit = P(g, root=(2, -8, 0), hips=(0, -6, 0), body=(14, -12, -2), rightArm=(-90, -10, 0), rightFore=(-4, 0, 0),
            leftArm=(-40, 22, -4), leftFore=(-104, 0, 0), rightLeg=(20, 0, 4), rightShin=(4, 0, 0), leftLeg=(-24, 0, -4),
            step=1.8, scale={"rightFore": SMEAR})
    over = P(hit, root=(2, -12, 0), body=(15, -15, -2), rightArm=(-92, -12, 0), scale={})
    return [(0.0, load, "lin"), (0.1, hit, "in3"), (0.17, over, "out"), (0.5, P(g, step=0.0), "io")], 0.5


def m_hook(g=GUARD):
    """Left hook: the lead elbow lifts out to the side, the forearm bent level, and the whole trunk swings it round."""
    load = P(g, root=(0, 40, 0), body=(10, 14, 4), leftArm=(-70, 30, -90), leftFore=(-85, 0, 0))
    hit = P(g, root=(0, -4, 0), hips=(0, -6, 0), body=(12, -14, -4), leftArm=(-85, -25, -90), leftFore=(-80, 0, 0),
            rightArm=(-30, -24, 6), rightFore=(-112, 0, 0), leftLeg=(-14, 0, -4), step=1.0)
    over = P(hit, root=(0, -12, 0), body=(13, -18, -5), leftArm=(-85, -34, -90))
    return [(0.0, load, "lin"), (0.15, hit, "in"), (0.23, over, "out"), (0.55, P(g, step=0.0), "io")], 0.55


def m_hook_r(g=GUARD):
    """Right hook: the power hand round from behind - a wide, crushing swing of the trunk."""
    load = P(g, root=(0, 36, 0), body=(9, 16, 0), rightArm=(-70, -30, 90), rightFore=(-85, 0, 0))
    hit = P(g, root=(2, -16, 0), hips=(0, -8, 0), body=(13, -16, 3), rightArm=(-85, 25, 90), rightFore=(-80, 0, 0),
            leftArm=(-36, 24, -6), leftFore=(-100, 0, 0), rightLeg=(18, 0, 4), step=1.2)
    over = P(hit, root=(2, -24, 0), body=(14, -20, 4), rightArm=(-85, 34, 90))
    return [(0.0, load, "lin"), (0.15, hit, "in"), (0.24, over, "out"), (0.58, P(g, step=0.0), "io")], 0.58


def m_upper(g=GUARD):
    """Right uppercut: it sinks on bent knees with the fist dropped by the hip, then rises through it, the fist
    driven up under the chin and the whole body lifted off its heels."""
    dip = P(g, root=(0, 30, 0), body=(20, 12, 0), rightArm=(16, -6, 12), rightFore=(-78, 0, 0),
            leftLeg=(-26, 0, -4), leftShin=(34, 0, 0), rightLeg=(18, 0, 5), rightShin=(30, 0, 0))
    hit = P(g, root=(-4, -4, 0), body=(-6, -10, 0), rightArm=(-75, -25, 5), rightFore=(-85, 0, 0),
            leftArm=(-30, 22, -10), leftFore=(-96, 0, 0), leftLeg=(-14, 0, -4), leftShin=(4, 0, 0),
            rightLeg=(10, 0, 5), rightShin=(4, 0, 0), air=1.2, step=1.0, scale={"rightFore": SMEAR})
    over = P(hit, root=(-6, -8, 0), body=(-9, -12, 0), rightArm=(-84, -26, 5), rightFore=(-80, 0, 0), air=1.4, scale={})
    return [(0.0, dip, "lin"), (0.15, hit, "in"), (0.24, over, "out"), (0.62, P(g, step=0.0), "io")], 0.62


def m_body(g=GUARD):
    """Body blow: it ducks in low, knees deep, and buries a short right in the stomach."""
    low = P(g, root=(0, 30, 0), body=(24, 14, 0), rightArm=(-10, -10, 12), rightFore=(-96, 0, 0), leftArm=(-50, 20, -6),
            leftFore=(-100, 0, 0), leftLeg=(-30, 0, -4), leftShin=(38, 0, 0), rightLeg=(18, 0, 5), rightShin=(34, 0, 0))
    hit = P(low, root=(2, -2, 0), body=(28, -10, 0), rightArm=(-64, -20, 4), rightFore=(-42, 0, 0), step=1.4,
            scale={"rightFore": SMEAR})
    over = P(hit, body=(29, -13, 0), rightArm=(-68, -22, 4), scale={})
    return [(0.0, low, "lin"), (0.15, hit, "in"), (0.22, over, "out"), (0.55, P(g, step=0.0), "io")], 0.55


def m_hammer(g=GUARD):
    """Two-handed hammer: both fists clasped and raised high over the wheel... then brought down like a falling
    building, the knees giving under the weight of it (the shockwave the script draws lands with it)."""
    up = P(g, root=(0, 6, 0), hips=(0, 0, 0), body=(-10, 2, 0), rightArm=(-168, -16, 0), leftArm=(-168, 16, 0),
           rightFore=(-36, 0, 0), leftFore=(-36, 0, 0), leftLeg=(-12, 0, -5), leftShin=(6, 0, 0), rightLeg=(8, 0, 5),
           rightShin=(6, 0, 0), air=0.6)
    top = P(up, body=(-14, 2, 0), rightArm=(-176, -14, 0), leftArm=(-176, 14, 0), rightFore=(-44, 0, 0), leftFore=(-44, 0, 0), air=1.0)
    hit = P(g, root=(4, 4, 0), body=(34, 0, 0), rightArm=(-62, -22, 0), leftArm=(-62, 22, 0), rightFore=(-14, 0, 0),
            leftFore=(-14, 0, 0), leftLeg=(-30, 0, -6), leftShin=(40, 0, 0), rightLeg=(20, 0, 6), rightShin=(40, 0, 0),
            step=1.4, air=0.0, scale={"rightFore": SMEAR, "leftFore": SMEAR})
    crush = P(hit, body=(38, 0, 0), rightArm=(-52, -22, 0), leftArm=(-52, 22, 0), scale={})
    return [(0.0, P(g), "lin"), (0.16, up, "out"), (0.24, top, "io"), (0.3, hit, "in3"), (0.4, crush, "out"),
            (0.58, crush, "lin"), (0.9, P(g, step=0.0), "io")], 0.9


def m_barrage(g=GUARD):
    """A storm of blows: straight punches left and right, five a second each hand, the trunk rocking behind them
    (looped while the script lands its rush)."""
    a = P(g, root=(0, 26, 0), body=(14, 10, 0), leftArm=(-86, 10, 0), leftFore=(-8, 0, 0), rightArm=(-34, -26, 8),
          rightFore=(-110, 0, 0), step=1.0, scale={"leftFore": SMEAR})
    b = P(g, root=(0, 2, 0), body=(14, -8, 0), rightArm=(-88, -8, 0), rightFore=(-6, 0, 0), leftArm=(-42, 24, -6),
          leftFore=(-104, 0, 0), step=1.0, scale={"rightFore": SMEAR})
    return [(0.0, a, "lin"), (0.1, b, "io"), (0.2, a, "io")], 0.2


# --------------------------------------------------------------------------------------------- the sword
def m_draw(g=GUARD):
    """The Sword of Extermination drawn: the right forearm raised before its chest, fist clenched, and the blade
    slides out of the arm (the script flashes a short glow on it); then the arm settles into the sword guard."""
    lift = P(g, root=(0, 12, 0), body=(2, 4, 0), rightArm=(-48, -14, 22), rightFore=(-74, 0, 0), leftArm=(-24, 14, -8),
             leftFore=(-70, 0, 0))
    flex = P(lift, body=(-2, 2, 0), rightArm=(-54, -16, 24), rightFore=(-78, 0, 0), leftArm=(-20, 10, -12), leftFore=(-40, 0, 0))
    return [(0.0, P(g), "lin"), (0.16, lift, "out"), (0.45, flex, "io"), (0.6, flex, "lin"), (0.85, GUARD_SW, "io")], 0.85


def m_sheath(g=GUARD):
    """The blade slides back into the forearm: the arm turned down and out, then the fists come back up."""
    low = P(GUARD_SW, root=(0, 14, 0), body=(4, 4, 0), rightArm=(-10, -4, 22), rightFore=(-30, 0, 0))
    return [(0.0, P(GUARD_SW), "lin"), (0.14, low, "out"), (0.36, low, "lin"), (0.6, P(g), "io")], 0.6


def m_hcleave(g=GUARD_SW):
    """Horizontal cleave: the sword arm cocked far back to its right, the blade level behind it... then the
    trunk unwinds and the blade sweeps flat across in front, waist high, and on past its left side."""
    wind = P(g, root=(0, 58, 0), hips=(0, 8, 0), body=(6, 20, 0), rightArm=(-78, 26, 30), rightFore=(-8, 0, 0),
             leftArm=(-40, 20, -16), leftFore=(-90, 0, 0), leftLeg=(-18, 0, -6), rightLeg=(14, 0, 6))
    hit = P(wind, root=(2, 0, 0), hips=(0, -4, 0), body=(12, -16, 0), rightArm=(-82, -10, 10), rightFore=(-4, 0, 0),
            leftArm=(-14, 10, -22), leftFore=(-50, 0, 0), step=1.4)
    over = P(hit, root=(2, -26, 0), hips=(0, -8, 0), body=(14, -24, 0), rightArm=(-80, -22, 10))
    return [(0.0, wind, "lin"), (0.15, hit, "in"), (0.26, over, "out"), (0.4, over, "lin"), (0.72, P(GUARD_SW, step=0.0), "io")], 0.72


def m_backhand(g=GUARD_SW):
    """Backhand cleave: the sword arm across its chest, the blade laid along its left side... and flung outward,
    a flat backhanded cut swept from left to right."""
    wind = P(g, root=(0, -6, 0), body=(10, -14, 0), rightArm=(-80, -46, 6), rightFore=(-36, 0, 0), leftArm=(-20, 10, -20),
             leftFore=(-40, 0, 0))
    hit = P(wind, root=(2, 30, 0), body=(12, 14, 0), rightArm=(-82, 10, 22), rightFore=(-4, 0, 0), step=1.2)
    over = P(hit, root=(2, 44, 0), body=(10, 18, 0), rightArm=(-78, 20, 34))
    return [(0.0, wind, "lin"), (0.15, hit, "in"), (0.25, over, "out"), (0.36, over, "lin"), (0.68, P(GUARD_SW, step=0.0), "io")], 0.68


def m_overhead(g=GUARD_SW):
    """Overhead cleave: the blade raised high beside its head, pointing to the sky... and brought straight down
    with the whole body behind it, the knees bending, the edge buried in the ground before it."""
    up = P(g, root=(0, 12, 0), body=(-10, 6, 0), rightArm=(-164, -6, 18), rightFore=(-14, 0, 0), leftArm=(-30, 14, -14),
           leftFore=(-70, 0, 0), air=0.4)
    top = P(up, body=(-13, 6, 0), rightArm=(-172, -6, 20), rightFore=(-10, 0, 0), air=0.6)
    hit = P(g, root=(4, 4, 0), body=(30, -4, 0), rightArm=(-50, -8, 6), rightFore=(-6, 0, 0), leftArm=(-4, 8, -24),
            leftFore=(-30, 0, 0), leftLeg=(-30, 0, -6), leftShin=(38, 0, 0), rightLeg=(22, 0, 6), rightShin=(38, 0, 0), step=1.6, air=0.0)
    crush = P(hit, body=(33, -4, 0), rightArm=(-44, -8, 6))
    return [(0.0, P(g), "lin"), (0.14, up, "out"), (0.2, top, "io"), (0.25, hit, "in3"), (0.34, crush, "out"),
            (0.5, crush, "lin"), (0.85, P(GUARD_SW, step=0.0), "io")], 0.85


def m_thrust(g=GUARD_SW):
    """Thrust: the elbow drawn back past its hip, the blade level at its side... then driven straight out, a
    lunge behind it."""
    back = P(g, root=(0, 34, 0), body=(8, 16, 0), rightArm=(24, -4, 14), rightFore=(-92, 0, 0), leftArm=(-50, 20, -10),
             leftFore=(-70, 0, 0), leftLeg=(-14, 0, -4), rightLeg=(14, 0, 5))
    hit = P(back, root=(4, 4, 0), body=(16, -6, 0), rightArm=(-86, -6, 2), rightFore=(-2, 0, 0), leftArm=(-10, 14, -20),
            leftFore=(-40, 0, 0), leftLeg=(-32, 0, -4), leftShin=(22, 0, 0), rightLeg=(24, 0, 5), rightShin=(6, 0, 0), step=2.6)
    over = P(hit, body=(18, -8, 0), rightArm=(-88, -6, 2), step=2.9)
    return [(0.0, back, "lin"), (0.12, hit, "in3"), (0.2, over, "out"), (0.32, over, "lin"), (0.64, P(GUARD_SW, step=0.0), "io")], 0.64


# --------------------------------------------------------------------------------------------- the wheel, hits
def m_wheel(g=GUARD):
    """The wheel turns: it straightens to its full height, chest out, arms down and a little out, the head tipped
    back - and holds there, breathing, while the wheel clangs round (variable.maho_wheel)."""
    tall = P(IDLE, body=(-6, 0, 0), rightArm=(-4, 0, 18), leftArm=(-4, 0, -18), rightFore=(-20, 0, 0), leftFore=(-20, 0, 0),
             head=(-14, 0, 0))
    return [(0.0, P(g), "lin"), (0.3, tall, "io"), (0.7, P(tall, body=(-7, 0, 0)), "io")], 0.7


def m_power(g=GUARD):
    """Any other technique the script may set (a neutral power stance: squared up, fists low and ready)."""
    st = P(g, root=(0, 6, 0), body=(6, 2, 0), rightArm=(-20, -10, 18), leftArm=(-20, 10, -18), rightFore=(-50, 0, 0),
           leftFore=(-50, 0, 0), leftLeg=(-8, 0, -8), rightLeg=(8, 0, 8), leftShin=(10, 0, 0), rightShin=(10, 0, 0))
    return [(0.0, P(g), "lin"), (0.25, st, "io"), (0.5, st, "lin")], 0.5


def m_block(g=GUARD):
    """Block: both forearms raised and crossed before its face, the chin tucked behind them, braced."""
    bl = P(g, root=(0, 8, 0), body=(14, 2, 0), rightArm=(-62, -34, 4), rightFore=(-96, 0, 0), leftArm=(-66, 34, -4),
           leftFore=(-92, 0, 0), leftLeg=(-20, 0, -5), leftShin=(22, 0, 0), rightLeg=(14, 0, 5), rightShin=(20, 0, 0))
    return [(0.0, P(g), "lin"), (0.1, bl, "out3"), (0.4, bl, "lin"), (0.65, P(g), "io")], 0.65


def m_hurt(g=GUARD, big=False):
    """Hit: the head and chest snap back, the arms thrown loose, one step back, then it leans straight back in."""
    k = 1.6 if big else 1.0
    hit = P(g, root=(-4 * k, 14, 0), body=(-14 * k, 2, -4), leftArm=(-10, 10, -24), leftFore=(-40, 0, 0),
            rightArm=(-6, -10, 26), rightFore=(-50, 0, 0), step=-1.2 * k, head=(-18 * k, 8, 6))
    back = P(hit, root=(-2 * k, 16, 0), body=(-8 * k, 4, -2), head=(-8 * k, 4, 2))
    rec = P(g, head=(0, 0, 0))
    L = 0.6 if big else 0.4
    return [(0.0, P(g, head=(0, 0, 0)), "lin"), (0.05, hit, "out3"), (0.16 * k, back, "io"), (L, rec, "io")], L


def m_air(g=GUARD):
    tuck = P(g, root=(0, 12, 0), leftLeg=(-36, 0, -4), leftShin=(50, 0, 0), rightLeg=(-4, 0, 5), rightShin=(40, 0, 0))
    return [(0.0, tuck, "lin"), (0.4, tuck, "lin")], 0.4


# ================================================================================================ fighter
POSE_IDS = {"MAHO_DRAW": 170, "MAHO_SHEATH": 171}
# anim name -> (maker, ab:pose values, loop?, head)
MOVES = {
    "jab": (m_jab, [5], False), "cross": (m_cross, [6], False), "hook": (m_hook, [8], False), "hook_r": (m_hook_r, [12], False),
    "upper": (m_upper, [9], False), "body": (m_body, [7], False), "hammer": (m_hammer, [10, 65], False),
    "barrage": (m_barrage, [11], True),
    "draw": (m_draw, [POSE_IDS["MAHO_DRAW"]], False), "sheath": (m_sheath, [POSE_IDS["MAHO_SHEATH"]], False),
    "hcleave": (m_hcleave, [45, 60, 19, 44], False), "backhand": (m_backhand, [28], False),
    "overhead": (m_overhead, [37, 61, 43], False), "thrust": (m_thrust, [38, 70], False),
    "wheel": (m_wheel, [22], False), "block": (m_block, [75], False),
    "hurt": (m_hurt, [76], False), "knocked": (lambda: m_hurt(big=True), [77], False),
}
SWORD_POSES = sorted({n for k in ("draw", "hcleave", "backhand", "overhead", "thrust") for n in MOVES[k][1]})
FIST_POSES = sorted({n for k in ("jab", "cross", "hook", "hook_r", "upper", "body", "hammer", "barrage", "sheath") for n in MOVES[k][1]})
CTRL = "controller.animation.ab.maho"
WALK_F = 26.0   # stride phase, degrees per unit of query.modified_distance_moved (the fighter's long legs)
WALK_F_CREATURE = 13.0
WALK_CREATURE_DEG = 400.0   # the creature's stride phase, degrees a second (its pet speed: 0.24 blocks a tick)


def _any(nums):
    return " || ".join(f"{P_} == {n}" for n in nums)


def _walk(F, w, r, k=1.0, arms=True, ph=None):
    """The walk / run cycle as Molang, driven by the distance moved (no foot sliding): heavy straight-kneed
    stance legs, the swing leg folding at the knee, the hips rolling over the stance leg and turning with the
    stride, the shoulders counter-turning, a long arm swing; at a run it leans in and the knees fold high.
    w: walk weight, r: run weight (Molang). ph: the stride phase in degrees (default: from the distance moved; the
    creature is moved by teleport, which moves no distance, so it gives a phase from query.anim_time)."""
    ph = ph or f"(query.modified_distance_moved * {F})"
    s, c = f"math.sin({ph})", f"math.cos({ph})"
    A = f"(24.0 + {r} * 12.0)"
    a = f"({A} * {s} * {w})"
    knee = f"(40.0 + {r} * 38.0)"
    # the stance leg keeps the body up: the hips sit at leg length * cos(swing) (+ the heel / toe reach)
    drop = f"(17.0 * (1.0 - math.cos({a})) - 3.4 * math.abs(math.sin({a})))"
    bones = {
        "root": {"position": [0, f"(-{drop} - math.abs({c}) * 0.6 * {w} * (1.0 - {r} * 0.4) + {r} * math.abs({s}) * 1.2) * {k}", 0]},
        "hips": {"rotation": [0, f"{s} * 7.0 * {w}", f"{c} * 3.5 * {w}"]},
        "body": {"rotation": [f"({w} * 5.0 + {r} * 12.0 + math.abs({c}) * 2.0 * {w})", f"-{s} * 11.0 * {w}", f"-{c} * 2.5 * {w}"]},
        "head": {"rotation": [f"-({w} * 4.0 + {r} * 9.0)", f"{s} * 4.0 * {w}", 0]},
        "rightLeg": {"rotation": [f"-{a}", 0, 0]},
        "leftLeg": {"rotation": [a, 0, 0]},
        "rightShin": {"rotation": [f"math.max(0.0, {c}) * {knee} * {w} + 4.0 * {w}", 0, 0]},
        "leftShin": {"rotation": [f"math.max(0.0, -{c}) * {knee} * {w} + 4.0 * {w}", 0, 0]},
    }
    if arms:
        bones["rightArm"] = {"rotation": [f"{s} * (18.0 + {r} * 22.0) * {w} - {r} * 10.0", 0, f"{w} * 3.0"]}
        bones["leftArm"] = {"rotation": [f"-{s} * (18.0 + {r} * 22.0) * {w} - {r} * 10.0", 0, f"-{w} * 3.0"]}
        bones["rightFore"] = {"rotation": [f"-(8.0 + math.max(0.0, -{s}) * 14.0) * {w} - {r} * 70.0", 0, 0]}
        bones["leftFore"] = {"rotation": [f"-(8.0 + math.max(0.0, {s}) * 14.0) * {w} - {r} * 70.0", 0, 0]}
    return bones


def _static(pose):
    """A pose's bone values as constants (head counter-turned like the baked poses)."""
    out = {}
    W = -lowest_foot(pose["rot"])
    for b, v in pose["rot"].items():
        out[(b, "rotation")] = v
    out[("root", "position")] = (0.0, W, 0.0)
    return out


def _blend(a, b, w):
    """Molang: constants of pose a blended toward pose b by weight expression w (bone channels of either)."""
    A, B = _static(a), _static(b)
    out = {}
    for key in sorted(set(A) | set(B)):
        va, vb = A.get(key, (0, 0, 0)), B.get(key, (0, 0, 0))
        out[key] = [(_num(x) if abs(x - y) < 1e-6 else f"({_num(x)} + ({_num(y - x)}) * {w})") for x, y in zip(va, vb)]
    return out


def _sum(*layers):
    """Molang: channels added together (constants folded)."""
    out = {}
    for L in layers:
        for key, v in L.items():
            if key not in out:
                out[key] = list(v)
            else:
                out[key] = [_add(x, y) for x, y in zip(out[key], v)]
    return out


def _add(x, y):
    if isinstance(x, (int, float)) and isinstance(y, (int, float)):
        return _num(x + y)
    if x == 0:
        return y
    if y == 0:
        return x
    return f"{x} + {y}"


def _bones_of(chan):
    out = {}
    for (b, ch), v in chan.items():
        if all(x == 0 for x in v) and ch != "scale":
            continue
        out.setdefault(b, {})[ch] = v
    return out


def fighter_animations():
    A = {}
    st, w, r = "variable.maho_st", "variable.maho_w", "variable.maho_r"
    # locomotion: relaxed idle <-> guard (by ab:stance, eased), the walk / run laid over it; the stance legs fade as it walks
    stand = _blend(IDLE, GUARD, st)
    # the guard's sword arm follows the blade: lower, forearm forward, while the sword is out
    sw_arm = {("rightArm", "rotation"): [f"({_num(GUARD_SW['rot']['rightArm'][i] - GUARD['rot']['rightArm'][i])}) * {st} * variable.maho_sw"
                                         for i in range(3)],
              ("rightFore", "rotation"): [f"({_num(GUARD_SW['rot']['rightFore'][0] - GUARD['rot']['rightFore'][0])}) * {st} * variable.maho_sw", 0, 0]}
    fade = f"(1.0 - {w})"
    legs = {}
    for key, v in stand.items():
        b = key[0]
        if b in ("rightLeg", "leftLeg", "rightShin", "leftShin", "root", "hips"):
            legs[key] = [(x if x == 0 else f"({x}) * {fade}") for x in v]
        else:
            legs[key] = v
    breath = {("body", "rotation"): [f"math.sin({LT} * 100.0) * 1.2", 0, 0],
              ("head", "rotation"): [f"-math.sin({LT} * 100.0) * 1.0", f"math.sin({LT} * 31.0) * 3.0", 0],
              ("rightArm", "rotation"): [f"-math.sin({LT} * 100.0) * 1.5", 0, f"math.cos({LT} * 70.0) * 1.5"],
              ("leftArm", "rotation"): [f"-math.sin({LT} * 100.0) * 1.5", 0, f"-math.cos({LT} * 70.0) * 1.5"]}
    # in the guard the arms hold their place while it walks (only a little sway); out of combat they swing
    walk = _walk(WALK_F, w, r)
    wk = {}
    for b, chs in walk.items():
        for ch, v in chs.items():
            if b in ("rightArm", "leftArm", "rightFore", "leftFore"):
                v = [(x if x == 0 else f"({x}) * (1.0 - {st} * 0.8)") for x in v]
            wk[(b, ch)] = v
    A["maho_loco"] = {"loop": True, "bones": _bones_of(_sum(legs, sw_arm, breath, wk))}
    A["maho_attack"] = {"loop": True, "bones": {  # the game's own melee swing (attack_time): a short right
        "rightArm": {"rotation": ["-math.sin(variable.attack_time * 180.0) * 60", "math.sin(variable.attack_time * 180.0) * 10", 0]},
        "rightFore": {"rotation": ["math.sin(variable.attack_time * 180.0) * 60", 0, 0]},
        "body": {"rotation": [0, "-math.sin(variable.attack_time * 180.0) * 16", 0]}}}
    A["maho_flinch"] = strike(*m_hurt())
    A["maho_air"] = {"loop": True, "bones": bake(*m_air(), head=False)}
    # the sword: its length follows variable.maho_sw (pre_animation); the wheel: variable.maho_wheel (degrees)
    A["maho_sword"] = {"loop": True, "bones": {"sword": {"scale": [
        "0.25 + 0.75 * math.min(1.0, variable.maho_sw)", "math.max(0.02, variable.maho_sw)", "0.25 + 0.75 * math.min(1.0, variable.maho_sw)"]}}}
    # (its own name: "maho_wheel" is the wheel-turn POSE below. In 2.1.4 the pose overwrote this loop, and the client
    # played that held, override_previous_animation pose on every frame - the Divine General stood frozen in it.)
    A["maho_wheel_spin"] = {"loop": True, "bones": {"wheel": {"rotation": [
        f"math.sin({LT} * 60.0) * 0.6", "variable.maho_wheel", f"math.cos({LT} * 60.0) * 0.6"]}}}
    for name, (make, _, loop) in MOVES.items():
        frames, L = make()
        A[f"maho_{name}"] = looped(frames, L) if loop else strike(frames, L)
    A["maho_power"] = strike(*m_power())
    return {f"animation.ab.{k}": v for k, v in A.items()}


def initialize():
    """Every rig variable starts at a value (so no Molang below needs '??')."""
    return ["variable.maho_st = 0.0; variable.maho_w = 0.0; variable.maho_r = 0.0; variable.maho_want = 0.0;"
            " variable.maho_had = 0.0; variable.maho_at = -10.0; variable.maho_u = 1.0; variable.maho_sw = 0.0;"
            " variable.maho_wt = 0.0; variable.maho_lp = 0.0; variable.maho_wv = 0.0; variable.maho_wheel = 0.0;"]


def pre_animation():
    """Molang run every frame before the animations (the fighter's client entity).
    The user's phone showed the Divine General standing stiff, no animation at all: this rig was the only one in the
    pack built on '??', math.lerp, math.pow and query.delta_time. It is now plain arithmetic, like every other fighter
    (variables set in initialize(), a fixed per-frame ease, cubes written out)."""
    sw, fi = _any(SWORD_POSES), _any(FIST_POSES)
    return [
        # the stance and the walk / run weights, eased (no pop when it squares up or sets off)
        f"variable.maho_st = variable.maho_st + ((query.property('ab:stance') ? 1.0 : 0.0) - variable.maho_st) * 0.2;",
        "variable.maho_w = variable.maho_w + (math.clamp(query.modified_move_speed * 5.0, 0.0, 1.0) - variable.maho_w) * 0.25;",
        "variable.maho_r = math.clamp((query.modified_move_speed - 0.32) * 3.0, 0.0, 1.0) * variable.maho_w;",
        # the sword: out after a sword pose, in after a fist pose; it slides out with an overshoot, back in smoothly
        f"variable.maho_want = ({sw}) ? 1.0 : (({fi}) ? 0.0 : variable.maho_want);",
        "variable.maho_at = (variable.maho_want != variable.maho_had) ? query.life_time : variable.maho_at;",
        "variable.maho_had = variable.maho_want;",
        "variable.maho_u = math.clamp((query.life_time - variable.maho_at) / (variable.maho_want > 0.5 ? 0.42 : 0.3), 0.0, 1.0);",
        "variable.maho_sw = variable.maho_want > 0.5 ? (1.0 + 2.2 * (variable.maho_u - 1.0) * (variable.maho_u - 1.0) * (variable.maho_u - 1.0)"
        " + 1.2 * (variable.maho_u - 1.0) * (variable.maho_u - 1.0)) : (1.0 - variable.maho_u * variable.maho_u * (3.0 - 2.0 * variable.maho_u));",
        # the wheel: a heavy 45-degree turn each time the wheel pose begins, eased with a little overshoot
        f"variable.maho_wt = ({P_} == 22 && variable.maho_lp != 22) ? variable.maho_wt + 45.0 : variable.maho_wt;",
        f"variable.maho_lp = {P_};",
        "variable.maho_wv = variable.maho_wv + ((variable.maho_wt - variable.maho_wheel) * 90.0 - variable.maho_wv * 11.0) * 0.033;",
        "variable.maho_wheel = variable.maho_wheel + variable.maho_wv * 0.033;",
    ]


def controller():
    """Its own pose controller: every pose crossfades in and out (blend_transition), any pose it has no move for
    plays the power stance."""
    known = sorted({n for _, ns, _ in MOVES.values() for n in ns})
    states = {"default": {"transitions": [{f"m_{k}": _any(ns)} for k, (_, ns, _) in MOVES.items()]
                          + [{"m_power": f"{P_} != 0 && !({_any(known)})"}], "blend_transition": 0.2}}
    for k, (_, ns, _) in MOVES.items():
        states[f"m_{k}"] = {"animations": [f"maho_{k}"], "transitions": [{"default": f"!({_any(ns)})"}], "blend_transition": 0.1}
    states["m_power"] = {"animations": ["maho_power"], "transitions": [{"default": f"{P_} == 0 || {_any(known)}"}], "blend_transition": 0.15}
    return {CTRL: {"initial_state": "default", "states": states}}


def client(desc):
    """Turn ab:mahoraga_general's client entity over to these animations (replaces the shared fighter set)."""
    an = {"look": "animation.ab.look_at_target"}
    for k in fighter_animations():
        an[k.split(".")[-1]] = k
    an["maho_pose"] = CTRL
    desc["animations"] = an
    desc["scripts"] = {"initialize": initialize(), "pre_animation": pre_animation(), "animate": [
        "look", "maho_loco", "maho_sword", "maho_wheel_spin",
        {"maho_attack": f"variable.attack_time > 0.0 && {P_} == 0"},
        {"maho_flinch": f"query.property('ab:expr') == 2 && {P_} == 0"},
        {"maho_air": f"!query.is_on_ground && {P_} == 0"},
        "maho_pose"]}


def js_block():
    return "Object.assign(POSE, { " + ", ".join(f"{k}: {v}" for k, v in POSE_IDS.items()) + " });"


# ================================================================================================ creature
def creature_spec():
    """anims / poses / walk / loops for constructs.CREATURES["mahoraga"] (the shikigami, 2.1x)."""
    k = CREATURE_K
    A = {}
    # the stance every other layer sits on: tall and menacing, arms hanging forward with a bend, breathing
    st = P(IDLE, body=(6, 0, 0), rightArm=(-10, -6, 8), leftArm=(-10, 6, -8), rightFore=(-24, 0, 0), leftFore=(-24, 0, 0),
           rightLeg=(-3, 0, 4), leftLeg=(3, 0, -4), rightShin=(5, 0, 0), leftShin=(5, 0, 0))
    idle = {}
    for (b, ch), v in _static(st).items():
        idle[(b, ch)] = [_num(x * k) if ch == "position" else _num(x) for x in v]
    # breathing big enough to read at its size: the chest heaves, the shoulders roll, the weight shifts from foot to
    # foot, the fists flex and the head turns slowly to look round
    breath = {("body", "rotation"): [f"math.sin({LT} * 90.0) * 3.0", f"math.sin({LT} * 37.0) * 4.0", f"math.sin({LT} * 45.0) * 1.5"],
              ("hips", "rotation"): [0, 0, f"-math.sin({LT} * 45.0) * 1.5"],
              ("head", "rotation"): [f"-math.sin({LT} * 90.0) * 2.5", f"math.sin({LT} * 23.0) * 14.0", 0],
              ("rightArm", "rotation"): [f"-math.sin({LT} * 90.0) * 4.0", 0, f"math.cos({LT} * 60.0) * 3.0"],
              ("leftArm", "rotation"): [f"-math.sin({LT} * 90.0) * 4.0", 0, f"-math.cos({LT} * 60.0) * 3.0"],
              ("rightFore", "rotation"): [f"-math.abs(math.sin({LT} * 45.0)) * 8.0", 0, 0],
              ("leftFore", "rotation"): [f"-math.abs(math.cos({LT} * 45.0)) * 8.0", 0, 0],
              ("root", "position"): [0, f"math.sin({LT} * 90.0) * {_num(0.25 * k)}", 0],
              ("wheel", "rotation"): [0, f"{LT} * 12.0", 0]}
    A["idle"] = {"loop": True, "bones": _bones_of(_sum(idle, breath))}
    A["base"] = {"loop": True, "bones": {}}   # (replaces the shared bob: the idle above is its breathing)
    # The shikigami is flown by the script (teleported a step at a time), which moves no distance for the game, so
    # query.modified_distance_moved stays still and a walk driven by it froze (2.1.4). Its stride runs on the
    # animation's own clock instead (like the other companions): ~1.1 strides a second at its pace, leaning in.
    A["walk"] = {"loop": True, "bones": _walk(WALK_F_CREATURE, "1.0", "0.35", k=k, ph=f"(query.anim_time * {WALK_CREATURE_DEG})")}
    g = P(GUARD, root=(0, 14, 0))

    def chain(*parts):
        """Moves played one after another (each ends in the guard the next starts from)."""
        frames, t0 = [], 0.0
        for fr, L in parts:
            for t, p, e in fr:
                if frames and t == 0.0:
                    continue
                frames.append((round(t0 + t, 4), p, e))
            t0 += L
        return frames, round(t0, 4)

    def into(fr_L, start, t_in=0.18):
        """Prefix a move with an eased rise from the creature's own stance into the guard."""
        fr, L = fr_L
        return [(0.0, start, "lin")] + [(round(t + t_in, 4), p, e) for t, p, e in fr], round(L + t_in, 4)

    def out_to(fr_L, end, t_out=0.3):
        fr, L = fr_L
        return fr + [(round(L + t_out, 4), end, "io")], round(L + t_out, 4)

    atk1 = out_to(into(chain(m_jab(g), m_cross(g), m_hook(g)), st), st)
    atk2 = out_to(into(chain(m_hammer(g), m_upper(g)), st), st)
    # special: drawn (the blade slides out), raised, brought down; the blade slides back into the arm
    d_fr, d_L = m_draw(g)
    sp = chain((d_fr, d_L), m_overhead(GUARD_SW), m_sheath(g))
    sp = out_to(into(sp, st), st)
    t_draw = 0.18 + 0.16
    t_sheath = 0.18 + d_L + m_overhead()[1]
    sword = [(0.0, 0.0, "lin"), (t_draw, 0.0, "lin"), (t_draw + 0.3, 1.06, "out"), (t_draw + 0.42, 1.0, "io"),
             (t_sheath + 0.1, 1.0, "lin"), (t_sheath + 0.38, 0.0, "io"), (sp[1], 0.0, "lin")]
    A["atk1"] = strike(*atk1, k=k)
    A["atk2"] = strike(*atk2, k=k)
    A["special"] = strike(*sp, k=k, sword=sword)
    bf, bl = m_barrage(g)
    A["barrage"] = looped(bf, bl, k=k)
    # hit: the head and chest snap back, a step back, then it leans straight back in (ab:pose 4, main.js petHurt)
    A["hurt"] = strike(*out_to(into(m_hurt(g), st, 0.05), st, 0.2), k=k)
    return {"anims": A, "poses": {1: "atk1", 2: "atk2", 3: "special", 4: "hurt", 7: "barrage"}, "walk": "walk", "loops": ["idle"]}


def creature_appear(t1):
    """The sword channel of the creature's appear: it grows out of the forearm as Mahoraga appears, is shown off
    for a moment, then slides back into the arm (it fights with its fists until the special draws it)."""
    return {"scale": {"0.0": [0.25, 0.02, 0.25], "0.2": [0.25, 0.02, 0.25], "0.75": [1, 1.06, 1], "0.9": [1, 1, 1],
                      "1.5": [1, 1, 1], "1.85": [0.25, 0.02, 0.25]}}, 1.85


def special_contact():
    """Seconds from ab:pose 3 to the blade hitting the ground (main.js times the sword trail and the slash on it)."""
    return round(0.18 + m_draw()[1] + 0.25, 2)


if __name__ == "__main__":
    import json
    d = fighter_animations()
    print(len(d), "fighter anims", len(json.dumps(d)), "bytes")
    c = creature_spec()
    print(len(c["anims"]), "creature anims", len(json.dumps(c["anims"])), "bytes; special contact", special_contact())
    print(js_block())
