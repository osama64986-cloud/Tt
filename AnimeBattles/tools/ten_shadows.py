"""Megumi's Ten Shadows, rebuilt in the clean block style of Mahoraga (summons.mahoraga): a few well-proportioned
boxes per part with crisp PAINTED detail (fur strokes, the black-and-white shikigami markings, eyes that read),
instead of lumpy many-cube blobs. Shapes and colours follow the anime:

  Divine Dogs   Shiro (white, black markings) and Kuro (black, white markings): wolf-like hounds with tall ears,
                a neck ruff and the shikigami marks on the brow; Totality: the two merged into one huge, feral,
                black wolf with a white mane and mask.
  Nue           a great owl with a pale, mask-like face and huge wings, lightning on the wing edges.
  Toad          a big squat frog with bulging eyes and a long tongue.
  Great Serpent a giant white serpent with black bands, rising out of the ground; a horned head.
  Max Elephant  a massive elephant with marks on its forehead, knees and back; water floods from its trunk.
  Rabbit Escape small white rabbits.
  Round Deer    a white deer with a round, halo-like wheel of antlers; it heals.
  Piercing Ox   a charging black bull with long forward horns.
  Tiger Funeral a white tiger with black stripes.

Every shikigami has the animations idle / walk / atk1 / atk2 (+ special), and rises out of a black pool of shadow
(appear) and sinks back into it (vanish). All face -z; model units (16 = one block) before the creature's size.
"""
import math

import models as M
from models import layered, _put
import sculpt as S
import weapons as WP

LT = "query.anim_time"
INK = (20, 20, 26)


# ------------------------------------------------------------------ painting
FACE_K = {"up": 3, "north": 2, "west": 2, "east": 2, "south": 2, "down": 1}


