"""Hand-tuned fighter animations (Bedrock keyframe JSON): strikes, sword work, ability poses, hurt and victory.

RIG FACTS THAT SHAPE EVERYTHING HERE
------------------------------------
* The fighters are Minecraft player rigs: root (feet), body (pivot at the NECK, 0/24/0), head, two straight
  arms (shoulder pivots) and two straight legs (hip pivots). There are NO elbow or knee bones, so a bent
  arm or a bent knee cannot be drawn. Every pose below is built for straight limbs: a guard is two straight
  arms angled inward so the fists sit in front of the chin; a crouch is a wider split of straight legs.
* Torso lean pivots at the WAIST: the body bone turns at the neck, so each body rotation is paired with a
  position offset that keeps the waist on top of the hips (no torso sliding off the legs).
* Feet stay on the floor: the root height of every baked frame is solved from the leg and root angles so
  the lowest foot touches the ground (no floating, no sinking). `air` lifts the whole fighter on purpose
  (hops, rising cuts).
* The head is counter-rotated against root + body every frame so the eyes stay on the target, plus a `look`
  offset for acting (chin down on a cleave, head back on a power-up scream).

TIMING
------
* Strikes: the server sets the pose and the damage lands 1 tick (0.05 s) later, so every contact frame sits
  at ~0.045-0.065 s. Anticipation is pre-loaded into frame 0, the action is ease-IN (still accelerating at
  contact), the follow-through is ease-OUT and overshoots, then a smooth recovery returns to the guard
  `G`, which is exactly the fighting-stance idle, so combos chain strike -> guard -> strike with no pop.
* Technique poses play once and hold their last frame (hold_on_last_frame) for as long as the server keeps
  the pose; held frames may carry Molang (trembling with power, breathing) so a long hold is never frozen.
* When the server clears a pose, the animation controller plays `recover_<pose>`: an eased 0.2 s return
  from that pose's last frame to the guard (or to the relaxed idle when out of combat), so nothing pops.

Conventions (checked in the renderer): arm X<0 raises the arm forward (-90 level, -180 straight up);
rightArm +Y swings it outward (to its right), leftArm -Y outward; rightArm/rightLeg +Z out to the side,
left mirrored. body/root +Y turns the right shoulder back (orthodox stance, left side leading).
body/root +X leans forward; +Z leans to the fighter's left. Leg X<0 swings the leg forward.
Swords are fixed to the hand pointing along the hand's forward axis: arm hanging -> blade level at the
target; arm level forward -> blade straight up; arm overhead -> blade back over the shoulder.
"""
import math

BONES = ["root", "body", "head", "rightArm", "leftArm", "rightLeg", "leftLeg"]
FPS = 60.0

EASE = {
    "lin": lambda u: u,
    "in": lambda u: u * u,                      # accelerate into contact
    "in3": lambda u: u * u * u,                 # whip-crack: slow start, explosive end
    "out": lambda u: 1 - (1 - u) ** 2,          # decelerate (overshoot, settle)
    "out3": lambda u: 1 - (1 - u) ** 3,         # hard snap then long settle
    "io": lambda u: u * u * (3 - 2 * u),        # smooth both ends (recovery to guard)
    "io5": lambda u: u * u * u * (u * (u * 6 - 15) + 10),  # smoother-step: long, soft holds
    "back": lambda u: 1 + 2.70158 * (u - 1) ** 3 + 1.70158 * (u - 1) ** 2,  # overshoot then settle
}


# ----------------------------------------------------------------------------------------------- poses
def P(base=None, *, air=None, step=None, look=None, scale=None, head=None, **rot):
    """A full-body snapshot. Rotations inherit from `base` (default: the guard G). air / step / look / scale
    inherit too unless given. `head` (absolute head rotation) switches off the target lock for that pose."""
    b = base if base is not None else G
    r = dict(b["rot"])
    for k, v in rot.items():
        assert k in BONES and k != "head", k
        r[k] = tuple(float(x) for x in v)
    return {"rot": r, "air": b["air"] if air is None else air, "step": b["step"] if step is None else tuple(step),
            "look": b["look"] if look is None else tuple(look), "scale": dict(b["scale"] if scale is None else scale),
            "head": head}


def _raw(**rot):
    r = {k: (0.0, 0.0, 0.0) for k in BONES if k != "head"}
    r.update({k: tuple(float(x) for x in v) for k, v in rot.items()})
    return {"rot": r, "air": 0.0, "step": (0.0, 0.0), "look": (0.0, 0.0, 0.0), "scale": {}, "head": None}


# Fighting guard (orthodox, left side leading): hips bladed, both straight arms up and angled in so the
# fists sit in front of the chin, lead fist a little higher and further out, weight on slightly split legs.
# (Without elbows a raised guard reads as two stiff arms sticking straight out, so the guard is LOW: the arms hang
#  down at the sides, tilted a little forward and in, fists ready at hip height. They only come up when he strikes.)
G = _raw(root=(0, 16, 0), body=(5, 10, 0), leftArm=(-24, 10, -7), rightArm=(-18, -12, 7),
         leftLeg=(-15, 0, -3), rightLeg=(13, 0, 3))
# Relaxed standing (out of combat)
N = _raw(rightArm=(0, 0, 4), leftArm=(0, 0, -4))


def mirror(p):
    """Left/right mirror of a pose: swap the sides, negate Y and Z rotations and the sideways step."""
    sw = lambda n: n.replace("right", "#").replace("left", "right").replace("#", "left")
    m = lambda v: (v[0], -v[1], -v[2])
    return {"rot": {sw(k): m(v) for k, v in p["rot"].items()}, "air": p["air"], "step": (-p["step"][0], p["step"][1]),
            "look": m(p["look"]), "scale": {sw(k): v for k, v in p["scale"].items()},
            "head": None if p["head"] is None else m(p["head"])}


# ------------------------------------------------------------------------------------ rig math (3D)
def _rx(a):
    c, s = math.cos(a), math.sin(a)
    return ((1, 0, 0), (0, c, -s), (0, s, c))


def _ry(a):
    c, s = math.cos(a), math.sin(a)
    return ((c, 0, s), (0, 1, 0), (-s, 0, c))


def _rz(a):
    c, s = math.cos(a), math.sin(a)
    return ((c, -s, 0), (s, c, 0), (0, 0, 1))