def P(base, *details):
    """A clean painted material with detail painters on top: one even tone per side (the game's own lighting shades
    the sides, so white fur stays white), a lit top, a one-pixel rim light and a contact shadow at the bottom."""
    def p(face, img):
        w, h = img.size
        px = img.load()
        t = M.tones(base)
        main = FACE_K[face]
        for y in range(h):
            for x in range(w):
                k = main
                if face not in ("up", "down") and h >= 6:
                    if y >= h - max(1, h // 10):
                        k = main - 1
                    elif y == 0:
                        k = main + 1
                px[x, y] = t[k] + (255,)
        for f in details:
            f(face, px, w, h, base)
    return p


def decal(faces, fn):
    """Detail painter: fn(face, u, v) -> colour or None, u and v in [0, 1] across the face picture."""
    def f(face, px, w, h, base):
        if face not in faces:
            return
        for y in range(h):
            for x in range(w):
                c = fn(face, (x + 0.5) / w, (y + 0.5) / h)
                if c is not None:
                    _put(px, w, h, x, y, c)
    return f


def fur(col, faces=("north", "south", "east", "west"), every=7, seed=0):
    """Short fur strokes: little two-pixel ticks scattered in rows."""
    def f(face, px, w, h, base):
        if face not in faces:
            return
        for y in range(2, h - 2, 4):
            off = (y * 5 + seed) % every
            for x in range(off, w - 1, every):
                _put(px, w, h, x, y, col)
                _put(px, w, h, x + 1, y + 1, col)
    return f


def edge(col, faces=("north", "south", "east", "west")):
    """A thin dark outline round the face (reads as a crisp edge, like the fighters' ink)."""
    def f(face, px, w, h, base):
        if face not in faces:
            return
        for x in range(w):
            _put(px, w, h, x, h - 1, col)
    return f


def bx(m, bone, center, size, paint, rot=None, hires=1):
    """A box centred on `center` (rotated about its centre)."""
    S.box_at(m, bone, center, size, paint, rot=rot)
    if hires > 1:
        m.cubes[-1]["hires"] = hires


def bxp(m, bone, center, size, paint, rot, pivot, hires=1):
    """A box centred on `center`, rotated about `pivot`."""
    frm = [center[i] - size[i] / 2 for i in range(3)]
    m.box(bone, frm, size, paint, rot=rot, pivot=list(pivot))
    if hires > 1:
        m.cubes[-1]["hires"] = hires


def bones(pivots, parents):
    return S.bones_from(pivots, parents)


def pool_parts(m, r=0.5):
    """The pool of shadow the shikigami rises out of: a tiny dark disc on its own top-level bone, scaled up by the
    appear / vanish animations (and scaled to nothing the rest of the time). Plain colour tiles, so it stays crisp
    however far it is scaled."""
    w = 2 * math.tan(math.pi / 12)   # six slabs 30 degrees apart: a round twelve-sided disc
    for sp in range(0, 180, 30):
        S.obox(m, "pool", [0, 0.1, 0], [r * 2, 0.25, r * w], S.swatch((8, 6, 12)), (0, 1, 0), sp)
    for sp in range(15, 180, 30):   # a faint violet rim
        S.obox(m, "pool", [0, 0.0, 0], [r * 2.25, 0.25, r * 2.25 * w], S.swatch((46, 26, 72)), (0, 1, 0), sp)


# ------------------------------------------------------------------ animation helpers
def _ease(t):
    return t * t * (3 - 2 * t)


def track(keys, dt=0.04, ease=_ease):
    """Smooth keyframes: `keys` = [(time, [x, y, z]), ...]; eased (smoothstep) between keys, sampled every dt."""
    out = {}
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        n = max(1, int(round((t1 - t0) / dt)))
        for i in range(n):
            f = ease(i / n)
            out[f"{round(t0 + (t1 - t0) * i / n, 3)}"] = [round(a[j] + (b[j] - a[j]) * f, 3) for j in range(3)]
    out[f"{round(keys[-1][0], 3)}"] = [round(v, 3) for v in keys[-1][1]]
    return out


def clip(length, bones_, loop="hold_on_last_frame"):
    """An animation from {bone: {channel: keys}}: keys are [(t, xyz), ...] (eased) or a constant / molang list."""
    out = {}
    for b, chans in bones_.items():
        out[b] = {}
        for ch, v in chans.items():
            out[b][ch] = track(v) if isinstance(v, list) and v and isinstance(v[0], tuple) else v
    a = {"loop": loop, "bones": out}
    if length:
        a["animation_length"] = length
    return a


def wave(period, amp, phase=0.0, base=0.0):
    """A molang sine over the animation's own time: one cycle per `period` seconds."""
    s = f"math.sin({LT} * {round(360.0 / period, 3)}{' + ' + str(phase) if phase else ''}) * {amp}"
    return f"{base} + {s}" if base else s


def lift(period, amp, phase=0.0):
    """Half-wave: only the positive half of a sine (a leg folding while it swings forward)."""
    return f"math.max(0.0, math.sin({LT} * {round(360.0 / period, 3)} + {phase})) * {amp}"


# Ten Shadows abilities (request 2): animations added after 2.1.4 for the shikigami's new moves. They go into a file
# of their own (RP/animations/ten_shadows_v2.animation.json, see build.py) with their own pose controllers, so the
# 2.1.4 animations stay exactly as they were. name -> {short name: animation}
V2 = {}
# per shikigami: its v2 pose table (pose value -> animation short name) and which short names point at a v2 animation
V2_POSES = {
    "nue": {1: "atk1", 2: "special", 3: "dive", 4: "soar"},                         # talons, lightning, the dive, the climb
    "great_serpent": {1: "atk1", 3: "grab"},                                        # bite, the grab from below and throw
    "max_elephant": {1: "flood", 3: "atk2", 4: "atk1"},                             # flood, stomp, gore (R1: no drop from the sky)
    "piercing_ox": {1: "atk1", 2: "stomp", 3: "atk2", 4: "glare"},                  # horns, stomp, charge, the stare
}
V2_REMAP = {"great_serpent": {"appear": "rise"}}   # (R1: Max Elephant rises out of its shadow like the others)


def shadow_rise(height, pool, t=0.9):
    """Appear: a pool of shadow spreads, the shikigami rises out of it and the pool closes under it."""
    s = pool
    return clip(t, {
        "pool": {"scale": [(0.0, [0.01, 1, 0.01]), (0.22, [s, 1, s]), (t - 0.2, [s * 1.05, 1, s * 1.05]), (t, [0.0, 0.0, 0.0])]},
        "root": {"position": [(0.0, [0, -height, 0]), (0.12, [0, -height, 0]), (t - 0.2, [0, height * 0.04, 0]), (t - 0.08, [0, 0, 0]), (t, [0, 0, 0])],
                 "scale": [(0.0, [0.8, 0.8, 0.8]), (t - 0.2, [1.02, 1.02, 1.02]), (t, [1, 1, 1])]}})


def shadow_sink(height, pool, t=0.4):
    """Vanish: the pool opens under it and it sinks back into its own shadow."""
    s = pool
    return clip(t, {
        "pool": {"scale": [(0.0, [0.01, 1, 0.01]), (0.1, [s, 1, s]), (t, [s * 0.9, 1, s * 0.9])]},
        "root": {"position": [(0.0, [0, 0, 0]), (0.06, [0, height * 0.03, 0]), (t, [0, -height * 1.05, 0])],
                 "scale": [(0.0, [1, 1, 1]), (t, [0.85, 0.85, 0.85])]}})


def spec_for(fn, size, label, anims, height, pool, poses=None, **kw):
    """The CREATURES entry of a shikigami: its model, size, animations and the pose / walk hooks. The script moves the
    companions and sets ab:move while one walks (the walk cycle plays from it, the idle only while it stands) and
    ab:pose for its moves (`poses`: pose value -> animation name)."""
    a = dict(anims)
    a["appear"] = shadow_rise(height, pool)
    a["vanish"] = shadow_sink(height, pool)
    if poses is None:
        poses = {1: "atk1", 2: "atk2"}
        if "special" in a:
            poses[3] = "special"
    assert all(v in a for v in poses.values()), f"{label}: a pose without its animation"
    return dict(fn=fn, size=size, label=label, anims=a, loops=["idle"], loop_cond={"idle": "!query.property('ab:move')"},
                poses=poses, walk="walk", **kw)


# ------------------------------------------------------------------ the Divine Dogs
DOG_BONES = {"root": [0, 0, 0], "pool": [0, 0, 0], "body": [0, 14, 0], "neck": [0, 16, -7], "head": [0, 19, -10], "jaw": [0, 18.8, -15],
             "earR": [2.2, 23.5, -12], "earL": [-2.2, 23.5, -12], "tail": [0, 16, 11.5],
             "rightArm": [3.2, 14.5, -6], "rightFore": [3.2, 8, -6], "leftArm": [-3.2, 14.5, -6], "leftFore": [-3.2, 8, -6],
             "rightLeg": [3.2, 14.5, 9], "rightShin": [3.2, 7.5, 11.5], "leftLeg": [-3.2, 14.5, 9], "leftShin": [-3.2, 7.5, 11.5]}
DOG_PARENTS = {"body": "root", "neck": "body", "head": "neck", "jaw": "head", "earR": "head", "earL": "head", "tail": "body",
               "rightArm": "body", "rightFore": "rightArm", "leftArm": "body", "leftFore": "leftArm",
               "rightLeg": "body", "rightShin": "rightLeg", "leftLeg": "body", "leftShin": "leftLeg"}


def _dog(furc, mark, eye, light_side=False, big=1.0, feral=False, brow="magatama", ear_in=(150, 140, 150), curl=True):
    """A Divine Dog: a lean, deep-chested wolf with a neck ruff, a long muzzle, tall pointed ears and a bushy tail, in
    one plain colour like the anime (no invented body marks); its own mark on the forehead (`brow`: Shiro's
    magatama, Kuro's ringed mark) in `mark`. Faces -z."""
    m = M.Model()
    m.bones = bones(DOG_BONES, DOG_PARENTS)
    shade = M.dark(furc, 0.8) if sum(furc) > 300 else M.light(furc, 0.12)
    stroke = M.dark(furc, 0.9) if sum(furc) > 300 else M.light(furc, 0.1)
    pale = (238, 236, 232) if sum(furc) > 300 else (232, 232, 236)

    furp = P(furc, fur(stroke))
    plain = P(furc, fur(stroke))
    belly = P(shade, fur(stroke))
    bx(m, "body", [0, 14.6, -4.6], [8.6, 9.8, 8.6], furp)                        # deep chest
    bx(m, "body", [0, 15.4, 2.6], [7.0, 6.4, 8.0], plain)                         # waist (tucked up)
    bx(m, "body", [0, 15.0, 8.6], [7.6, 7.4, 5.2], furp)                         # hips
    bx(m, "body", [0, 19.2, -5.4], [6.6, 1.2, 6.0], plain)                        # withers
    bx(m, "body", [0, 10.4, -4.2], [7.0, 2.0, 6.6], belly)                       # brisket
    # neck and its ruff of rough fur
    bx(m, "neck", [0, 18.0, -8.8], [6.6, 7.2, 6.0], plain, rot=[-28, 0, 0])
    ruff = P(furc, fur(stroke, every=3))
    for sx in (1, -1):
        bxp(m, "neck", [sx * 3.6, 17.0, -8.6], [1.6, 6.8, 5.0], ruff, [0, sx * 10, sx * -14], [sx * 3.0, 19, -8.6])
    bx(m, "neck", [0, 14.4, -9.6], [5.4, 4.6, 3.2], ruff, rot=[20, 0, 0])        # chest tuft

    # head: skull, long muzzle, nose, eyes and the markings
    def skull_paint(face, u, v):
        if feral and face == "north":   # Totality (anime): a black head, fierce yellow eyes, white round the mouth
            for ex in (0.17, 0.83):
                dx, dy = (u - ex), (v - 0.36)
                if abs(dx) < 0.1 and abs(dy + dx * (0.45 if ex < 0.5 else -0.45)) < 0.06:
                    return INK if abs(dx) < 0.03 else eye
            if v > 0.62 and abs(u - 0.5) < 0.3:
                return mark
            return None
        if feral and face in ("east", "west") and v > 0.62:
            return mark
        if face == "north":
            # eyes: almond, slanted, dark-rimmed, set either side above the muzzle
            for ex in (0.17, 0.83):
                dx, dy = (u - ex), (v - 0.36)
                sl = dy + (dx if ex < 0.5 else -dx) * 0.45
                if abs(dx) < 0.12 and abs(sl) < 0.06:
                    return INK if abs(dx + (0.03 if ex < 0.5 else -0.03)) < 0.035 else eye
                if abs(dx) < 0.14 and abs(sl) < 0.085:
                    return INK                                    # the dark rim of the eye
            x, y = u - 0.5, v - 0.15
            if brow == "magatama":       # Shiro: a comma-shaped magatama on the forehead
                if math.hypot(x, y) < 0.065:
                    return mark
                if 0 < y < 0.16 and abs(x + 0.06 * math.sin(y / 0.16 * math.pi * 0.5) * 1.2 - 0.02 + y * 0.15) < 0.035 * (1 - y / 0.18):
                    return mark
            elif brow == "dots":         # Kuro (anime): three red dots in a triangle, joined by thin lines
                pts = ((0.0, -0.05), (-0.07, 0.07), (0.07, 0.07))
                for px_, py_ in pts:
                    if math.hypot(x - px_, y - py_) < 0.035:
                        return mark
                if abs(y - 0.07) < 0.012 and abs(x) < 0.07:
                    return M.dark(mark, 0.7)
                for sx_ in (-1, 1):
                    t_ = (y + 0.05) / 0.12
                    if 0 < t_ < 1 and abs(x - sx_ * 0.07 * t_) < 0.012:
                        return M.dark(mark, 0.7)
            else:                        # a ringed mark with a dot
                r = math.hypot(x, y * 1.1)
                if abs(r - 0.075) < 0.022 or r < 0.025:
                    return mark
        if face in ("east", "west"):
            uu = u if face == "west" else 1 - u                   # 0 at the front
            if uu < 0.16 and abs(v - 0.37) < 0.07:
                return INK if uu < 0.06 or abs(v - 0.37) > 0.05 else eye
        return None
    bx(m, "head", [0, 21.0, -13.0], [6.6, 6.0, 6.4], P(furc, decal(("north", "east", "west", "up"), skull_paint)), hires=3)
    for sx in (1, -1):   # cheek fur flaring out under the ears
        bxp(m, "head", [sx * 3.6, 19.6, -12.0], [1.4, 3.8, 4.4], ruff, [0, 0, sx * -16], [sx * 3.0, 21, -12])

    def muzzle_paint(face, u, v):
        if face == "north" and v > 0.78:
            return INK                                            # the mouth line
        if face in ("east", "west"):
            if v > 0.8:
                return INK
        if face == "up" and abs(u - 0.5) < 0.05:
            return M.dark(furc, 0.85) if sum(furc) > 300 else M.light(furc, 0.15)
        return None
    muz = pale if feral else furc   # Totality: the white muzzle
    bx(m, "head", [0, 19.5, -18.4], [3.8, 3.2, 5.0], P(muz, decal(("north", "east", "west") if feral else ("north", "east", "west", "up"), muzzle_paint)), hires=2)
    if feral:
        bx(m, "head", [0, 21.15, -18.4], [3.9, 0.3, 5.0], P(furc))   # the black bridge of the nose
    bx(m, "head", [0, 20.5, -21.0], [2.0, 1.4, 0.8], P((24, 22, 26)))           # nose
    for sx in (1, -1):
        bx(m, "head", [sx * 1.4, 18.0, -20.4], [0.5, 0.9, 0.5], P((248, 246, 238)))   # fangs
    bx(m, "jaw", [0, 17.6, -18.0], [3.2, 1.2, 4.8], P(pale if feral else shade))
    bx(m, "jaw", [0, 18.3, -17.8], [2.4, 0.25, 4.2], P((170, 60, 70)))         # inside of the mouth

    # tall pointed ears: base and tip, dark inside
    def ear_shape(xf, u):
        half = 0.5 * (1 - u) ** 0.85
        d = abs(xf - 0.5)
        if d > half:
            return None
        return ear_in if (d < half * 0.5 and u < 0.7) else furc
    for sx, ear in ((1, "earR"), (-1, "earL")):
        WP.extruded(m, ear, [sx * 2.2, 23.0, -12.0], [sx * 0.18, 1, 0.12], [1, 0, 0], 6.2, 3.8, ear_shape, furc, t=0.9, step=1.0, res=3)

    # legs: upper leg, lower leg, paw with dark claws; the markings run down the front of the legs
    legp = P(furc, fur(stroke))
    paw = P(furc, decal(("north",), lambda f, u, v: INK if v > 0.55 and int(u * 4) != u * 4 and abs((u * 4) % 1 - 0) < 0.12 else None))
    for sx, arm, fore in ((1, "rightArm", "rightFore"), (-1, "leftArm", "leftFore")):
        x = sx * 3.2
        bx(m, arm, [x, 11.4, -6.0], [3.0, 7.4, 3.8], legp)
        bx(m, fore, [x, 4.6, -6.1], [2.4, 7.0, 2.6], legp)
        bx(m, fore, [x, 0.8, -6.9], [3.0, 1.6, 3.8], paw)
        for k in (-1, 0, 1):
            bx(m, fore, [x + k * 0.9, 0.4, -9.0], [0.5, 0.6, 0.8], P((30, 28, 32)))
    for sx, leg, shin in ((1, "rightLeg", "rightShin"), (-1, "leftLeg", "leftShin")):
        x = sx * 3.2
        bx(m, leg, [x, 11.4, 9.6], [3.4, 7.6, 5.4], furp)                       # thigh
        bxp(m, shin, [x, 4.4, 12.2], [2.4, 7.0, 2.6], legp, [18, 0, 0], [x, 7.5, 11.5])   # hock, angled back
        bx(m, shin, [x, 0.8, 11.0], [3.0, 1.6, 3.8], paw)
        for k in (-1, 0, 1):
            bx(m, shin, [x + k * 0.9, 0.4, 8.9], [0.5, 0.6, 0.8], P((30, 28, 32)))
    # a long bushy tail hanging in a gentle curve, its tip in the marking colour
    tailp = P(furc, fur(stroke, every=4))
    pts = ([[0, 16.4, 11.2], [0, 18.6, 14.2], [0, 22.4, 15.6], [0, 25.4, 14.2], [0, 26.0, 11.4]] if curl else
           [[0, 16.4, 11.2], [0, 15.6, 15.0], [0, 13.6, 18.6], [0, 11.0, 21.6], [0, 8.6, 23.6]])
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        d = [b[j] - a[j] for j in range(3)]
        L = math.sqrt(sum(x * x for x in d))
        w = (3.4 if not feral else 3.8) + 1.2 * math.sin(math.pi * (i + 0.5) / 4)
        S.obox(m, "tail", [(a[j] + b[j]) / 2 for j in range(3)], [w, L + 1.0, w], tailp, d)
    if feral:
        _totality_extras(m, furc, mark, pale)
    pool_parts(m)
    if big != 1.0:
        for c in m.cubes:
            c["frm"] = [v * big for v in c["frm"]]
            c["size"] = [v * big for v in c["size"]]
            if c.get("pivot"):
                c["pivot"] = [v * big for v in c["pivot"]]
    return m


def _totality_extras(m, furc, mark, pale):
    """Divine Dog: Totality — a mane of white flame-like spikes over the head, neck and back, a white collar of fur
    and long white claws."""
    spike = P(furc, fur(M.light(furc, 0.12), every=4))       # the shaggy black mane (anime)
    white = P(pale, fur(M.dark(pale, 0.88), every=4))
    bx(m, "neck", [0, 14.0, -10.0], [6.4, 6.4, 3.0], white, rot=[20, 0, 0])   # the white throat and chest
    bx(m, "body", [0, 12.0, -8.4], [6.6, 4.4, 1.2], white)
    for sx in (1, -1):
        bxp(m, "neck", [sx * 3.8, 17.4, -8.4], [2.2, 8.0, 6.4], spike, [0, sx * 8, sx * -18], [sx * 3.0, 20, -8.4])
        fore = "rightFore" if sx > 0 else "leftFore"         # the white forelegs
        bx(m, fore, [sx * 3.2, 4.2, -6.1], [2.6, 6.4, 2.8], white)
        bx(m, fore, [sx * 3.2, 0.8, -6.9], [3.2, 1.7, 4.0], P(pale))
    bx(m, "leftShin", [-3.2, 0.8, 11.0], [3.2, 1.7, 4.0], P(pale))       # one white hind sock
    for i in range(8):   # spikes of the mane: from the crown down the neck and along the back
        z = -12.5 + i * 2.7
        y = 24.4 - i * 1.3 if i < 3 else 20.4 - (i - 3) * 0.5
        bone = "head" if i == 0 else "neck" if i < 3 else "body"
        L = 6.0 - i * 0.45
        bx(m, bone, [0, y + L * 0.25, z + L * 0.2], [3.2 - i * 0.2, L, 2.0], spike, rot=[-58 + i * 3, 0, 0])
        for sx in (1, -1):
            bx(m, bone, [sx * 2.4, y - 0.6 + L * 0.2, z + 0.6], [1.6, L * 0.8, 1.8], spike, rot=[-52 + i * 3, 0, sx * -32])
    for sx in (1, -1):    # long white claws
        for k in (-1, 0, 1):
            for bone_, z in (("rightFore" if sx > 0 else "leftFore", -9.6), ("rightShin" if sx > 0 else "leftShin", 8.6)):
                bx(m, bone_, [sx * 3.2 + k * 0.9, 0.5, z - 0.6], [0.5, 0.7, 2.0], P((40, 40, 46)))


def divine_dog_white():
    """Shiro: the white Divine Dog with black shikigami markings."""
    return _dog((238, 238, 242), (26, 26, 32), (44, 44, 54), brow="magatama", ear_in=(178, 170, 182))


def divine_dog_black():
    """Kuro: the black Divine Dog with white shikigami markings."""
    return _dog((32, 32, 38), (196, 28, 36), (206, 214, 96), light_side=True, brow="dots", ear_in=(20, 20, 24))   # anime: red mark, yellow-green eyes


def divine_dog_totality():
    """Divine Dog: Totality — the two dogs merged into one huge, feral black wolf with a white mane."""
    return _dog((30, 30, 36), (236, 236, 240), (240, 196, 50), light_side=True, feral=True, ear_in=(20, 20, 24), curl=False)   # anime: yellow eyes


def dog_anims(k, howl=False):
    """Divine Dog animations; k: the creature's size, positions are model units * k."""
    W = 0.5   # trot period
    p = lambda v: round(v * k, 3)  # noqa: E731
    A = {}
    A["idle"] = clip(None, {   # breathing, the head looking about, the tail swaying
        "body": {"position": [0, wave(2.4, p(0.2)), 0]},
        "neck": {"rotation": [wave(2.4, 2.0), 0, 0]},
        "head": {"rotation": [wave(3.1, 3.0), wave(4.3, 8.0), 0]},
        "jaw": {"rotation": [f"4 + {wave(1.2, 3.0)}", 0, 0]},
        "earR": {"rotation": [0, 0, wave(2.7, 4.0)]}, "earL": {"rotation": [0, 0, wave(2.7, -4.0, 40)]},
        "tail": {"rotation": [wave(2.4, 4.0, base=0), wave(1.6, 10.0), 0]}}, loop=True)
    # trot: diagonal pairs (front right with hind left), the lower legs folding as each leg swings forward
    A["walk"] = clip(W, {
        "rightArm": {"rotation": [wave(W, -30), 0, 0]}, "leftLeg": {"rotation": [wave(W, 26), 0, 0]},
        "leftArm": {"rotation": [wave(W, 30), 0, 0]}, "rightLeg": {"rotation": [wave(W, -26), 0, 0]},
        "rightFore": {"rotation": [lift(W, 40, 90), 0, 0]}, "leftFore": {"rotation": [lift(W, 40, 270), 0, 0]},
        "rightShin": {"rotation": [f"-{lift(W, 30, 270)}", 0, 0]}, "leftShin": {"rotation": [f"-{lift(W, 30, 90)}", 0, 0]},
        "body": {"position": [0, f"math.abs(math.sin({LT} * {360 / W})) * {p(0.7)}", 0], "rotation": [wave(W / 2, 1.5), 0, 0]},
        "head": {"rotation": [wave(W / 2, 3.0, 90), 0, 0]},
        "tail": {"rotation": [-15, wave(W, 12.0), 0]},
        "jaw": {"rotation": [12, 0, 0]}}, loop=True)
    # atk1: a lunging bite — head back, jaws open wide, then forward and snap shut
    A["atk1"] = clip(0.6, {
        "body": {"position": [(0, [0, 0, 0]), (0.18, [0, p(-0.6), p(1.5)]), (0.32, [0, p(0.4), p(-4.5)]), (0.6, [0, 0, p(-1)])],
                 "rotation": [(0, [0, 0, 0]), (0.18, [-6, 0, 0]), (0.32, [8, 0, 0]), (0.6, [2, 0, 0])]},
        "neck": {"rotation": [(0, [0, 0, 0]), (0.18, [-18, 0, 0]), (0.32, [12, 0, 0]), (0.6, [2, 0, 0])]},
        "head": {"rotation": [(0, [0, 0, 0]), (0.18, [-14, 0, 0]), (0.32, [10, 0, 0]), (0.6, [0, 0, 0])]},
        "jaw": {"rotation": [(0, [4, 0, 0]), (0.18, [45, 0, 0]), (0.3, [42, 0, 0]), (0.36, [0, 0, 0]), (0.6, [6, 0, 0])]},
        "rightArm": {"rotation": [(0, [0, 0, 0]), (0.32, [-40, 0, 0]), (0.6, [-6, 0, 0])]},
        "leftArm": {"rotation": [(0, [0, 0, 0]), (0.32, [-30, 0, 0]), (0.6, [-4, 0, 0])]},
        "earR": {"rotation": [(0, [0, 0, 0]), (0.18, [30, 0, 0]), (0.6, [0, 0, 0])]},
        "earL": {"rotation": [(0, [0, 0, 0]), (0.18, [30, 0, 0]), (0.6, [0, 0, 0])]}})
    # atk2: a pounce — crouch, spring up and forward with the forelegs reaching, land and maul
    A["atk2"] = clip(1.0, {
        "body": {"position": [(0, [0, 0, 0]), (0.22, [0, p(-3.0), p(2)]), (0.5, [0, p(9), p(-10)]), (0.72, [0, p(0.5), p(-16)]), (0.85, [0, p(-1.5), p(-16)]), (1.0, [0, 0, p(-15)])],
                 "rotation": [(0, [0, 0, 0]), (0.22, [8, 0, 0]), (0.45, [-22, 0, 0]), (0.72, [10, 0, 0]), (1.0, [3, 0, 0])]},
        "rightArm": {"rotation": [(0, [0, 0, 0]), (0.22, [20, 0, 0]), (0.45, [-75, 0, -6]), (0.72, [-20, 0, 0]), (0.85, [-45, 0, 0]), (1.0, [-8, 0, 0])]},
        "leftArm": {"rotation": [(0, [0, 0, 0]), (0.22, [20, 0, 0]), (0.45, [-75, 0, 6]), (0.72, [-20, 0, 0]), (0.85, [-30, 0, 0]), (1.0, [-8, 0, 0])]},
        "rightFore": {"rotation": [(0, [0, 0, 0]), (0.22, [-30, 0, 0]), (0.45, [-10, 0, 0]), (0.72, [10, 0, 0]), (1.0, [0, 0, 0])]},
        "leftFore": {"rotation": [(0, [0, 0, 0]), (0.22, [-30, 0, 0]), (0.45, [-10, 0, 0]), (0.72, [10, 0, 0]), (1.0, [0, 0, 0])]},
        "rightLeg": {"rotation": [(0, [0, 0, 0]), (0.22, [-30, 0, 0]), (0.45, [45, 0, 0]), (0.72, [-10, 0, 0]), (1.0, [0, 0, 0])]},
        "leftLeg": {"rotation": [(0, [0, 0, 0]), (0.22, [-30, 0, 0]), (0.45, [45, 0, 0]), (0.72, [-10, 0, 0]), (1.0, [0, 0, 0])]},
        "rightShin": {"rotation": [(0, [0, 0, 0]), (0.22, [35, 0, 0]), (0.45, [-10, 0, 0]), (1.0, [0, 0, 0])]},
        "leftShin": {"rotation": [(0, [0, 0, 0]), (0.22, [35, 0, 0]), (0.45, [-10, 0, 0]), (1.0, [0, 0, 0])]},
        "neck": {"rotation": [(0, [0, 0, 0]), (0.45, [-12, 0, 0]), (0.8, [16, 0, 0]), (1.0, [6, 0, 0])]},
        "jaw": {"rotation": [(0, [4, 0, 0]), (0.45, [40, 0, 0]), (0.78, [44, 0, 0]), (0.86, [0, 0, 0]), (1.0, [6, 0, 0])]},
        "tail": {"rotation": [(0, [0, 0, 0]), (0.45, [-40, 0, 0]), (1.0, [-10, 0, 0])]}})
    if howl:   # Totality: rears back and howls at the sky
        A["special"] = clip(1.4, {
            "body": {"rotation": [(0, [0, 0, 0]), (0.35, [-22, 0, 0]), (1.1, [-24, 0, 0]), (1.4, [0, 0, 0])],
                     "position": [(0, [0, 0, 0]), (0.35, [0, p(-1.5), p(3)]), (1.1, [0, p(-1.5), p(3)]), (1.4, [0, 0, 0])]},
            "rightLeg": {"rotation": [(0, [0, 0, 0]), (0.35, [22, 0, 0]), (1.1, [22, 0, 0]), (1.4, [0, 0, 0])]},
            "leftLeg": {"rotation": [(0, [0, 0, 0]), (0.35, [22, 0, 0]), (1.1, [22, 0, 0]), (1.4, [0, 0, 0])]},
            "rightArm": {"rotation": [(0, [0, 0, 0]), (0.35, [18, 0, 0]), (1.1, [18, 0, 0]), (1.4, [0, 0, 0])]},
            "leftArm": {"rotation": [(0, [0, 0, 0]), (0.35, [18, 0, 0]), (1.1, [18, 0, 0]), (1.4, [0, 0, 0])]},
            "neck": {"rotation": [(0, [0, 0, 0]), (0.4, [-40, 0, 0]), (1.1, [-44, 0, 0]), (1.4, [0, 0, 0])]},
            "head": {"rotation": [(0, [0, 0, 0]), (0.4, [-20, 0, 0]), (0.8, [-24, 4, 0]), (1.1, [-20, -4, 0]), (1.4, [0, 0, 0])]},
            "jaw": {"rotation": [(0, [4, 0, 0]), (0.4, [34, 0, 0]), (1.1, [30, 0, 0]), (1.4, [4, 0, 0])]},
            "earR": {"rotation": [(0, [0, 0, 0]), (0.4, [35, 0, 0]), (1.1, [35, 0, 0]), (1.4, [0, 0, 0])]},
            "earL": {"rotation": [(0, [0, 0, 0]), (0.4, [35, 0, 0]), (1.1, [35, 0, 0]), (1.4, [0, 0, 0])]},
            "tail": {"rotation": [(0, [0, 0, 0]), (0.4, [-30, 0, 0]), (1.4, [0, 0, 0])]}})
    return A


# ------------------------------------------------------------------ Nue
NUE_BONES = {"root": [0, 0, 0], "pool": [0, 0, 0], "body": [0, 15, 0], "head": [0, 20, -2], "tail": [0, 14, 5.5],
             "rightWing": [4, 18.5, -1], "rightWingTip": [20, 19.9, -1], "leftWing": [-4, 18.5, -1], "leftWingTip": [-20, 19.9, -1],
             "rightLeg": [2.2, 11.5, 0], "leftLeg": [-2.2, 11.5, 0]}
NUE_PARENTS = {"body": "root", "head": "body", "tail": "body", "rightWing": "body", "rightWingTip": "rightWing",
               "leftWing": "body", "leftWingTip": "leftWing", "rightLeg": "body", "leftLeg": "body"}


def nue():
    """Nue (anime): a big, shaggy owl-like bird in rust-red feathers with a white skull-like mask (two round eye
    sockets with yellow eyes, a nose hollow, a grin of square teeth), a spiky mane of feathers round the mask, very
    wide ragged wings, a short shaggy tail and black legs with big black talons. Its forehead carries its shikigami
    mark. Lightning runs over it when it strikes (main.js nueBolts)."""
    m = M.Model()
    m.bones = bones(NUE_BONES, NUE_PARENTS)
    RED, RED2, LINE, MASK, LEG = (166, 56, 44), (124, 38, 34), (206, 104, 80), (240, 238, 230), (30, 26, 28)

    def shag(face, u, v):   # ragged feather strokes over the whole plumage
        if face in ("up", "down"):
            return None
        row = int(v * 6)
        fu = (u * 5 + (row % 2) * 0.5) % 1
        if abs((v * 6) % 1 - (0.25 + abs(fu - 0.5) * 1.1)) < 0.08:
            return LINE if row % 2 else RED2
        return None
    plum = P(RED, decal(("north", "south", "east", "west"), shag))
    plum2 = P(RED2, decal(("north", "south", "east", "west"), shag))
    bx(m, "body", [0, 15.4, -0.6], [11.4, 10.8, 9.6], plum)                    # the big shaggy chest
    for sx in (1, -1):                                                         # shaggy shoulders where the wings join
        bx(m, "body", [sx * 5.2, 19.0, -0.4], [3.4, 3.6, 7.0], plum2)
    bx(m, "body", [0, 11.6, 0.2], [8.0, 3.4, 7.0], plum2)                      # belly
    bx(m, "body", [0, 17.2, 4.0], [8.2, 7.0, 5.6], plum2)                      # back
    for k in range(5):                                                         # shaggy feathers hanging off the breast
        x = -4.0 + k * 2.0
        bxp(m, "body", [x, 10.0, -4.2], [1.8, 3.6, 0.6], plum, [10, 0, (k - 2) * 6], [x, 11.6, -4.2])
    # the head: a ruff of spiky red feathers framing the white skull mask
    bx(m, "head", [0, 23.6, -1.6], [8.6, 7.6, 7.2], plum)
    for k in range(11):   # the mane: spikes all round the face
        a = math.radians(-150 + k * 30)
        cx, cy = math.sin(a) * 4.9, 23.6 + math.cos(a) * 4.4
        bxp(m, "head", [cx, cy, -3.4], [1.8, 3.4, 1.2], plum2 if k % 2 else plum, [0, 0, -math.degrees(a)], [cx, cy, -3.4])

    def mask(face, u, v):   # the skull mask: round eye sockets, yellow eyes, the nose hollow, rows of teeth
        if face != "north":
            return None
        cx = abs(u - 0.5)
        if v > 0.98 or cx > 0.48 - max(0, v - 0.75) * 0.5:
            return None
        for ex in (0.28, 0.72):
            d = math.hypot(u - ex, (v - 0.36) * 1.05)
            if d < 0.075:
                return INK if d < 0.03 else (246, 196, 40)
            if d < 0.12:
                return INK
            if d < 0.15:
                return (150, 146, 140)
        if cx < 0.055 and 0.48 < v < 0.62:   # the nose hollow
            return INK
        if 0.68 < v < 0.95 and cx < 0.32:     # the grin: two rows of square teeth
            if abs(v - 0.815) < 0.02 or (abs((u * 9) % 1 - 0.5) > 0.42):
                return (96, 90, 86)
            return (252, 250, 244)
        if cx < 0.05 and v < 0.14:            # the shikigami mark on the forehead
            return (40, 36, 44)
        return None
    bx(m, "head", [0, 23.4, -5.6], [7.0, 6.6, 0.6], P(MASK, decal(("north",), mask)), hires=4)
    # legs: black, scaly, with big black talons
    for sx, leg in ((1, "rightLeg"), (-1, "leftLeg")):
        x = sx * 2.4
        bx(m, leg, [x, 10.2, 0.0], [3.2, 3.4, 3.6], plum2)
        bx(m, leg, [x, 6.6, -0.2], [1.5, 5.0, 1.5], P(LEG, decal(("north", "east", "west"), lambda f, u, v: (60, 54, 56) if int(v * 7) % 2 else None)))
        for k in (-1, 0, 1):
            bxp(m, leg, [x + k * 1.0, 3.8, -1.8], [0.7, 0.8, 2.8], P(LEG), [-28, k * 22, 0], [x, 4.2, -0.4])
            bxp(m, leg, [x + k * 1.4, 2.9, -3.3], [0.5, 1.2, 0.5], P((14, 12, 14)), [30, 0, 0], [x + k * 1.4, 3.4, -3.2])
        bxp(m, leg, [x, 3.8, 1.2], [0.7, 0.8, 2.0], P(LEG), [30, 0, 0], [x, 4.2, 0])
    # a short shaggy tail
    for k in (-2, -1, 0, 1, 2):
        S.obox(m, "tail", [k * 1.3, 12.4, 8.6], [1.9, 8.0, 0.5], P(RED2, decal(SIDES_ALL, lambda f, u, v: LINE if abs(u - 0.5) < 0.1 else None)),
               [k * 0.18, -0.4, 1], 0, [1, 0, 0])

    # the wings: very wide and ragged, inner wing (coverts in rows) and the wingtip with long ragged primaries
    def inner(xf, u):
        k = (u * 7) % 1
        te = 0.84 - 0.14 * k                       # the trailing edge cut into points
        if xf < 0.02 or xf > te:
            return None
        if xf < 0.4:
            return RED2 if (xf * 7 + u * 3) % 1 > 0.14 else LINE
        return LINE if k < 0.1 else RED

    def tip(xf, u):
        lead = 0.02 + 0.12 * u
        te = 0.9 - 0.3 * u * u
        if xf < lead or xf > te or u > 0.99:
            return None
        f = ((xf - lead) / max(0.01, te - lead) * 6) % 1
        if u > 0.35 and f > 0.8 and u > 0.35 + 0.4 * (1 - f):   # the primaries part into ragged points
            return None
        if xf < 0.3 and u < 0.4:
            return RED2 if (xf * 7 + u * 3) % 1 > 0.14 else LINE
        return LINE if f < 0.1 else (RED if u < 0.8 else RED2)
    for sx, w, t in ((1, "rightWing", "rightWingTip"), (-1, "leftWing", "leftWingTip")):
        WP.extruded(m, w, [sx * 4, 19.6, -2.4], [sx, 0.1, 0], [0, 0.7, -0.72], 16.2, 12.0, inner, RED, t=0.8, step=1.1, res=2)   # tilted: the feathers face forward
        WP.extruded(m, t, [sx * 20, 21.2, -2.4], [sx, 0.06, 0.1], [0, 0.7, -0.72], 19.0, 12.0, tip, RED, t=0.6, step=1.25, res=2)
    pool_parts(m)
    return m


SIDES_ALL = ("north", "south", "east", "west", "up", "down")


def nue_anims(k):
    p = lambda v: round(v * k, 3)  # noqa: E731
    A = {}
    F = 1.0
    A["idle"] = clip(None, {   # hovering: slow, deep wingbeats, the tip lagging behind, the body bobbing with them
        "rightWing": {"rotation": [0, wave(F, 6), wave(F, 34, 0, 6)]}, "leftWing": {"rotation": [0, wave(F, -6), wave(F, -34, 0, -6)]},
        "rightWingTip": {"rotation": [0, 0, wave(F, 22, -70)]}, "leftWingTip": {"rotation": [0, 0, wave(F, -22, -70)]},
        "body": {"position": [0, wave(F, p(-0.9)), 0], "rotation": [wave(F, 3), 0, 0]},
        "head": {"rotation": [wave(F, -3), wave(3.7, 14), 0]},
        "tail": {"rotation": [wave(F, 6), 0, 0]},
        "rightLeg": {"rotation": [wave(F, 6, 90, 4), 0, 0]}, "leftLeg": {"rotation": [wave(F, 6, 90, 4), 0, 0]}}, loop=True)
    G = 0.55
    A["walk"] = clip(G, {     # flying forward: leaned in, faster beats, legs swept back
        "body": {"rotation": [18, 0, wave(G * 2, 4)], "position": [0, wave(G, p(-0.6)), 0]},
        "head": {"rotation": [-16, 0, 0]},
        "rightWing": {"rotation": [0, wave(G, 10, 0, 8), wave(G, 40, 0, 4)]}, "leftWing": {"rotation": [0, wave(G, -10, 0, -8), wave(G, -40, 0, -4)]},
        "rightWingTip": {"rotation": [0, wave(G, 8, -70), wave(G, 26, -70)]}, "leftWingTip": {"rotation": [0, wave(G, -8, -70), wave(G, -26, -70)]},
        "rightLeg": {"rotation": [50, 0, 0]}, "leftLeg": {"rotation": [50, 0, 0]},
        "tail": {"rotation": [-12, 0, 0]}}, loop=True)
    up = lambda a, b: [(0, [0, 0, 0]), (a[0], a[1]), (b[0], b[1]), (b[0] + 0.25, [0, 0, 0])]  # noqa: E731
    A["atk1"] = clip(0.75, {  # talons: it rears back, wings flared, and rakes forward with both feet
        "body": {"rotation": [(0, [0, 0, 0]), (0.2, [-34, 0, 0]), (0.42, [-10, 0, 0]), (0.75, [0, 0, 0])],
                 "position": [(0, [0, 0, 0]), (0.2, [0, p(2), p(2)]), (0.42, [0, p(-1), p(-5)]), (0.75, [0, 0, 0])]},
        "rightLeg": {"rotation": [(0, [0, 0, 0]), (0.2, [-75, 0, 0]), (0.42, [20, 0, 0]), (0.75, [0, 0, 0])]},
        "leftLeg": {"rotation": [(0, [0, 0, 0]), (0.2, [-75, 0, 0]), (0.42, [20, 0, 0]), (0.75, [0, 0, 0])]},
        "head": {"rotation": [(0, [0, 0, 0]), (0.2, [24, 0, 0]), (0.42, [10, 0, 0]), (0.75, [0, 0, 0])]},
        "rightWing": {"rotation": [(0, [0, 0, 0]), (0.2, [0, -30, 46]), (0.42, [0, 10, -20]), (0.75, [0, 0, 0])]},
        "leftWing": {"rotation": [(0, [0, 0, 0]), (0.2, [0, 30, -46]), (0.42, [0, -10, 20]), (0.75, [0, 0, 0])]},
        "rightWingTip": {"rotation": [(0, [0, 0, 0]), (0.2, [0, 0, 20]), (0.42, [0, 0, -30]), (0.75, [0, 0, 0])]},
        "leftWingTip": {"rotation": [(0, [0, 0, 0]), (0.2, [0, 0, -20]), (0.42, [0, 0, 30]), (0.75, [0, 0, 0])]}})
    A["atk2"] = clip(1.0, {   # the electric dive: wings swept back tight, it plunges head first, then flares
        "body": {"rotation": [(0, [0, 0, 0]), (0.25, [-20, 0, 0]), (0.5, [55, 0, 0]), (0.75, [55, 0, 0]), (1.0, [0, 0, 0])],
                 "position": [(0, [0, 0, 0]), (0.25, [0, p(4), p(2)]), (0.75, [0, p(-6), p(-10)]), (1.0, [0, 0, p(-4)])]},
        "head": {"rotation": [(0, [0, 0, 0]), (0.5, [-30, 0, 0]), (0.75, [-30, 0, 0]), (1.0, [0, 0, 0])]},
        "rightWing": {"rotation": [(0, [0, 0, 0]), (0.25, [0, 0, 50]), (0.5, [0, 60, 10]), (0.75, [0, 62, 6]), (0.9, [0, -10, 40]), (1.0, [0, 0, 0])]},
        "leftWing": {"rotation": [(0, [0, 0, 0]), (0.25, [0, 0, -50]), (0.5, [0, -60, -10]), (0.75, [0, -62, -6]), (0.9, [0, 10, -40]), (1.0, [0, 0, 0])]},
        "rightWingTip": {"rotation": [(0, [0, 0, 0]), (0.5, [0, 40, 0]), (0.75, [0, 40, 0]), (1.0, [0, 0, 0])]},
        "leftWingTip": {"rotation": [(0, [0, 0, 0]), (0.5, [0, -40, 0]), (0.75, [0, -40, 0]), (1.0, [0, 0, 0])]},
        "rightLeg": {"rotation": [(0, [0, 0, 0]), (0.5, [60, 0, 0]), (0.85, [-50, 0, 0]), (1.0, [0, 0, 0])]},
        "leftLeg": {"rotation": [(0, [0, 0, 0]), (0.5, [60, 0, 0]), (0.85, [-50, 0, 0]), (1.0, [0, 0, 0])]},
        "tail": {"rotation": [(0, [0, 0, 0]), (0.5, [-25, 0, 0]), (1.0, [0, 0, 0])]}})
    # special: lightning — wings thrown wide and held, shuddering with the current, head thrown up
    jit = [(round(0.3 + i * 0.05, 2), [0, 0, (-1) ** i * 5]) for i in range(14)]
    A["special"] = clip(1.3, {
        "rightWing": {"rotation": [(0, [0, 0, 0]), (0.3, [0, -14, 34])] + [(t, [0, -14, 34 + d[2]]) for t, d in jit] + [(1.3, [0, 0, 0])]},
        "leftWing": {"rotation": [(0, [0, 0, 0]), (0.3, [0, 14, -34])] + [(t, [0, 14, -34 - d[2]]) for t, d in jit] + [(1.3, [0, 0, 0])]},
        "rightWingTip": {"rotation": [(0, [0, 0, 0]), (0.3, [0, 0, 12]), (1.0, [0, 0, 12]), (1.3, [0, 0, 0])]},
        "leftWingTip": {"rotation": [(0, [0, 0, 0]), (0.3, [0, 0, -12]), (1.0, [0, 0, -12]), (1.3, [0, 0, 0])]},
        "body": {"rotation": [(0, [0, 0, 0]), (0.3, [-16, 0, 0]), (1.0, [-16, 0, 0]), (1.3, [0, 0, 0])],
                 "position": [(0, [0, 0, 0]), (0.3, [0, p(3), 0]), (1.0, [0, p(3), 0]), (1.3, [0, 0, 0])]},
        "head": {"rotation": [(0, [0, 0, 0]), (0.3, [-24, 0, 0]), (1.0, [-24, 0, 0]), (1.3, [0, 0, 0])]},
        "tail": {"rotation": [(0, [0, 0, 0]), (0.3, [-20, 0, 0]), (1.3, [0, 0, 0])]}})
    # v2 (ten_shadows_v2.animation.json): "dive" — the dive (the script flies it down onto the enemy): wings swept
    # back tight, head first, then at the bottom wings wide and talons forward into the enemy, and it pulls up
    A2 = {}
    A2["dive"] = clip(0.9, {
        "body": {"rotation": K((0, 0, 0, 0), (0.1, 58, 0, 0), (0.3, 62, 0, 0), (0.4, -24, 0, 0), (0.6, -10, 0, 0), (0.9, 0, 0, 0)),
                 "position": K((0, 0, 0, 0), (0.3, 0, 0, 0), (0.4, 0, p(1.5), 0), (0.9, 0, 0, 0))},
        "head": {"rotation": K((0, 0, 0, 0), (0.1, -38, 0, 0), (0.3, -38, 0, 0), (0.4, 14, 0, 0), (0.9, 0, 0, 0))},
        "rightWing": {"rotation": K((0, 0, 0, 0), (0.1, 0, 64, 8), (0.3, 0, 66, 4), (0.4, 0, -22, 44), (0.6, 0, -10, 20), (0.9, 0, 0, 0))},
        "leftWing": {"rotation": K((0, 0, 0, 0), (0.1, 0, -64, -8), (0.3, 0, -66, -4), (0.4, 0, 22, -44), (0.6, 0, 10, -20), (0.9, 0, 0, 0))},
        "rightWingTip": {"rotation": K((0, 0, 0, 0), (0.1, 0, 44, 0), (0.3, 0, 44, 0), (0.4, 0, -10, 24), (0.9, 0, 0, 0))},
        "leftWingTip": {"rotation": K((0, 0, 0, 0), (0.1, 0, -44, 0), (0.3, 0, -44, 0), (0.4, 0, 10, -24), (0.9, 0, 0, 0))},
        "rightLeg": {"rotation": K((0, 0, 0, 0), (0.1, 70, 0, 0), (0.3, 70, 0, 0), (0.38, -85, 0, 0), (0.6, -40, 0, 0), (0.9, 0, 0, 0))},
        "leftLeg": {"rotation": K((0, 0, 0, 0), (0.1, 70, 0, 0), (0.3, 70, 0, 0), (0.38, -85, 0, 0), (0.6, -40, 0, 0), (0.9, 0, 0, 0))},
        "tail": {"rotation": K((0, 0, 0, 0), (0.1, -30, 0, 0), (0.3, -30, 0, 0), (0.45, 20, 0, 0), (0.9, 0, 0, 0))}})
    # soar: the climb before the dive — huge, fast wingbeats, body pitched up, talons tucked (held while it climbs)
    S_ = 0.42
    A2["soar"] = clip(None, {
        "rightWing": {"rotation": [0, wave(S_, 12, 0, 6), wave(S_, 52, 0, 10)]}, "leftWing": {"rotation": [0, wave(S_, -12, 0, -6), wave(S_, -52, 0, -10)]},
        "rightWingTip": {"rotation": [0, 0, wave(S_, 34, -70)]}, "leftWingTip": {"rotation": [0, 0, wave(S_, -34, -70)]},
        "body": {"rotation": [f"-22 + {wave(S_, 4)}", 0, 0], "position": [0, wave(S_, p(-1.2)), 0]},
        "head": {"rotation": [16, 0, 0]},
        "rightLeg": {"rotation": [55, 0, 0]}, "leftLeg": {"rotation": [55, 0, 0]},
        "tail": {"rotation": [wave(S_, 10), 0, 0]}}, loop=True)
    V2["nue"] = A2
    return A


# ------------------------------------------------------------------ Toad
TOAD_BONES = {"root": [0, 0, 0], "pool": [0, 0, 0], "body": [0, 6, 2], "head": [0, 10, -3.5], "jaw": [0, 8.6, -3.5],
              "tongue": [0, 8.9, -5.4], "rightArm": [5.4, 7, -4.5], "leftArm": [-5.4, 7, -4.5],
              "rightLeg": [6, 8, 5], "rightFoot": [7.4, 3.8, 1.6], "leftLeg": [-6, 8, 5], "leftFoot": [-7.4, 3.8, 1.6]}
TOAD_PARENTS = {"body": "root", "head": "body", "jaw": "head", "tongue": "jaw", "rightArm": "body", "leftArm": "body",
                "rightLeg": "body", "rightFoot": "rightLeg", "leftLeg": "body", "leftFoot": "leftLeg"}


def toad():
    """Toad: a big, squat, dark frog with a pale belly, the white shikigami lines over its back, golden bulging eyes
    with black bar pupils, a wide mouth and a long pink tongue that shoots out. Faces -z."""
    m = M.Model()
    m.bones = bones(TOAD_BONES, TOAD_PARENTS)
    SK, SK2, BEL, MARK, EYE, PINK = (92, 168, 64), (66, 128, 48), (226, 234, 206), (236, 240, 226), (206, 226, 240), (150, 88, 172)  # the anime's green Toad, purple tongue (2.9.14)

    def back(face, u, v):   # the white marks: a chevron down the back and spots
        if face == "up":
            if abs(abs(u - 0.5) - (0.12 + 0.25 * v)) < 0.03 and v < 0.75:
                return MARK
            for cu, cv in ((0.18, 0.3), (0.82, 0.3), (0.24, 0.7), (0.76, 0.7), (0.5, 0.86)):
                if math.hypot(u - cu, v - cv) < 0.05:
                    return SK2
        if face in ("east", "west"):
            if abs(v - (0.35 + 0.1 * math.sin(u * 9))) < 0.04:
                return MARK
            if v > 0.62:
                return BEL
        return None
    bx(m, "body", [0, 8.0, 2.4], [13.0, 8.4, 13.0], P(SK, decal(("up", "east", "west"), back)), hires=2)
    def belly(face, u, v):   # (anime) white bands across the belly and its shikigami mark: a ring of dots round a dot
        if face == "north":
            x, y = u - 0.5, v - 0.45
            r = math.hypot(x, y)
            if r < 0.06 or abs(r - 0.2) < 0.025:
                return SK2
            for k in range(6):
                a_ = k * math.pi / 3
                if math.hypot(x - 0.2 * math.cos(a_), y - 0.2 * math.sin(a_)) < 0.05:
                    return SK2
                if abs(x * math.sin(a_) - y * math.cos(a_)) < 0.012 and r < 0.2:
                    return SK2
        if face in ("east", "west") and (v * 3) % 1 < 0.14:
            return M.dark(BEL, 0.86)
        return None
    bx(m, "body", [0, 4.6, 1.0], [11.4, 3.4, 11.0], P(BEL, decal(("east", "west"), belly)))   # pale belly
    bx(m, "body", [0, 6.4, -5.2], [10.6, 5.6, 1.4], P(BEL, decal(("north",), belly)), hires=3)   # the white chest, its mark
    bx(m, "body", [0, 12.6, 6.6], [9.0, 1.4, 6.0], P(SK2))                       # the hump of the back

    def head_paint(face, u, v):
        if face == "north":
            if v > 0.82:
                return INK                                                       # the wide mouth line
            for nx in (0.42, 0.58):
                if abs(u - nx) < 0.03 and 0.2 < v < 0.3:
                    return INK                                                   # nostrils
        if face == "up":
            if abs(u - 0.5) < 0.03 and v > 0.3:
                return MARK
        if face in ("east", "west") and v > 0.82:
            return INK
        return None
    bx(m, "head", [0, 10.8, -6.6], [12.4, 4.8, 7.0], P(SK, decal(("north", "up", "east", "west"), head_paint)), hires=2)
    bx(m, "jaw", [0, 7.6, -6.4], [11.8, 2.2, 6.8], P(BEL))
    bx(m, "jaw", [0, 8.8, -6.2], [10.6, 0.25, 6.0], P((176, 70, 86)))           # inside of the mouth
    # the tongue, coiled in the mouth: it shoots out by stretching its bone
    bx(m, "tongue", [0, 8.95, -7.2], [2.6, 0.5, 3.6], P(PINK))
    bx(m, "tongue", [0, 9.0, -9.3], [3.0, 0.75, 0.8], P(M.light(PINK, 0.2)))

    def eye_paint(face, u, v):   # (anime) pale-blue eyes with dark rings round a small pupil
        if face in ("north", "east", "west"):
            r = math.hypot(u - 0.5, v - 0.5)
            if r < 0.1:
                return INK
            if abs(r - 0.24) < 0.04 or abs(r - 0.4) < 0.035:
                return (70, 96, 120)
        return None
    for sx in (1, -1):
        bx(m, "head", [sx * 4.2, 14.2, -6.0], [3.8, 3.6, 3.8], P(EYE, decal(("north", "east", "west"), eye_paint)), hires=3)
        bx(m, "head", [sx * 4.2, 13.0, -6.0], [4.4, 1.6, 4.4], P(SK))           # the lids round the eyes
        bx(m, "head", [sx * 4.2, 16.1, -5.8], [3.6, 0.5, 3.2], P(SK2))
        arm, leg, foot = ("rightArm", "rightLeg", "rightFoot") if sx > 0 else ("leftArm", "leftLeg", "leftFoot")
        x = sx * 5.8
        bxp(m, arm, [x, 4.4, -5.8], [2.4, 5.6, 2.4], P(SK), [-14, 0, sx * -10], [sx * 5.4, 7, -4.5])
        hand = P(SK2, decal(("up",), lambda f, u, v: BEL if int(u * 6) % 2 and v < 0.6 else None))
        bx(m, arm, [sx * 6.6, 0.7, -7.6], [3.8, 1.4, 3.8], hand)
        for k in (-1, 0, 1):
            bx(m, arm, [sx * 6.6 + k * 1.3, 0.6, -9.9], [0.9, 0.9, 1.0], P(BEL))  # toe pads
        # the big folded hind leg: thigh, shin folded under it, and a long webbed foot
        bx(m, leg, [sx * 7.4, 7.0, 5.2], [4.0, 5.4, 8.4], P(SK, decal(("east", "west", "up"), back)))
        bx(m, foot, [sx * 7.8, 2.8, 2.4], [3.2, 3.0, 6.2], P(SK2))
        bx(m, foot, [sx * 8.4, 0.6, -1.2], [4.6, 1.2, 5.4], hand)
        for k in (-1, 0, 1):
            bx(m, foot, [sx * 8.4 + k * 1.5, 0.55, -4.3], [1.0, 0.9, 1.0], P(BEL))
    pool_parts(m)
    return m


def toad_anims(k):
    p = lambda v: round(v * k, 3)  # noqa: E731
    A = {}
    A["idle"] = clip(None, {   # its throat pumping, the body breathing, eyes turning
        "jaw": {"position": [0, wave(0.6, p(-0.25), 0, p(-0.1)), 0]},
        "body": {"scale": [wave(2.2, 0.02, 0, 1), wave(2.2, -0.02, 0, 1), 1]},
        "head": {"rotation": [wave(3.1, 2), wave(4.7, 6), 0]}}, loop=True)
    H = 0.8   # one hop: crouch, kick off, fly, land
    hop_y = [(0, [0, 0, 0]), (0.15, [0, p(-0.6), 0]), (0.42, [0, p(5.5), 0]), (0.66, [0, 0, 0]), (0.72, [0, p(-0.5), 0]), (H, [0, 0, 0])]
    A["walk"] = clip(H, {
        "body": {"position": hop_y, "rotation": [(0, [0, 0, 0]), (0.15, [6, 0, 0]), (0.3, [-14, 0, 0]), (0.55, [6, 0, 0]), (H, [0, 0, 0])]},
        "rightLeg": {"rotation": [(0, [0, 0, 0]), (0.15, [-8, 0, 0]), (0.3, [40, 0, 0]), (0.55, [10, 0, 0]), (H, [0, 0, 0])]},
        "leftLeg": {"rotation": [(0, [0, 0, 0]), (0.15, [-8, 0, 0]), (0.3, [40, 0, 0]), (0.55, [10, 0, 0]), (H, [0, 0, 0])]},
        "rightFoot": {"rotation": [(0, [0, 0, 0]), (0.3, [30, 0, 0]), (0.55, [0, 0, 0]), (H, [0, 0, 0])]},
        "leftFoot": {"rotation": [(0, [0, 0, 0]), (0.3, [30, 0, 0]), (0.55, [0, 0, 0]), (H, [0, 0, 0])]},
        "rightArm": {"rotation": [(0, [0, 0, 0]), (0.3, [30, 0, 0]), (0.5, [-30, 0, 0]), (0.66, [0, 0, 0]), (H, [0, 0, 0])]},
        "leftArm": {"rotation": [(0, [0, 0, 0]), (0.3, [30, 0, 0]), (0.5, [-30, 0, 0]), (0.66, [0, 0, 0]), (H, [0, 0, 0])]}}, loop=True)
    # atk1: the tongue lash — the mouth gapes and the tongue shoots out (its bone stretched), wraps, and snaps back
    A["atk1"] = clip(0.8, {
        "jaw": {"rotation": [(0, [0, 0, 0]), (0.12, [26, 0, 0]), (0.55, [26, 0, 0]), (0.7, [0, 0, 0]), (0.8, [0, 0, 0])]},
        "head": {"rotation": [(0, [0, 0, 0]), (0.12, [-10, 0, 0]), (0.55, [-6, 0, 0]), (0.8, [0, 0, 0])]},
        "tongue": {"scale": [(0, [1, 1, 1]), (0.12, [1, 1, 1]), (0.25, [1.2, 1.2, 6.5]), (0.45, [1.2, 1.2, 6]), (0.62, [1, 1, 1]), (0.8, [1, 1, 1])],
                   "rotation": [(0, [0, 0, 0]), (0.12, [-26, 0, 0]), (0.25, [-24, 0, 0]), (0.45, [-14, 0, 0]), (0.62, [0, 0, 0])]},
        "body": {"rotation": [(0, [0, 0, 0]), (0.12, [-4, 0, 0]), (0.3, [3, 0, 0]), (0.8, [0, 0, 0])]}})
    # atk2: the body slam — a huge leap up and forward and a crushing, squashing landing
    A["atk2"] = clip(1.1, {
        "body": {"position": [(0, [0, 0, 0]), (0.2, [0, p(-1.2), 0]), (0.55, [0, p(14), p(-8)]), (0.8, [0, 0, p(-14)]), (0.9, [0, p(-1), p(-14)]), (1.1, [0, 0, p(-14)])],
                 "scale": [(0, [1, 1, 1]), (0.2, [1.08, 0.9, 1.08]), (0.5, [0.95, 1.08, 0.95]), (0.8, [1, 1, 1]), (0.88, [1.18, 0.78, 1.18]), (1.1, [1, 1, 1])],
                 "rotation": [(0, [0, 0, 0]), (0.35, [-18, 0, 0]), (0.7, [12, 0, 0]), (0.9, [0, 0, 0])]},
        "rightLeg": {"rotation": [(0, [0, 0, 0]), (0.2, [-10, 0, 0]), (0.4, [50, 0, 0]), (0.75, [-10, 0, 0]), (1.1, [0, 0, 0])]},
        "leftLeg": {"rotation": [(0, [0, 0, 0]), (0.2, [-10, 0, 0]), (0.4, [50, 0, 0]), (0.75, [-10, 0, 0]), (1.1, [0, 0, 0])]},
        "rightFoot": {"rotation": [(0, [0, 0, 0]), (0.4, [40, 0, 0]), (0.75, [0, 0, 0])]},
        "leftFoot": {"rotation": [(0, [0, 0, 0]), (0.4, [40, 0, 0]), (0.75, [0, 0, 0])]},
        "rightArm": {"rotation": [(0, [0, 0, 0]), (0.4, [40, 0, 0]), (0.7, [-50, 0, 0]), (0.88, [0, 0, -20]), (1.1, [0, 0, 0])]},
        "leftArm": {"rotation": [(0, [0, 0, 0]), (0.4, [40, 0, 0]), (0.7, [-50, 0, 0]), (0.88, [0, 0, 20]), (1.1, [0, 0, 0])]},
        "jaw": {"rotation": [(0, [0, 0, 0]), (0.5, [14, 0, 0]), (0.85, [0, 0, 0])]}})
    return A


# ------------------------------------------------------------------ Great Serpent
SERPENT_J = [[0, -3, 8], [0, 5, 8.6], [0, 12.5, 7.2], [0, 19.5, 4.4], [0, 26, 1.6], [0, 31.5, 0.2], [0, 36.5, -0.8], [0, 40.5, -1.6]]
SERPENT_W = [10.0, 9.6, 9.2, 8.6, 8.0, 7.6, 7.2]


def _serpent_bones():
    piv = {"root": [0, 0, 0], "pool": [0, 0, 0], "coils": [0, 0, 8]}
    par = {"coils": "root"}
    for i in range(len(SERPENT_J) - 1):
        piv[f"seg{i}"] = SERPENT_J[i]
        par[f"seg{i}"] = "root" if i == 0 else f"seg{i - 1}"
    piv["head"] = SERPENT_J[-1]
    par["head"] = f"seg{len(SERPENT_J) - 2}"
    piv["jaw"] = [0, 40.0, -4.0]
    par["jaw"] = "head"
    return piv, par


def great_serpent():
    """The Great Serpent: a giant white snake with black marks rising out of the ground in a slow S, its body in
    segments, coils lying on the ground behind; a broad flat head with a pale jaw, gold slit eyes, a black mask over
    the brow, two swept-back horns and long fangs. Faces -z."""
    m = M.Model()
    piv, par = _serpent_bones()
    m.bones = bones(piv, par)
    WH, BLK_, BEL, HORN, EYE = (236, 236, 236), (26, 26, 32), (220, 220, 222), (40, 38, 46), (226, 196, 60)  # yellow eyes, as in the anime (2.9.14)

    def scales(seed):
        def f(face, u, v):
            if face == "north":       # belly plates facing forward
                return INK if (v * 5) % 1 < 0.08 else BEL
            if face in ("east", "west", "south", "up"):
                # bold black marks: a jagged band round each segment and a diamond between bands
                vv = (v + seed * 0.37) % 1
                band = 0.18 + 0.06 * math.sin(u * 12 + seed)
                if abs(vv - 0.5) < band * 0.5:
                    return BLK_
                if abs(u - 0.5) + abs(((vv + 0.5) % 1) - 0.5) * 1.2 < 0.14:
                    return BLK_
                if face in ("east", "west") and ((v * 6 + u * 2) % 1) < 0.05:
                    return (200, 198, 194)
            return None
        return f
    for i in range(len(SERPENT_J) - 1):
        a, b = SERPENT_J[i], SERPENT_J[i + 1]
        d = [b[j] - a[j] for j in range(3)]
        L = math.sqrt(sum(x * x for x in d))
        w = SERPENT_W[i]
        c = [(a[j] + b[j]) / 2 for j in range(3)]
        S.obox(m, f"seg{i}", c, [w, L + 1.2, w], P(WH, decal(SIDES_ALL, scales(i))), d)
        m.cubes[-1]["hires"] = 2
    # coils lying on the ground behind it, sinking into the shadow
    for k in range(7):
        a = math.pi * (0.15 + 1.5 * k / 6)
        cx, cz = math.cos(a) * 8.5, 9 + math.sin(a) * 6.5
        a2 = a + math.pi * 1.5 / 6
        dx, dz = math.cos(a2) * 8.5 - cx, 9 + math.sin(a2) * 6.5 - cz
        S.obox(m, "coils", [cx + dx / 2, 2.6 - k * 0.25, cz + dz / 2], [6.0 - k * 0.3, math.hypot(dx, dz) + 1.2, 5.2 - k * 0.3],
               P(WH, decal(SIDES_ALL, scales(k + 3))), [dx, 0, dz])
    # the head
    hy, hz = 42.4, -6.4

    def skull(face, u, v):   # (anime) a long white head, its shikigami mark on the brow, black lines back from the eyes
        if face == "up":
            x, y = u - 0.5, v - 0.3                     # the mark: a black ring with a dot, two small ticks under it
            r = math.hypot(x, y)
            if abs(r - 0.1) < 0.03 or r < 0.035:
                return BLK_
            if 0.16 < y < 0.24 and 0.03 < abs(x) < 0.09:
                return BLK_
            for sx_ in (-1, 1):                         # the black lines running back along the head
                if abs(abs(x) - (0.36 - 0.1 * v)) < 0.025 and v > 0.25:
                    return BLK_
        if face in ("east", "west"):
            uu = u if face == "west" else 1 - u
            if abs(v - 0.42) < 0.13 and abs(uu - 0.3) < 0.08:
                return INK if abs(uu - 0.3) < 0.02 else EYE        # the yellow eye
            if abs(v - 0.42 - (uu - 0.38) * 0.4) < 0.035 and 0.38 < uu < 0.95:
                return BLK_                                          # the black line back from the eye
            if abs(v - 0.2) < 0.03 and 0.1 < uu < 0.7:
                return BLK_
            if v > 0.86:
                return INK
        if face == "north" and v > 0.82:
            return INK
        return None
    bx(m, "head", [0, hy, hz], [8.6, 5.2, 10.6], P(WH, decal(("up", "east", "west", "north"), skull)), hires=3)
    bx(m, "head", [0, hy - 0.6, hz - 7.4], [6.0, 3.8, 5.0], P(WH, decal(("north", "up", "east", "west"), lambda f, u, v: INK if (f == "north" and (v > 0.85 or (abs(u - 0.5) > 0.14 and abs(u - 0.5) < 0.22 and v < 0.3))) or (f in ("east", "west") and v > 0.86) else None)), hires=2)
    bx(m, "head", [0, hy - 0.9, hz - 10.6], [4.4, 3.0, 2.2], P(WH, decal(("north",), lambda f, u, v: INK if v > 0.8 or (abs(u - 0.5) > 0.16 and abs(u - 0.5) < 0.26 and v < 0.35) else None)))  # the long, tapered snout
    for sx in (1, -1):
        for k in range(3):   # white fins swept back from the back of the head (anime), no horns
            bxp(m, "head", [sx * (4.0 + k * 0.5), hy + 1.2 - k * 0.6, hz + 5.6 + k * 2.2], [0.6, 3.4 - k * 0.8, 3.0],
                P(WH, decal(SIDES_ALL, lambda f, u, v: BLK_ if u > 0.86 else None)), [0, sx * -20, sx * -30], [sx * 4.0, hy, hz + 5.0])
        bx(m, "head", [sx * 1.8, hy - 3.4, hz - 10.4], [0.6, 2.2, 0.6], P((250, 250, 244)))   # fangs
        bx(m, "head", [sx * 4.4, hy + 0.4, hz + 1.0], [1.0, 3.4, 7.0], P(WH, decal(SIDES_ALL, scales(9))))  # jowls
    bx(m, "jaw", [0, 39.0, -11.6], [6.8, 1.8, 15.0], P(BEL))
    bx(m, "jaw", [0, 40.0, -11.6], [5.8, 0.25, 14.0], P((150, 40, 60)))        # inside of the mouth
    for sx in (1, -1):
        bx(m, "jaw", [sx * 2.0, 40.6, -15.4], [0.6, 1.6, 0.6], P((250, 250, 244)))
    pool_parts(m)
    return m


def serpent_anims(k):
    p = lambda v: round(v * k, 3)  # noqa: E731
    n = len(SERPENT_J) - 1
    A = {}
    A["idle"] = clip(None, dict({f"seg{i}": {"rotation": [wave(3.0, 1.5, i * 40), wave(4.0, 2.0, i * 50), wave(3.0, 2.5, i * 45)]} for i in range(n)},
                                head={"rotation": [wave(3.0, 3.0, 300), wave(5.0, 10.0), 0]},
                                jaw={"rotation": [wave(2.0, 3.0, 0, 3), 0, 0]},
                                coils={"rotation": [0, wave(6.0, 3.0), 0]}), loop=True)
    G = 1.2   # slithering: a wave running up the body, each segment a step behind the one below
    A["walk"] = clip(G, dict({f"seg{i}": {"rotation": [wave(G, 2.0, i * 60), wave(G, 6.0, i * 60), wave(G, 9.0 - i * 0.6, i * 60)]} for i in range(n)},
                             head={"rotation": [8, wave(G, -14.0, n * 60), 0]},
                             coils={"rotation": [0, wave(G, 8.0), 0], "position": [wave(G, p(1.0), 90), 0, 0]}), loop=True)
    # atk1: the strike — it draws back into an S, then lunges, jaws wide, and snaps shut
    back = {0: -4, 1: -8, 2: -12, 3: 10, 4: 18, 5: 16, 6: 8}
    fwd = {0: 6, 1: 10, 2: 14, 3: 14, 4: 10, 5: 6, 6: 4}
    A["atk1"] = clip(0.8, dict({f"seg{i}": {"rotation": [(0, [0, 0, 0]), (0.25, [back[i], 0, 0]), (0.45, [fwd[i], 0, 0]), (0.8, [0, 0, 0])]} for i in range(n)},
                               head={"rotation": [(0, [0, 0, 0]), (0.25, [-20, 0, 0]), (0.45, [16, 0, 0]), (0.8, [0, 0, 0])]},
                               jaw={"rotation": [(0, [3, 0, 0]), (0.25, [50, 0, 0]), (0.42, [48, 0, 0]), (0.5, [0, 0, 0]), (0.8, [3, 0, 0])]}))
    # atk2: the coil-crush — the body swings round in a spiral, wraps in, squeezes, the head biting down from above
    A["atk2"] = clip(1.4, dict({f"seg{i}": {"rotation": [(0, [0, 0, 0]), (0.35, [-8, 6, 10]), (0.8, [8, 10, 25]), (1.05, [10, 12, 28]), (1.4, [0, 0, 0])],
                                            "scale": [(0, [1, 1, 1]), (0.8, [1, 1, 1]), (0.95, [0.88, 1.04, 0.88]), (1.1, [1, 1, 1])]} for i in range(n)},
                               head={"rotation": [(0, [0, 0, 0]), (0.35, [-20, -10, 0]), (0.8, [40, -20, -30]), (1.05, [44, -20, -30]), (1.4, [0, 0, 0])]},
                               jaw={"rotation": [(0, [3, 0, 0]), (0.5, [45, 0, 0]), (0.85, [0, 0, 0]), (1.4, [3, 0, 0])]},
                               coils={"rotation": [(0, [0, 0, 0]), (0.8, [0, -30, 0]), (1.4, [0, 0, 0])]}))
    # v2: "grab" — it bursts up under the enemy with its jaws gaping at the sky, snaps them shut on it, rears up tall
    # holding it and thrashing, draws back and whips its head forward to hurl it away (main.js serpentGrab: same beats)
    hold_sway = lambda i: [(0, [0, 0, 0]), (0.3, [-4, 0, 0]), (0.45, [-2, 0, 0]), (1.25, [-3, 0, 0]), (1.45, [-9 - i, 0, 0]),  # noqa: E731
                           (1.58, [10 + i, 0, 0]), (1.75, [8, 0, 0]), (2.1, [0, 0, 0])]
    V2["great_serpent"] = {"grab": clip(2.1, dict({f"seg{i}": {"rotation": hold_sway(i)} for i in range(n)},
                               head={"rotation": [(0, [-55, 0, 0]), (0.3, [-55, 0, 0]), (0.4, [-8, 0, 0])] +
                                     [(round(0.5 + j * 0.1, 2), [-10, (-1) ** j * 12, (-1) ** j * 6]) for j in range(8)] +
                                     [(1.45, [-34, 0, 0]), (1.58, [36, 0, 0]), (1.75, [20, 0, 0]), (2.1, [0, 0, 0])]},
                               jaw={"rotation": [(0, [58, 0, 0]), (0.3, [58, 0, 0]), (0.38, [4, 0, 0]), (1.5, [4, 0, 0]), (1.56, [50, 0, 0]),
                                                 (1.8, [30, 0, 0]), (2.1, [3, 0, 0])]},
                               coils={"rotation": [(0, [0, 0, 0]), (0.5, [0, -12, 0]), (1.5, [0, 12, 0]), (2.1, [0, 0, 0])]})),
                           "rise": shadow_rise(50 * k, 30, 0.45)}
    return A


# ------------------------------------------------------------------ four-legged rig shared by the big beasts
def quad_rig(lx, fz, hz, top, knee, neck, head, jaw, tail, extra=None):
    """Bones of a four-legged beast: body, neck, head, jaw, tail and two-part legs (upper leg + lower leg)."""
    piv = {"root": [0, 0, 0], "pool": [0, 0, 0], "body": [0, top, 0], "neck": neck, "head": head, "jaw": jaw, "tail": tail}
    par = {"body": "root", "neck": "body", "head": "neck", "jaw": "head", "tail": "body"}
    for sx, side in ((1, "right"), (-1, "left")):
        for up, low, z in (("Arm", "Fore", fz), ("Leg", "Shin", hz)):
            piv[side + up] = [sx * lx, top, z]
            piv[side + low] = [sx * lx, knee, z]
            par[side + up] = "body"
            par[side + low] = side + up
    for name, (pv, parent) in (extra or {}).items():
        piv[name] = pv
        par[name] = parent
    return bones(piv, par)


def quad_legs(m, lx, fz, hz, top, knee, up_w, low_w, up_p, low_p, foot_p, foot, hind_up_w=None, claws=None):
    """Four legs: an upper leg from the body down to the knee, a lower leg to the ground and a foot (paw / hoof)."""
    for sx, side in ((1, "right"), (-1, "left")):
        x = sx * lx
        for up, low, z, uw in (("Arm", "Fore", fz, up_w), ("Leg", "Shin", hz, hind_up_w or up_w)):
            bx(m, side + up, [x, (top + knee) / 2 + 0.5, z], [uw, top - knee + 2.0, uw * 1.1], up_p)
            bx(m, side + low, [x, (knee + foot[1]) / 2, z], [low_w, knee - foot[1] + 0.6, low_w], low_p)
            bx(m, side + low, [x, foot[1] / 2, z - (foot[2] - low_w) / 2 + 0.2], foot, foot_p)
            if claws:
                for k in (-1, 0, 1):
                    bx(m, side + low, [x + k * foot[0] * 0.3, 0.35, z - foot[2] / 2 - 0.1], [0.5, 0.7, 0.9], claws)


def gait(W, k, fa=26, ha=22, fold=34, bob=0.6, head=3.0, tail=None):
    """A diagonal trot: front right with hind left; each lower leg folds while its leg swings forward."""
    g = {
        "rightArm": {"rotation": [wave(W, -fa), 0, 0]}, "leftLeg": {"rotation": [wave(W, ha), 0, 0]},
        "leftArm": {"rotation": [wave(W, fa), 0, 0]}, "rightLeg": {"rotation": [wave(W, -ha), 0, 0]},
        "rightFore": {"rotation": [lift(W, fold, 90), 0, 0]}, "leftFore": {"rotation": [lift(W, fold, 270), 0, 0]},
        "rightShin": {"rotation": [f"-{lift(W, fold * 0.7, 270)}", 0, 0]}, "leftShin": {"rotation": [f"-{lift(W, fold * 0.7, 90)}", 0, 0]},
        "body": {"position": [0, f"math.abs(math.sin({LT} * {round(360 / W, 3)})) * {round(bob * k, 3)}", 0], "rotation": [0, 0, wave(W, 1.5)]},
        "head": {"rotation": [wave(W / 2, head, 90), 0, 0]}}
    if tail:
        g["tail"] = {"rotation": [tail[0], wave(W, tail[1]), 0]}
    return g


def K(*keys):
    """Keyframes from (t, x, y, z) tuples."""
    return [(t, [x, y, z]) for t, x, y, z in keys]


# ------------------------------------------------------------------ Max Elephant
def max_elephant():
    """Max Elephant: a massive slate-grey elephant on pillar legs with the white shikigami marks on its forehead, its
    knees and along its back, great flapping ears, white tusks and a long trunk in three parts (it floods water)."""
    m = M.Model()
    m.bones = quad_rig(6.6, -9.5, 9.5, 17, 8, neck=[0, 26, -13], head=[0, 28, -15], jaw=[0, 24.5, -23.5], tail=[0, 28, 15],
                       extra={"trunk2": ([0, 16.5, -24.5], "jaw"), "trunk3": ([0, 9.5, -24.6], "trunk2"),
                              "earR": ([6.2, 32, -16.5], "head"), "earL": ([-6.2, 32, -16.5], "head")})
    GR, GR2, MARK, TUSK = (234, 166, 190), (206, 134, 162), (214, 168, 66), (246, 240, 220)  # the anime's pink Max Elephant with gold marks (2.9.14)

    RED = (204, 40, 44)

    def back_mark(face, u, v):   # (anime) a great gold oval over the back, a ring round it and a border of gold dots
        if face == "up":
            d = math.hypot((u - 0.5) / 0.36, (v - 0.5) / 0.4)
            if d < 0.5 or abs(d - 0.72) < 0.07:
                return MARK
            if abs(d - 0.95) < 0.06 and (math.atan2(v - 0.5, u - 0.5) * 3.2) % 1 < 0.35:
                return MARK
        if face in ("east", "west"):
            uu = u if face == "west" else 1 - u
            if v < 0.3 and abs(math.hypot((uu - 0.5) / 0.5, v / 0.3) - 0.9) < 0.07:
                return MARK                                         # the edge of the oval coming down the flank
            if (uu * 30) % 1 < 0.08 and v > 0.55 and int(uu * 30) % 3 == 0:
                return GR2                                          # wrinkles
        return None
    bx(m, "body", [0, 24.5, 0.5], [17.4, 15.4, 30.0], P(GR, decal(("up", "east", "west"), back_mark)), hires=2)
    bx(m, "body", [0, 17.6, 0.5], [15.0, 2.0, 25.0], P(GR2))
    bx(m, "body", [0, 32.6, -3.0], [13.0, 1.6, 18.0], P(GR, decal(("up",), back_mark)))   # the high back
    bx(m, "neck", [0, 26.0, -15.0], [12.6, 13.0, 3.2], P(GR2))

    def head_paint(face, u, v):
        if face == "north":    # (anime) the gold headdress: a plate over the crown, lines down the face, its symbol
            x, y = u - 0.5, v
            if y < 0.2 and abs(x) < 0.4 - y:
                return MARK
            if abs(abs(x) - (0.3 - y * 0.15)) < 0.025 and y < 0.75:
                return MARK
            r = math.hypot(x, y - 0.4)                 # the symbol: a ring with a stem and a crossbar under it
            if abs(r - 0.06) < 0.02 or (abs(x) < 0.018 and 0.46 < y < 0.64) or (abs(y - 0.56) < 0.018 and abs(x) < 0.08):
                return MARK
            if abs(abs(x) - 0.36) < 0.03 and 0.4 < y < 0.62:
                return RED                                          # the red marks by the eyes
            if v > 0.78 and abs(x) > 0.22:
                return GR2
        if face == "up" and v > 0.4:
            return MARK
        if face in ("east", "west"):
            uu = u if face == "west" else 1 - u
            if math.hypot(uu - 0.22, (v - 0.45) * 1.1) < 0.07:
                return INK if math.hypot(uu - 0.22, (v - 0.45) * 1.1) < 0.045 else (240, 236, 226)   # a small eye
            if abs(uu - 0.22) < 0.03 and 0.52 < v < 0.66:
                return RED
        return None
    bx(m, "head", [0, 29.0, -20.0], [12.4, 12.6, 8.0], P(GR, decal(("north", "east", "west", "up"), head_paint)), hires=3)
    bx(m, "head", [0, 35.6, -19.0], [10.6, 1.4, 6.6], P(MARK, decal(("up",), lambda f, u, v: GR if abs(math.hypot(u - 0.5, v - 0.5) - 0.3) < 0.05 else None)))  # the gold cap on the crown
    bx(m, "head", [0, 22.4, -23.6], [4.4, 1.6, 2.4], P(GR2))                       # lower lip
    # trunk: three parts, ringed with wrinkles, the tip curling forward
    ring = decal(("north", "south", "east", "west"), lambda f, u, v: GR2 if (v * 6) % 1 < 0.14 else None)
    bx(m, "jaw", [0, 20.6, -24.4], [5.0, 8.4, 5.0], P(GR, ring))
    bx(m, "trunk2", [0, 13.0, -24.5], [4.0, 7.6, 4.0], P(GR, ring))
    bx(m, "trunk3", [0, 6.4, -24.9], [3.2, 6.6, 3.2], P(GR, ring))
    bxp(m, "trunk3", [0, 3.4, -26.0], [3.0, 2.4, 3.4], P(GR2, decal(("north",), lambda f, u, v: INK if abs(v - 0.5) < 0.2 and abs(abs(u - 0.5) - 0.2) < 0.08 else None)),
        [-30, 0, 0], [0, 4.4, -24.9])
    for sx, ear in ((1, "earR"), (-1, "earL")):
        bxp(m, "head", [sx * 3.4, 23.2, -24.0], [1.6, 1.6, 4.0], P(TUSK), [32, 0, 0], [sx * 3.4, 23.6, -22.5])   # tusks
        bxp(m, "head", [sx * 3.6, 20.4, -27.0], [1.3, 1.3, 3.6], P(TUSK), [-12, 0, 0], [sx * 3.6, 21.0, -25.4])

        def ear_paint(face, u, v, sx=sx):
            if face in ("east", "west"):
                if u < 0.14 or u > 0.86 or v > 0.86:
                    return RED                                      # (anime) the red band round the edge of the ear
                if (u * 9 + v * 2) % 1 < 0.06 and v > 0.6:
                    return GR2                                      # wrinkles
            return None
        bxp(m, ear, [sx * 8.6, 26.0, -14.6], [1.2, 15.0, 12.0], P(GR, decal(("east", "west"), ear_paint)), [0, sx * 20, sx * 8], [sx * 6.2, 32, -16.5], hires=2)

    def knee(face, u, v):   # (anime) gold rings on the legs: concentric circles ringed with dots, a band below
        if face in ("north", "east", "west"):
            r = math.hypot(u - 0.5, (v - 0.64) * 0.75)
            if r < 0.08 or abs(r - 0.16) < 0.035:
                return MARK
            if abs(r - 0.26) < 0.03 and (math.atan2(v - 0.64, u - 0.5) * 2.5) % 1 < 0.4:
                return MARK
        return None
    foot = P(GR, decal(("north", "east", "west", "south"), lambda f, u, v: (54, 50, 62) if v > 0.45 and f == "north" and int(u * 4) % 2 == 1 and (u * 4) % 1 > 0.15 else (MARK if v < 0.22 else None)))   # dark toenails, a gold anklet
    band = decal(("north", "south", "east", "west"), lambda f, u, v: MARK if abs(v - 0.12) < 0.07 else None)
    quad_legs(m, 6.6, -9.5, 9.5, 17, 8, 6.6, 6.2, P(GR, decal(("north", "east", "west"), knee)), P(GR, band), foot, [7.0, 2.2, 7.0], hind_up_w=7.0)
    bx(m, "tail", [0, 22.0, 15.8], [1.0, 12.0, 1.0], P(GR2))
    bx(m, "tail", [0, 15.6, 15.8], [1.8, 2.4, 1.8], P(GR2))
    pool_parts(m)
    return m


def elephant_anims(k):
    p = lambda v: round(v * k, 3)  # noqa: E731
    A = {}
    A["idle"] = clip(None, {
        "earR": {"rotation": [0, wave(2.6, 14, 0, 6), 0]}, "earL": {"rotation": [0, wave(2.6, -14, 0, -6), 0]},
        "jaw": {"rotation": [wave(3.0, 5), wave(4.2, 6), 0]}, "trunk2": {"rotation": [wave(3.0, 7, 60), 0, wave(4.2, 4, 40)]},
        "trunk3": {"rotation": [wave(3.0, 10, 120, -6), 0, 0]},
        "head": {"rotation": [wave(3.0, 2), wave(5.5, 4), 0]},
        "body": {"position": [0, wave(3.0, p(0.2)), 0]},
        "tail": {"rotation": [wave(1.8, 6), 0, wave(2.4, 10)]}}, loop=True)
    W = 1.1
    walk = gait(W, k, fa=18, ha=16, fold=24, bob=0.5, head=2.0, tail=(8, 12))
    walk.update({"earR": {"rotation": [0, wave(W, 10, 0, 6), 0]}, "earL": {"rotation": [0, wave(W, -10, 0, -6), 0]},
                 "jaw": {"rotation": [wave(W, 6, 90), wave(W, 5), 0]}, "trunk2": {"rotation": [wave(W, 8, 150), 0, 0]},
                 "trunk3": {"rotation": [wave(W, 10, 210), 0, 0]}})
    A["walk"] = clip(W, walk, loop=True)
    # atk1: a tusk gore and trunk swing — head down, then tossed up hard
    A["atk1"] = clip(0.9, {
        "head": {"rotation": K((0, 0, 0, 0), (0.3, 18, 0, 0), (0.5, -22, 6, 0), (0.9, 0, 0, 0))},
        "neck": {"rotation": K((0, 0, 0, 0), (0.3, 6, 0, 0), (0.5, -6, 0, 0), (0.9, 0, 0, 0))},
        "jaw": {"rotation": K((0, 0, 0, 0), (0.3, 30, 0, 0), (0.5, -50, 0, -14), (0.7, -30, 0, 0), (0.9, 0, 0, 0))},
        "trunk2": {"rotation": K((0, 0, 0, 0), (0.3, 20, 0, 0), (0.5, -30, 0, 0), (0.9, 0, 0, 0))},
        "trunk3": {"rotation": K((0, 0, 0, 0), (0.5, -40, 0, 0), (0.9, 0, 0, 0))},
        "body": {"position": K((0, 0, 0, 0), (0.3, 0, p(-1), p(-1.5)), (0.5, 0, p(0.5), p(-3)), (0.9, 0, 0, 0))},
        "earR": {"rotation": K((0, 0, 0, 0), (0.4, 0, 40, 0), (0.9, 0, 0, 0))}, "earL": {"rotation": K((0, 0, 0, 0), (0.4, 0, -40, 0), (0.9, 0, 0, 0))}})
    # atk2: the stomp — it rears up on its hind legs, forelegs high, and crashes down
    A["atk2"] = clip(1.3, {
        "body": {"rotation": K((0, 0, 0, 0), (0.5, -32, 0, 0), (0.65, -34, 0, 0), (0.85, 4, 0, 0), (1.0, 0, 0, 0), (1.3, 0, 0, 0)),
                 "position": K((0, 0, 0, 0), (0.5, 0, p(2), p(4)), (0.85, 0, p(-1.2), 0), (1.0, 0, 0, 0), (1.3, 0, 0, 0))},
        "rightLeg": {"rotation": K((0, 0, 0, 0), (0.5, 32, 0, 0), (0.85, -4, 0, 0), (1.3, 0, 0, 0))},
        "leftLeg": {"rotation": K((0, 0, 0, 0), (0.5, 32, 0, 0), (0.85, -4, 0, 0), (1.3, 0, 0, 0))},
        "rightArm": {"rotation": K((0, 0, 0, 0), (0.5, -10, 0, 0), (0.85, 0, 0, 0), (1.3, 0, 0, 0))},
        "leftArm": {"rotation": K((0, 0, 0, 0), (0.5, 4, 0, 0), (0.85, 0, 0, 0), (1.3, 0, 0, 0))},
        "rightFore": {"rotation": K((0, 0, 0, 0), (0.5, 40, 0, 0), (0.85, 0, 0, 0))},
        "leftFore": {"rotation": K((0, 0, 0, 0), (0.5, 60, 0, 0), (0.85, 0, 0, 0))},
        "jaw": {"rotation": K((0, 0, 0, 0), (0.5, -70, 0, 0), (0.85, 10, 0, 0), (1.3, 0, 0, 0))},
        "trunk2": {"rotation": K((0, 0, 0, 0), (0.5, -40, 0, 0), (0.85, 10, 0, 0), (1.3, 0, 0, 0))},
        "trunk3": {"rotation": K((0, 0, 0, 0), (0.5, -40, 0, 0), (1.3, 0, 0, 0))},
        "earR": {"rotation": K((0, 0, 0, 0), (0.5, 0, 50, 0), (1.0, 0, 10, 0), (1.3, 0, 0, 0))},
        "earL": {"rotation": K((0, 0, 0, 0), (0.5, 0, -50, 0), (1.0, 0, -10, 0), (1.3, 0, 0, 0))}})
    # special: the flood — trunk raised and thrust forward, pumping as the water pours, ears spread wide
    pump = [(round(0.4 + i * 0.1, 2), [-80 + (6 if i % 2 else -6), 0, 0]) for i in range(9)]
    A["special"] = clip(1.6, {
        "jaw": {"rotation": [(0, [0, 0, 0]), (0.35, [-80, 0, 0])] + pump + [(1.6, [0, 0, 0])]},
        "trunk2": {"rotation": K((0, 0, 0, 0), (0.35, -20, 0, 0), (1.3, -20, 0, 0), (1.6, 0, 0, 0))},
        "trunk3": {"rotation": K((0, 0, 0, 0), (0.35, 10, 0, 0), (1.3, 10, 0, 0), (1.6, 0, 0, 0))},
        "head": {"rotation": K((0, 0, 0, 0), (0.35, -14, 0, 0), (1.3, -14, 0, 0), (1.6, 0, 0, 0))},
        "earR": {"rotation": K((0, 0, 0, 0), (0.35, 0, 55, 0), (1.3, 0, 55, 0), (1.6, 0, 0, 0))},
        "earL": {"rotation": K((0, 0, 0, 0), (0.35, 0, -55, 0), (1.3, 0, -55, 0), (1.6, 0, 0, 0))},
        "body": {"rotation": K((0, 0, 0, 0), (0.35, -5, 0, 0), (1.3, -5, 0, 0), (1.6, 0, 0, 0))}})
    # v2: "flood" — it trumpets with its trunk raised high, then levels the trunk at the enemy and the water pours out
    # of it (the jet is an effect entity at the tip: main.js ELE_TIP), the trunk pumping, ears spread wide
    A2 = {}
    pump = [(round(0.5 + i * 0.1, 2), [-54 + (4 if i % 2 else -4), 0, 0]) for i in range(13)]
    A2["flood"] = clip(2.1, {
        "jaw": {"rotation": [(0, [0, 0, 0]), (0.25, [-112, 0, 0]), (0.36, [-110, 0, 0]), (0.46, [-54, 0, 0])] + pump + [(2.1, [0, 0, 0])]},
        "trunk2": {"rotation": K((0, 0, 0, 0), (0.25, -30, 0, 0), (0.46, -10, 0, 0), (1.75, -10, 0, 0), (2.1, 0, 0, 0))},
        "trunk3": {"rotation": K((0, 0, 0, 0), (0.25, -30, 0, 0), (0.46, -6, 0, 0), (1.75, -6, 0, 0), (2.1, 0, 0, 0))},
        "head": {"rotation": K((0, 0, 0, 0), (0.25, -18, 0, 0), (0.46, -6, 0, 0), (1.75, -6, 0, 0), (2.1, 0, 0, 0))},
        "neck": {"rotation": K((0, 0, 0, 0), (0.25, -6, 0, 0), (0.46, 0, 0, 0), (2.1, 0, 0, 0))},
        "earR": {"rotation": K((0, 0, 0, 0), (0.3, 0, 60, 0), (1.75, 0, 55, 0), (2.1, 0, 0, 0))},
        "earL": {"rotation": K((0, 0, 0, 0), (0.3, 0, -60, 0), (1.75, 0, -55, 0), (2.1, 0, 0, 0))},
        "body": {"rotation": K((0, 0, 0, 0), (0.25, -6, 0, 0), (0.46, 2, 0, 0), (1.75, 2, 0, 0), (2.1, 0, 0, 0)),
                 "position": K((0, 0, 0, 0), (0.46, 0, 0, p(1.0)), (1.75, 0, 0, p(1.4)), (2.1, 0, 0, 0))}})
    V2["max_elephant"] = A2
    return A


# ------------------------------------------------------------------ Round Deer
def round_deer():
    """Round Deer (manga): a plump white deer on slender legs with spiral eyes, huge white antlers branching like open
    hands, a necklace of big white beads and a round disc with a spiral on each side. (The `halo` bone is kept, empty,
    for its animations.) Faces -z."""
    m = M.Model()
    m.bones = quad_rig(3.4, -6.5, 6.5, 16, 8, neck=[0, 21, -7], head=[0, 28, -10], jaw=[0, 27.2, -13], tail=[0, 21, 9],
                       extra={"halo": ([0, 34, -8.5], "head"), "earR": ([2.6, 31, -10.5], "head"), "earL": ([-2.6, 31, -10.5], "head")})
    W_, W2, GOLD, ANT, HOOF = (240, 240, 242), (218, 218, 224), (30, 30, 36), (244, 244, 246), (40, 40, 46)

    def spiral(cu, cv, rad, col):
        """A spiral mark centred on (cu, cv) (manga: on its side discs and in its eyes)."""
        def f(u, v):
            dx, dy = u - cu, v - cv
            r = math.hypot(dx, dy)
            if r > rad:
                return None
            t = (math.atan2(dy, dx) / (2 * math.pi)) % 1
            return col if abs(((r / rad) * 3.0 - t) % 1 - 0.5) > 0.32 else None
        return f
    sp_flank = spiral(0.5, 0.5, 0.48, GOLD)

    def flank(face, u, v):
        if face in ("east", "west") and v > 0.78:
            return W2
        if face == "up" and abs(u - 0.5) < 0.025 and 0.1 < v < 0.9:
            return GOLD
        return None
    bx(m, "body", [0, 19.0, 0.0], [10.4, 10.6, 17.6], P(W_, decal(("east", "west", "up"), flank)), hires=2)
    for sx in (1, -1):   # (manga) the great round discs at its sides, each with a spiral
        bx(m, "body", [sx * 5.6, 19.0, 0.6], [0.8, 8.4, 8.4], P(W_, decal(("east", "west"), lambda f, u, v: sp_flank(u, v) or (W2 if math.hypot(u - 0.5, v - 0.5) > 0.47 else None))), hires=3)
    bx(m, "body", [0, 13.6, 0.0], [8.6, 1.4, 13.0], P(W2))
    bx(m, "body", [0, 24.4, -4.6], [8.0, 1.0, 7.0], P(W_))
    bxp(m, "neck", [0, 24.6, -8.6], [5.0, 9.4, 5.2], P(W_, decal(("north",), lambda f, u, v: W2 if v > 0.4 and abs(u - 0.5) < 0.3 else None)), [-22, 0, 0], [0, 21, -7])
    # (manga) a necklace of big white beads hanging round the base of the neck
    for i in range(9):
        a_ = math.pi * (0.1 + 0.8 * i / 8)
        bx(m, "neck", [math.cos(a_) * 4.2, 20.6 - math.sin(a_) * 1.6, -7.6 - math.sin(a_) * 3.4], [1.9, 1.9, 1.9],
           P((252, 252, 250), decal(SIDES_ALL, lambda f, u, v: W2 if u > 0.75 or v > 0.75 else None)))
    sp_eye = spiral(0.35, 0.42, 0.15, (30, 24, 26))

    def face_p(face, u, v):
        if face in ("east", "west"):
            uu = u if face == "west" else 1 - u
            d = math.hypot(uu - 0.35, (v - 0.42) * 1.2)
            if d < 0.15:
                return sp_eye(uu, v) or (210, 210, 216)                 # the spiral eye (manga)
        if face == "north":
            if abs(u - 0.5) + abs(v - 0.22) < 0.12:
                return GOLD                                          # a small dark diamond on the brow
        return None
    bx(m, "head", [0, 29.8, -11.6], [5.6, 5.2, 6.4], P(W_, decal(("north", "east", "west"), face_p)), hires=3)
    bx(m, "head", [0, 28.6, -15.8], [3.6, 3.2, 3.2], P(W_, decal(("north", "up"), lambda f, u, v: GOLD if f == "up" and abs(u - 0.5) < 0.12 else None)), hires=2)
    bx(m, "head", [0, 29.6, -17.5], [2.0, 1.2, 0.5], P((40, 34, 36)))
    bx(m, "jaw", [0, 26.9, -15.4], [3.0, 1.0, 3.2], P(W2))
    ant = P(ANT, decal(SIDES_ALL, lambda f, u, v: W2 if (v * 4) % 1 < 0.1 else None))
    for sx, ear in ((1, "earR"), (-1, "earL")):
        bxp(m, ear, [sx * 4.2, 31.6, -10.6], [3.6, 1.8, 0.8], P(W_, decal(("north",), lambda f, u, v: (236, 180, 176) if 0.2 < u < 0.8 and 0.25 < v < 0.75 else None)),
            [0, 0, sx * 20], [sx * 2.6, 31, -10.5])
        # (manga) huge white antlers branching like open hands: a main beam up and out, tines off it
        S.obox(m, "head", [sx * 3.0, 35.4, -9.6], [1.4, 6.4, 1.4], ant, [sx * 0.5, 1, 0.1])
        S.obox(m, "head", [sx * 7.4, 40.4, -9.2], [1.3, 8.4, 1.3], ant, [sx * 0.9, 1, 0.15])
        S.obox(m, "head", [sx * 12.6, 45.0, -8.8], [1.1, 6.4, 1.1], ant, [sx * 1, 0.6, 0.1])
        for (bx_, by_, dx_, dy_, L) in ((4.6, 39.0, 0.05, 1, 5.6), (8.4, 45.0, 0.2, 1, 6.4), (12.0, 48.6, 0.4, 1, 5.0),
                                        (15.6, 47.4, 1, 0.9, 4.4), (10.6, 41.6, 1, 0.2, 3.6)):
            S.obox(m, "head", [sx * bx_, by_, -8.9], [0.9, L, 0.9], ant, [sx * dx_, dy_, 0])
    hoof = P(HOOF)
    quad_legs(m, 3.4, -6.5, 6.5, 16, 8, 3.2, 1.8, P(W_), P(W_, decal(("north",), lambda f, u, v: GOLD if abs(v - 0.15) < 0.06 else None)), hoof, [2.2, 1.6, 2.6], hind_up_w=3.8)
    bx(m, "tail", [0, 20.0, 9.6], [2.4, 3.2, 1.6], P(W_), rot=[20, 0, 0])
    pool_parts(m)
    return m


def deer_anims(k):
    p = lambda v: round(v * k, 3)  # noqa: E731
    A = {}
    A["idle"] = clip(None, {
        "neck": {"rotation": [wave(3.2, 3), 0, 0]}, "head": {"rotation": [wave(3.2, 3, 60), wave(5.0, 10), 0]},
        "earR": {"rotation": [0, 0, wave(1.9, 8)]}, "earL": {"rotation": [0, 0, wave(2.3, -8)]},
        "halo": {"rotation": [0, 0, f"{LT} * 12.0"]},
        "body": {"position": [0, wave(3.2, p(0.2)), 0]}, "tail": {"rotation": [wave(1.2, 10), 0, 0]}}, loop=True)
    W = 0.6
    walk = gait(W, k, fa=26, ha=24, fold=40, bob=0.6, head=3.0, tail=(10, 8))
    walk["halo"] = {"rotation": [0, 0, f"{LT} * 30.0"]}
    A["walk"] = clip(W, walk, loop=True)
    A["atk1"] = clip(0.8, {   # a headbutt with the antler wheel
        "neck": {"rotation": K((0, 0, 0, 0), (0.3, -24, 0, 0), (0.5, 30, 0, 0), (0.8, 0, 0, 0))},
        "head": {"rotation": K((0, 0, 0, 0), (0.3, -10, 0, 0), (0.5, 26, 0, 0), (0.8, 0, 0, 0))},
        "body": {"position": K((0, 0, 0, 0), (0.3, 0, 0, p(2)), (0.5, 0, 0, p(-4)), (0.8, 0, 0, 0))},
        "rightArm": {"rotation": K((0, 0, 0, 0), (0.5, -18, 0, 0), (0.8, 0, 0, 0))}})
    A["atk2"] = clip(1.0, {   # it rears and strikes down with both forehooves
        "body": {"rotation": K((0, 0, 0, 0), (0.4, -38, 0, 0), (0.7, 6, 0, 0), (1.0, 0, 0, 0)),
                 "position": K((0, 0, 0, 0), (0.4, 0, p(2), p(3)), (0.7, 0, 0, p(-3)), (1.0, 0, 0, 0))},
        "rightLeg": {"rotation": K((0, 0, 0, 0), (0.4, 38, 0, 0), (0.7, 0, 0, 0), (1.0, 0, 0, 0))},
        "leftLeg": {"rotation": K((0, 0, 0, 0), (0.4, 38, 0, 0), (0.7, 0, 0, 0), (1.0, 0, 0, 0))},
        "rightArm": {"rotation": K((0, 0, 0, 0), (0.4, -40, 0, 0), (0.7, -10, 0, 0), (1.0, 0, 0, 0))},
        "leftArm": {"rotation": K((0, 0, 0, 0), (0.4, -20, 0, 0), (0.7, -20, 0, 0), (1.0, 0, 0, 0))},
        "rightFore": {"rotation": K((0, 0, 0, 0), (0.4, 70, 0, 0), (0.7, 0, 0, 0))},
        "leftFore": {"rotation": K((0, 0, 0, 0), (0.4, 90, 0, 0), (0.7, 10, 0, 0), (1.0, 0, 0, 0))},
        "neck": {"rotation": K((0, 0, 0, 0), (0.4, 20, 0, 0), (0.7, 10, 0, 0), (1.0, 0, 0, 0))}})
    # special: healing — head raised, the halo turning fast and swelling with light
    A["special"] = clip(1.8, {
        "halo": {"rotation": K((0, 0, 0, 0), (1.8, 0, 0, 540)),
                 "scale": K((0, 1, 1, 1), (0.4, 1.25, 1.25, 1.25), (0.7, 1.12, 1.12, 1.12), (1.0, 1.25, 1.25, 1.25), (1.3, 1.12, 1.12, 1.12), (1.8, 1, 1, 1))},
        "neck": {"rotation": K((0, 0, 0, 0), (0.4, -18, 0, 0), (1.4, -18, 0, 0), (1.8, 0, 0, 0))},
        "head": {"rotation": K((0, 0, 0, 0), (0.4, -16, 0, 0), (1.4, -16, 0, 0), (1.8, 0, 0, 0))},
        "earR": {"rotation": K((0, 0, 0, 0), (0.4, 0, 0, 20), (1.4, 0, 0, 20), (1.8, 0, 0, 0))},
        "earL": {"rotation": K((0, 0, 0, 0), (0.4, 0, 0, -20), (1.4, 0, 0, -20), (1.8, 0, 0, 0))}})
    return A


# ------------------------------------------------------------------ Piercing Ox
def piercing_ox():
    """Piercing Ox (manga): a heavy black bull, a great hump over its shoulders, curved white horns, a white band
    across its brow and eyes with its symbols on it, big white teeth and a thin tufted tail. Faces -z."""
    m = M.Model()
    m.bones = quad_rig(4.4, -7.5, 8.0, 15, 7, neck=[0, 20, -9], head=[0, 21, -12], jaw=[0, 16.5, -15], tail=[0, 22, 12])
    BK, BK2, MARK, HORN, RED, RING = (34, 34, 40), (52, 52, 60), (236, 236, 240), (240, 238, 230), (232, 232, 238), None

    def hide(face, u, v):
        if face == "up" and abs(u - 0.5) < 0.04:
            return MARK
        if face in ("east", "west"):
            uu = u if face == "west" else 1 - u
            if abs(v - (0.3 + 0.35 * uu)) < 0.03 and uu < 0.45:
                return MARK                                          # a slash over the shoulder
            if (uu * 14 + v * 3) % 1 < 0.06 and v > 0.3:
                return BK2
        return None
    bx(m, "body", [0, 19.0, -3.4], [12.6, 13.4, 13.2], P(BK, decal(("up", "east", "west"), hide)), hires=2)    # chest and shoulders
    bx(m, "body", [0, 18.8, 7.0], [10.6, 10.6, 9.2], P(BK, decal(("up", "east", "west"), hide)))              # hindquarters
    bx(m, "body", [0, 26.6, -4.8], [9.4, 2.6, 9.0], P(BK, decal(("up",), hide)))                              # the hump
    bx(m, "body", [0, 13.0, -6.0], [6.6, 2.0, 5.0], P(BK2))                                                    # dewlap
    bx(m, "neck", [0, 21.0, -10.6], [8.4, 8.8, 4.6], P(BK))

    def face_p(face, u, v):   # (manga) a white band across the brow and eyes, its symbols drawn on it in black
        if face == "north":
            if 0.22 < v < 0.52:
                x = u - 0.5
                if abs(x) < 0.05 and 0.27 < v < 0.47:
                    return INK                                      # the mark in the middle: a bar with a dot either side
                if abs(abs(x) - 0.14) < 0.03 and abs(v - 0.37) < 0.03:
                    return INK
                for ex in (0.12, 0.88):
                    if abs(u - ex) < 0.07 and abs(v - 0.38) < 0.05:
                        return (200, 30, 36) if abs(u - ex) < 0.03 else INK   # small fierce eyes in the band
                return MARK
        if face in ("east", "west"):
            uu = u if face == "west" else 1 - u
            if 0.22 < v < 0.52 and uu < 0.5:
                return MARK
        return None
    bx(m, "head", [0, 20.6, -15.0], [7.6, 8.2, 6.4], P(BK, decal(("north", "east", "west"), face_p)), hires=3)
    bx(m, "head", [0, 17.2, -18.8], [6.4, 4.2, 2.6], P(BK2, decal(("north",), lambda f, u, v: INK if abs(v - 0.4) < 0.12 and abs(abs(u - 0.5) - 0.22) < 0.07 else None)), hires=2)
    bx(m, "jaw", [0, 15.0, -17.0], [5.4, 1.6, 4.4], P(BK2))
    teeth = P(HORN, decal(("north",), lambda f, u, v: INK if (u * 6) % 1 < 0.12 else None))
    bx(m, "head", [0, 15.6, -20.15], [5.8, 1.2, 0.3], teeth, hires=2)                        # (manga) big white teeth
    bx(m, "jaw", [0, 15.9, -19.2], [4.8, 0.8, 0.3], teeth, hires=2)
    for sx in (1, -1):    # (manga) curved white horns: out from the skull, curving up and inward at the tips
        bx(m, "head", [sx * 5.4, 23.6, -14.6], [4.4, 2.4, 2.6], P(HORN))
        pts = [[sx * 7.2, 23.8, -14.8], [sx * 9.4, 25.4, -15.2], [sx * 10.2, 28.2, -15.8], [sx * 9.2, 30.8, -16.6]]
        for i, (a, b) in enumerate(zip(pts, pts[1:])):
            d = [b[j] - a[j] for j in range(3)]
            w = 2.3 - i * 0.55
            S.obox(m, "head", [(a[j] + b[j]) / 2 for j in range(3)], [w, math.sqrt(sum(x * x for x in d)) + w * 0.6, w],
                   P(M.light(HORN, 0.1 * i)), d)
        bxp(m, "head", [sx * 4.6, 21.0, -13.2], [2.4, 1.2, 1.6], P(BK), [0, 0, sx * 30], [sx * 4.0, 21, -13.2])   # ears
    hoof = P((22, 22, 26), decal(("north",), lambda f, u, v: (60, 60, 66) if abs(u - 0.5) < 0.06 else None))
    quad_legs(m, 4.4, -7.5, 8.0, 15, 7, 4.2, 3.0, P(BK), P(BK, decal(("north",), lambda f, u, v: MARK if abs(v - 0.2) < 0.05 else None)), hoof, [3.6, 1.8, 3.8], hind_up_w=4.8)
    bx(m, "tail", [0, 17.0, 12.8], [0.7, 11.0, 0.7], P(BK2))                 # a thin tail with a tuft (manga)
    bx(m, "tail", [0, 10.8, 12.8], [2.0, 3.0, 2.0], P(BK, fur(BK2)))
    pool_parts(m)
    return m


def ox_anims(k):
    p = lambda v: round(v * k, 3)  # noqa: E731
    A = {}
    A["idle"] = clip(None, {   # snorting, head tossing, pawing the ground
        "head": {"rotation": [wave(2.5, 4), wave(4.0, 5), 0]}, "neck": {"rotation": [wave(2.5, 2, 60), 0, 0]},
        "body": {"position": [0, wave(2.5, p(0.25)), 0], "scale": [wave(1.25, 0.015, 0, 1), 1, 1]},
        "rightArm": {"rotation": [f"math.max(0, math.sin({LT} * 120.0)) * -14", 0, 0]},
        "rightFore": {"rotation": [f"math.max(0, math.sin({LT} * 120.0)) * 24", 0, 0]},
        "tail": {"rotation": [wave(1.4, 8), 0, wave(2.0, 14)]}}, loop=True)
    W = 0.55
    A["walk"] = clip(W, gait(W, k, fa=28, ha=24, fold=40, bob=0.6, head=3.0, tail=(10, 10)), loop=True)
    A["atk1"] = clip(0.8, {   # a hooking headbutt with the horns
        "neck": {"rotation": K((0, 0, 0, 0), (0.25, 18, -10, 0), (0.45, -16, 14, 0), (0.8, 0, 0, 0))},
        "head": {"rotation": K((0, 0, 0, 0), (0.25, 20, -10, -8), (0.45, -28, 18, 10), (0.8, 0, 0, 0))},
        "body": {"position": K((0, 0, 0, 0), (0.25, 0, p(-0.6), p(1)), (0.45, 0, p(0.4), p(-4)), (0.8, 0, 0, 0)),
                 "rotation": K((0, 0, 0, 0), (0.25, 5, 0, 0), (0.45, -6, 0, 0), (0.8, 0, 0, 0))}})
    # atk2: the charge — head down, horns levelled, a hard gallop (legs in a fast pair-wise beat)
    G = 0.3
    gal = lambda amp, ph: f"math.sin(({LT} * {round(360 / G, 1)}) + {ph}) * {amp}"  # noqa: E731
    A["atk2"] = clip(1.2, {
        "neck": {"rotation": K((0, 0, 0, 0), (0.2, 26, 0, 0), (1.0, 26, 0, 0), (1.2, 0, 0, 0))},
        "head": {"rotation": K((0, 0, 0, 0), (0.2, 22, 0, 0), (1.0, 22, 0, 0), (1.2, 0, 0, 0))},
        "body": {"rotation": [f"6 + {gal(4, 0)}", 0, 0], "position": [0, f"math.abs({gal(1, 0)}) * {p(1.2)}", 0]},
        "rightArm": {"rotation": [gal(-40, 0), 0, 0]}, "leftArm": {"rotation": [gal(-40, 40), 0, 0]},
        "rightLeg": {"rotation": [gal(34, 180), 0, 0]}, "leftLeg": {"rotation": [gal(34, 220), 0, 0]},
        "rightFore": {"rotation": [f"math.max(0, {gal(50, 270)})", 0, 0]}, "leftFore": {"rotation": [f"math.max(0, {gal(50, 310)})", 0, 0]},
        "tail": {"rotation": [-50, 0, 0]}})
    # v2: "glare" — it stops dead and stares the enemy down: head lowered, horns levelled at it, a forehoof scraping
    # the ground again and again, tail lashing, snorting (held until the charge)
    Sc = 0.5
    V2["piercing_ox"] = {"glare": clip(None, {
        "neck": {"rotation": [f"20 + {wave(1.0, 2)}", 0, 0]},
        "head": {"rotation": [f"18 + math.max(0, math.sin({LT} * 720.0 - 60)) * 4", 0, 0]},
        "body": {"rotation": [5, 0, 0], "position": [0, p(-0.5), p(1.0)]},
        "rightArm": {"rotation": [f"-6 + math.sin({LT} * {round(360 / Sc, 1)}) * 26", 0, 0]},
        "rightFore": {"rotation": [f"math.max(0, math.sin({LT} * {round(360 / Sc, 1)} + 90)) * 40", 0, 0]},
        "leftArm": {"rotation": [-8, 0, 0]}, "rightLeg": {"rotation": [10, 0, 0]}, "leftLeg": {"rotation": [10, 0, 0]},
        "rightShin": {"rotation": [-6, 0, 0]}, "leftShin": {"rotation": [-6, 0, 0]},
        "tail": {"rotation": [-20, wave(0.6, 26), 0]}}, loop=True)}
    return A


# ------------------------------------------------------------------ Tiger Funeral
def tiger_funeral():
    """Tiger Funeral: a big white tiger with bold black stripes over its back, flanks, legs, tail and face, ice-blue
    eyes, a white ruff of cheek fur, black-lined ears and long fangs. Faces -z."""
    m = M.Model()
    m.bones = quad_rig(3.6, -7.0, 8.0, 13.5, 6.5, neck=[0, 16, -8], head=[0, 17.5, -11], jaw=[0, 15.6, -14.5], tail=[0, 16, 11],
                       extra={"tail2": ([0, 16.8, 17.6], "tail")})
    W_, W2, ST, EYE = (240, 240, 244), (218, 218, 226), (24, 24, 30), (226, 226, 234)

    def stripes(seed, faces=("east", "west", "up")):
        def f(face, u, v):
            if face == "up":       # stripes crossing the back
                t = (v * 5 + seed) % 1
                return ST if abs(t - 0.5) < 0.09 + 0.04 * math.sin(u * 7) and abs(u - 0.5) < 0.45 else None
            if face in ("east", "west"):   # tapering stripes down the flanks
                t = (u * 5 + seed + v * 0.4) % 1
                return ST if abs(t - 0.5) < 0.1 * (1 - v) + 0.02 and v < 0.85 else None
            if face in ("north", "south"):
                t = (v * 4 + seed) % 1
                return ST if abs(t - 0.5) < 0.08 and abs(u - 0.5) > 0.15 else None
            return None
        return decal(faces, f)
    bx(m, "body", [0, 15.0, 1.6], [9.0, 8.6, 18.6], P(W_, stripes(0.1)), hires=2)
    bx(m, "body", [0, 14.6, -6.2], [9.8, 9.6, 6.8], P(W_, stripes(0.4)), hires=2)       # deep chest
    bx(m, "body", [0, 10.4, -2.0], [7.6, 1.4, 14.0], P(W2))                               # pale belly
    bxp(m, "neck", [0, 17.6, -9.4], [7.4, 6.8, 4.8], P(W_, stripes(0.2, ("up",))), [-16, 0, 0], [0, 16, -8])

    def face_p(face, u, v):
        if face == "north":
            for ex in (0.24, 0.76):
                dx, dy = u - ex, v - 0.5
                sl = dy + (dx if ex < 0.5 else -dx) * 0.4
                if abs(dx) < 0.11 and abs(sl) < 0.06:
                    return INK if abs(dx) < 0.03 else EYE
                if abs(dx) < 0.14 and 0.06 < sl < 0.1:
                    return ST                                         # dark liner under the eye
            for k_ in range(3):   # stripes on the brow, the 'king' mark
                if abs(v - (0.1 + k_ * 0.1)) < 0.03 and abs(u - 0.5) < 0.22 - k_ * 0.05:
                    return ST
            for sx_ in (0.08, 0.92):
                if abs(u - sx_) < 0.05 and v < 0.4:
                    return ST
        if face in ("east", "west"):
            uu = u if face == "west" else 1 - u
            for k_ in range(3):
                if abs(v - (0.35 + k_ * 0.16) + uu * 0.2) < 0.04 and uu > 0.3:
                    return ST
        if face == "up":
            if abs((u * 4) % 1 - 0.5) < 0.1 and v < 0.7 and abs(u - 0.5) < 0.4:
                return ST
        return None
    bx(m, "head", [0, 18.6, -14.0], [8.2, 7.0, 6.6], P(W_, decal(("north", "east", "west", "up"), face_p)), hires=3)
    bx(m, "head", [0, 16.6, -18.4], [4.8, 3.4, 2.6], P(W_, decal(("north", "up"), lambda f, u, v: (ST if (f == "up" and abs(u - 0.5) < 0.08) else
                                                                                                         (224, 140, 150) if (f == "north" and v < 0.3 and abs(u - 0.5) < 0.18) else
                                                                                                         ST if (f == "north" and abs(u - 0.5) < 0.03 and v < 0.75) else None))), hires=3)
    for sx in (1, -1):
        bxp(m, "head", [sx * 4.6, 16.6, -14.4], [1.8, 4.2, 4.4], P(W2, decal(SIDES_ALL, lambda f, u, v: ST if (v * 3) % 1 < 0.18 else None)), [0, 0, sx * -24], [sx * 4.0, 17.6, -14.4])
        bxp(m, "head", [sx * 2.8, 22.8, -13.2], [2.4, 2.2, 1.0], P(W_, decal(("north", "south"), lambda f, u, v: ST if (u < 0.2 or u > 0.8 or v < 0.2) else None)),
            [0, 0, sx * -14], [sx * 2.8, 22, -13.2])
        bx(m, "jaw", [sx * 1.4, 15.2, -18.9], [0.6, 1.8, 0.6], P((252, 250, 244)))        # long fangs
    bx(m, "jaw", [0, 14.6, -16.6], [4.2, 1.4, 4.4], P(W2))
    bx(m, "jaw", [0, 15.35, -16.6], [3.4, 0.25, 4.0], P((180, 60, 72)))
    legst = P(W_, decal(("east", "west", "north", "south"), lambda f, u, v: ST if abs((v * 3) % 1 - 0.5) < 0.1 and (u < 0.6 if f != "north" else True) else None))
    quad_legs(m, 3.6, -7.0, 8.0, 13.5, 6.5, 3.6, 2.8, legst, legst, P(W_), [3.6, 1.6, 4.0], hind_up_w=4.4, claws=P((40, 40, 46)))
    tp = P(W_, decal(SIDES_ALL, lambda f, u, v: ST if (v * 3) % 1 < 0.3 else None))
    S.obox(m, "tail", [0, 16.4, 14.4], [2.0, 7.4, 2.0], tp, [0, 0.12, 1])
    S.obox(m, "tail2", [0, 18.0, 20.6], [1.8, 7.0, 1.8], tp, [0, 0.5, 1])
    bx(m, "tail2", [0, 19.6, 23.6], [2.0, 2.0, 2.0], P(ST))
    pool_parts(m)
    return m


def tiger_anims(k):
    p = lambda v: round(v * k, 3)  # noqa: E731
    A = {}
    A["idle"] = clip(None, {
        "head": {"rotation": [wave(3.0, 3), wave(4.6, 10), 0]}, "neck": {"rotation": [wave(3.0, 2, 60), 0, 0]},
        "body": {"position": [0, wave(2.4, p(0.25)), 0]},
        "jaw": {"rotation": [wave(2.4, 2, 0, 2), 0, 0]},
        "tail": {"rotation": [wave(2.0, 6, 0, -6), wave(2.8, 14), 0]}, "tail2": {"rotation": [wave(2.0, 14, 60), wave(2.8, 14, 60), 0]}}, loop=True)
    W = 0.6
    walk = gait(W, k, fa=28, ha=24, fold=40, bob=0.45, head=2.0, tail=(-6, 10))
    walk["tail2"] = {"rotation": [wave(W, 8, 90), wave(W, 12, 60), 0]}
    walk["body"]["rotation"] = [0, wave(W, 3), wave(W, 2)]
    A["walk"] = clip(W, walk, loop=True)
    A["atk1"] = clip(0.75, {   # a claw swipe: it rises on its haunches, right paw raking down and across, a snarl
        "body": {"rotation": K((0, 0, 0, 0), (0.25, -18, 0, 0), (0.45, 4, -8, 0), (0.75, 0, 0, 0)),
                 "position": K((0, 0, 0, 0), (0.25, 0, p(1), p(1.5)), (0.45, 0, 0, p(-2.5)), (0.75, 0, 0, 0))},
        "rightArm": {"rotation": K((0, 0, 0, 0), (0.25, -120, 0, 20), (0.45, -10, 0, -30), (0.75, 0, 0, 0))},
        "rightFore": {"rotation": K((0, 0, 0, 0), (0.25, -20, 0, 0), (0.45, 20, 0, 0), (0.75, 0, 0, 0))},
        "leftArm": {"rotation": K((0, 0, 0, 0), (0.25, -30, 0, 0), (0.45, 0, 0, 0), (0.75, 0, 0, 0))},
        "rightLeg": {"rotation": K((0, 0, 0, 0), (0.25, 16, 0, 0), (0.75, 0, 0, 0))}, "leftLeg": {"rotation": K((0, 0, 0, 0), (0.25, 16, 0, 0), (0.75, 0, 0, 0))},
        "head": {"rotation": K((0, 0, 0, 0), (0.25, 12, 0, 0), (0.45, 8, 10, 0), (0.75, 0, 0, 0))},
        "jaw": {"rotation": K((0, 2, 0, 0), (0.2, 34, 0, 0), (0.5, 30, 0, 0), (0.75, 2, 0, 0))}})
    A["atk2"] = clip(1.1, {   # the pounce: low crouch, a long spring with both forepaws out, landing on the prey and biting
        "body": {"position": K((0, 0, 0, 0), (0.3, 0, p(-3), p(2)), (0.6, 0, p(9), p(-12)), (0.82, 0, p(0), p(-20)), (0.92, 0, p(-1.5), p(-20)), (1.1, 0, 0, p(-19))),
                 "rotation": K((0, 0, 0, 0), (0.3, 6, 0, 0), (0.55, -20, 0, 0), (0.82, 10, 0, 0), (1.1, 2, 0, 0))},
        "rightArm": {"rotation": K((0, 0, 0, 0), (0.3, 24, 0, 0), (0.55, -80, 0, -8), (0.82, -30, 0, 0), (1.1, -10, 0, 0))},
        "leftArm": {"rotation": K((0, 0, 0, 0), (0.3, 24, 0, 0), (0.55, -80, 0, 8), (0.82, -30, 0, 0), (1.1, -10, 0, 0))},
        "rightFore": {"rotation": K((0, 0, 0, 0), (0.3, -34, 0, 0), (0.55, -10, 0, 0), (1.1, 0, 0, 0))},
        "leftFore": {"rotation": K((0, 0, 0, 0), (0.3, -34, 0, 0), (0.55, -10, 0, 0), (1.1, 0, 0, 0))},
        "rightLeg": {"rotation": K((0, 0, 0, 0), (0.3, -34, 0, 0), (0.55, 50, 0, 0), (0.82, -10, 0, 0), (1.1, 0, 0, 0))},
        "leftLeg": {"rotation": K((0, 0, 0, 0), (0.3, -34, 0, 0), (0.55, 50, 0, 0), (0.82, -10, 0, 0), (1.1, 0, 0, 0))},
        "rightShin": {"rotation": K((0, 0, 0, 0), (0.3, 40, 0, 0), (0.55, -10, 0, 0), (1.1, 0, 0, 0))},
        "leftShin": {"rotation": K((0, 0, 0, 0), (0.3, 40, 0, 0), (0.55, -10, 0, 0), (1.1, 0, 0, 0))},
        "jaw": {"rotation": K((0, 2, 0, 0), (0.55, 40, 0, 0), (0.85, 44, 0, 0), (0.92, 0, 0, 0), (1.1, 4, 0, 0))},
        "neck": {"rotation": K((0, 0, 0, 0), (0.55, -14, 0, 0), (0.9, 18, 0, 0), (1.1, 6, 0, 0))},
        "tail": {"rotation": K((0, 0, 0, 0), (0.55, -30, 0, 0), (1.1, 0, 0, 0))}})
    A["special"] = clip(1.2, {   # a roar
        "body": {"rotation": K((0, 0, 0, 0), (0.3, -8, 0, 0), (0.9, -8, 0, 0), (1.2, 0, 0, 0))},
        "neck": {"rotation": K((0, 0, 0, 0), (0.3, -20, 0, 0), (0.9, -20, 0, 0), (1.2, 0, 0, 0))},
        "head": {"rotation": K((0, 0, 0, 0), (0.3, -14, 0, 0), (0.6, -16, 6, 0), (0.9, -14, -6, 0), (1.2, 0, 0, 0))},
        "jaw": {"rotation": K((0, 2, 0, 0), (0.3, 45, 0, 0), (0.9, 42, 0, 0), (1.2, 2, 0, 0))},
        "tail": {"rotation": K((0, 0, 0, 0), (0.3, -30, 0, 0), (1.2, 0, 0, 0))}})
    return A


# ------------------------------------------------------------------ Rabbit Escape
RABBIT_BONES = {"root": [0, 0, 0], "pool": [0, 0, 0], "body": [0, 4, 0.5], "head": [0, 6.6, -2.2], "earR": [1.0, 9.0, -2.6],
                "earL": [-1.0, 9.0, -2.6], "rightArm": [1.4, 3.4, -2.2], "leftArm": [-1.4, 3.4, -2.2], "rightLeg": [1.9, 4.0, 2.0],
                "leftLeg": [-1.9, 4.0, 2.0], "tail": [0, 5, 3.6]}
RABBIT_PARENTS = {"body": "root", "head": "body", "earR": "head", "earL": "head", "rightArm": "body", "leftArm": "body",
                  "rightLeg": "body", "leftLeg": "body", "tail": "body"}


def rabbit():
    """Rabbit Escape: one of the swarm — a round white rabbit, long ears pink inside, big dark eyes with a shine, a
    pink nose, big hind feet and a cotton tail. Faces -z."""
    m = M.Model()
    m.bones = bones(RABBIT_BONES, RABBIT_PARENTS)
    W_, W2, PINK = (246, 246, 250), (224, 224, 234), (240, 160, 180)
    bx(m, "body", [0, 4.4, 0.8], [5.0, 4.8, 6.6], P(W_, fur(W2, every=5)), hires=2)
    bx(m, "body", [0, 3.8, -1.8], [4.2, 3.8, 2.0], P(W_, decal(("north",), lambda f, u, v: (150, 150, 166) if (abs(math.hypot(u - 0.5, v - 0.5) - 0.24) < 0.06 or math.hypot(u - 0.5, v - 0.5) < 0.07) else None)), hires=3)   # chest, its shikigami mark

    def face_p(face, u, v):
        if face == "north":
            if abs(u - 0.5) < 0.1 and 0.6 < v < 0.72:
                return PINK
            if abs(u - 0.5) < 0.03 and 0.72 <= v < 0.86:
                return (200, 140, 150)
            for ex in (0.2, 0.8):
                if math.hypot(u - ex, v - 0.42) < 0.12:
                    return (255, 255, 255) if math.hypot(u - ex + 0.04, v - 0.37) < 0.04 else (196, 30, 40)   # red eyes (anime)
        if face in ("east", "west"):
            uu = u if face == "west" else 1 - u
            if math.hypot(uu - 0.25, v - 0.42) < 0.14:
                return (255, 255, 255) if math.hypot(uu - 0.2, v - 0.36) < 0.05 else (196, 30, 40)
        return None
    bx(m, "head", [0, 7.4, -3.0], [4.2, 3.8, 3.8], P(W_, decal(("north", "east", "west"), face_p)), hires=4)
    for sx, ear in ((1, "earR"), (-1, "earL")):
        bxp(m, ear, [sx * 1.0, 11.4, -2.6], [1.6, 5.0, 0.8], P(W_, decal(("north",), lambda f, u, v: PINK if 0.25 < u < 0.75 and 0.15 < v < 0.9 else None)),
            [-8, 0, sx * -10], [sx * 1.0, 9.0, -2.6], hires=3)
        arm, leg = ("rightArm", "rightLeg") if sx > 0 else ("leftArm", "leftLeg")
        bx(m, arm, [sx * 1.4, 1.6, -2.4], [1.2, 3.2, 1.2], P(W_))
        bx(m, leg, [sx * 1.9, 2.8, 2.2], [1.8, 3.4, 3.6], P(W_))
        bx(m, leg, [sx * 1.9, 0.5, 0.8], [1.6, 1.0, 4.0], P(W2))
    bx(m, "tail", [0, 5.2, 4.4], [2.2, 2.2, 1.6], P((255, 255, 255)))
    pool_parts(m)
    return m


def rabbit_anims(k):
    p = lambda v: round(v * k, 3)  # noqa: E731
    A = {}
    A["idle"] = clip(None, {   # the nose twitching (the head bobbing quickly), ears turning
        "head": {"rotation": [f"math.max(0, math.sin({LT} * 900.0)) * 3", wave(3.5, 10), 0]},
        "earR": {"rotation": [wave(2.1, 6), 0, wave(3.1, 8)]}, "earL": {"rotation": [wave(2.5, 6), 0, wave(2.7, -8)]},
        "body": {"scale": [1, wave(1.0, 0.03, 0, 1), 1]}, "tail": {"rotation": [0, wave(0.4, 10), 0]}}, loop=True)
    H = 0.45
    A["walk"] = clip(H, {   # hopping
        "body": {"position": K((0, 0, 0, 0), (0.12, 0, p(2.4), p(-0.5)), (0.25, 0, p(1.6), 0), (0.36, 0, 0, 0), (H, 0, 0, 0)),
                 "rotation": K((0, 0, 0, 0), (0.08, -12, 0, 0), (0.25, 8, 0, 0), (0.36, 0, 0, 0), (H, 0, 0, 0))},
        "rightLeg": {"rotation": K((0, 0, 0, 0), (0.1, 50, 0, 0), (0.3, -10, 0, 0), (H, 0, 0, 0))},
        "leftLeg": {"rotation": K((0, 0, 0, 0), (0.1, 50, 0, 0), (0.3, -10, 0, 0), (H, 0, 0, 0))},
        "rightArm": {"rotation": K((0, 0, 0, 0), (0.12, 30, 0, 0), (0.3, -40, 0, 0), (H, 0, 0, 0))},
        "leftArm": {"rotation": K((0, 0, 0, 0), (0.12, 30, 0, 0), (0.3, -40, 0, 0), (H, 0, 0, 0))},
        "earR": {"rotation": K((0, 0, 0, 0), (0.12, 30, 0, 0), (0.3, -10, 0, 0), (H, 0, 0, 0))},
        "earL": {"rotation": K((0, 0, 0, 0), (0.12, 30, 0, 0), (0.3, -10, 0, 0), (H, 0, 0, 0))}}, loop=True)
    A["atk1"] = clip(0.5, {   # a nip
        "head": {"rotation": K((0, 0, 0, 0), (0.15, -15, 0, 0), (0.3, 20, 0, 0), (0.5, 0, 0, 0))},
        "body": {"position": K((0, 0, 0, 0), (0.15, 0, 0, p(0.5)), (0.3, 0, 0, p(-1.5)), (0.5, 0, 0, 0))}})
    A["atk2"] = clip(0.8, {   # a leaping double kick of the hind feet
        "body": {"position": K((0, 0, 0, 0), (0.2, 0, p(5), p(-2)), (0.45, 0, p(3), p(-3)), (0.7, 0, 0, 0), (0.8, 0, 0, 0)),
                 "rotation": K((0, 0, 0, 0), (0.2, 40, 0, 0), (0.45, 30, 0, 0), (0.7, 0, 0, 0))},
        "rightLeg": {"rotation": K((0, 0, 0, 0), (0.2, -30, 0, 0), (0.32, 60, 0, 0), (0.7, 0, 0, 0))},
        "leftLeg": {"rotation": K((0, 0, 0, 0), (0.2, -30, 0, 0), (0.32, 60, 0, 0), (0.7, 0, 0, 0))},
        "earR": {"rotation": K((0, 0, 0, 0), (0.2, -30, 0, 0), (0.7, 0, 0, 0))}, "earL": {"rotation": K((0, 0, 0, 0), (0.2, -30, 0, 0), (0.7, 0, 0, 0))}})
    A["special"] = clip(1.0, {   # the swarm scatter: a quick zig-zag of hops
        "body": {"position": K((0, 0, 0, 0), (0.15, p(-2), p(3), p(-1)), (0.3, p(-3), 0, p(-2)), (0.45, p(1), p(3), p(-3)), (0.6, p(3), 0, p(-4)),
                               (0.75, p(1), p(2.5), p(-3)), (1.0, 0, 0, 0)),
                 "rotation": K((0, 0, 0, 0), (0.3, 0, 30, 0), (0.6, 0, -30, 0), (1.0, 0, 0, 0))},
        "rightLeg": {"rotation": K((0, 0, 0, 0), (0.1, 40, 0, 0), (0.25, 0, 0, 0), (0.4, 40, 0, 0), (0.55, 0, 0, 0), (0.7, 40, 0, 0), (1.0, 0, 0, 0))},
        "leftLeg": {"rotation": K((0, 0, 0, 0), (0.1, 40, 0, 0), (0.25, 0, 0, 0), (0.4, 40, 0, 0), (0.55, 0, 0, 0), (0.7, 40, 0, 0), (1.0, 0, 0, 0))}})
    return A


# ------------------------------------------------------------------ the creature specs
def extra_anims(k):
    """The quick moves the companions' brains call for besides the big ones (main.js PET: pose 2 of the dogs, the
    tiger, the ox and the toad, the Round Deer's small heal, the Toad's tongue grab)."""
    p = lambda v: round(v * k, 3)  # noqa: E731
    E = {}
    E["claw"] = clip(0.55, {    # dogs: a raking swipe of a forepaw with a snap of the jaws
        "rightArm": {"rotation": K((0, 0, 0, 0), (0.18, -80, 0, 14), (0.32, -10, 0, -16), (0.55, 0, 0, 0))},
        "rightFore": {"rotation": K((0, 0, 0, 0), (0.18, -20, 0, 0), (0.32, 24, 0, 0), (0.55, 0, 0, 0))},
        "body": {"rotation": K((0, 0, 0, 0), (0.18, -10, 0, 4), (0.32, 4, 0, -3), (0.55, 0, 0, 0)),
                 "position": K((0, 0, 0, 0), (0.18, 0, p(0.6), p(0.6)), (0.32, 0, 0, p(-2)), (0.55, 0, 0, 0))},
        "jaw": {"rotation": K((0, 4, 0, 0), (0.18, 30, 0, 0), (0.34, 4, 0, 0), (0.55, 4, 0, 0))},
        "neck": {"rotation": K((0, 0, 0, 0), (0.18, -8, 0, 0), (0.32, 8, 0, 0), (0.55, 0, 0, 0))}})
    E["bite"] = clip(0.55, {    # tiger: a lunging bite
        "neck": {"rotation": K((0, 0, 0, 0), (0.18, -16, 0, 0), (0.32, 14, 0, 0), (0.55, 0, 0, 0))},
        "head": {"rotation": K((0, 0, 0, 0), (0.18, -10, 0, 0), (0.32, 10, 0, 0), (0.55, 0, 0, 0))},
        "jaw": {"rotation": K((0, 2, 0, 0), (0.18, 40, 0, 0), (0.3, 38, 0, 0), (0.36, 0, 0, 0), (0.55, 2, 0, 0))},
        "body": {"position": K((0, 0, 0, 0), (0.18, 0, 0, p(1)), (0.32, 0, p(-0.4), p(-3)), (0.55, 0, 0, 0))},
        "rightArm": {"rotation": K((0, 0, 0, 0), (0.32, -26, 0, 0), (0.55, 0, 0, 0))}, "leftArm": {"rotation": K((0, 0, 0, 0), (0.32, -20, 0, 0), (0.55, 0, 0, 0))}})
    E["stomp"] = clip(0.7, {    # ox: it rears its forequarters and stamps both forehooves down
        "body": {"rotation": K((0, 0, 0, 0), (0.3, -16, 0, 0), (0.42, 3, 0, 0), (0.7, 0, 0, 0)),
                 "position": K((0, 0, 0, 0), (0.3, 0, p(1.2), 0), (0.42, 0, p(-0.6), 0), (0.7, 0, 0, 0))},
        "rightArm": {"rotation": K((0, 0, 0, 0), (0.3, -40, 0, 0), (0.42, 4, 0, 0), (0.7, 0, 0, 0))},
        "leftArm": {"rotation": K((0, 0, 0, 0), (0.3, -40, 0, 0), (0.42, 4, 0, 0), (0.7, 0, 0, 0))},
        "rightFore": {"rotation": K((0, 0, 0, 0), (0.3, 50, 0, 0), (0.42, 0, 0, 0))}, "leftFore": {"rotation": K((0, 0, 0, 0), (0.3, 50, 0, 0), (0.42, 0, 0, 0))},
        "rightLeg": {"rotation": K((0, 0, 0, 0), (0.3, 14, 0, 0), (0.42, 0, 0, 0))}, "leftLeg": {"rotation": K((0, 0, 0, 0), (0.3, 14, 0, 0), (0.42, 0, 0, 0))},
        "head": {"rotation": K((0, 0, 0, 0), (0.3, -10, 0, 0), (0.42, 14, 0, 0), (0.7, 0, 0, 0))}})
    E["slap"] = clip(0.55, {    # toad: a lurch forward and a slap of its forefeet
        "body": {"rotation": K((0, 0, 0, 0), (0.18, -14, 0, 0), (0.32, 8, 0, 0), (0.55, 0, 0, 0)),
                 "position": K((0, 0, 0, 0), (0.18, 0, p(1.5), p(0.5)), (0.32, 0, 0, p(-2.5)), (0.55, 0, 0, 0))},
        "rightArm": {"rotation": K((0, 0, 0, 0), (0.18, -70, 0, 0), (0.32, 6, 0, 0), (0.55, 0, 0, 0))},
        "leftArm": {"rotation": K((0, 0, 0, 0), (0.18, -70, 0, 0), (0.32, 6, 0, 0), (0.55, 0, 0, 0))},
        "jaw": {"rotation": K((0, 0, 0, 0), (0.18, 16, 0, 0), (0.32, 0, 0, 0))}})
    E["grab"] = clip(0.9, {     # toad: the tongue shoots out, wraps the enemy and hauls it in
        "jaw": {"rotation": K((0, 0, 0, 0), (0.1, 28, 0, 0), (0.7, 26, 0, 0), (0.85, 0, 0, 0))},
        "head": {"rotation": K((0, 0, 0, 0), (0.1, -10, 0, 0), (0.7, -6, 0, 0), (0.9, 0, 0, 0))},
        "tongue": {"scale": K((0, 1, 1, 1), (0.1, 1, 1, 1), (0.25, 1.3, 1.3, 6.5), (0.4, 1.4, 1.4, 6.0), (0.75, 1.2, 1.2, 1.4), (0.85, 1, 1, 1)),
                   "rotation": K((0, 0, 0, 0), (0.1, -26, 0, 0), (0.25, -22, 0, 0), (0.4, -22, 0, -10), (0.75, -6, 0, 0), (0.85, 0, 0, 0))},
        "body": {"rotation": K((0, 0, 0, 0), (0.25, 4, 0, 0), (0.5, -8, 0, 0), (0.9, 0, 0, 0))}})
    E["heal"] = clip(0.7, {     # Round Deer: a small heal - a nod while the halo flares and turns
        "halo": {"rotation": K((0, 0, 0, 0), (0.7, 0, 0, 120)),
                 "scale": K((0, 1, 1, 1), (0.25, 1.18, 1.18, 1.18), (0.7, 1, 1, 1))},
        "neck": {"rotation": K((0, 0, 0, 0), (0.25, -10, 0, 0), (0.7, 0, 0, 0))},
        "head": {"rotation": K((0, 0, 0, 0), (0.25, -8, 0, 0), (0.45, 6, 0, 0), (0.7, 0, 0, 0))}})
    return E


def creatures():
    """Pose numbers follow the companions' brains in main.js (PET moves and the techniques), per shikigami."""
    out = {}
    out["nue"] = spec_for(nue, 1.4, "Nue", nue_anims(1.4), height=30 * 1.4, pool=0.01,   # it flies: its pool is the shadow on the ground (main.js shadowPool)
                          poses={1: "atk1", 2: "special", 3: "atk2"})                     # talons, lightning bolt, dive
    toad_a = dict(toad_anims(1.8), **{k: v for k, v in extra_anims(1.8).items() if k in ("slap", "grab")})
    out["toad"] = spec_for(toad, 1.8, "Toad", toad_a, height=18 * 1.8, pool=26,
                           poses={1: "atk1", 2: "slap", 3: "grab", 4: "atk2"})            # tongue, slap, tongue grab, slam
    out["great_serpent"] = spec_for(great_serpent, 2.0, "Great Serpent", serpent_anims(2.0), height=50 * 2.0, pool=30,
                                    poses={1: "atk1", 2: "atk1", 3: "atk2"})              # bite, bite, the grab (coil)
    out["max_elephant"] = spec_for(max_elephant, 1.9, "Max Elephant", elephant_anims(1.9), height=46 * 1.9, pool=40,
                                   poses={1: "special", 2: "special", 3: "atk2", 4: "atk1"})   # flood, flood, the drop
    deer_a = dict(deer_anims(1.5), heal=extra_anims(1.5)["heal"])
    out["round_deer"] = spec_for(round_deer, 1.5, "Round Deer", deer_a, height=42 * 1.5, pool=30,
                                 poses={1: "heal", 2: "atk1", 3: "special", 4: "atk2"})  # small heal, headbutt, big heal
    ox_a = dict(ox_anims(1.6), stomp=extra_anims(1.6)["stomp"])
    out["piercing_ox"] = spec_for(piercing_ox, 1.6, "Piercing Ox", ox_a, height=30 * 1.6, pool=34,
                                  poses={1: "atk1", 2: "stomp", 3: "atk2"})               # horns, stomp, the charge
    tiger_a = dict(tiger_anims(1.8), bite=extra_anims(1.8)["bite"])
    out["tiger_funeral"] = spec_for(tiger_funeral, 1.8, "Tiger Funeral", tiger_a, height=26 * 1.8, pool=36,
                                    poses={1: "atk1", 2: "bite", 3: "atk2", 4: "special"})  # claw, bite, pounce, roar
    out["rabbit_escape"] = spec_for(rabbit, 1.0, "Rabbit Escape", rabbit_anims(1.0), height=14, pool=12)
    for name, fn, size, label, howl in (("divine_dog_white", divine_dog_white, 1.25, "Divine Dog: White", False),
                                        ("divine_dog_black", divine_dog_black, 1.25, "Divine Dog: Black", False),
                                        ("divine_dog_totality", divine_dog_totality, 2.2, "Divine Dog: Totality", True)):
        a = dict(dog_anims(size, howl), claw=extra_anims(size)["claw"])
        poses = {1: "atk1", 2: "claw", 3: "atk2"}                                         # bite, claw, pounce
        if howl:
            poses[4] = "special"                                                          # Totality's howl
        out[name] = spec_for(fn, size, label, a, height=26 * size, pool=36, poses=poses)
    for name, a2 in V2.items():   # the abilities' animations: a file and pose controllers of their own (build.py)
        out[name].update(anims_v2=a2, poses_v2=V2_POSES[name], remap=V2_REMAP.get(name, {}))
    return out


CREATURES = creatures()