def _mm(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def _mv(m, v):
    return tuple(sum(m[i][k] * v[k] for k in range(3)) for i in range(3))


def _rot(r):
    """Bedrock bone rotation as a matrix in a right-handed frame with x flipped (the renderer's frame)."""
    D = math.pi / 180
    return _mm(_mm(_rz(r[2] * D), _ry(-r[1] * D)), _rx(-r[0] * D))


def _waist(body_rot):
    """Position offset that makes the body (pivot at the neck) turn about the waist instead."""
    v = (0.0, -12.0, 0.0)
    w = _mv(_rot(body_rot), v)
    o = (v[0] - w[0], v[1] - w[1], v[2] - w[2])
    return (-o[0], o[1], o[2])


def _lowest_foot(root_rot, legs):
    R = _rot(root_rot)
    low = 99.0
    for hx, lr in ((-1.9, legs[0]), (1.9, legs[1])):
        L = _rot(lr)
        for dx in (-2, 2):
            for dz in (-2, 2):
                c = _mv(L, (-dx, -12.0, dz))
                p = _mv(R, (-hx + c[0], 12.0 + c[1], c[2]))
                low = min(low, p[1])
    return low


def _clamp(v, lo, hi):
    return max(lo, min(hi, v))


# ------------------------------------------------------------------------------------------- sampling
def _interp(seq, t, loop_len=None):
    """seq: [(time, value_tuple, ease)] -> value at t. Ease 'cr' = Catmull-Rom through the neighbours."""
    if t <= seq[0][0]:
        return seq[0][1]
    if t >= seq[-1][0]:
        return seq[-1][1]
    for i in range(len(seq) - 1):
        t0, v0, _ = seq[i]
        t1, v1, e = seq[i + 1]
        if t0 <= t <= t1:
            u = (t - t0) / (t1 - t0) if t1 > t0 else 1.0
            if e == "cr":
                if i > 0:
                    pa = seq[i - 1][1]
                elif loop_len:
                    pa = seq[-2][1]
                else:
                    pa = v0
                if i + 2 < len(seq):
                    pb = seq[i + 2][1]
                elif loop_len:
                    pb = seq[1][1]
                else:
                    pb = v1
                u2, u3 = u * u, u * u * u
                return tuple(0.5 * (2 * b + (-a + c) * u + (2 * a - 5 * b + 4 * c - d) * u2 + (-a + 3 * b - 3 * c + d) * u3)
                             for a, b, c, d in zip(pa, v0, v1, pb))
            w = EASE[e](u)
            return tuple(a + (b - a) * w for a, b in zip(v0, v1))
    return seq[-1][1]


def _num(v, nd=2):
    v = round(v, nd)
    return int(v) if v == int(v) else v


def _key(t):
    s = str(round(t, 4))
    return s


def _simplify(samples, tol):
    """Drop baked frames that linear interpolation between the kept neighbours reproduces within tol."""
    if len(samples) <= 2:
        return samples
    keep = [samples[0]]
    a = 0
    j = 2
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


def bake(frames, length, loop=False, tail=None, hold_molang=None, free_head=False, pivot=None):
    """frames: [(time, pose, ease_into_this_key)] -> Bedrock bones dict, baked at 60 fps and simplified.
    hold_molang: {(bone, channel): ["expr", ...]} added to the LAST key (held trembling / breathing).
    pivot: the root turns about a point this high above the feet (flips, somersaults) instead of standing on the
    floor; `air` then lifts that point."""
    assert frames[0][0] == 0.0 and abs(frames[-1][0] - length) < 1e-9, (frames[0][0], frames[-1][0], length)
    n = int(round(length * FPS))
    times = sorted({round(k / FPS, 4) for k in range(n + 1)} | {round(f[0], 4) for f in frames})
    LL = length if loop else None
    tracks = {}

    def seq(get):
        return [(t, tuple(get(p)), e) for t, p, e in frames]

    rot_seq = {b: seq(lambda p, b=b: p["rot"][b]) for b in BONES if b != "head"}
    air_seq = seq(lambda p: (p["air"],))
    step_seq = seq(lambda p: p["step"])
    look_seq = seq(lambda p: p["look"])
    head_abs = any(p["head"] is not None for _, p, _ in frames)
    head_seq = seq(lambda p: p["head"] if p["head"] is not None else (0, 0, 0)) if head_abs else None
    scale_bones = sorted({b for _, p, _ in frames for b in p["scale"]})
    scale_seq = {b: seq(lambda p, b=b: p["scale"].get(b, (1, 1, 1))) for b in scale_bones}

    for t in times:
        R = {b: _interp(rot_seq[b], t, LL) for b in rot_seq}
        air = _interp(air_seq, t, LL)[0]
        st = _interp(step_seq, t, LL)
        lk = _interp(look_seq, t, LL)
        ro, bo = R["root"], R["body"]
        if head_abs:
            hd = _interp(head_seq, t, LL)
        else:
            hd = (_clamp(-(ro[0] + bo[0]), -40, 40) + lk[0], _clamp(-(ro[1] + bo[1]), -80, 80) + lk[1],
                  _clamp(-(ro[2] + bo[2]), -30, 30) + lk[2])
        if pivot:
            v = (0.0, pivot, 0.0)
            w = _mv(_rot(ro), v)
            rp = (st[0] + (w[0] - v[0]), air + v[1] - w[1], -st[1] + v[2] - w[2])
        else:
            ground = -_lowest_foot(ro, (R["rightLeg"], R["leftLeg"]))
            rp = (st[0], ground + air, -st[1])
        vals = {
            ("root", "rotation"): ro, ("root", "position"): rp,
            ("body", "rotation"): bo, ("body", "position"): _waist(bo), ("head", "rotation"): hd,
        }
        for b in ("rightArm", "leftArm", "rightLeg", "leftLeg"):
            vals[(b, "rotation")] = R[b]
        for b in scale_bones:
            vals[(b, "scale")] = _interp(scale_seq[b], t, LL)
        for k, v in vals.items():
            tracks.setdefault(k, []).append((t, v))

    bones = {}
    for (b, ch), smp in tracks.items():
        tol = 0.25 if ch == "rotation" else 0.02
        if all(max(abs(x - y) for x, y in zip(v, smp[0][1])) < 1e-6 for _, v in smp) and not (hold_molang and (b, ch) in hold_molang):
            bones.setdefault(b, {})[ch] = [_num(x) for x in smp[0][1]]
            continue
        smp = _simplify(smp, tol)
        out = {_key(t): [_num(x) for x in v] for t, v in smp}
        if hold_molang and (b, ch) in hold_molang:
            last = _key(smp[-1][0])
            out[last] = [f"{_num(x)} + {m}" if m else _num(x) for x, m in zip(smp[-1][1], hold_molang[(b, ch)])]
        bones.setdefault(b, {})[ch] = out
    if tail:
        bones["tail"] = tail
    return bones


def strike(frames, length, **kw):
    return {"loop": "hold_on_last_frame", "animation_length": length, "override_previous_animation": True,
            "bones": bake(frames, length, **kw)}


def looped(frames, length, **kw):
    return {"loop": True, "animation_length": length, "override_previous_animation": True,
            "bones": bake(frames, length, loop=True, **kw)}


def mirrored(frames, keep_last_guard=True):
    out = [(t, mirror(p), e) for t, p, e in frames]
    if keep_last_guard:  # the guard is asymmetric (orthodox): a mirrored move still settles into it
        out[-1] = (out[-1][0], frames[-1][1], out[-1][2])
    return out


def tremble(amp=0.25, f1=2900.0, f2=2300.0):
    """Molang for a held pose that shakes with power (root position x/z)."""
    return {("root", "position"): [f"math.sin(query.life_time * {f1}) * {amp}", None, f"math.cos(query.life_time * {f2}) * {amp}"]}


def breathe(amp=1.2, rate=160.0):
    """Molang for a calm held pose: the chest rises and falls."""
    return {("body", "rotation"): [f"math.sin(query.life_time * {rate}) * {amp}", None, None]}


SMEAR = (1, 1.12, 1)


# ============================================================================================ strikes
def jab_l():
    """Lead jab (3 ticks): the lead shoulder snaps forward, the hips turn in, the rear fist stays on the chin."""
    load = P(root=(0, 20, 0), body=(4, 16, 0), leftArm=(-84, 26, 0), rightArm=(-84, -32, 0), look=(0, 0, 0))
    hit = P(root=(3, 24, 0), body=(10, 32, 0), leftArm=(-92, -40, 0), rightArm=(-92, -42, 0),
            leftLeg=(-24, 0, -3), rightLeg=(18, 0, 3), step=(0, 1.0), scale={"leftArm": (1, 1.16, 1)})
    over = P(hit, body=(11, 36, 0), leftArm=(-93, -44, 0), scale={"leftArm": (1, 1.08, 1)})
    snap = P(root=(1, 18, 0), body=(6, 16, 0), leftArm=(-90, 6, 0), rightArm=(-86, -34, 0), step=(0, 0.3), scale={})
    return strike([(0.0, load, "lin"), (0.045, hit, "in"), (0.065, over, "out"), (0.1, snap, "out3"), (0.15, G, "io")], 0.15)


def jab_r():
    """Rear cross (3 ticks): hips then shoulders turn over, the rear foot pivots, the lead fist guards the jaw."""
    load = P(root=(0, 24, 0), body=(3, 22, 0), rightArm=(-72, -26, 0), leftArm=(-98, 20, 0))
    drive = P(root=(1, 8, 0), body=(5, 0, 0), rightArm=(-86, -4, 0), leftArm=(-100, 26, 0), scale={"rightArm": SMEAR})
    hit = P(root=(3, -8, 0), body=(9, -24, 0), rightArm=(-93, 26, 0), leftArm=(-104, 34, 0),
            leftLeg=(-24, 0, -3), rightLeg=(18, 0, 4), step=(0, 0.9), scale={"rightArm": (1, 1.1, 1)})
    over = P(hit, root=(4, -12, 0), body=(10, -30, 0), rightArm=(-95, 30, 0), scale={"rightArm": (1, 1.03, 1)})
    back = P(root=(2, 4, 0), body=(6, -4, 0), rightArm=(-84, -14, 0), leftArm=(-98, 22, 0), step=(0, 0.4), scale={})
    return strike([(0.0, load, "lin"), (0.025, drive, "in"), (0.05, hit, "in"), (0.07, over, "out"),
                   (0.105, back, "io"), (0.15, G, "out")], 0.15)


def kick():
    """Rear-leg front kick (5 ticks): lean back to counterbalance, arms open, the kicking leg snaps up."""
    arms = dict(rightArm=(-10, 0, 34), leftArm=(-86, 24, -14))
    chamber = P(root=(-2, 8, 0), body=(-4, 6, 0), rightLeg=(-48, 0, 3), leftLeg=(4, 0, -3), **arms)
    hit = P(chamber, root=(-4, 4, 0), body=(-14, 2, 0), rightLeg=(-104, 0, 0), leftLeg=(8, 0, -3),
            rightArm=(18, 0, 30), leftArm=(-92, 30, -18), step=(0, 0.4), look=(6, 0, 0), scale={"rightLeg": (1, 1.1, 1)})
    over = P(hit, rightLeg=(-110, 0, 0), body=(-16, 2, 0), scale={})
    retract = P(chamber, rightLeg=(-60, 0, 3), body=(-6, 6, 0), step=(0, 0.6))
    land = P(root=(2, 10, 0), body=(6, 8, 0), rightLeg=(18, 0, 3), leftLeg=(-20, 0, -3), step=(0, 0.6))
    return strike([(0.0, chamber, "lin"), (0.055, hit, "in"), (0.08, over, "out"), (0.14, retract, "io"),
                   (0.2, land, "io"), (0.25, G, "io")], 0.25)


def round_r():
    """Rear roundhouse (6 ticks): the support foot pivots, the hips turn over, the leg whips across at head height."""
    load = P(root=(0, 30, 0), body=(2, 14, 0), rightLeg=(16, 0, 10), leftLeg=(-12, 0, -3),
             rightArm=(-60, -30, 10), leftArm=(-96, 24, -6))
    whip = P(load, root=(0, -20, 8), body=(0, 6, 8), rightLeg=(-40, 0, 56), leftLeg=(0, 0, -8),
             rightArm=(-10, 0, 40), scale={"rightLeg": (1, 1.12, 1)})
    hit = P(load, root=(0, -64, 10), body=(0, 6, 12), rightLeg=(-14, 0, 92), leftLeg=(2, 0, -10),
            rightArm=(20, 0, 36), leftArm=(-94, 36, -10), look=(0, 0, 0), scale={"rightLeg": (1, 1.04, 1)})
    over = P(hit, root=(0, -80, 10), rightLeg=(-12, 0, 90), scale={})
    recoil = P(hit, root=(0, -44, 6), body=(2, 10, 6), rightLeg=(-30, 0, 50), rightArm=(-30, -10, 30), scale={})
    land = P(root=(2, -6, 0), body=(5, 14, 0), rightLeg=(12, 0, 8), leftLeg=(-18, 0, -3), rightArm=(-70, -26, 4))
    return [(0.0, load, "lin"), (0.03, whip, "in"), (0.055, hit, "in3"), (0.085, over, "out"),
            (0.15, recoil, "io"), (0.23, land, "io"), (0.3, G, "io")]


def upper():
    """Rear uppercut (5 ticks): dip low with the fist at the hip, drive up through the legs, rise onto the toes."""
    dip = P(root=(4, 24, 0), body=(16, 26, 0), rightArm=(-8, -10, 12), leftArm=(-100, 24, 0),
            leftLeg=(-26, 0, -4), rightLeg=(24, 0, 4), look=(-4, 0, 0))
    drive = P(dip, root=(2, 6, 0), body=(6, 4, 0), rightArm=(-80, -6, 4), scale={"rightArm": SMEAR})
    hit = P(dip, root=(-2, -10, 0), body=(-10, -22, 0), rightArm=(-158, 10, 0), leftArm=(-104, 34, 0),
            leftLeg=(-12, 0, -3), rightLeg=(10, 0, 3), air=0.8, step=(0, 0.6), look=(-14, 0, 0), scale={"rightArm": (1, 1.08, 1)})
    follow = P(hit, root=(-3, -14, 0), body=(-14, -26, 0), rightArm=(-172, 8, 0), air=1.2, look=(-18, 0, 0), scale={})
    settle = P(root=(0, 4, 0), body=(0, 0, 0), rightArm=(-120, -16, 0), leftArm=(-98, 22, 0), air=0.2, step=(0, 0.6), look=(-6, 0, 0))
    return strike([(0.0, dip, "lin"), (0.025, drive, "in"), (0.05, hit, "in"), (0.09, follow, "out"),
                   (0.16, settle, "io"), (0.25, G, "io")], 0.25)


def axe():
    """Axe kick (pose 10, 7 ticks): the straight leg hangs at the apex, then the heel hammers down."""
    arms = dict(rightArm=(-30, 0, 46), leftArm=(-60, 20, -40))
    high = P(root=(-4, 4, 0), body=(-14, 6, 0), rightLeg=(-150, 0, 10), leftLeg=(4, 0, -3), air=0.4, look=(6, 0, 0), **arms)
    apex = P(high, root=(-5, 4, 0), body=(-18, 6, 0), rightLeg=(-170, 0, 6), air=0.8)
    fall = P(apex, root=(0, 4, 0), body=(0, 6, 0), rightLeg=(-104, 0, 3), rightArm=(-8, 0, 36), air=0.4, scale={"rightLeg": (1, 1.14, 1)})
    hit = P(high, root=(4, 4, 0), body=(20, 4, 0), rightLeg=(-34, 0, 0), leftLeg=(22, 0, -3),
            rightArm=(24, 0, 30), leftArm=(-40, 16, -30), air=0, step=(0, 0.6), look=(12, 0, 0), scale={})
    crush = P(hit, body=(24, 4, 0), rightLeg=(-30, 0, 0), leftLeg=(28, 0, -3))
    hold = P(crush, body=(22, 4, 0))
    rise = P(root=(2, 10, 0), body=(8, 10, 0), rightLeg=(-12, 0, 3), leftLeg=(16, 0, -3), rightArm=(-60, -26, 6),
             leftArm=(-86, 14, -6), step=(0, 0.6), look=(4, 0, 0))
    return strike([(0.0, high, "lin"), (0.025, apex, "out"), (0.045, fall, "in"), (0.065, hit, "in"),
                   (0.09, crush, "out"), (0.15, hold, "lin"), (0.24, rise, "io"), (0.35, G, "io")], 0.35)


def rush():
    """Machine-gun flurry (looping 0.2 s, 20 punches/s): fists alternate face and body, the torso rocks with
    each one, wide planted base. Right fists land on the server's hit ticks (0.05, 0.15)."""
    base = dict(root=(4, 8, 0), leftLeg=(-24, 0, -6), rightLeg=(22, 0, 6))
    R_back, L_back = (-70, -36, 0), (-74, 34, 0)
    R_face, R_body = (-98, 22, 0), (-74, 18, 6)
    L_face, L_body = (-98, -20, 0), (-74, -16, -6)
    p0 = P(**base, body=(10, 20, 0), leftArm=L_body, rightArm=R_back, scale={"leftArm": (1, 1.1, 1)})       # left body shot
    p1 = P(**base, body=(9, 0, 0), leftArm=(-80, 20, 0), rightArm=(-86, 0, 0), scale={})
    p2 = P(**base, body=(8, -20, 0), leftArm=L_back, rightArm=R_face, scale={"rightArm": (1, 1.12, 1)})     # right to the face
    p3 = P(**base, body=(9, 0, 0), leftArm=(-86, 0, 0), rightArm=(-82, -20, 0), scale={})
    p4 = P(**base, body=(8, 20, 0), leftArm=L_face, rightArm=R_back, scale={"leftArm": (1, 1.12, 1)})       # left to the face
    p5 = P(p1)
    p6 = P(**base, body=(11, -22, 0), leftArm=L_back, rightArm=R_body, scale={"rightArm": (1, 1.1, 1)})     # right body shot
    p7 = P(p3)
    fr = [(0.0, p0, "lin"), (0.025, p1, "out"), (0.05, p2, "in"), (0.075, p3, "out"), (0.1, p4, "in"),
          (0.125, p5, "out"), (0.15, p6, "in"), (0.175, p7, "out"), (0.2, p0, "in")]
    return looped(fr, 0.2)


def slash_frames():
    """Right-hand diagonal cut (3 ticks): sword cocked back over the right shoulder, the torso uncoils and the
    blade comes down across to the left hip; the free arm opens for balance then rises for the next cut."""
    wind = P(root=(0, 26, 0), body=(-6, 24, 0), rightArm=(-160, 14, 24), leftArm=(-70, 20, -16),
             leftLeg=(-14, 0, -3), rightLeg=(14, 0, 3), look=(-2, 0, 0))
    drive = P(wind, root=(1, 8, 0), body=(2, 4, 0), rightArm=(-120, -4, 12), scale={"rightArm": (1, 1.1, 1)})
    hit = P(wind, root=(3, -12, 0), body=(14, -26, 0), rightArm=(-48, -36, 0), leftArm=(-30, 10, -36),
            leftLeg=(-26, 0, -4), rightLeg=(20, 0, 4), step=(0, 0.8), look=(4, 0, 0), scale={"rightArm": (1, 1.04, 1)})
    through = P(hit, root=(4, -16, 0), body=(16, -34, 0), rightArm=(-24, -48, 0), scale={})
    settle = P(through, root=(3, -12, 0), body=(12, -28, 0), rightArm=(-34, -40, 0), leftArm=(-60, 0, -24))
    ready = P(root=(1, 0, 0), body=(6, -10, 0), rightArm=(-60, -24, 0), leftArm=(-110, -10, -20),
              leftLeg=(-18, 0, -3), rightLeg=(16, 0, 3), step=(0, 0.6), scale={})
    return [(0.0, wind, "lin"), (0.022, drive, "in"), (0.045, hit, "in"), (0.07, through, "out"),
            (0.1, settle, "out"), (0.15, ready, "io")]


def dodge():
    """Dodge (pose 29): a sharp slip away from the blow, weight on the far leg, then back to the guard."""
    slip = P(root=(-2, 24, 0), body=(-10, 18, 22), leftArm=(-110, 30, -10), rightArm=(-90, -40, 10),
             leftLeg=(-8, 0, -14), rightLeg=(10, 0, 18), step=(-1.6, -0.6), look=(4, 0, 0))
    deep = P(slip, body=(-12, 18, 26), step=(-2.0, -0.8))
    return strike([(0.0, G, "lin"), (0.05, slip, "out3"), (0.12, deep, "out"), (0.25, P(slip, body=(-4, 14, 12), step=(-1.0, -0.4)), "io")], 0.25)


# ======================================================================================= sword poses
WIDE = dict(rightLeg=(22, 0, 6), leftLeg=(-24, 0, -6))       # a planted, wide base
# two-handed ready: both hands on the hilt in front of the belly, blade angled up at the opponent's eyes
READY2H = _raw(root=(0, 10, 0), body=(6, 6, 0), rightArm=(-44, -28, 0), leftArm=(-44, 40, 0), **WIDE)
# one-handed ready: blade hand forward and low, the free hand up as a guard
READY1H = P(READY2H, rightArm=(-40, -14, 0), leftArm=(-86, 20, -8))


def cleave():
    """Two-handed overhead cleave that buries the weapon in the ground (pose 37, 7 ticks)."""
    raised = P(READY2H, root=(-2, 6, 0), body=(-12, 4, 0), rightArm=(-172, -12, 0), leftArm=(-172, 14, 0),
               rightLeg=(14, 0, 5), leftLeg=(-16, 0, -5), air=0.3, look=(-8, 0, 0))
    apex = P(raised, body=(-18, 4, 0), rightArm=(-190, -8, 0), leftArm=(-190, 10, 0), air=0.6)
    drive = P(raised, root=(2, 4, 0), body=(8, 2, 0), rightArm=(-112, -18, 0), leftArm=(-112, 22, 0), air=0.2,
              scale={"rightArm": (1, 1.12, 1), "leftArm": (1, 1.12, 1)})
    hit = P(READY2H, root=(2, 2, 0), body=(30, 0, 0), rightArm=(-50, -24, 0), leftArm=(-50, 30, 0),
            rightLeg=(30, 0, 7), leftLeg=(-34, 0, -7), air=0, step=(0, 0.8), look=(10, 0, 0),
            scale={"rightArm": (1, 1.04, 1), "leftArm": (1, 1.04, 1)})
    crush = P(hit, body=(36, 0, 0), rightArm=(-42, -24, 0), leftArm=(-42, 30, 0), rightLeg=(34, 0, 7), leftLeg=(-38, 0, -7), scale={})
    hold = P(crush, body=(33, 0, 0))
    return strike([(0.0, raised, "lin"), (0.025, apex, "out"), (0.05, drive, "in"), (0.072, hit, "in"),
                   (0.11, crush, "out"), (0.2, hold, "lin"), (0.35, P(READY2H, step=(0, 0.8)), "io")], 0.35)


def thrust():
    """Lunging stab (pose 38, 4 ticks): blade drawn back at the hip, the whole body drives behind the point."""
    chamber = P(READY1H, root=(0, 34, 0), body=(-2, 16, 0), rightArm=(26, 0, 14), leftArm=(-80, 30, -10),
                rightLeg=(12, 0, 4), leftLeg=(-10, 0, -4))
    mid = P(chamber, root=(2, 8, 0), body=(8, 0, 0), rightArm=(4, -4, 4), leftArm=(-60, 10, -20), scale={"rightArm": SMEAR})
    hit = P(READY1H, root=(2, -16, 0), body=(20, -20, 0), rightArm=(0, -10, 0), leftArm=(24, 0, -36),
            leftLeg=(-44, 0, -4), rightLeg=(38, 0, 4), step=(0, 1.6), look=(4, 0, 0), scale={"rightArm": (1, 1.08, 1)})
    over = P(hit, root=(3, -20, 0), body=(24, -24, 0), step=(0, 1.9), scale={})
    hold = P(hit, body=(18, -18, 0), scale={})
    return strike([(0.0, chamber, "lin"), (0.025, mid, "in"), (0.05, hit, "in"), (0.08, over, "out"),
                   (0.14, hold, "out"), (0.25, P(READY1H, step=(0, 1.2)), "io")], 0.25)


def rising():
    """Rising cut (pose 43): from low on the left, the blade climbs to high over the right shoulder."""
    low = P(READY1H, root=(2, -24, 0), body=(16, -26, 0), rightArm=(-6, -40, 0), leftArm=(-40, 24, -14),
            rightLeg=(26, 0, 6), leftLeg=(-28, 0, -6), look=(-2, 0, 0))
    drive = P(low, root=(0, -6, 0), body=(4, -6, 0), rightArm=(-80, -16, 0), scale={"rightArm": SMEAR})
    hit = P(low, root=(-2, 14, 0), body=(-10, 22, 0), rightArm=(-150, 22, 14), leftArm=(-30, 0, -36),
            rightLeg=(12, 0, 4), leftLeg=(-14, 0, -4), air=0.8, step=(0, 0.6), look=(-10, 0, 0), scale={"rightArm": (1, 1.05, 1)})
    over = P(hit, root=(-3, 18, 0), body=(-14, 28, 0), rightArm=(-170, 30, 16), air=1.1, scale={})
    settle = P(hit, root=(0, 8, 0), body=(-2, 12, 0), rightArm=(-120, 14, 8), air=0.2, scale={})
    return strike([(0.0, low, "lin"), (0.025, drive, "in"), (0.05, hit, "in"), (0.09, over, "out"),
                   (0.16, settle, "io"), (0.25, P(READY1H, step=(0, 0.6)), "io")], 0.25)


def sweep():
    """Flat horizontal cut (pose 45): drawn from the left hip, carried round by the hips at waist height."""
    draw = P(READY1H, root=(2, -30, 0), body=(8, -36, 0), rightArm=(-36, -60, 0), leftArm=(-30, 30, -10),
             rightLeg=(24, 0, 6), leftLeg=(-24, 0, -6))
    drive = P(draw, root=(2, -16, 0), body=(6, -20, 0), rightArm=(-30, -14, 56), scale={"rightArm": SMEAR})
    hit = P(draw, root=(2, -4, 0), body=(4, -2, 0), rightArm=(-14, 0, 86), leftArm=(-40, 0, -40),
            step=(0, 0.6), scale={"rightArm": (1, 1.05, 1)})
    over = P(hit, root=(2, 14, 0), body=(4, 26, 0), rightArm=(-14, 20, 86), scale={})
    settle = P(over, root=(2, 10, 0), body=(4, 20, 0), rightArm=(-26, 14, 70))
    return strike([(0.0, draw, "lin"), (0.025, drive, "in"), (0.05, hit, "in"), (0.09, over, "out"),
                   (0.16, settle, "io"), (0.25, P(READY1H, step=(0, 0.6)), "io")], 0.25)


def blade_rush():
    """Looping sword flurry (pose 44): an X of two cuts every 0.2 s, the torso whipping left and right."""
    base = dict(**WIDE, leftArm=(-60, 20, -20))
    # the blade cocked over the right shoulder (roll kept small: at 16 deg the sword swept through the head)
    hr = P(READY1H, root=(2, 14, 0), body=(-4, 24, 0), rightArm=(-155, 24, 4), **base)
    ll = P(READY1H, root=(4, -10, 0), body=(14, -26, 0), rightArm=(-34, -50, 0), scale={"rightArm": (1, 1.1, 1)}, **base)
    hl = P(READY1H, root=(2, -8, 0), body=(-4, -18, 0), rightArm=(-155, -30, -10), scale={}, **base)
    lr = P(READY1H, root=(4, 12, 0), body=(14, 24, 0), rightArm=(-34, 36, 8), scale={"rightArm": (1, 1.1, 1)}, **base)
    hr2 = P(hr, scale={})
    return looped([(0.0, hr2, "lin"), (0.05, ll, "in"), (0.1, hl, "out"), (0.15, lr, "in"), (0.2, hr2, "out")], 0.2)


# =================================================================================== ability poses
def cup():
    """Beam charge (pose 2): Kamehameha cup - both hands drawn back to the right hip, torso coiled away from
    the target, wide braced legs, the whole body trembling with gathering energy (loops)."""
    base = P(root=(0, 30, 0), body=(-4, 26, 0), rightArm=(30, -16, 10), leftArm=(-20, 62, 0), **WIDE, look=(4, 0, 0))
    a = P(base, rightArm=(32, -16, 11), leftArm=(-18, 63, 0), body=(-5, 27, 0), step=(0.15, 0))
    b = P(base, rightArm=(28, -15, 9), leftArm=(-22, 61, 0), body=(-3, 25, 0), step=(-0.15, 0))
    return looped([(0.0, base, "lin"), (0.05, a, "io"), (0.1, b, "io"), (0.15, base, "io")], 0.15)


def _beam_release(length, recoil=True):
    cup_ = P(root=(0, 30, 0), body=(-4, 26, 0), rightArm=(30, -16, 10), leftArm=(-20, 62, 0), **WIDE)
    shove = P(root=(2, 0, 0), body=(10, 0, 0), rightArm=(-92, -12, 0), leftArm=(-92, 12, 0),
              rightLeg=(28, 0, 8), leftLeg=(-30, 0, -8), step=(0, 0.8), look=(-6, 0, 0),
              scale={"rightArm": SMEAR, "leftArm": SMEAR})
    brace = P(shove, body=(6, 0, 0), rightArm=(-90, -10, 0), leftArm=(-90, 10, 0), step=(0, 0.4), scale={})
    fr = [(0.0, cup_, "lin"), (0.04, shove, "in"), (0.1, brace, "out")]
    t, k = 0.1, 0
    if recoil:
        while t < length - 0.06:
            t = round(t + 0.06, 3)
            k += 1
            fr.append((t, P(brace, body=(4 if k % 2 else 8, 0, 0), step=(0, 0.2 if k % 2 else 0.5)), "io"))
    if fr[-1][0] < length:
        fr.append((length, brace, "io"))
    return fr


def beam_fire():
    """Beam fire (pose 42): out of the cupped charge both palms shove forward, the legs brace against the recoil."""
    return strike(_beam_release(0.6), 0.6, hold_molang=tremble(0.2))


def pose_beam():
    """Pose 1: the beam release (also the two-sword cross cut): palms or blades thrust out together."""
    return strike(_beam_release(0.3, recoil=False), 0.3, hold_molang=tremble(0.15))


def point():
    """Pose 4: aim / ball throw / ki blast - arm cocked back by the ear, then the palm snaps out and the other
    hand braces the wrist, rear leg driving."""
    load = P(root=(0, 30, 0), body=(-4, 22, 0), rightArm=(-150, 30, 30), leftArm=(-80, 30, -10),
             leftLeg=(-14, 0, -3), rightLeg=(14, 0, 3))
    out = P(root=(2, -10, 0), body=(8, -20, 0), rightArm=(-94, 18, 0), leftArm=(-82, 50, 0),
            leftLeg=(-24, 0, -4), rightLeg=(20, 0, 4), step=(0, 0.6), scale={"rightArm": SMEAR})
    over = P(out, body=(10, -24, 0), rightArm=(-96, 20, 0), scale={"rightArm": (1, 1.03, 1)})
    hold = P(out, body=(7, -18, 0), rightArm=(-92, 18, 0), scale={})
    return strike([(0.0, load, "lin"), (0.045, out, "in"), (0.07, over, "out"), (0.2, hold, "io")], 0.2, hold_molang=tremble(0.12))


def raise_():
    """Pose 3: both arms swept up overhead to hold a giant sphere (Spirit Bomb, Supernova, Solar Flare)."""
    load = P(root=(0, 0, 0), body=(10, 0, 0), rightArm=(-20, 0, 20), leftArm=(-20, 0, -20),
             rightLeg=(8, 0, 6), leftLeg=(-8, 0, -6), look=(6, 0, 0))
    up = P(load, body=(-12, 0, 0), rightArm=(-176, 0, -14), leftArm=(-176, 0, 14), rightLeg=(14, 0, 9), leftLeg=(-14, 0, -9),
           look=(-26, 0, 0))
    over = P(up, body=(-15, 0, 0), rightArm=(-182, 0, -12), leftArm=(-182, 0, 12))
    hold = P(up, body=(-11, 0, 0), rightArm=(-174, 0, -15), leftArm=(-174, 0, 15))
    return strike([(0.0, load, "lin"), (0.12, up, "out3"), (0.2, over, "out"), (0.4, hold, "io")], 0.4,
                  hold_molang={**tremble(0.15), ("rightArm", "rotation"): ["math.sin(query.life_time * 1900.0) * 1.5", None, None],
                               ("leftArm", "rotation"): ["math.sin(query.life_time * 1700.0 + 40) * 1.5", None, None]})


def finger_up():
    """Pose 23: one arm thrust straight up (Death Ball, Supernova, Kirin) - the body arches, the other fist clenched."""
    load = P(root=(0, 10, 0), body=(10, 8, 0), rightArm=(-40, 0, 10), leftArm=(-30, 0, -20), look=(4, 0, 0))
    up = P(root=(-2, 6, 0), body=(-12, 4, 0), rightArm=(-178, 0, -6), leftArm=(6, 0, -22),
           rightLeg=(12, 0, 7), leftLeg=(-12, 0, -7), look=(-22, 0, 0), scale={"rightArm": (1, 1.1, 1)})
    over = P(up, body=(-15, 4, 0), rightArm=(-182, 0, -4), scale={})
    hold = P(up, body=(-10, 4, 0), rightArm=(-176, 0, -6), scale={})
    return strike([(0.0, load, "lin"), (0.08, up, "out3"), (0.15, over, "out"), (0.35, hold, "io")], 0.35,
                  hold_molang={**tremble(0.12), ("rightArm", "rotation"): ["math.sin(query.life_time * 2000.0) * 1.2", None, None]})


def handsign():
    """Pose 21: domain / summoning hand sign - the hands snap together before the chest, a slight dip and the
    head bows over them, then held with calm breathing."""
    load = P(N, rightArm=(-50, 30, 24), leftArm=(-50, -30, -24), rightLeg=(6, 0, 3), leftLeg=(-6, 0, -3))
    snap = P(N, body=(8, 0, 0), rightArm=(-80, -36, 0), leftArm=(-80, 36, 0), rightLeg=(8, 0, 5), leftLeg=(-8, 0, -5),
             look=(10, 0, 0))
    settle = P(snap, body=(5, 0, 0), rightArm=(-76, -34, 0), leftArm=(-76, 34, 0), look=(6, 0, 0))
    return strike([(0.0, load, "lin"), (0.06, snap, "in"), (0.12, settle, "out"), (0.3, settle, "lin")], 0.3, hold_molang=breathe(1.5))


def seal():
    """Pose 35: ninja hand seals - hands flick through two signs and lock together."""
    a = P(N, body=(4, 0, 0), rightArm=(-70, -30, 0), leftArm=(-70, 30, 0), rightLeg=(8, 0, 5), leftLeg=(-8, 0, -5), look=(8, 0, 0))
    b = P(a, rightArm=(-90, -40, 6), leftArm=(-60, 26, 0))
    c = P(a, rightArm=(-64, -28, 0), leftArm=(-92, 38, -6))
    lock = P(a, body=(7, 0, 0), rightArm=(-82, -38, 0), leftArm=(-82, 38, 0), look=(10, 0, 0))
    return strike([(0.0, P(N), "lin"), (0.06, a, "out"), (0.12, b, "io"), (0.18, c, "io"), (0.25, lock, "io"),
                   (0.4, P(lock, body=(5, 0, 0)), "io")], 0.4, hold_molang=breathe(1.2))


def powerup():
    """Pose 22: transformation scream - hunch and gather (arms crossed low), then explode outward: chest up,
    head thrown back, arms driven down and out with clenched fists, wide legs, shaking with power."""
    gather = P(N, root=(0, 0, 0), body=(22, 0, 0), rightArm=(-54, -40, 0), leftArm=(-54, 40, 0),
               rightLeg=(12, 0, 8), leftLeg=(-12, 0, -8), look=(16, 0, 0))
    burst = P(N, body=(-14, 0, 0), rightArm=(-14, 0, 38), leftArm=(-14, 0, -38),
              rightLeg=(14, 0, 16), leftLeg=(-14, 0, -16), look=(-24, 0, 0), air=0.4)
    over = P(burst, body=(-18, 0, 0), rightArm=(-10, 0, 44), leftArm=(-10, 0, -44), air=0.2)
    hold = P(burst, body=(-12, 0, 0), rightArm=(-16, 0, 34), leftArm=(-16, 0, -34), air=0)
    mol = {**tremble(0.3, 3100, 2700), ("rightArm", "rotation"): [None, None, "math.sin(query.life_time * 2500.0) * 2"],
           ("leftArm", "rotation"): [None, None, "-math.sin(query.life_time * 2300.0) * 2"],
           ("body", "rotation"): ["math.sin(query.life_time * 2900.0) * 1.2", None, None]}
    return strike([(0.0, P(N), "lin"), (0.1, gather, "out"), (0.16, P(gather, body=(26, 0, 0)), "io"),
                   (0.22, burst, "in"), (0.3, over, "out"), (0.45, hold, "io")], 0.45, hold_molang=mol)


def arms_wide():
    """Pose 27: Final Flash charge / tendrils - chest open, arms flung wide and back, legs braced."""
    load = P(N, body=(10, 0, 0), rightArm=(-50, -30, 0), leftArm=(-50, 30, 0), look=(8, 0, 0))
    wide = P(N, body=(-10, 0, 0), rightArm=(-14, 0, 92), leftArm=(-14, 0, -92), rightLeg=(14, 0, 9), leftLeg=(-14, 0, -9),
             look=(-10, 0, 0))
    over = P(wide, rightArm=(-8, 0, 100), leftArm=(-8, 0, -100), body=(-13, 0, 0))
    hold = P(wide, rightArm=(-12, 0, 94), leftArm=(-12, 0, -94))
    return strike([(0.0, load, "lin"), (0.08, wide, "out3"), (0.15, over, "out"), (0.3, hold, "io")], 0.3, hold_molang=tremble(0.2))


def fuga():
    """Pose 20: archer stance (Fuga, Susanoo arrow) - body turned side-on, the bow arm straight at the target,
    the draw arm pulled back level to the shoulder line, the string held with trembling tension."""
    nock = P(N, root=(0, 40, 0), body=(2, 30, 0), rightArm=(-80, -40, 0), leftArm=(-80, 30, 0),
             rightLeg=(16, 0, 6), leftLeg=(-18, 0, -6))
    draw = P(nock, root=(0, 50, 0), body=(-2, 36, 0), rightArm=(0, 0, 88), leftArm=(0, 0, -90),
             rightLeg=(18, 0, 7), leftLeg=(-20, 0, -7), look=(0, 0, 0))
    hold = P(draw, rightArm=(0, 0, 92))
    return strike([(0.0, nock, "lin"), (0.08, P(nock, rightArm=(-60, -30, 40), leftArm=(-40, 6, -60)), "io"),
                   (0.22, draw, "io"), (0.32, hold, "out")], 0.32,
                  hold_molang={("rightArm", "rotation"): [None, None, "math.sin(query.life_time * 2400.0) * 1.5"]})


def void_sign():
    """Pose 26: Gojo's Unlimited Void / Kamui / Amaterasu - one hand raised before the face, fingers crossed,
    the other arm loose, head tilted with total calm."""
    load = P(N, rightArm=(-30, 0, 8))
    up = P(N, body=(-2, -10, 0), rightArm=(-126, -18, 0), leftArm=(4, 0, -6), look=(-4, 10, 6))
    return strike([(0.0, load, "lin"), (0.1, up, "out3"), (0.25, P(up, rightArm=(-122, -18, 0)), "io")], 0.25, hold_molang=breathe(1))


def two_fingers():
    """Pose 25: Instant Transmission - two fingers raised to the forehead, eyes closed in focus."""
    up = P(N, body=(2, 0, 0), rightArm=(-152, -40, 0), leftArm=(2, 0, -8), look=(8, 0, 0))
    return strike([(0.0, P(N), "lin"), (0.1, up, "out3"), (0.25, P(up, rightArm=(-150, -40, 0)), "io")], 0.25, hold_molang=breathe(1))


def rasengan():
    """Pose 36: forming the Rasengan (held) - the right palm cupped out in front of the hip with the ball on it,
    the left hand circling over it to shape the spin, knees sunk, the body leaning over the ball. The drive
    into the target is the palm strike (pose 41)."""
    base = P(root=(2, 20, 0), body=(14, 14, 0), rightArm=(-56, -14, 0), leftArm=(-74, 52, 0),
             rightLeg=(24, 0, 7), leftLeg=(-26, 0, -7), look=(-10, 0, 0))
    return strike([(0.0, G, "lin"), (0.1, base, "out3"), (0.2, base, "lin")], 0.2,
                  hold_molang={("leftArm", "rotation"): ["math.sin(query.life_time * 1100.0) * 8", "math.cos(query.life_time * 1100.0) * 8", None],
                               **tremble(0.12)})


def prayer():
    """Pose 39: Netero's gassho - palms open wide, then clap together, a deep bow of the head."""
    open_ = P(N, rightArm=(-60, 30, 40), leftArm=(-60, -30, -40), rightLeg=(4, 0, 4), leftLeg=(-4, 0, -4))
    clap = P(open_, body=(12, 0, 0), rightArm=(-82, -36, 0), leftArm=(-82, 36, 0), look=(16, 0, 0))
    settle = P(clap, body=(9, 0, 0), rightArm=(-78, -34, 0), leftArm=(-78, 34, 0), look=(14, 0, 0))
    return strike([(0.0, open_, "lin"), (0.045, clap, "in"), (0.08, settle, "out"), (0.3, settle, "lin")], 0.3, hold_molang=breathe(0.8))


def palm():
    """Pose 41: open-palm strike (Shinra Tensei, Netero's First Hand): palm driven straight out, rear leg pushing."""
    load = P(root=(0, 28, 0), body=(2, 24, 0), rightArm=(-60, -20, 16), leftArm=(-90, 30, -6))
    mid = P(load, root=(1, 8, 0), body=(5, 4, 0), rightArm=(-84, -4, 4), scale={"rightArm": SMEAR})
    hit = P(root=(2, -12, 0), body=(10, -24, 0), rightArm=(-94, 20, 0), leftArm=(-20, 0, -30),
            leftLeg=(-28, 0, -5), rightLeg=(24, 0, 5), step=(0, 1.0), look=(2, 0, 0), scale={"rightArm": (1, 1.07, 1)})
    over = P(hit, root=(3, -14, 0), body=(12, -28, 0), rightArm=(-96, 22, 0))
    hold = P(hit, body=(8, -20, 0), rightArm=(-92, 18, 0), scale={})
    return strike([(0.0, load, "lin"), (0.025, mid, "in"), (0.05, hit, "in"), (0.08, over, "out"), (0.3, hold, "io")], 0.3)


def tail_strike():
    """Pose 40: Meruem spins on the spot and the tail cracks across the target (6 ticks)."""
    arms = dict(rightArm=(-40, 0, 50), leftArm=(-40, 0, -50))
    load = P(root=(0, -30, 0), body=(8, -10, 0), **WIDE, **arms)
    fr = [(0.0, load, "lin"), (0.03, P(load, root=(0, 70, 0)), "in"), (0.06, P(load, root=(0, 190, 0), body=(14, -6, 0),
          rightArm=(-20, 0, 66), leftArm=(-50, 0, -34)), "in"), (0.12, P(load, root=(0, 290, 0)), "out"),
          (0.22, P(G, root=(0, 350, 0)), "io"), (0.3, P(G, root=(0, 376, 0)), "out")]
    tail = {"rotation": {"0.0": [-10, -50, 0], "0.03": [20, -30, 0], "0.06": [60, 40, 0],
                         "0.12": [50, 70, 0], "0.22": [20, 20, 0], "0.3": [10, 0, 0]}}
    a = strike(fr, 0.3, tail=tail)
    a["bones"]["head"]["rotation"] = {"0.0": [0, 20, 0], "0.06": [0, -40, 0], "0.12": [0, 0, 0], "0.3": [-5, -26, 0]}
    return a


def ground_touch():
    """Pose 46: palm slammed flat on the ground (Shigaraki's Decay, summoning, ice wall): a deep lunge, the torso
    folding down over the lead leg so the straight arm reaches the floor, the other arm flung back, eyes up."""
    stand = P(N, rightArm=(-60, 0, 14), leftArm=(-10, 0, -8), look=(4, 0, 0))
    raise_ = P(stand, body=(-6, 0, 0), rightArm=(-150, -6, 8), leftArm=(10, 0, -20), rightLeg=(10, 0, 6), leftLeg=(-14, 0, -6))
    down = P(N, body=(60, 0, 0), rightArm=(-72, -6, 0), leftArm=(30, 0, -34),
             rightLeg=(52, 0, 8), leftLeg=(-58, 0, -6), look=(-26, 0, 0), scale={"rightArm": (1, 1.06, 1)})
    press = P(down, body=(62, 0, 0), rightArm=(-70, -6, 0), scale={})
    return strike([(0.0, stand, "lin"), (0.04, raise_, "out"), (0.08, down, "in"), (0.12, press, "out"), (0.4, press, "lin")], 0.4,
                  hold_molang=breathe(2, 500))


def tail_whip():
    """Pose 33: Frieza's tail lash - turns his back, the tail cracks across, hands loose."""
    a = P(N, root=(0, -20, 0), body=(4, -10, 0), rightArm=(-20, 0, 30), leftArm=(-20, 0, -30), **WIDE)
    b = P(a, root=(0, 150, 0), body=(8, 10, 0))
    c = P(a, root=(0, 175, 0), body=(6, 6, 0))
    an = strike([(0.0, a, "lin"), (0.1, b, "in"), (0.2, c, "out")], 0.2,
                tail={"rotation": {"0.0": [10, -40, 0], "0.1": [45, 60, 0], "0.2": [35, 40, 0]}})
    an["bones"]["head"]["rotation"] = {"0.0": [0, 20, 0], "0.1": [0, -60, 0], "0.2": [0, -70, 0]}
    return an


def pump():
    """Pose 30: Luffy's Gear 2 - crouched low on a wide base, hands toward the ground, legs pumping the blood."""
    low = P(N, body=(34, 0, 0), rightArm=(-40, 0, 12), leftArm=(-40, 0, -12), rightLeg=(26, 0, 14), leftLeg=(-26, 0, -14),
            look=(-28, 0, 0))
    return strike([(0.0, P(N), "lin"), (0.12, low, "out3"), (0.25, low, "lin")], 0.25,
                  hold_molang={("rightLeg", "rotation"): ["math.sin(query.life_time * 1400.0) * 8", None, None],
                               ("leftLeg", "rotation"): ["-math.sin(query.life_time * 1400.0) * 8", None, None],
                               **breathe(3, 700)})


def cross():
    """Pose 31: victory 'Tch.' - arms folded high on the chest, weight on one leg, chin up and turned away."""
    f = P(N, body=(-3, 0, 0), rightArm=(-62, -52, 0), leftArm=(-54, 52, 0), rightLeg=(2, 0, 4), leftLeg=(-6, 0, -2),
          head=(-10, 28, 6))
    return strike([(0.0, P(N), "lin"), (0.14, f, "out3"), (0.3, f, "lin")], 0.3, hold_molang=breathe(1))


def scratch():
    """Pose 34: Goku's sheepish grin - hand to the back of the head, a little bounce."""
    f = P(N, body=(2, 0, -3), rightArm=(-168, -24, 0), leftArm=(4, 0, -6), head=(-6, 0, -10))
    return strike([(0.0, P(N), "lin"), (0.12, f, "out3"), (0.3, f, "lin")], 0.3,
                  hold_molang={("rightArm", "rotation"): [None, "math.sin(query.life_time * 900.0) * 5", None],
                               ("root", "position"): [None, "math.abs(math.sin(query.life_time * 300.0)) * 0.4", None]})


def tie_bandana():
    """Pose 32: Zoro gets serious - both hands up behind his head tying the bandana, head bowed."""
    f = P(N, body=(4, 0, 0), rightArm=(-166, -34, 0), leftArm=(-166, 34, 0), look=(14, 0, 0))
    g = P(f, rightArm=(-160, -24, 0), leftArm=(-170, 40, 0))
    return strike([(0.0, P(N), "lin"), (0.15, f, "out3"), (0.3, g, "io"), (0.45, f, "io")], 0.45, hold_molang=breathe(1))


def flinch():
    """Hurt recoil (pain face, pose 0): the head snaps back, the torso folds, the arms fly loose, a stagger back,
    then a hunched, guarded hold while the pain face shows."""
    # (the arms stay LOW: the hold lasts as long as the pain face, and arms held up in front read as zombie arms)
    hit = P(G, root=(-4, 16, 0), body=(-18, 16, -6), leftArm=(-10, 6, -26), rightArm=(-6, -6, 24),
            leftLeg=(-8, 0, -4), rightLeg=(18, 0, 4), step=(0, -1.2), look=(-20, 0, 8))
    fold = P(G, root=(0, 16, 0), body=(16, 10, 4), leftArm=(-22, 14, -8), rightArm=(-16, -14, 8),
             leftLeg=(-12, 0, -4), rightLeg=(16, 0, 4), step=(0, -1.0), look=(10, 0, -4))
    return strike([(0.0, G, "lin"), (0.06, hit, "out3"), (0.2, fold, "io"), (0.35, P(fold, body=(12, 10, 2)), "io")], 0.35,
                  hold_molang=breathe(2.5, 400))


# --------------------------------------------------------------- Luffy's rubber attacks (scale = reach)
def pistol():
    """Pose 13: Gum-Gum Pistol - the arm flies back behind him, the hips wind, then it snaps out at full stretch."""
    # the arm winds back high over the shoulder and comes over the top, so the stretched arm never digs into the floor
    back = P(root=(0, 30, 0), body=(-4, 30, 0), rightArm=(-250, 0, 14), leftArm=(-90, 30, -10), scale={"rightArm": (1, 1, 1)})
    far = P(back, rightArm=(-262, 0, 10), body=(-6, 34, 0), scale={"rightArm": (1, 3.5, 1)})
    hit = P(root=(2, -14, 0), body=(10, -24, 0), rightArm=(-92, 24, 0), leftArm=(-30, 10, -30),
            leftLeg=(-28, 0, -4), rightLeg=(24, 0, 4), step=(0, 0.8), scale={"rightArm": (1, 7.5, 1)})
    hold = P(hit, rightArm=(-90, 24, 0), scale={"rightArm": (1, 7, 1)})
    return strike([(0.0, back, "lin"), (0.1, far, "out"), (0.18, hit, "in"), (0.3, hold, "out")], 0.3)


def bazooka():
    """Pose 15: Gum-Gum Bazooka - both arms stretch far back, the body coils, then both palms slam forward."""
    back = P(root=(0, 0, 0), body=(-10, 0, 0), rightArm=(-250, -10, 0), leftArm=(-250, 10, 0), **WIDE, scale={})
    far = P(back, rightArm=(-262, -12, 0), leftArm=(-262, 12, 0), body=(-14, 0, 0),
            scale={"rightArm": (1, 3, 1), "leftArm": (1, 3, 1)})
    hit = P(back, body=(14, 0, 0), rightArm=(-92, -6, 0), leftArm=(-92, 6, 0), step=(0, 0.8),
            scale={"rightArm": (1, 5.5, 1), "leftArm": (1, 5.5, 1)})
    hold = P(hit, body=(10, 0, 0), scale={"rightArm": (1, 5, 1), "leftArm": (1, 5, 1)})
    return strike([(0.0, back, "lin"), (0.1, far, "out"), (0.18, hit, "in"), (0.3, hold, "out")], 0.3)


def giant_fist():
    """Pose 16: Elephant Gun / giant fist - the huge fist cocked back, then driven forward with the whole body."""
    back = P(root=(0, 30, 0), body=(-6, 30, 0), rightArm=(-60, -10, 30), leftArm=(-60, 30, -20), scale={"rightArm": (3.2, 3.2, 3.2)})
    hit = P(root=(2, -14, 0), body=(12, -24, 0), rightArm=(-92, 22, 0), leftArm=(-10, 0, -30),
            leftLeg=(-30, 0, -5), rightLeg=(26, 0, 5), step=(0, 1.0), scale={"rightArm": (4.4, 4.4, 4.4)})
    hold = P(hit, body=(9, -20, 0), scale={"rightArm": (4.2, 4.2, 4.2)})
    return strike([(0.0, back, "lin"), (0.12, P(back, rightArm=(-50, -4, 40), scale={"rightArm": (4, 4, 4)}), "out"),
                   (0.2, hit, "in"), (0.35, hold, "out")], 0.35)


def giant_up():
    """Pose 18: a giant fist raised high overhead (Gear 5 / Dawn rocket), ready to come down."""
    up = P(N, body=(-12, 0, 0), rightArm=(-176, 0, -6), leftArm=(-30, 0, -30), rightLeg=(12, 0, 8), leftLeg=(-12, 0, -8),
           look=(-14, 0, 0), scale={"rightArm": (6, 6, 6)})
    return strike([(0.0, P(N, scale={"rightArm": (2, 2, 2)}), "lin"), (0.15, up, "out3"), (0.3, P(up, body=(-10, 0, 0)), "io")], 0.3,
                  hold_molang=tremble(0.15))


def whip():
    """Pose 17: Gum-Gum Whip - the leg stretches out and the hips sweep it across."""
    a = P(N, root=(0, 40, 0), body=(0, 10, -10), rightLeg=(-60, 0, 50), leftArm=(-30, 0, -40), rightArm=(-20, 0, 50),
          scale={"rightLeg": (1, 3, 1)})
    b = P(a, root=(0, -30, 0), body=(0, 10, -14), rightLeg=(-80, 0, 70), scale={"rightLeg": (1, 6, 1)})
    c = P(b, root=(0, -40, 0))
    return strike([(0.0, a, "lin"), (0.12, b, "in"), (0.3, c, "out")], 0.3)


def spin():
    """Pose 24: Zoro's Tatsumaki - both swords held out, the whole body whirling."""
    return {"loop": True, "override_previous_animation": True, "bones": {
        "root": {"rotation": [0, "query.life_time * 1800.0", 0], "position": [0, -1.2, 0]},
        "body": {"rotation": [6, 0, 0], "position": list(_num(x) for x in _waist((6, 0, 0)))},
        "rightArm": {"rotation": [-60, 0, 76]}, "leftArm": {"rotation": [-60, 0, -76]},
        "rightLeg": {"rotation": [20, 0, 10]}, "leftLeg": {"rotation": [-20, 0, -10]},
        "head": {"rotation": [-6, 0, 0]}}}


def gatling():
    """Pose 14: Gum-Gum Gatling - stretched fists blur forward in turns, the torso rocking with them."""
    st = "math.sin(query.life_time * 2400.0)"
    return {"loop": True, "override_previous_animation": True, "bones": {
        "root": {"rotation": [4, 0, 0], "position": [0, -1.4, 0]},
        "body": {"rotation": [10, f"{st} * 14", 0], "position": list(_num(x) for x in _waist((10, 0, 0)))},
        "head": {"rotation": [-14, f"-{st} * 14", 0]},
        "rightArm": {"rotation": [f"-90 + {st} * 12", f"20 + {st} * 25", 0], "scale": [1, f"4.5 + {st} * 1.5", 1]},
        "leftArm": {"rotation": [f"-90 - {st} * 12", f"-20 - {st} * 25", 0], "scale": [1, f"4.5 - {st} * 1.5", 1]},
        "rightLeg": {"rotation": [24, 0, 6]}, "leftLeg": {"rotation": [-24, 0, -6]}}}


# ================================================================================ signature techniques
# Dedicated animations for the famous moves (poses 47+, appended to build.EXTRA_POSES in SIG_POSES order).
# Charge poses loop or hold with Molang (trembling, breathing); strike poses keep the contact at ~0.05 s.
BRACE = dict(rightLeg=(24, 0, 9), leftLeg=(-26, 0, -9))           # wide, braced against recoil
PALMS = dict(rightArm=(-90, -22, 0), leftArm=(-90, 22, 0))        # both arms level, palms pressed together


def _palms_release(start, length=0.5):
    """Both straight arms sweep from `start` into the joined-palms beam pose, the legs brace, then recoil trembles."""
    swing = P(start, root=(1, 4, 0), body=(2, 2, 0), rightArm=(-70, -10, 30), leftArm=(-70, 10, -30), scale={})
    hit = P(root=(3, 0, 0), body=(12, 0, 0), step=(0, 0.9), look=(-6, 0, 0), **PALMS, **BRACE,
            scale={"rightArm": SMEAR, "leftArm": SMEAR})
    brace = P(hit, body=(7, 0, 0), step=(0, 0.5), scale={})
    fr = [(0.0, start, "lin"), (0.035, swing, "in"), (0.06, hit, "in"), (0.12, brace, "out")]
    t, k = 0.12, 0
    while t < length - 0.07:
        t = round(t + 0.07, 3)
        k += 1
        fr.append((t, P(brace, body=(5 if k % 2 else 9, 0, 0), step=(0, 0.35 if k % 2 else 0.55)), "io"))
    fr.append((length, brace, "io"))
    return strike(fr, length, hold_molang=tremble(0.22))


def _wide_open():
    return P(N, root=(0, 0, 0), body=(-12, 0, 0), rightArm=(-12, 0, 94), leftArm=(-12, 0, -94), **BRACE, look=(-10, 0, 0))


def ff_fire():
    """Final Flash release: out of the arms-wide charge both arms clap shut in front, palms stacked, legs braced."""
    return _palms_release(_wide_open(), 0.5)


def galick_charge():
    """Galick Gun charge: the whole body twists side-on, both arms swept back past the right hip, palms out,
    the lead shoulder at the target; trembling."""
    base = P(root=(0, 58, 0), body=(-4, 30, 0), rightArm=(-62, 64, 26), leftArm=(-80, 86, 0), rightLeg=(20, 0, 10),
             leftLeg=(-24, 0, -10), look=(4, 0, 0))
    a = P(base, body=(-5, 32, 0), rightArm=(-60, 66, 26), step=(0.15, 0))
    b = P(base, body=(-3, 29, 0), rightArm=(-64, 62, 26), step=(-0.15, 0))
    return looped([(0.0, base, "lin"), (0.05, a, "io"), (0.1, b, "io"), (0.15, base, "io")], 0.15)


def galick_fire():
    """Galick Gun release: the hips unwind and both arms whip round from the side to the target, palms together."""
    return _palms_release(P(root=(0, 58, 0), body=(-4, 30, 0), rightArm=(-62, 64, 26), leftArm=(-80, 86, 0),
                            rightLeg=(20, 0, 10), leftLeg=(-24, 0, -10)), 0.45)


def bigbang():
    """Big Bang Attack: the right arm drives straight out, one open palm; the left hand grips the right forearm,
    wide braced legs, the whole body behind the palm, shaking with power."""
    load = P(root=(0, 30, 0), body=(-6, 24, 0), rightArm=(-150, 30, 30), leftArm=(-60, 40, -10), leftLeg=(-16, 0, -4), rightLeg=(14, 0, 4))
    out = P(root=(2, -14, 0), body=(8, -20, 0), rightArm=(-92, 18, 0), leftArm=(-86, 66, 0),
            leftLeg=(-30, 0, -7), rightLeg=(26, 0, 7), step=(0, 0.8), look=(-2, 0, 0), scale={"rightArm": SMEAR})
    over = P(out, body=(10, -24, 0), scale={"rightArm": (1, 1.04, 1)})
    hold = P(out, body=(6, -18, 0), scale={})
    return strike([(0.0, load, "lin"), (0.05, out, "in"), (0.08, over, "out"), (0.22, hold, "io")], 0.22,
                  hold_molang={**tremble(0.2), ("rightArm", "rotation"): ["math.sin(query.life_time * 2300.0) * 1.2", None, None]})


def hurl():
    """Two-handed throw of a giant sphere held overhead (Spirit Bomb, Death Ball, Supernova): arch back, then
    both arms whip over and down at the target, the body following through."""
    up = P(N, body=(-11, 0, 0), rightArm=(-174, 0, -15), leftArm=(-174, 0, 15), rightLeg=(14, 0, 9), leftLeg=(-14, 0, -9), look=(-20, 0, 0))
    arch = P(up, body=(-20, 0, 0), rightArm=(-196, 0, -10), leftArm=(-196, 0, 10), look=(-24, 0, 0))
    throw = P(N, root=(3, 0, 0), body=(20, 0, 0), rightArm=(-64, -8, 0), leftArm=(-64, 8, 0), rightLeg=(26, 0, 8), leftLeg=(-30, 0, -8),
              step=(0, 1.0), look=(-8, 0, 0), scale={"rightArm": SMEAR, "leftArm": SMEAR})
    follow = P(throw, body=(24, 0, 0), rightArm=(-52, -8, 0), leftArm=(-52, 8, 0), scale={})
    hold = P(throw, body=(14, 0, 0), rightArm=(-72, -8, 0), leftArm=(-72, 8, 0), step=(0, 0.8), scale={})
    return strike([(0.0, up, "lin"), (0.06, arch, "out"), (0.12, throw, "in"), (0.17, follow, "out"), (0.4, hold, "io")], 0.4,
                  hold_molang=tremble(0.12))


def masenko():
    """Masenko charge: both palms pressed together above the forehead, the chest arched, legs wide (held, trembling)."""
    load = P(N, body=(6, 0, 0), rightArm=(-60, -20, 10), leftArm=(-60, 20, -10))
    up = P(N, body=(-10, 0, 0), rightArm=(-158, -16, 0), leftArm=(-158, 16, 0), **BRACE, look=(-6, 0, 0))
    over = P(up, body=(-13, 0, 0), rightArm=(-164, -16, 0), leftArm=(-164, 16, 0))
    return strike([(0.0, load, "lin"), (0.08, up, "out3"), (0.14, over, "out"), (0.3, up, "io")], 0.3,
                  hold_molang={**tremble(0.2), ("body", "rotation"): ["math.sin(query.life_time * 2600.0) * 1.0", None, None]})


def hurl_one():
    """One-armed throw from overhead (Death Ball flick, Rasenshuriken, Kirin): the raised arm cocks back and comes
    over the top, the other arm swings back for balance, a long step."""
    up = P(root=(-2, 6, 0), body=(-12, 4, 0), rightArm=(-178, 0, -6), leftArm=(6, 0, -22), rightLeg=(12, 0, 7), leftLeg=(-12, 0, -7), look=(-16, 0, 0))
    cock = P(up, root=(0, 26, 0), body=(-16, 20, 0), rightArm=(-204, 10, -4), leftArm=(-60, 30, -16))
    throw = P(root=(3, -16, 0), body=(18, -24, 0), rightArm=(-70, 14, 0), leftArm=(24, 0, -30), leftLeg=(-32, 0, -6), rightLeg=(28, 0, 6),
              step=(0, 1.0), look=(-4, 0, 0), scale={"rightArm": SMEAR})
    follow = P(throw, body=(22, -28, 0), rightArm=(-50, 14, 0), scale={})
    hold = P(throw, body=(12, -20, 0), rightArm=(-80, 14, 0), step=(0, 0.8), scale={})
    return strike([(0.0, up, "lin"), (0.06, cock, "out"), (0.11, throw, "in"), (0.16, follow, "out"), (0.35, hold, "io")], 0.35)


def purple_split():
    """Hollow Purple, the gathering: Blue on one hand, Red on the other - both arms held out forward and wide to
    either side, square calm stance, the hands drifting slowly as the two forces are aimed."""
    load = P(N, rightArm=(-30, 0, 10), leftArm=(-30, 0, -10))
    split = P(N, body=(2, 0, 0), rightArm=(-84, 46, 0), leftArm=(-84, -46, 0), rightLeg=(10, 0, 7), leftLeg=(-10, 0, -7))
    return strike([(0.0, load, "lin"), (0.12, split, "out3"), (0.3, P(split, rightArm=(-86, 42, 0), leftArm=(-86, -42, 0)), "io")], 0.3,
                  hold_molang={("rightArm", "rotation"): [None, "math.sin(query.life_time * 300.0) * 3", None],
                               ("leftArm", "rotation"): [None, "math.sin(query.life_time * 300.0) * 3", None], **breathe(1)})


def purple_join():
    """Hollow Purple, the release: the two hands swing together in front and collide, then the right hand stabs
    forward to send the imaginary mass; the left drops away."""
    split = P(N, body=(2, 0, 0), rightArm=(-86, 42, 0), leftArm=(-86, -42, 0), rightLeg=(10, 0, 7), leftLeg=(-10, 0, -7))
    meet = P(split, body=(6, 0, 0), rightArm=(-92, -20, 0), leftArm=(-92, 20, 0), look=(2, 0, 0))
    send = P(meet, root=(2, -10, 0), body=(8, -16, 0), rightArm=(-94, 14, 0), leftArm=(-40, 10, -16), leftLeg=(-22, 0, -6), rightLeg=(18, 0, 6),
             step=(0, 0.6), scale={"rightArm": SMEAR})
    hold = P(send, body=(5, -12, 0), leftArm=(-10, 0, -12), scale={})
    return strike([(0.0, split, "lin"), (0.06, meet, "in"), (0.1, P(meet, rightArm=(-93, -22, 0), leftArm=(-93, 22, 0)), "out"),
                   (0.16, send, "in"), (0.35, hold, "io")], 0.35, hold_molang=breathe(1))


def shrine_sign():
    """Malevolent Shrine: Sukuna's Enma hand sign raised before his face, a wide arrogant stance, chest out,
    head cocked to one side."""
    load = P(N, rightArm=(-40, 20, 20), leftArm=(-40, -20, -20))
    sign = P(N, body=(-6, 0, 0), rightArm=(-96, -30, 0), leftArm=(-96, 30, 0), rightLeg=(16, 0, 12), leftLeg=(-16, 0, -12),
             look=(8, 0, 10))
    snap = P(sign, rightArm=(-100, -32, 0), leftArm=(-100, 32, 0), body=(-8, 0, 0))
    return strike([(0.0, load, "lin"), (0.07, snap, "in"), (0.13, sign, "out"), (0.3, sign, "lin")], 0.3,
                  hold_molang={**breathe(1.5), **tremble(0.08)})


def flick():
    """Dismantle flick (3 ticks): the right hand starts across the chest and snaps open outward, a casual backhand;
    the left arm hangs loose."""
    load = P(root=(0, -20, 0), body=(2, -16, 0), rightArm=(-96, -64, 0), leftArm=(4, 0, -8), leftLeg=(-12, 0, -4), rightLeg=(12, 0, 4))
    hit = P(load, root=(0, 10, 0), body=(4, 16, 0), rightArm=(-92, 56, 0), step=(0, 0.3), scale={"rightArm": SMEAR})
    over = P(hit, rightArm=(-88, 66, 0), body=(4, 20, 0), scale={})
    return [(0.0, load, "lin"), (0.045, hit, "in3"), (0.07, over, "out"), (0.15, P(over, rightArm=(-80, 50, 0)), "io"), (0.25, G, "io")]


def shinra():
    """Shinra Tensei: standing tall and still, one palm pushed out at the world - a short shove of the shoulders
    and the push holds."""
    load = P(N, rightArm=(-40, 6, 12), leftArm=(2, 0, -6), rightLeg=(4, 0, 5), leftLeg=(-4, 0, -5))
    push = P(load, root=(0, -12, 0), body=(5, -12, 0), rightArm=(-96, 16, 0), step=(0, 0.3), scale={"rightArm": SMEAR}, look=(-4, 0, 0))
    hold = P(push, body=(2, -10, 0), rightArm=(-94, 14, 0), scale={})
    return strike([(0.0, load, "lin"), (0.05, push, "in"), (0.1, P(push, body=(7, -14, 0), scale={}), "out"), (0.3, hold, "io")], 0.3,
                  hold_molang=breathe(0.8))


def big_slash():
    """Signature flying cut (Getsuga Tensho, World Slash, Kamusari): the blade cocked high behind the right
    shoulder with the body coiled, then a huge diagonal cut down to the left hip through a long lunge."""
    wind = P(READY1H, root=(-2, 34, 0), body=(-14, 30, 0), rightArm=(-196, 20, 26), leftArm=(-80, 30, -24),
             rightLeg=(16, 0, 5), leftLeg=(-16, 0, -5), air=0.3, look=(-4, 0, 0))
    drive = P(wind, root=(1, 10, 0), body=(4, 6, 0), rightArm=(-130, 0, 14), air=0.2, scale={"rightArm": (1, 1.14, 1)})
    hit = P(READY1H, root=(4, -16, 0), body=(24, -30, 0), rightArm=(-40, -40, 0), leftArm=(10, 0, -40),
            rightLeg=(34, 0, 6), leftLeg=(-40, 0, -6), step=(0, 1.6), look=(6, 0, 0), scale={"rightArm": (1, 1.06, 1)})
    # the follow-through rolls the arm out a little, so a long weapon (bisento, kanabo, hammer) ends outside the
    # forward left leg instead of through it
    through = P(hit, root=(5, -22, 0), body=(28, -38, 0), rightArm=(-14, -54, 15), step=(0, 1.9), scale={})
    hold = P(through, body=(24, -34, 0), rightArm=(-20, -50, 15))
    return strike([(0.0, wind, "lin"), (0.025, drive, "in"), (0.05, hit, "in"), (0.09, through, "out"), (0.25, hold, "out"),
                   (0.4, P(READY1H, step=(0, 1.4)), "io")], 0.4)


def leap_cleave():
    """Leaping overhead smash (Thunder Bagua, Nozarashi): he appears at the top of a leap, the weapon raised in
    both hands high over the head, and drives it straight down into the ground (contact at 0.05 s), then hangs
    crouched over the crater."""
    apex = P(READY2H, root=(-2, 4, 0), body=(-10, 4, 0), rightArm=(-194, -6, 0), leftArm=(-194, 8, 0),
             rightLeg=(22, 0, 4), leftLeg=(-34, 0, -4), air=12.0, step=(0, 1.0), look=(-12, 0, 0))
    drive = P(apex, root=(2, 4, 0), body=(10, 2, 0), rightArm=(-120, -16, 0), leftArm=(-120, 20, 0), air=6.0, step=(0, 2.4),
              scale={"rightArm": (1, 1.14, 1), "leftArm": (1, 1.14, 1)})
    hit = P(READY2H, root=(4, 2, 0), body=(36, 0, 0), rightArm=(-46, -24, 0), leftArm=(-46, 30, 0),
            rightLeg=(34, 0, 8), leftLeg=(-38, 0, -8), air=0, step=(0, 3.0), look=(12, 0, 0),
            scale={"rightArm": (1, 1.05, 1), "leftArm": (1, 1.05, 1)})
    crush = P(hit, body=(40, 0, 0), rightArm=(-40, -24, 0), leftArm=(-40, 30, 0), rightLeg=(38, 0, 8), leftLeg=(-42, 0, -8), scale={})
    return strike([(0.0, apex, "lin"), (0.025, drive, "in"), (0.05, hit, "in3"), (0.1, crush, "out"), (0.3, crush, "lin"),
                   (0.5, P(READY2H, step=(0, 2.6)), "io")], 0.5)


def vspin():
    """Water Wheel / Fire Wheel: he arrives upside-down in the middle of a forward somersault, the blade held out
    at arm's length; the turn brings it down through the target (contact at 0.05 s) and he lands in a low crouch.
    The root turns about the hips."""
    tuck = dict(rightArm=(-120, -10, 0), leftArm=(-70, 20, -20), rightLeg=(-60, 0, 6), leftLeg=(-70, 0, -6))
    top = P(READY1H, root=(190, 0, 0), body=(18, 0, 0), air=14.0, step=(0, 0.0), head=(-10, 0, 0), **tuck)
    mid = P(top, root=(285, 0, 0), air=10.0, step=(0, 2.0))
    hit = P(READY1H, root=(360, 0, 0), body=(28, 0, 0), rightArm=(-46, -14, 0), leftArm=(-40, 10, -30), rightLeg=(-10, 0, 7), leftLeg=(-30, 0, -7),
            air=0.0, step=(0, 4.0), head=(-24, 0, 0), scale={"rightArm": (1, 1.08, 1)})
    flip = bake([(0.0, top, "lin"), (0.025, mid, "lin"), (0.05, hit, "in")], 0.05, pivot=10.0)
    land = P(READY1H, body=(28, 0, 0), rightArm=(-46, -14, 0), leftArm=(-40, 10, -30), rightLeg=(30, 0, 7), leftLeg=(-36, 0, -7),
             step=(0, 4.0), look=(8, 0, 0), scale={"rightArm": (1, 1.08, 1)})
    rest = bake([(0.0, land, "lin"), (0.08, P(land, body=(32, 0, 0), scale={}), "out"), (0.2, P(land, body=(26, 0, 0), scale={}), "lin"),
                 (0.4, P(READY1H, step=(0, 3.5)), "io")], 0.4)
    return {"loop": "hold_on_last_frame", "animation_length": 0.45, "override_previous_animation": True,
            "bones": _concat(flip, rest, 0.05)}


def _concat(a, b, t0):
    """Join two baked bone dicts: b's keys shifted by t0 (b's first key replaces a's last frame from t0 on)."""
    out = {}
    for bone in set(a) | set(b):
        for ch in set(a.get(bone, {})) | set(b.get(bone, {})):
            ka, kb = a.get(bone, {}).get(ch), b.get(bone, {}).get(ch)
            fa = ka if isinstance(ka, dict) else ({"0.0": ka} if ka is not None else {})
            fb = kb if isinstance(kb, dict) else ({"0.0": kb} if kb is not None else {})
            m = {k: v for k, v in fa.items() if float(k) < t0 - 1e-6}
            if fa:
                last = fa[max(fa, key=float)]
                m[_key(t0 - 0.0001)] = last
            for k, v in fb.items():
                m[_key(float(k) + t0)] = v
            out.setdefault(bone, {})[ch] = m
    return out


def hakai():
    """Hakai: an open palm raised to the side at head height toward the target, the other hand behind the back,
    a bored, upright stance; the palm trembles as the destruction forms."""
    load = P(N, rightArm=(-20, 0, 10), leftArm=(14, 0, -6))
    up = P(N, root=(0, -16, 0), body=(-3, -8, 0), rightArm=(-124, 40, 22), leftArm=(28, -20, -6), rightLeg=(4, 0, 4), leftLeg=(-6, 0, -4),
           look=(-4, 0, 6))
    return strike([(0.0, load, "lin"), (0.14, up, "out3"), (0.3, P(up, rightArm=(-120, 40, 22)), "io")], 0.3,
                  hold_molang={("rightArm", "rotation"): ["math.sin(query.life_time * 2600.0) * 1.0", None, "math.cos(query.life_time * 2300.0) * 1.0"],
                               **breathe(0.8)})


def windup():
    """Smash wind-up (held): the right fist pulled far back past the hip, the hips coiled away, weight sunk on
    the rear leg, the lead hand reaching out to aim; shaking with gathered power."""
    base = P(root=(2, 44, 0), body=(6, 34, 0), rightArm=(40, -8, 22), leftArm=(-96, 30, -8),
             rightLeg=(26, 0, 7), leftLeg=(-30, 0, -7), look=(-2, 0, 0))
    return strike([(0.0, G, "lin"), (0.12, base, "out3"), (0.25, P(base, body=(7, 36, 0)), "io")], 0.25,
                  hold_molang={**tremble(0.28), ("rightArm", "rotation"): ["math.sin(query.life_time * 2500.0) * 2", None, None]})


def haymaker():
    """The all-out punch (Detroit Smash, Dragon Fist, Divergent Fist, Black Flash, Rock): from the coiled wind-up
    the hips, shoulders and fist unwind through a long lunge; contact at 0.05 s, a held follow-through."""
    load = P(root=(2, 44, 0), body=(6, 34, 0), rightArm=(40, -8, 22), leftArm=(-96, 30, -8), rightLeg=(26, 0, 7), leftLeg=(-30, 0, -7))
    drive = P(load, root=(3, 14, 0), body=(10, 6, 0), rightArm=(-60, -12, 10), leftArm=(-60, 30, -14), scale={"rightArm": (1, 1.15, 1)})
    hit = P(root=(4, -22, 0), body=(16, -38, 0), rightArm=(-94, 30, 0), leftArm=(20, 0, -30),
            leftLeg=(-42, 0, -6), rightLeg=(36, 0, 6), step=(0, 1.8), look=(2, 0, 0), scale={"rightArm": (1, 1.12, 1)})
    over = P(hit, root=(5, -26, 0), body=(18, -42, 0), rightArm=(-96, 34, 0), step=(0, 2.0), scale={"rightArm": (1, 1.04, 1)})
    hold = P(over, body=(15, -38, 0), rightArm=(-93, 30, 0), scale={})
    return strike([(0.0, load, "lin"), (0.025, drive, "in"), (0.05, hit, "in"), (0.09, over, "out"), (0.22, hold, "out"),
                   (0.4, P(G, step=(0, 1.4)), "io")], 0.4)


def volley():
    """Ki blast volley (loop 0.2 s): open palms fired alternately at full arm's length, the shoulders rocking
    with each shot, a planted wide base; a blast leaves each palm every 0.1 s."""
    base = dict(root=(2, 0, 0), rightLeg=(24, 0, 8), leftLeg=(-26, 0, -8))
    r_out = P(**base, body=(8, -18, 0), rightArm=(-94, 20, 0), leftArm=(-70, 30, -10), scale={"rightArm": (1, 1.1, 1)})
    mid1 = P(**base, body=(6, 0, 0), rightArm=(-80, -6, 6), leftArm=(-80, 6, -6), scale={})
    l_out = P(**base, body=(8, 18, 0), leftArm=(-94, -20, 0), rightArm=(-70, -30, 10), scale={"leftArm": (1, 1.1, 1)})
    mid2 = P(mid1)
    return looped([(0.0, r_out, "lin"), (0.05, mid1, "out"), (0.1, l_out, "in"), (0.15, mid2, "out"), (0.2, r_out, "in")], 0.2)


def finger_beam():
    """Death Beam / Bang / Cero: a calm, side-on stance, the right arm snaps up dead straight at the target, the
    other hand resting at the hip; held steady with a faint recoil."""
    load = P(N, root=(0, -24, 0), body=(0, -12, 0), rightArm=(-30, 0, 8), leftArm=(10, 0, -14), rightLeg=(6, 0, 4), leftLeg=(-8, 0, -4))
    aim_ = P(load, rightArm=(-94, 30, 0), scale={"rightArm": (1, 1.06, 1)})
    kick = P(aim_, rightArm=(-100, 30, 0), body=(-2, -12, 0), scale={})
    hold = P(aim_, scale={})
    return strike([(0.0, load, "lin"), (0.05, aim_, "out3"), (0.08, kick, "out"), (0.18, hold, "io")], 0.18,
                  hold_molang=breathe(0.6))


def fire_breath():
    """Fire Style (Great Fireball, Blast Breath): the hand at the mouth, a deep breath leaning back, then the
    whole torso pitches forward and the fire is blown out over the fingers; held, chest heaving."""
    inhale = P(root=(0, 20, 0), body=(-14, 10, 0), rightArm=(-150, -42, 0), leftArm=(-20, 20, -10),
               rightLeg=(18, 0, 6), leftLeg=(-20, 0, -6), look=(-12, 0, 0))
    blow = P(inhale, root=(3, 12, 0), body=(16, 6, 0), rightArm=(-132, -40, 0), leftArm=(-10, 0, -20), rightLeg=(26, 0, 8),
             leftLeg=(-30, 0, -8), step=(0, 0.6), look=(-6, 0, 0))
    hold = P(blow, body=(13, 6, 0))
    return strike([(0.0, inhale, "lin"), (0.06, blow, "in"), (0.12, P(blow, body=(18, 6, 0)), "out"), (0.3, hold, "io")], 0.3,
                  hold_molang={**tremble(0.12), ("body", "rotation"): ["math.sin(query.life_time * 900.0) * 2", None, None]})


def chidori():
    """Chidori / Raikiri charge (loop): crouched low, the lightning hand held down by the right hip, the left
    hand gripping the right wrist, the lead leg forward like a sprinter; the arm buzzes."""
    base = P(root=(4, 12, 0), body=(22, 10, 0), rightArm=(-10, -16, 14), leftArm=(-38, 50, 0),
             rightLeg=(30, 0, 7), leftLeg=(-32, 0, -7), look=(-16, 0, 0))
    a = P(base, rightArm=(-12, -15, 15), body=(23, 11, 0), step=(0.12, 0))
    b = P(base, rightArm=(-8, -17, 13), body=(21, 9, 0), step=(-0.12, 0))
    return looped([(0.0, base, "lin"), (0.033, a, "io"), (0.066, b, "io"), (0.1, base, "io")], 0.1)


def chidori_thrust():
    """Chidori / Raikiri thrust: out of the low sprint the lightning hand is driven straight through the target,
    the body flat out behind it, the left arm flung back; contact at 0.05 s."""
    start = P(root=(4, 12, 0), body=(22, 10, 0), rightArm=(-10, -16, 14), leftArm=(-38, 50, 0), rightLeg=(30, 0, 7), leftLeg=(-32, 0, -7))
    mid = P(start, root=(4, 0, 0), body=(20, -6, 0), rightArm=(-60, 0, 6), leftArm=(0, 20, -20), scale={"rightArm": SMEAR})
    hit = P(root=(5, -18, 0), body=(26, -26, 0), rightArm=(-96, 22, 0), leftArm=(34, 0, -24), leftLeg=(-46, 0, -6), rightLeg=(40, 0, 6),
            step=(0, 2.2), look=(-6, 0, 0), scale={"rightArm": (1, 1.1, 1)})
    over = P(hit, body=(28, -30, 0), step=(0, 2.5), scale={})
    hold = P(over, body=(24, -26, 0))
    return strike([(0.0, start, "lin"), (0.025, mid, "in"), (0.05, hit, "in"), (0.09, over, "out"), (0.25, hold, "out"),
                   (0.4, P(G, step=(0, 2.0)), "io")], 0.4)


def onigiri():
    """Oni Giri: the three blades crossed in an X in front of the chest, then the dash-through - arms flung out and
    back, the body flat and low, far past the target; contact at 0.05 s."""
    cross_ = P(READY2H, root=(4, 0, 0), body=(20, 0, 0), rightArm=(-84, -52, 0), leftArm=(-84, 52, 0),
               rightLeg=(28, 0, 7), leftLeg=(-32, 0, -7), look=(-10, 0, 0))
    hit = P(cross_, root=(6, 0, 0), body=(28, 0, 0), rightArm=(-30, 30, 70), leftArm=(-30, -30, -70), rightLeg=(44, 0, 6), leftLeg=(-46, 0, -6),
            step=(0, 3.0), scale={"rightArm": SMEAR, "leftArm": SMEAR})
    over = P(hit, rightArm=(-10, 40, 80), leftArm=(-10, -40, -80), step=(0, 3.4), scale={})
    hold = P(over, body=(24, 0, 0))
    return strike([(0.0, cross_, "lin"), (0.05, hit, "in"), (0.1, over, "out"), (0.3, hold, "out"), (0.45, P(READY2H, step=(0, 3.0)), "io")], 0.45)


def blaze():
    """Prominence Burn / full-body eruption: hunch and gather the fire, then explode upward - chest thrown open,
    arms flung up and out in a wide V, head back, lifted off the ground; shaking."""
    gather = P(N, body=(24, 0, 0), rightArm=(-50, -40, 0), leftArm=(-50, 40, 0), rightLeg=(14, 0, 9), leftLeg=(-14, 0, -9), look=(18, 0, 0))
    burst_ = P(N, body=(-20, 0, 0), rightArm=(-30, 0, 128), leftArm=(-30, 0, -128), rightLeg=(10, 0, 14), leftLeg=(-10, 0, -14),
               look=(-30, 0, 0), air=1.4)
    over = P(burst_, body=(-24, 0, 0), rightArm=(-26, 0, 136), leftArm=(-26, 0, -136), air=1.8)
    hold = P(burst_, body=(-18, 0, 0), air=1.2)
    mol = {**tremble(0.3, 3100, 2700), ("rightArm", "rotation"): [None, None, "math.sin(query.life_time * 2500.0) * 3"],
           ("leftArm", "rotation"): [None, None, "-math.sin(query.life_time * 2300.0) * 3"]}
    return strike([(0.0, P(N), "lin"), (0.1, gather, "out"), (0.16, P(gather, body=(28, 0, 0)), "io"), (0.22, burst_, "in"),
                   (0.3, over, "out"), (0.45, hold, "io")], 0.45, hold_molang=mol)


def thumb_blow():
    """Gear 3 / Gear 4: the thumb bitten and blown into - the right hand at the mouth, cheeks puffed, the chest
    swelling as the air goes in; the other arm swells up with it (scale)."""
    a = P(N, body=(6, 0, 0), rightArm=(-140, -44, 0), leftArm=(-10, 0, -14), rightLeg=(10, 0, 8), leftLeg=(-10, 0, -8), look=(4, 0, 0))
    b = P(a, body=(-8, 0, 0), look=(-6, 0, 0), scale={"body": (1.08, 1.03, 1.12), "leftArm": (1.5, 1.2, 1.5)})
    c = P(a, body=(-10, 0, 0), look=(-8, 0, 0), scale={"body": (1.12, 1.04, 1.18), "leftArm": (2.2, 1.6, 2.2)})
    return strike([(0.0, P(N), "lin"), (0.12, a, "out3"), (0.4, b, "io"), (0.7, c, "io")], 0.7, hold_molang=tremble(0.15))


def mask_pull():
    """Hollow mask / blindfold: the right hand raised to the top of the head, then dragged down over the face,
    the head bowed; held still."""
    up = P(N, body=(2, 0, 0), rightArm=(-176, -30, 0), leftArm=(2, 0, -8), look=(10, 0, 0))
    down = P(up, body=(8, 0, 0), rightArm=(-120, -42, 0), look=(18, 0, 0))
    return strike([(0.0, P(N), "lin"), (0.12, up, "out3"), (0.3, down, "io"), (0.45, P(down, rightArm=(-60, -20, 0), body=(4, 0, 0), look=(4, 0, 0)), "io")],
                  0.45, hold_molang=breathe(1))


def block():
    """Cross-arm block: both forearms crossed in front of the face, chin tucked, knees sunk, a short skid back."""
    hold = P(root=(2, 8, 0), body=(12, 6, 0), rightArm=(-112, -40, 0), leftArm=(-118, 40, 0),
             rightLeg=(24, 0, 8), leftLeg=(-24, 0, -8), step=(0, -0.6), look=(8, 0, 0))
    hit = P(hold, body=(6, 6, 0), step=(0, -1.0), look=(4, 0, 0))
    return strike([(0.0, G, "lin"), (0.04, hold, "out3"), (0.08, hit, "out"), (0.2, P(hold, step=(0, -1.0)), "io")], 0.2,
                  hold_molang=tremble(0.15))


def guard_break():
    """Guard break: the crossed arms are knocked wide apart, the torso snaps back, a stumble backwards."""
    open_ = P(root=(-2, 8, 0), body=(-22, 6, 0), rightArm=(-150, 0, 40), leftArm=(-150, 0, -40), rightLeg=(26, 0, 6), leftLeg=(-8, 0, -6),
              step=(0, -1.4), look=(-12, 0, 6))
    stag = P(open_, body=(-12, 10, 6), rightArm=(-60, 0, 50), leftArm=(-70, 0, -40), step=(0, -1.9), look=(0, 0, 8))
    return strike([(0.0, P(G, rightArm=(-112, -40, 0), leftArm=(-118, 40, 0)), "lin"), (0.05, open_, "out3"), (0.2, stag, "io"),
                   (0.4, P(stag, body=(-6, 10, 2)), "io")], 0.4, hold_molang=breathe(3, 500))


def knocked():
    """Launched by a heavy blow: folded around the hit with arms and legs flung forward, flying back off the
    ground, then a skid on the feet with one hand dragging along the floor."""
    hit = P(root=(-10, 0, 0), body=(28, 0, 0), rightArm=(-80, -10, 20), leftArm=(-80, 10, -20), rightLeg=(-30, 0, 6), leftLeg=(-40, 0, -6),
            air=2.2, step=(0, -1.0), look=(-10, 0, 0))
    fly = P(hit, root=(-18, 0, 0), body=(20, 0, 0), rightArm=(-110, 0, 30), leftArm=(-100, 0, -30), air=2.8, step=(0, -2.2))
    skid = P(root=(0, 30, 0), body=(40, 20, 0), rightArm=(-50, -10, 26), leftArm=(-100, 30, -20), rightLeg=(40, 0, 10), leftLeg=(-44, 0, -10),
             step=(0, -2.6), look=(-24, 0, 0))
    settle = P(skid, body=(34, 20, 0), step=(0, -2.8))
    return strike([(0.0, G, "lin"), (0.05, hit, "out3"), (0.15, fly, "lin"), (0.25, skid, "in"), (0.4, settle, "out")], 0.4,
                  hold_molang=breathe(2.5, 450))


SIG_ANIMS = {
    "ff_fire": ff_fire, "galick_charge": galick_charge, "galick_fire": galick_fire, "bigbang": bigbang, "hurl": hurl,
    "masenko": masenko, "hurl_one": hurl_one, "purple_split": purple_split, "purple_join": purple_join,
    "shrine_sign": shrine_sign, "flick_r": lambda: strike(flick(), 0.25), "flick_l": lambda: strike(mirrored(flick()), 0.25),
    "shinra": shinra, "big_slash": big_slash, "leap_cleave": leap_cleave, "vspin": vspin, "hakai": hakai,
    "windup": windup, "haymaker": haymaker, "volley": volley, "finger_beam": finger_beam, "fire_breath": fire_breath,
    "chidori": chidori, "chidori_thrust": chidori_thrust, "onigiri": onigiri, "blaze": blaze, "thumb_blow": thumb_blow,
    "mask_pull": mask_pull, "block": block, "guard_break": guard_break, "knocked": knocked,
}
# poses 47.. in this order (build.EXTRA_POSES appends SIG_POSES after NEW_POSES)
SIG_POSES = list(SIG_ANIMS)


ANIMS = {
    "jab_r": jab_r, "jab_l": jab_l, "kick": kick,
    "round": lambda: strike(round_r(), 0.3),
    "upper": upper, "knee": axe, "rush": rush,
    "elbow": lambda: strike(mirrored(round_r()), 0.3),                 # pose 12 = LEFT roundhouse
    "slash": lambda: strike(slash_frames(), 0.15),
    "slash_l": lambda: strike(mirrored(slash_frames(), keep_last_guard=False), 0.15),  # pose 28
    "dodge": dodge,
    "pose_beam": pose_beam,      # pose 1
    "pose_cup": cup,             # pose 2  (beam charge)
    "pose_raise": raise_,        # pose 3
    "pose_point": point,         # pose 4  (aim / ball / ki blast)
    "pistol": pistol, "gatling": gatling, "bazooka": bazooka, "giant_fist": giant_fist, "whip": whip,
    "giant_up": giant_up, "fuga": fuga, "handsign": handsign, "powerup": powerup, "finger_up": finger_up,
    "spin": spin, "two_fingers": two_fingers, "void_sign": void_sign, "arms_wide": arms_wide,
    "pump": pump, "cross": cross, "tie_bandana": tie_bandana, "tail_whip": tail_whip, "scratch": scratch,
    "seal": seal, "rasengan": rasengan, "flinch": flinch,
    "cleave": cleave,            # pose 37
    "thrust": thrust,            # pose 38
    "prayer": prayer,            # pose 39
    "tail_strike": tail_strike,  # pose 40
    "palm": palm,                # pose 41
    "beam_fire": beam_fire,      # pose 42
    "rising": rising,            # pose 43
    "blade_rush": blade_rush,    # pose 44
    "sweep": sweep,              # pose 45
    "ground_touch": ground_touch,  # pose 46
    **SIG_ANIMS,                 # poses 47..
}
# technique poses appended to build.EXTRA_POSES (poses 37..46, in this order)
NEW_POSES = ["cleave", "thrust", "prayer", "tail_strike", "palm", "beam_fire", "rising", "blade_rush", "sweep", "ground_touch"]


# ----------------------------------------------------------------------- recovery (pose -> guard / idle)
_GUARD_VALUES = None


def _target(bone, ch, guard, idle):
    """Molang target for a recovery: the guard in combat stance, the relaxed idle otherwise."""
    g, i = guard.get((bone, ch)), idle.get((bone, ch))
    out = []
    for a, b in zip(g, i):
        out.append(_num(a) if abs(a - b) < 1e-6 else f"(query.property('ab:stance') ? {_num(a)} : {_num(b)})")
    return out


def _static_values(pose):
    b = bake([(0.0, pose, "lin"), (0.1, pose, "lin")], 0.1)
    out = {}
    for bone, chans in b.items():
        for ch, v in chans.items():
            out[(bone, ch)] = v if isinstance(v, list) else list(v.values())[-1]
    return out


def _eval(expr):
    """Numeric value of a channel entry at rest (Molang terms with life_time evaluated at 0)."""
    if isinstance(expr, (int, float)):
        return float(expr)
    s = str(expr)
    s = s.replace("query.life_time", "0").replace("query.property('ab:stance')", "1")
    s = s.replace("math.sin(", "_s(").replace("math.cos(", "_c(").replace("math.abs(", "abs(")
    s = s.replace("query.modified_move_speed", "0").replace("query.modified_distance_moved", "0")
    try:
        return float(eval(s, {"_s": lambda d: math.sin(math.radians(d)), "_c": lambda d: math.cos(math.radians(d)), "abs": abs}))
    except Exception:  # noqa: BLE001
        return 0.0


def _last(v):
    if isinstance(v, dict):
        k = max(v, key=float)
        v = v[k]
        if isinstance(v, dict):
            v = v.get("post", v.get("pre"))
    return [_eval(x) for x in v]


def recovery(anim, length=0.2):
    """recover_<pose>: from the pose's last frame back to the guard (stance) or the idle, ease-out."""
    guard, idle = _static_values(G), _static_values(N)
    bones = {}
    for bone, chans in anim["bones"].items():
        for ch, v in chans.items():
            start = _last(v)
            if (bone, ch) not in guard:
                tgt = [1, 1, 1] if ch == "scale" else [0, 0, 0]
            else:
                tgt = _target(bone, ch, guard, idle)
            if ch == "rotation" and bone == "root":   # spins end a full turn round: take the short way back
                start[1] = (start[1] + 180) % 360 - 180
            start = [_num(x) for x in start]
            mid = [s if isinstance(t, (int, float)) and abs(s - t) < 1e-6 else
                   (_num(s + (t - s) * 0.72) if isinstance(t, (int, float)) else f"{s} + ({t} - {s}) * 0.72")
                   for s, t in zip(start, tgt)]
            bones.setdefault(bone, {})[ch] = {"0.0": start, _key(length * 0.4): mid, _key(length): tgt}
    for bone, ch in guard:  # bones the pose left alone still settle where the guard puts them
        if bone not in bones or ch not in bones[bone]:
            if anim.get("override_previous_animation"):
                bones.setdefault(bone, {})[ch] = _target(bone, ch, guard, idle)
    return {"loop": "hold_on_last_frame", "animation_length": length, "override_previous_animation": True, "bones": bones}


# ------------------------------------------------- arms never stay up: every pose drops back to the guard by itself
# A pose is only set by the script, and only the script puts it back to 0. Any reset that comes late or is skipped
# (busy, stunned, a technique cut short, a clash) used to leave the fighter walking about with both arms held
# straight out like a zombie (pose_point / pose_beam / block hold them at 80-110 degrees). So every one-shot pose now
# returns to the guard (idle out of combat) on its own, client side: a melee strike right after the blow lands, any
# other pose after a short hold. Beams (pose_beam, beam_fire: the arms ARE the attack while it fires) and the looped
# multi-hit / charge poses keep their hold; the script ends those.
QUICK = {"jab_r", "jab_l", "kick", "round", "upper", "knee", "elbow", "slash", "slash_l", "dodge", "tail_whip", "cleave",
         "thrust", "tail_strike", "palm", "rising", "sweep", "flick_r", "flick_l", "block", "guard_break", "haymaker",
         "big_slash", "leap_cleave", "vspin", "onigiri", "chidori_thrust", "pistol", "bazooka", "giant_fist", "whip"}
KEEP_HOLD = {"pose_beam", "beam_fire"}
QUICK_HOLD, POSE_HOLD, RETURN = 0.12, 1.2, 0.25


def settle(anim, hold, ret=RETURN):
    """Append to a hold_on_last_frame pose: keep the last frame `hold` s more, then ease back to the guard / idle."""
    L = float(anim["animation_length"])
    rec = recovery(anim, ret)
    bones = {}
    for bone, chans in anim["bones"].items():
        for ch, v in chans.items():
            keys = dict(v) if isinstance(v, dict) else {"0.0": v}
            last = keys[max(keys, key=float)]
            if isinstance(last, dict):
                last = last.get("post", last.get("pre"))
            keys[_key(L + hold)] = last
            for t, val in rec["bones"].get(bone, {}).get(ch, {}).items():
                if float(t) > 0:
                    keys[_key(L + hold + float(t))] = val
            bones.setdefault(bone, {})[ch] = keys
    end = L + hold + ret
    for bone, chans in rec["bones"].items():  # guard bones the pose left alone (already at the guard: unchanged)
        for ch, v in chans.items():
            if ch not in bones.get(bone, {}):
                bones.setdefault(bone, {})[ch] = v
    out = dict(anim)
    out["bones"], out["animation_length"] = bones, round(end, 4)
    return out


def settle_all(animations: dict, pose_names) -> None:
    for k in pose_names:
        a = animations[f"animation.ab.{k}"]
        if k in KEEP_HOLD or a.get("loop") != "hold_on_last_frame":
            continue
        animations[f"animation.ab.{k}"] = settle(a, QUICK_HOLD if k in QUICK else POSE_HOLD)


def apply(animations: dict) -> None:
    """Replace the fighter animations in an ab.animation.json "animations" dict."""
    for name, make in ANIMS.items():
        animations[f"animation.ab.{name}"] = make()


def _validate():
    d = {}
    apply(d)
    for name, a in d.items():
        L = a.get("animation_length", 99)
        for bone, chans in a["bones"].items():
            for ch, v in chans.items():
                frames = v.items() if isinstance(v, dict) else [("0.0", v)]
                for t, val in frames:
                    assert 0.0 <= float(t) <= L + 1e-9, (name, bone, ch, t)
                    assert isinstance(val, str) or (isinstance(val, list) and len(val) == 3), (name, bone, ch, val)
    return d


if __name__ == "__main__":
    import json
    d = _validate()
    for k, a in sorted(d.items()):
        n = sum(len(v) if isinstance(v, dict) else 1 for c in a["bones"].values() for v in c.values())
        print(k, a.get("animation_length"), a["loop"], "keys:", n)
    print(len(json.dumps(d)), "bytes")
