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
  Round Deer    a towering white deer with four eyes, wide fine-pronged antlers and a necklace of orbs; it heals.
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
def _dots(kind):
    """The shikigami seal on a Divine Dog's brow, as the anime paints it: red dots ringed in dark red, joined by thin
    dark lines. Returns a painter (u, v) -> colour or None over the forehead, centred at (0.5, cy) and `s` wide.
    'black'    Kuro: one dot over two, the three joined in a triangle.
    'white'    Shiro: two dots over one, a bar between the two and a stem down to the third.
    'totality' both seals one over the other (it inherited the white dog's power): six dots."""
    if kind == "black":
        dots = [(0, -0.95), (-0.95, 0.6), (0.95, 0.6)]
        lines = [((0, -0.95), (-0.95, 0.6)), ((0, -0.95), (0.95, 0.6)), ((-0.95, 0.6), (0.95, 0.6))]
    elif kind == "white":
        dots = [(-0.95, -0.6), (0.95, -0.6), (0, 0.95)]
        lines = [((-0.95, -0.6), (0.95, -0.6)), ((0, -0.6), (0, 0.95))]
    else:
        dots = [(0, -1.75), (-0.9, -0.75), (0.9, -0.75), (-0.9, 0.55), (0.9, 0.55), (0, 1.6)]
        lines = [((0, -1.75), (0, -0.75)), ((-0.9, -0.75), (0.9, -0.75)), ((-0.9, 0.55), (0.9, 0.55)), ((0, 0.55), (0, 1.6))]

    def seg(px, py, a, b):
        ax, ay = a
        bx_, by = b
        dx, dy = bx_ - ax, by - ay
        t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / max(1e-6, dx * dx + dy * dy)))
        return math.hypot(px - ax - t * dx, py - ay - t * dy)

    def paint(x, y):   # x, y in seal units (one unit ~ the gap between two dots)
        for d in dots:
            r = math.hypot(x - d[0], y - d[1])
            if r < 0.42:
                return SEAL if r < 0.3 else SEAL_RIM
        for a, b in lines:
            if seg(x, y, a, b) < 0.11:
                return SEAL_RIM
        return None
    return paint


SEAL, SEAL_RIM = (204, 44, 50), (70, 14, 20)    # the anime's seal: red dots, dark red rims and lines


def spike(m, bone, base, d, L, w, paint, t=None):
    """A tuft of fur: a tapering spike from `base` along `d` (two boxes, the tip half as wide)."""
    n = S.norm(d)
    t = t if t is not None else w * 0.7
    S.obox(m, bone, [base[i] + n[i] * L * 0.3 for i in range(3)], [w, L * 0.62, t], paint, d)
    S.obox(m, bone, [base[i] + n[i] * L * 0.72 for i in range(3)], [w * 0.5, L * 0.5, t * 0.7], paint, d)


def shag(col, every=9, seed=0, n=3):
    """The anime's fur: sparse, sharp, slanting strokes (a few pixels long) in rows."""
    def f(face, px, w, h, base):
        if face in ("up", "down"):
            return
        for y in range(1, h - 3, 4):
            off = (y * 7 + seed) % every
            for x in range(off, w, every):
                for k in range(n):
                    _put(px, w, h, x + (k // 2 if (y // 4) % 2 else -(k // 2)), y + k, col)
    return f


DOG_BONES = {"root": [0, 0, 0], "pool": [0, 0, 0], "body": [0, 14, 0], "neck": [0, 16, -7], "head": [0, 19, -10], "jaw": [0, 18.8, -15],
             "earR": [2.2, 23.5, -12], "earL": [-2.2, 23.5, -12], "tail": [0, 17.2, 10.6],
             "rightArm": [3.2, 14.5, -6], "rightFore": [3.2, 8, -6], "leftArm": [-3.2, 14.5, -6], "leftFore": [-3.2, 8, -6],
             "rightLeg": [3.2, 14.5, 9], "rightShin": [3.2, 7.5, 11.5], "leftLeg": [-3.2, 14.5, 9], "leftShin": [-3.2, 7.5, 11.5]}
DOG_PARENTS = {"body": "root", "neck": "body", "head": "neck", "jaw": "head", "earR": "head", "earL": "head", "tail": "body",
               "rightArm": "body", "rightFore": "rightArm", "leftArm": "body", "leftFore": "leftArm",
               "rightLeg": "body", "rightShin": "rightLeg", "leftLeg": "body", "leftShin": "leftLeg"}


def _dog(furc, stroke, shade, eye, seal, nose=(22, 22, 26), ear_in=None):
    """A Divine Dog as the anime draws it: a big, lean, shaggy wolf (tall pointed ears, a long muzzle, a rough ruff of
    spiky fur round the neck, ragged 'trousers' on the hind legs and a big bushy tail curled up over the back), all in
    one colour, with yellow-green eyes in dark rims and its red seal on the brow (`seal`: 'white' / 'black'). -z."""
    m = M.Model()
    m.bones = bones(DOG_BONES, DOG_PARENTS)
    furp = P(furc, shag(stroke))
    plain = P(furc, shag(stroke, every=7, seed=3))
    belly = P(shade, shag(stroke, every=6))
    tuft = P(furc, shag(stroke, every=3))
    bx(m, "body", [0, 14.6, -4.6], [8.6, 9.8, 8.6], furp)                        # deep chest
    bx(m, "body", [0, 15.6, 2.6], [6.8, 6.0, 8.0], plain)                         # waist (tucked up)
    bx(m, "body", [0, 15.2, 8.6], [7.6, 7.2, 5.2], furp)                         # hips
    bx(m, "body", [0, 19.2, -5.4], [6.6, 1.2, 6.0], plain)                        # withers
    bx(m, "body", [0, 10.4, -4.2], [7.0, 2.0, 6.6], belly)                       # brisket
    for z in (-1.0, 2.5, 6.0):                                                    # a ragged fringe under the belly
        for sx in (1, -1):
            spike(m, "body", [sx * 2.4, 12.8, z], [sx * 0.15, -1, 0.25], 3.0, 1.6, belly)
    # neck and the shaggy ruff
    bx(m, "neck", [0, 18.0, -8.8], [6.6, 7.2, 6.0], plain, rot=[-28, 0, 0])
    for sx in (1, -1):
        bxp(m, "neck", [sx * 3.6, 17.0, -8.6], [1.6, 6.8, 5.0], tuft, [0, sx * 10, sx * -14], [sx * 3.0, 19, -8.6])
        for k, (y, z) in enumerate(((19.5, -10.5), (17.0, -9.8), (14.8, -8.6), (19.0, -7.0))):
            spike(m, "neck", [sx * 3.4, y, z], [sx * 0.8, -0.7, 0.35 + 0.1 * k], 4.2 - 0.3 * k, 2.0, tuft)
    for x in (-1.8, 0, 1.8):                                                        # the chest tuft, hanging in points
        spike(m, "neck", [x, 14.6, -10.6], [x * 0.08, -1, -0.25], 4.6 - abs(x) * 0.5, 2.2, tuft)
    for z in (-6.8, -3.8):                                                          # rough fur over the withers
        spike(m, "body", [0, 19.6, z], [0, 0.55, 1], 3.6, 2.4, tuft)

    def skull_paint(face, u, v):
        if face == "north":
            for ex in (0.17, 0.83):        # almond eyes, slanted, in dark rims: yellow-green with a dark pupil
                dx, dy = (u - ex), (v - 0.5)
                sl = dy + (dx if ex < 0.5 else -dx) * 0.5
                if abs(dx) < 0.13 and abs(sl) < 0.07:
                    return INK if abs(dx + (0.02 if ex < 0.5 else -0.02)) < 0.03 else eye
                if abs(dx) < 0.16 and abs(sl) < 0.1:
                    return INK
            if abs(u - 0.5) < 0.06 and 0.62 < v:
                return M.dark(furc, 0.78) if sum(furc) > 300 else M.light(furc, 0.12)   # the furrow of the brow
            c = _dots(seal)((u - 0.5) / 0.1, (v - 0.24) / 0.1)
            if c:
                return c
        if face in ("east", "west"):
            uu = u if face == "west" else 1 - u                   # 0 at the front
            if uu < 0.16 and abs(v - 0.5) < 0.07:
                return INK if uu < 0.06 or abs(v - 0.5) > 0.05 else eye
        return None
    bx(m, "head", [0, 21.0, -13.0], [6.6, 6.0, 6.4], P(furc, decal(("north", "east", "west"), skull_paint), shag(stroke, every=6)), hires=4)
    for sx in (1, -1):   # cheek fur flaring out under the ears, in points
        bxp(m, "head", [sx * 3.6, 19.6, -12.0], [1.4, 3.8, 4.4], tuft, [0, 0, sx * -16], [sx * 3.0, 21, -12])
        spike(m, "head", [sx * 3.8, 19.2, -11.0], [sx * 0.9, -0.5, 0.5], 3.2, 1.8, tuft)
        spike(m, "head", [sx * 3.6, 21.2, -10.6], [sx * 0.8, 0.1, 0.7], 2.8, 1.6, tuft)

    def muzzle_paint(face, u, v):
        if face in ("east", "west") and v > 0.82:
            return INK                                            # the dark lips
        if face == "north" and v > 0.86:
            return INK
        if face == "up" and abs(u - 0.5) < 0.06:
            return M.dark(furc, 0.85) if sum(furc) > 300 else M.light(furc, 0.15)
        return None
    bx(m, "head", [0, 19.5, -18.4], [3.8, 3.2, 5.0], P(furc, decal(("north", "east", "west", "up"), muzzle_paint)), hires=2)
    bx(m, "head", [0, 20.5, -21.0], [2.2, 1.6, 1.0], P(nose))                    # the big black nose
    for sx in (1, -1):
        bx(m, "head", [sx * 1.3, 17.9, -20.4], [0.5, 1.0, 0.5], P((248, 246, 238)))   # fangs
    bx(m, "jaw", [0, 17.6, -18.0], [3.2, 1.2, 4.8], P(shade, decal(("east", "west", "north"), lambda f, u, v: INK if v < 0.3 else None)))
    bx(m, "jaw", [0, 18.3, -17.8], [2.4, 0.25, 4.2], P((150, 40, 52)))         # inside of the mouth
    for sx in (1, -1):
        bx(m, "jaw", [sx * 1.1, 18.5, -20.0], [0.45, 0.8, 0.45], P((248, 246, 238)))

    # tall pointed ears, dark inside
    inner = ear_in or M.dark(furc, 0.7)

    def ear_shape(xf, u):
        half = 0.5 * (1 - u) ** 0.85
        d = abs(xf - 0.5)
        if d > half:
            return None
        if d > half - 0.07:
            return INK if sum(furc) > 300 else M.light(furc, 0.1)     # the ear's outline
        return inner if (d < half * 0.55 and u < 0.72) else furc
    for sx, ear in ((1, "earR"), (-1, "earL")):
        WP.extruded(m, ear, [sx * 2.2, 23.0, -12.0], [sx * 0.2, 1, 0.12], [1, 0, 0], 6.6, 4.0, ear_shape, furc, t=0.9, step=1.0, res=3)

    # legs: upper leg, lower leg, paw with dark claws
    legp = P(furc, shag(stroke, every=6))
    paw = P(furc, decal(("north",), lambda f, u, v: M.dark(furc, 0.7) if v > 0.55 and abs((u * 3) % 1 - 0.5) > 0.42 else None))
    for sx, arm, fore in ((1, "rightArm", "rightFore"), (-1, "leftArm", "leftFore")):
        x = sx * 3.2
        bx(m, arm, [x, 11.4, -6.0], [3.0, 7.4, 3.8], legp)
        spike(m, arm, [x, 10.0, -4.6], [0, -0.6, 1], 2.6, 1.8, tuft)         # feathering behind the foreleg
        bx(m, fore, [x, 4.6, -6.1], [2.4, 7.0, 2.6], legp)
        bx(m, fore, [x, 0.8, -6.9], [3.0, 1.6, 3.8], paw)
        for k in (-1, 0, 1):
            bx(m, fore, [x + k * 0.9, 0.4, -9.0], [0.5, 0.6, 0.8], P((30, 28, 32)))
    for sx, leg, shin in ((1, "rightLeg", "rightShin"), (-1, "leftLeg", "leftShin")):
        x = sx * 3.2
        bx(m, leg, [x, 11.4, 9.6], [3.4, 7.6, 5.4], furp)                       # thigh
        for k in range(3):                                                         # ragged 'trousers' of fur
            spike(m, leg, [x + sx * 0.4, 13.0 - k * 2.2, 12.0], [sx * 0.2, -0.5, 1], 3.0, 2.0, tuft)
        bxp(m, shin, [x, 4.4, 12.2], [2.4, 7.0, 2.6], legp, [18, 0, 0], [x, 7.5, 11.5])   # hock, angled back
        bx(m, shin, [x, 0.8, 11.0], [3.0, 1.6, 3.8], paw)
        for k in (-1, 0, 1):
            bx(m, shin, [x + k * 0.9, 0.4, 8.9], [0.5, 0.6, 0.8], P((30, 28, 32)))
    # a big bushy tail, carried up and curled over the back, in rough points
    tailp = P(furc, shag(stroke, every=4))
    pts = [[0, 17.4, 10.8], [0, 19.6, 13.6], [0, 23.0, 15.0], [0, 26.0, 14.2], [0, 27.6, 11.6], [0, 27.4, 9.0]]
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        d = [b[j] - a[j] for j in range(3)]
        L = math.sqrt(sum(x * x for x in d))
        w = 2.8 + 1.6 * math.sin(math.pi * (i + 0.6) / 5)
        c = [(a[j] + b[j]) / 2 for j in range(3)]
        S.obox(m, "tail", c, [w, L + 1.2, w], tailp, d)
        if i < 4:
            for sx in (1, -1):
                spike(m, "tail", c, [sx, 0.2 * (i - 2), 0.4], w * 0.5 + 1.6, 1.8, tailp)
    spike(m, "tail", pts[-1], [0, -0.6, -1], 3.0, 2.2, tailp)
    pool_parts(m)
    return m


def divine_dog_white():
    """Shiro: the white Divine Dog — white fur (blue-grey strokes and shadow), black nose and lips, yellow-green eyes,
    its seal (two red dots over one) on the brow."""
    return _dog((236, 240, 246), (196, 204, 222), (200, 206, 222), (198, 222, 84), "white", ear_in=(190, 196, 214))


def divine_dog_black():
    """Kuro: the black Divine Dog — charcoal fur, yellow-green eyes, its seal (one red dot over two) on the brow."""
    return _dog((58, 59, 64), (44, 45, 50), (44, 45, 50), (198, 222, 84), "black", ear_in=(30, 30, 34))


TOT_BONES = {"root": [0, 0, 0], "pool": [0, 0, 0], "body": [0, 18, 0], "neck": [0, 22, -8], "head": [0, 25, -12], "jaw": [0, 23.4, -17],
             "earR": [2.6, 29.4, -13], "earL": [-2.6, 29.4, -13], "tail": [0, 20.5, 9.5],
             "rightArm": [4.4, 21, -7], "rightFore": [4.4, 11, -7.6], "leftArm": [-4.4, 21, -7], "leftFore": [-4.4, 11, -7.6],
             "rightLeg": [3.8, 18, 8], "rightShin": [3.8, 9, 10.5], "leftLeg": [-3.8, 18, 8], "leftShin": [-3.8, 9, 10.5]}


def divine_dog_totality():
    """Divine Dog: Totality (the anime's design): a huge, hunched, werewolf-like wolf — charcoal body under a vast
    spiky mane, long forelegs that turn white from the elbow into big clawed hands, white hind feet, white cheek
    ruffs and a white beard and bib, a long tongue lolling out, yellow eyes and both dogs' seals (six red dots) on the
    brow; a huge bushy tail. -z."""
    m = M.Model()
    m.bones = bones(TOT_BONES, DOG_PARENTS)
    FUR, FUR2, MANE, DEEP, WH, WH2 = (62, 63, 68), (44, 45, 50), (72, 73, 78), (30, 31, 36), (232, 240, 248), (164, 172, 186)
    EYE, TONGUE, CLAW = (232, 206, 70), (176, 100, 104), (226, 232, 240)
    furp = P(FUR, shag(FUR2))
    manep = P(MANE, shag(FUR2, every=3))
    whp = P(WH, shag(WH2, every=4))
    deep = P(DEEP, shag(FUR2))
    # body: a deep chest and high shoulders, sloping down to narrow hips
    bx(m, "body", [0, 19.0, -4.0], [10.4, 11.0, 10.0], furp)
    bx(m, "body", [0, 18.6, 3.2], [8.0, 7.6, 8.0], furp)
    bx(m, "body", [0, 17.6, 8.4], [8.6, 7.6, 5.6], furp)
    bx(m, "body", [0, 13.8, -2.0], [7.6, 1.6, 9.0], deep)
    # the mane: a great shaggy mass over the neck and shoulders, ragged with long spikes along its crest and flanks
    bx(m, "body", [0, 25.0, -6.0], [12.0, 8.0, 11.0], manep, rot=[-12, 0, 0])
    bx(m, "body", [0, 23.0, 1.6], [9.6, 5.6, 8.0], manep, rot=[-6, 0, 0])
    for i, (y, z, L) in enumerate(((29.6, -8.6, 7.0), (29.4, -4.8, 8.0), (28.2, -1.0, 7.4), (26.4, 2.6, 6.4), (24.8, 5.6, 5.0))):
        spike(m, "body", [0, y - 1.5, z], [0, 0.55, 1], L, 4.6 - i * 0.4, manep)
        for sx in (1, -1):
            spike(m, "body", [sx * 4.0, y - 3.2, z + 0.4], [sx * 0.9, 0.35, 0.7], L * 0.75, 3.4, manep)
            if i < 3:
                spike(m, "body", [sx * 5.6, y - 7.6, z], [sx * 0.8, -0.5, 0.4], L * 0.65, 3.0, manep)
    bx(m, "neck", [0, 23.0, -9.6], [8.6, 8.4, 7.4], furp, rot=[-24, 0, 0])
    for sx in (1, -1):
        spike(m, "neck", [sx * 3.8, 27.0, -9.0], [sx * 0.5, 1, 0.6], 6.4, 3.4, manep)
    # the white beard and bib hanging from the chin and throat in long points
    for x, L in ((-2.6, 6.0), (-0.9, 8.0), (0.9, 8.4), (2.6, 6.2)):
        spike(m, "neck", [x, 20.8, -12.4], [x * 0.07, -1, -0.12], L, 2.4, whp)
    bx(m, "neck", [0, 19.6, -11.4], [6.4, 4.0, 2.6], whp)

    def skull_paint(face, u, v):
        if face == "north":
            for ex in (0.2, 0.8):
                dx, dy = (u - ex), (v - 0.62)
                sl = dy + (dx if ex < 0.5 else -dx) * 0.55
                if abs(dx) < 0.12 and abs(sl) < 0.055:
                    return INK if abs(dx) < 0.025 else EYE
                if abs(dx) < 0.15 and abs(sl) < 0.085:
                    return INK
                if abs(dx) < 0.2 and 0.07 < sl < 0.16 and (dx > 0) == (ex < 0.5):
                    return WH                                    # the white streak under each eye
            if u < 0.06 or u > 0.94:
                return WH if v > 0.5 else None
            c = _dots("totality")((u - 0.5) / 0.085, (v - 0.3) / 0.085)
            if c:
                return c
        if face in ("east", "west"):
            uu = u if face == "west" else 1 - u
            if uu < 0.14 and abs(v - 0.62) < 0.06:
                return INK if uu < 0.05 else EYE
            if v > 0.5:
                return WH                                        # the white of the cheeks
        return None
    bx(m, "head", [0, 26.0, -14.2], [7.6, 6.8, 7.0], P(FUR, decal(("north", "east", "west"), skull_paint), shag(FUR2, every=7)), hires=5)
    for sx in (1, -1):   # the white cheek ruffs sweeping out and back from under the eyes
        for k, (y, d, L) in enumerate(((24.4, [sx, -0.3, 0.55], 5.6), (22.8, [sx * 0.8, -0.8, 0.5], 5.2), (26.0, [sx, 0.15, 0.7], 4.4))):
            spike(m, "head", [sx * 3.6, y, -14.6 + k * 0.6], d, L, 2.6, whp)
        bxp(m, "head", [sx * 4.1, 24.2, -13.8], [1.4, 3.8, 4.6], whp, [0, 0, sx * -14], [sx * 3.6, 25.4, -13.8])

    def muzzle_paint(face, u, v):
        if face in ("north", "east", "west") and v > 0.72:
            return INK
        if face == "up" and abs(u - 0.5) < 0.07:
            return FUR2
        if face in ("east", "west") and v > 0.42:
            return WH                                            # white lips and chin
        return None
    bx(m, "head", [0, 24.4, -20.4], [4.6, 3.8, 6.4], P(FUR, decal(("north", "east", "west", "up"), muzzle_paint)), hires=2)
    bx(m, "head", [0, 25.7, -23.7], [2.6, 1.8, 1.0], P((22, 22, 26)))           # nose
    for sx in (1, -1):
        bx(m, "head", [sx * 1.6, 22.5, -23.0], [0.6, 1.4, 0.6], P((248, 246, 238)))   # fangs
    bx(m, "jaw", [0, 22.0, -20.0], [4.0, 1.4, 6.0], P(WH, decal(("north", "east", "west"), lambda f, u, v: INK if v < 0.25 else None)))
    bx(m, "jaw", [0, 22.8, -19.8], [3.2, 0.25, 5.4], P((140, 36, 48)))
    for sx in (1, -1):
        bx(m, "jaw", [sx * 1.4, 23.1, -22.4], [0.5, 1.0, 0.5], P((248, 246, 238)))
    # the long tongue lolling out of the left of the mouth
    bx(m, "jaw", [-1.2, 22.9, -21.6], [1.6, 0.4, 3.6], P(TONGUE))
    bxp(m, "jaw", [-2.4, 21.0, -23.0], [1.6, 3.6, 0.5], P(TONGUE, decal(("north", "south"), lambda f, u, v: M.dark(TONGUE, 0.75) if abs(u - 0.5) < 0.1 else None)),
        [0, 0, 18], [-1.8, 22.8, -23.0])

    def ear_shape(xf, u):
        half = 0.5 * (1 - u) ** 0.8
        d = abs(xf - 0.5)
        if d > half:
            return None
        return DEEP if (d < half * 0.5 and u < 0.7) else FUR
    for sx, ear in ((1, "earR"), (-1, "earL")):
        WP.extruded(m, ear, [sx * 2.6, 29.0, -13.0], [sx * 0.35, 1, 0.3], [1, 0, 0], 6.4, 4.2, ear_shape, FUR, t=1.0, step=1.0, res=3)

    # forelegs: dark upper arm, white from the elbow down into a big hand with long white claws
    for sx, arm, fore in ((1, "rightArm", "rightFore"), (-1, "leftArm", "leftFore")):
        x = sx * 4.4
        bx(m, arm, [x, 16.2, -7.2], [4.0, 11.0, 4.6], furp)
        spike(m, arm, [x + sx * 0.6, 12.6, -5.4], [sx * 0.4, -0.6, 1], 4.0, 2.6, manep)      # fur at the elbow
        spike(m, arm, [x + sx * 1.6, 18.0, -7.0], [sx * 1, -0.3, 0.2], 4.4, 2.8, manep)
        bx(m, fore, [x, 6.4, -7.8], [3.2, 10.0, 3.4], whp)
        spike(m, fore, [x, 11.0, -6.4], [0, -0.2, 1], 3.0, 2.2, whp)                       # white fur at the elbow
        bx(m, fore, [x, 1.0, -8.8], [4.4, 2.0, 5.2], P(WH, decal(("north", "up"), lambda f, u, v: WH2 if abs((u * 4) % 1 - 0.5) > 0.44 else None)))
        for k in (-1.5, -0.5, 0.5, 1.5):        # four long claws, curving down
            bxp(m, fore, [x + k * 1.0, 0.8, -12.6], [0.6, 0.8, 3.4], P(CLAW, decal(SIDES_ALL, lambda f, u, v: WH2 if v > 0.7 else None)), [14, 0, 0], [x + k, 1.0, -11.0])
    for sx, leg, shin in ((1, "rightLeg", "rightShin"), (-1, "leftLeg", "leftShin")):
        x = sx * 3.8
        bx(m, leg, [x, 13.6, 9.0], [4.4, 10.4, 6.6], furp)                             # thigh
        for k in range(3):
            spike(m, leg, [x + sx * 0.5, 15.0 - k * 2.6, 12.4], [sx * 0.25, -0.4, 1], 4.0, 2.6, manep)
        bxp(m, shin, [x, 5.0, 11.8], [3.0, 8.6, 3.2], whp, [16, 0, 0], [x, 9.0, 10.5])     # white below the hock
        bx(m, shin, [x, 1.0, 9.6], [3.6, 2.0, 4.6], whp)
        for k in (-1, 0, 1):
            bxp(m, shin, [x + k * 1.0, 0.7, 6.8], [0.6, 0.8, 2.4], P(CLAW), [12, 0, 0], [x + k, 1.0, 7.6])
    # the great bushy tail, swept back and up in a curve, ragged all along
    tailp = P(MANE, shag(FUR2, every=3))
    pts = [[0, 20.4, 10.4], [0, 23.0, 15.0], [0, 27.0, 18.6], [0, 31.0, 20.0], [0, 34.0, 19.0], [0, 35.6, 16.4]]
    for i, (a, b) in enumerate(zip(pts, pts[1:])):
        d = [b[j] - a[j] for j in range(3)]
        L = math.sqrt(sum(x * x for x in d))
        w = 3.4 + 2.6 * math.sin(math.pi * (i + 0.7) / 5)
        c = [(a[j] + b[j]) / 2 for j in range(3)]
        S.obox(m, "tail", c, [w, L + 1.6, w], tailp, d)
        for sx in (1, -1):
            spike(m, "tail", c, [sx, 0.1, 0.6], w * 0.5 + 2.6, 2.4, tailp)
        spike(m, "tail", c, [0, -0.7, 0.7], w * 0.5 + 2.6, 2.4, tailp)
    spike(m, "tail", pts[-1], [0, -0.3, -1], 4.0, 3.0, tailp)
    pool_parts(m)
    return m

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
             "rightWing": [4, 18.5, -1], "rightWingTip": [17, 19.8, -1], "leftWing": [-4, 18.5, -1], "leftWingTip": [-17, 19.8, -1],
             "rightLeg": [2.2, 11.5, 0], "leftLeg": [-2.2, 11.5, 0]}
NUE_PARENTS = {"body": "root", "head": "body", "tail": "body", "rightWing": "body", "rightWingTip": "rightWing",
               "leftWing": "body", "leftWingTip": "leftWing", "rightLeg": "body", "leftLeg": "body"}


def nue():
    """Nue as the anime draws it: a great, shaggy owl-like bird in rust-orange feathers, its face hidden by a blocky
    white mask (plates over the brow, the eyes and the nose) with round yellow eyes in thick black rings, a row of
    human teeth bared under the mask, huge ragged wings, a fan tail and dark talons. -z."""
    m = M.Model()
    m.bones = bones(NUE_BONES, NUE_PARENTS)
    BLK, BLK2, LINE, MASK, LEG = (176, 93, 68), (140, 66, 48), (104, 42, 33), (235, 235, 233), (44, 43, 38)
    MASK2, EYE, TEETH, GUM = (184, 173, 169), (232, 200, 24), (246, 244, 236), (70, 30, 26)
    feath = P(BLK, shag(LINE, every=6, n=4))
    deep = P(BLK2, shag(LINE, every=5, n=4))

    def breast(face, u, v):   # ragged feather points down the breast
        if face != "north" or v < 0.12:
            return None
        row = int(v * 6)
        fu = (u * 5 + (row % 2) * 0.5) % 1
        if abs((v * 6) % 1 - (0.2 + abs(fu - 0.5) * 1.2)) < 0.08:
            return LINE
        return None
    plum = P(BLK, decal(("north", "east", "west"), breast))
    bx(m, "body", [0, 16.0, -1.0], [8.4, 8.6, 7.4], plum)                       # chest
    bx(m, "body", [0, 12.4, 0.0], [7.0, 3.6, 6.2], deep)                        # belly
    bx(m, "body", [0, 17.0, 4.0], [7.2, 6.4, 5.4], deep)                        # back
    for x in (-2.6, -0.8, 1.0, 2.8):                                              # shaggy points hanging off the breast
        spike(m, "body", [x, 12.6, -3.6], [x * 0.05, -1, -0.15], 3.6, 2.0, feath)
    # the head: a shaggy orange crown of ragged feathers round the mask
    bx(m, "head", [0, 23.4, -1.6], [8.6, 7.4, 7.4], feath)
    for i, (x, y, d, L) in enumerate(((0, 27.4, [0, 1, -0.2], 4.0), (-2.6, 27.0, [-0.5, 1, 0], 3.8), (2.6, 27.0, [0.5, 1, 0], 3.8),
                                      (-4.2, 25.4, [-1, 0.6, 0], 3.6), (4.2, 25.4, [1, 0.6, 0], 3.6), (-4.4, 22.0, [-1, -0.3, 0], 3.4),
                                      (4.4, 22.0, [1, -0.3, 0], 3.4), (-1.4, 27.2, [-0.2, 1, 0.5], 3.4), (1.4, 27.2, [0.2, 1, 0.5], 3.4))):
        spike(m, "head", [x, y, -1.0], d, L, 2.4, feath)
    for x in (-3.0, -1.0, 1.0, 3.0):                                              # the shaggy beard under the teeth
        spike(m, "head", [x, 19.6, -4.8], [x * 0.08, -1, -0.2], 3.6, 2.2, feath)

    # the mask: blocky white plates with dark seams, standing out from the face
    def seams(face, u, v):
        if u < 0.07 or u > 0.93 or v < 0.08 or v > 0.92:
            return INK
        return None
    plate = lambda c, s, hr=2: bx(m, "head", c, s, P(MASK, decal(SIDES_ALL, seams)), hires=hr)  # noqa: E731
    plate([0, 26.0, -5.6], [7.0, 1.8, 1.0])                                       # the brow plate
    plate([0, 24.0, -5.8], [1.6, 2.4, 1.2])                                       # the nose bridge
    plate([0, 21.7, -5.7], [3.0, 2.0, 1.0])                                       # the snout plate

    def eye_plate(face, u, v):
        if face == "north":
            d = math.hypot(u - 0.5, (v - 0.5) * 0.9)
            if d < 0.2:
                return INK if d < 0.07 else EYE                   # a round yellow eye with a black pupil
            if d < 0.32:
                return INK                                       # the thick black ring
        return seams(face, u, v)
    for sx in (1, -1):
        bx(m, "head", [sx * 2.4, 23.8, -5.6], [3.2, 2.8, 1.0], P(MASK, decal(SIDES_ALL, eye_plate)), hires=4)
        plate([sx * 3.0, 21.8, -5.4], [2.2, 1.8, 1.0])                            # the cheek plates
        bx(m, "head", [sx * 3.6, 24.0, -4.6], [0.8, 4.0, 1.6], P(MASK2))          # the mask's sides
    # the row of human teeth bared under the mask
    bx(m, "head", [0, 20.0, -5.2], [4.6, 1.4, 1.0], P(GUM))
    for k in range(5):
        bx(m, "head", [(k - 2) * 0.88, 20.0, -5.8], [0.72, 1.2, 0.5], P(TEETH, decal(SIDES_ALL, lambda f, u, v: (150, 140, 130) if v > 0.85 else None)))
    # legs: a shaggy feathered thigh, a dark scaly shank, three talons forward and one back
    for sx, leg in ((1, "rightLeg"), (-1, "leftLeg")):
        x = sx * 2.2
        bx(m, leg, [x, 10.4, 0.0], [2.8, 3.2, 3.2], deep)
        spike(m, leg, [x, 9.6, -0.6], [sx * 0.2, -1, -0.2], 2.6, 2.4, feath)
        bx(m, leg, [x, 6.6, -0.2], [1.1, 5.0, 1.1], P(LEG, decal(("north", "east", "west"), lambda f, u, v: M.light(LEG, 0.12) if int(v * 6) % 2 else None)))

        for k in (-1, 0, 1):
            bxp(m, leg, [x + k * 0.8, 3.9, -1.4], [0.5, 0.6, 2.0], P((24, 24, 28)), [-30, k * 20, 0], [x, 4.2, -0.4])
        bxp(m, leg, [x, 3.9, 1.0], [0.5, 0.6, 1.6], P((24, 24, 28)), [30, 0, 0], [x, 4.2, 0])
    # a fan tail
    for k in (-2, -1, 0, 1, 2):
        S.obox(m, "tail", [k * 1.1, 12.8, 9.0], [1.6, 8.0, 0.4], P(BLK2, decal(SIDES_ALL, lambda f, u, v: LINE if abs(u - 0.5) < 0.12 else None)),
               [k * 0.15, -0.35, 1], 0, [1, 0, 0])

    # the wings: an inner wing (coverts and secondaries) and a fingered wingtip (primaries), extruded pictures
    def inner(xf, u):
        k = (u * 6) % 1
        te = 0.86 - 0.1 * k
        if xf < 0.03 or xf > te:
            return None
        if xf < 0.36:
            return BLK2 if (xf * 6 + u * 3) % 1 > 0.12 else LINE      # coverts in rows
        return LINE if k < 0.1 else BLK

    def tip(xf, u):
        lead = 0.03 + 0.18 * u
        te = 0.88 - 0.35 * u * u
        if xf < lead or xf > te or u > 0.98:
            return None
        if u > 0.45:   # the primaries part into fingers
            f = ((xf - lead) / max(0.01, te - lead) * 5) % 1
            if f > 0.82:
                return None
            if u > 0.86:
                return (196, 118, 88)
            return LINE if f < 0.08 else BLK
        if xf < 0.3:
            return BLK2 if (xf * 6 + u * 3) % 1 > 0.12 else LINE
        return LINE if ((u * 6) % 1) < 0.1 else BLK
    for sx, w, t in ((1, "rightWing", "rightWingTip"), (-1, "leftWing", "leftWingTip")):
        WP.extruded(m, w, [sx * 4, 18.5, -0.6], [sx, 0.1, 0], [0, 0, -1], 13.2, 10.0, inner, BLK, t=0.7, step=1.1, res=2)
        WP.extruded(m, t, [sx * 17, 19.8, -0.6], [sx, 0.05, 0.12], [0, 0, -1], 15.0, 10.0, tip, BLK, t=0.6, step=1.25, res=2)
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
    return A


# ------------------------------------------------------------------ Toad
TOAD_BONES = {"root": [0, 0, 0], "pool": [0, 0, 0], "body": [0, 6, 2], "head": [0, 14.0, -1.0], "jaw": [0, 13.0, -1.0],
              "tongue": [0, 13.3, -4.0], "rightArm": [4.8, 10.5, -4.0], "leftArm": [-4.8, 10.5, -4.0],
              "rightLeg": [6.0, 7.0, 4.0], "rightFoot": [7.0, 3.0, 1.0], "leftLeg": [-6.0, 7.0, 4.0], "leftFoot": [-7.0, 3.0, 1.0]}
TOAD_PARENTS = {"body": "root", "head": "body", "jaw": "head", "tongue": "jaw", "rightArm": "body", "leftArm": "body",
                "rightLeg": "body", "rightFoot": "rightLeg", "leftLeg": "body", "leftFoot": "leftLeg"}


def _mirror_seal(x, y):
    """The Toad's seal on its belly (the Mirror of the Deep), as the anime draws it: a black ring round a white disc; in
    it a dot on a stem over a bar with a dot at each end, and under it four dots joined by an X. x, y from the centre."""
    r = math.hypot(x, y)
    if r > 0.5:
        return None
    if r > 0.42:
        return INK
    dots = [(0, -0.27), (-0.22, -0.08), (0.22, -0.08), (-0.1, 0.12), (0.1, 0.12), (-0.1, 0.3), (0.1, 0.3)]
    for dx, dy in dots:
        if math.hypot(x - dx, y - dy) < 0.055:
            return INK
    if abs(x) < 0.018 and -0.27 < y < -0.08:
        return INK
    if abs(y + 0.08) < 0.018 and abs(x) < 0.22:
        return INK
    if -0.1 < x < 0.1 and 0.12 < y < 0.3 and (abs((y - 0.21) - x * 0.9) < 0.02 or abs((y - 0.21) + x * 0.9) < 0.02):
        return INK
    return (250, 248, 240)


def toad():
    """Toad as the anime draws it: a human-sized, plump green frog sitting up on its haunches, a big cream belly with
    the shikigami's seal in a black ring, a wide mouth (big enough to carry a person), white bulging eyes with black
    bar pupils in dark-green rims, long thin fingers, and a long purple tongue with a round tip. Faces -z."""
    m = M.Model()
    m.bones = bones(TOAD_BONES, TOAD_PARENTS)
    G, G2, G3, BEL, BEL2, EYE, TONG, TONG2, MOUTH = ((122, 156, 64), (94, 127, 48), (69, 86, 41), (240, 236, 200), (200, 198, 160),
                                                    (248, 248, 242), (138, 84, 158), (180, 132, 196), (70, 30, 36))
    skin = P(G, decal(("north", "east", "west", "south", "up"), lambda f, u, v: G2 if ((u * 7 + v * 3) % 1 < 0.06 and (v * 5) % 1 < 0.5) else None))
    dark = P(G2)
    # the round body, sitting up (tilted back), and the big belly plate facing forward
    bxp(m, "body", [0, 8.6, 2.4], [12.4, 11.0, 10.4], skin, [-24, 0, 0], [0, 4, 2], hires=1)
    bxp(m, "body", [0, 5.2, 4.0], [13.2, 6.0, 10.0], skin, [0, 0, 0], [0, 4, 2])                   # the haunches
    bxp(m, "body", [0, 8.2, -2.9], [10.2, 9.4, 0.8], P(BEL, decal(("north",), lambda f, u, v: _mirror_seal((u - 0.5) * 1.08, (v - 0.5)) or
                                                                     (BEL2 if (u < 0.08 or u > 0.92 or v > 0.94) else None))), [-24, 0, 0], [0, 4, 2], hires=5)
    bxp(m, "body", [0, 3.4, -1.8], [10.0, 1.2, 3.0], P(BEL2), [0, 0, 0], [0, 4, 2])
    # the head: broad and flat, a wide mouth line round it; the bulging eyes on top
    def head_paint(face, u, v):
        if face in ("north", "east", "west") and v > 0.84:
            return INK
        if face == "north" and 0.18 < v < 0.3:
            for nx in (0.44, 0.56):
                if abs(u - nx) < 0.025:
                    return INK                                                   # nostrils
        return None
    bx(m, "head", [0, 15.6, -2.4], [12.6, 4.4, 8.4], P(G, decal(("north", "east", "west"), head_paint)), hires=2)
    bx(m, "head", [0, 17.8, -1.0], [10.0, 1.2, 6.0], skin)
    bx(m, "jaw", [0, 12.4, -2.6], [12.0, 2.0, 8.0], P(G, decal(("north", "east", "west"), lambda f, u, v: INK if v < 0.15 else None)))
    bx(m, "jaw", [0, 13.5, -2.6], [10.8, 0.25, 7.2], P(MOUTH))                    # inside of the mouth
    bx(m, "jaw", [0, 11.3, -2.0], [10.4, 0.6, 6.4], P(BEL2))                      # the pale throat
    # the tongue, lying in the mouth: it shoots out by stretching its bone; a round purple tip
    bx(m, "tongue", [0, 13.65, -4.4], [2.4, 0.6, 2.2], P(TONG, decal(("up",), lambda f, u, v: TONG2 if abs(u - 0.3) < 0.1 else None)))
    bx(m, "tongue", [0, 13.75, -5.8], [2.6, 0.9, 1.0], P(TONG2))

    def eye_paint(face, u, v):
        if face in ("north", "east", "west"):
            if abs(v - 0.5) < 0.09 and 0.18 < u < 0.82:
                return INK                                                       # the black bar pupil
            if u < 0.06 or u > 0.94 or v < 0.06:
                return INK
        if face == "up" and (u < 0.06 or u > 0.94 or v < 0.06 or v > 0.94):
            return INK
        return None
    for sx in (1, -1):
        bx(m, "head", [sx * 4.2, 19.2, -3.2], [3.6, 3.2, 3.4], P(EYE, decal(("north", "east", "west", "up"), eye_paint)), hires=4)
        bx(m, "head", [sx * 4.2, 18.0, -3.0], [4.4, 1.6, 4.2], P(G3))            # the dark rims round the eyes
        arm, leg, foot = ("rightArm", "rightLeg", "rightFoot") if sx > 0 else ("leftArm", "leftLeg", "leftFoot")
        # forelegs: thin, splayed out, long fingers spread flat
        bxp(m, arm, [sx * 5.8, 6.2, -5.0], [1.8, 8.6, 1.8], skin, [-10, 0, sx * -16], [sx * 4.8, 10.5, -4.0])
        bx(m, arm, [sx * 7.2, 0.5, -6.2], [2.4, 1.0, 2.0], dark)
        for k, a in enumerate((-40, -10, 20, 50)):                                 # four long fingers
            ang = math.radians(a + (0 if sx > 0 else 0))
            dx, dz = math.sin(ang) * sx, -math.cos(ang)
            S.obox(m, arm, [sx * 7.2 + dx * 2.0, 0.35, -6.2 + dz * 2.0], [0.7, 3.2, 0.6], dark, [dx, 0, dz])
            bx(m, arm, [sx * 7.2 + dx * 3.6, 0.4, -6.2 + dz * 3.6], [1.0, 0.8, 1.0], P(G3))
        # the big folded hind leg: thigh, shin folded under it, and a long webbed foot
        bx(m, leg, [sx * 7.2, 6.4, 4.6], [3.6, 5.6, 8.6], skin)
        bx(m, foot, [sx * 7.6, 2.6, 1.6], [3.0, 2.6, 6.0], dark)
        bx(m, foot, [sx * 8.2, 0.5, -2.0], [3.4, 1.0, 3.6], dark)
        for k in (-1, 0, 1):
            S.obox(m, foot, [sx * 8.2 + k * 1.2, 0.4, -4.8], [0.8, 3.0, 0.6], dark, [k * 0.3, 0, -1])
            bx(m, foot, [sx * 8.2 + k * 1.7, 0.45, -6.2], [1.0, 0.8, 1.0], P(G3))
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
    """The Great Serpent as the anime draws it: a gigantic white snake with a tan-yellow underbelly, a black chain of
    marks down its back, rising out of the shadow in a slow S with its coils on the ground behind; a long, narrow,
    skull-like white head with two tall pointed crests swept back, yellow slit eyes, black lines from the eyes back
    and its seal on the brow (a black ring round a dot, a row of marks under it). Faces -z."""
    m = M.Model()
    piv, par = _serpent_bones()
    m.bones = bones(piv, par)
    WH, WH2, BLK_, BEL, BEL2, EYE = (236, 236, 234), (196, 199, 196), (22, 22, 26), (222, 206, 140), (178, 160, 98), (234, 204, 40)

    def scales(seed):
        def f(face, u, v):
            if face == "north":       # the tan belly plates, facing forward
                return BEL2 if (v * 5) % 1 < 0.07 else BEL
            if face in ("east", "west"):
                uu = u if face == "east" else 1 - u       # 0 at the belly edge, 1 at the back
                if uu < 0.16:
                    return BEL                            # the belly wraps a little round the sides
                if uu < 0.2:
                    return BEL2
                if abs(uu - 0.86 - 0.05 * math.sin(v * 6.3 + seed)) < 0.05:
                    return BLK_                           # a dark line along each side of the back
            if face == "south":       # the black chain down the back: diamonds joined by a line
                vv = (v * 2 + seed * 0.5) % 1
                dd = abs(u - 0.5) + abs(vv - 0.5) * 0.7
                if dd < 0.2 and dd > 0.1:
                    return BLK_
                if abs(u - 0.5) < 0.05:
                    return BLK_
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
    # the head: a long, narrow white skull
    hy = 42.4

    def skull(face, u, v):
        if face == "up":          # the seal on the brow: a black ring round a dot, a row of short marks under it
            x, y = u - 0.5, (v - 0.38) * 0.9
            r = math.hypot(x, y)
            if 0.11 < r < 0.19 or r < 0.055:
                return BLK_
            if abs(v - 0.14) < 0.035 and abs(x) < 0.18 and (abs(x) * 10) % 1 < 0.6:
                return BLK_
            if abs(abs(u - 0.5) - 0.34) < 0.04 and v > 0.3:
                return BLK_                                      # the black lines running back over the skull
        if face in ("east", "west"):
            uu = u if face == "west" else 1 - u                  # 0 at the front
            if abs(v - 0.42) < 0.17 and abs(uu - 0.2) < 0.14:
                return INK if abs(uu - 0.2) < 0.03 or abs(v - 0.42) > 0.13 or abs(uu - 0.2) > 0.12 else EYE   # a yellow slit eye
            if abs(v - 0.3 + (uu - 0.34) * 0.3) < 0.04 and uu > 0.34:
                return BLK_                                      # a black line from the eye back
            if abs(v - 0.62 - (uu - 0.3) * 0.2) < 0.035 and uu > 0.3 and uu < 0.85:
                return BLK_
            if v > 0.9:
                return INK
        return None
    bx(m, "head", [0, hy, -5.0], [8.0, 6.4, 9.0], P(WH, decal(("north", "up", "east", "west"), skull)), hires=4)

    def snout(face, u, v):
        if face == "north":
            if v > 0.84:
                return INK
            if abs(abs(u - 0.5) - 0.2) < 0.05 and 0.3 < v < 0.5:
                return INK                                       # nostrils
        if face in ("east", "west"):
            if v > 0.84:
                return INK                                       # the long mouth line
            uu = u if face == "west" else 1 - u
            if abs(v - 0.3) < 0.04 and uu > 0.2:
                return WH2
        if face == "up" and abs(abs(u - 0.5) - 0.18) < 0.05:
            return WH2
        return None
    bx(m, "head", [0, hy - 0.6, -12.8], [6.2, 5.0, 7.0], P(WH, decal(("north", "up", "east", "west"), snout)), hires=3)
    bx(m, "head", [0, hy - 1.0, -17.0], [4.8, 4.0, 2.0], P(WH, decal(("north", "east", "west"), snout)), hires=3)
    for sx in (1, -1):

        def crest(xf, u):   # a tall pointed crest (like an ear), black-edged with a black line up the middle
            half = 0.5 * (1 - u) ** 0.9
            d = abs(xf - 0.5)
            if d > half:
                return None
            if d > half - 0.08 or (abs(xf - 0.5 - 0.1) < 0.04 and u < 0.8):
                return BLK_
            return WH
        WP.extruded(m, "head", [sx * 2.6, hy + 2.6, -2.6], [sx * 0.22, 1, 0.65], [1, 0, 0], 11.0, 4.2, crest, WH, t=1.2, step=1.0, res=3)
        bx(m, "jaw", [sx * 1.8, 39.6, -17.0], [0.7, 1.8, 0.7], P((250, 250, 244)))   # fangs
    bx(m, "jaw", [0, 38.6, -11.0], [5.6, 1.8, 13.0], P(WH, decal(("east", "west", "north"), lambda f, u, v: INK if v < 0.15 else None)))
    bx(m, "jaw", [0, 39.6, -11.0], [4.8, 0.25, 12.0], P((150, 40, 60)))          # inside of the mouth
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
    """Max Elephant as the anime draws it: a massive PINK elephant on pillar legs, dressed in gold markings — a gold
    cap over the crown with a row of dots, gold lines down the face to the trunk and the seal on the brow (a ring on a
    stem, a cross-bar with rings at its ends, a gate under it), a great gold oval ringed with dots on its back, gold
    discs and bands on its knees and round the trunk's tip — big pink ears edged with ragged red, a red collar, red
    lines round its small dark eyes, short white tusks, dark toenails and a thin tail with a tuft. It floods water
    from its trunk. Faces -z."""
    m = M.Model()
    m.bones = quad_rig(6.6, -9.5, 9.5, 17, 8, neck=[0, 26, -13], head=[0, 28, -15], jaw=[0, 24.5, -23.5], tail=[0, 28, 15],
                       extra={"trunk2": ([0, 16.5, -24.5], "jaw"), "trunk3": ([0, 9.5, -24.6], "trunk2"),
                              "earR": ([6.4, 32, -16.0], "head"), "earL": ([-6.4, 32, -16.0], "head")})
    PK, PK2, GOLD, RED, RED2, TUSK, NAIL = (242, 193, 198), (212, 152, 170), (176, 145, 28), (184, 42, 40), (140, 30, 30), (240, 236, 218), (56, 63, 71)
    crease = lambda f, u, v: PK2 if ((u * 13 + v * 2) % 1 < 0.05 and (v * 3) % 1 < 0.45) else None  # noqa: E731

    def back(face, u, v):
        if face == "up":   # the great gold oval on the back, ringed with gold dots
            x, y = (u - 0.5) / 0.5, (v - 0.5) / 0.5
            r = math.hypot(x * 1.5, y * 1.0)
            if r < 0.5:
                return GOLD if r > 0.36 or r < 0.22 else None
            if abs(r - 0.68) < 0.07 and (math.atan2(y, x * 1.5) * 12 / math.pi) % 1 < 0.45:
                return GOLD
        if face in ("east", "west"):
            uu = u if face == "west" else 1 - u
            if v < 0.1 and 0.25 < uu < 0.85:
                return GOLD                                       # the edge of the oval, seen from the side
            if abs(v - 0.17) < 0.025 and 0.3 < uu < 0.8 and (uu * 18) % 1 < 0.5:
                return GOLD
        return crease(face, u, v) if face in ("east", "west") and v > 0.4 else None
    bx(m, "body", [0, 25.0, 0.5], [18.0, 15.6, 29.0], P(PK, decal(("up", "east", "west"), back)), hires=2)
    bx(m, "body", [0, 33.4, -1.0], [14.6, 1.8, 22.0], P(PK, decal(("up",), back)), hires=2)          # the rounded back
    bx(m, "body", [0, 16.8, 0.5], [15.0, 1.6, 24.0], P(PK2))                                       # the belly
    bx(m, "body", [0, 25.0, 15.4], [15.0, 13.0, 1.6], P(PK))                                       # the rump
    bx(m, "body", [0, 25.0, -14.2], [15.0, 13.0, 1.6], P(PK))                                      # the chest
    # the red collar behind the head, with a row of gold studs
    stud = decal(("north", "south", "east", "west", "up"), lambda f, u, v: GOLD if abs(v - 0.5) < 0.18 and (u * 6) % 1 < 0.3 else None)
    bx(m, "neck", [0, 27.0, -13.8], [15.4, 13.0, 2.2], P(RED, stud))

    def head_paint(face, u, v):
        if face == "north":
            x, y = u - 0.5, v
            # the seal: a ring on a stem, a cross-bar with rings at its ends, a gate under it
            if abs(math.hypot(x, (y - 0.3) * 1.2) - 0.045) < 0.017:
                return GOLD
            if abs(x) < 0.018 and 0.35 < y < 0.58:
                return GOLD
            if abs(y - 0.42) < 0.016 and abs(x) < 0.12:
                return GOLD
            for ex in (-0.15, 0.15):
                if abs(math.hypot(x - ex, (y - 0.42) * 1.2) - 0.032) < 0.014:
                    return GOLD
            if (abs(y - 0.58) < 0.018 and abs(x) < 0.13) or (abs(abs(x) - 0.13) < 0.018 and 0.58 < y < 0.68):
                return GOLD
            if abs(x) < 0.05 and 0.48 < y < 0.58 and abs(x) > 0.02:
                return GOLD
            # the gold lines framing the face, down to the trunk, and the band round the top of the trunk
            if abs(abs(x) - (0.3 - (y - 0.2) * 0.25)) < 0.025 and 0.2 < y < 0.85:
                return GOLD
            if y > 0.9 and abs(x) < 0.3:
                return GOLD
            if y < 0.2:                                           # the gold cap over the crown, with its dots
                if y > 0.12 and (u * 9) % 1 < 0.4:
                    return PK
                return GOLD
        if face in ("east", "west"):
            uu = u if face == "west" else 1 - u
            d = math.hypot((uu - 0.18) * 1.4, v - 0.5)
            if d < 0.06:
                return (42, 41, 59) if d < 0.045 else INK          # a small dark eye
            if abs(d - 0.09) < 0.025 and v > 0.42:
                return RED                                         # red lines round it
            if v < 0.16 and uu < 0.7:
                return GOLD
        if face == "up":
            if v < 0.7:
                return GOLD if not (abs(v - 0.62) < 0.05 and (u * 8) % 1 < 0.4) else PK
        return None
    bx(m, "head", [0, 29.4, -19.8], [13.0, 13.0, 8.4], P(PK, decal(("north", "east", "west", "up"), head_paint)), hires=4)
    bx(m, "head", [0, 36.4, -19.0], [11.0, 1.6, 6.6], P(GOLD, decal(("east", "west", "north", "south"), lambda f, u, v: PK if (u * 7) % 1 < 0.35 and v > 0.4 else None)))
    bx(m, "head", [0, 22.6, -23.8], [4.6, 1.8, 2.6], P(PK2))                       # lower lip
    # trunk: three parts, ringed with creases, gold bands near the tip
    ring = decal(("north", "south", "east", "west"), lambda f, u, v: PK2 if (v * 6) % 1 < 0.1 else None)
    gold_band = decal(("north", "south", "east", "west"), lambda f, u, v: GOLD if (0.55 < v < 0.68 or 0.8 < v < 0.92) else PK2 if (v * 6) % 1 < 0.1 else None)
    bx(m, "jaw", [0, 20.6, -24.4], [5.2, 8.6, 5.2], P(PK, ring))
    bx(m, "trunk2", [0, 13.0, -24.5], [4.2, 7.6, 4.2], P(PK, ring))
    bx(m, "trunk3", [0, 6.4, -24.9], [3.4, 6.8, 3.4], P(PK, gold_band))
    bxp(m, "trunk3", [0, 3.4, -26.0], [3.2, 2.4, 3.6], P(PK2, decal(("north",), lambda f, u, v: INK if abs(v - 0.5) < 0.2 and abs(abs(u - 0.5) - 0.2) < 0.08 else None)),
        [-30, 0, 0], [0, 4.4, -24.9])
    for sx, ear in ((1, "earR"), (-1, "earL")):
        bxp(m, "head", [sx * 3.4, 23.2, -24.0], [1.6, 1.6, 4.0], P(TUSK), [32, 0, 0], [sx * 3.4, 23.6, -22.5])   # tusks
        bxp(m, "head", [sx * 3.6, 20.4, -27.0], [1.3, 1.3, 3.6], P(TUSK), [-12, 0, 0], [sx * 3.6, 21.0, -25.4])

        def ear_shape(face, u, v):   # u across the ear (0 at the head), v down
            if face in ("east", "west", "north", "south", "up", "down"):
                if u > 0.8 or v > 0.86 or (u > 0.7 and (v * 7) % 1 < 0.5) or (v > 0.78 and (u * 7) % 1 < 0.5):
                    return RED if (u * 11 + v * 7) % 1 > 0.12 else RED2   # the ragged red fringe round the outer edge
                if (u * 9 + v * 2) % 1 < 0.05 and v > 0.3:
                    return PK2
            return None
        bxp(m, ear, [sx * 10.2, 26.0, -16.6], [8.0, 16.0, 1.2], P(PK, decal(SIDES_ALL, lambda f, u, v, sx=sx: ear_shape(f, u if sx > 0 else 1 - u, v))),
            [0, sx * -10, sx * -6], [sx * 6.4, 32, -16.0], hires=3)
        bxp(m, ear, [sx * 14.4, 25.0, -16.6], [1.2, 14.0, 1.4], P(RED), [0, sx * -10, sx * -6], [sx * 6.4, 32, -16.0])

    def knee(face, u, v):
        if face == "north":   # a gold disc with a dark-gold centre on each knee, bands above and below
            d = math.hypot(u - 0.5, (v - 0.4) * 0.9)
            if d < 0.32:
                return GOLD if d > 0.22 or d < 0.1 else None
            if v < 0.08:
                return GOLD
        if face in ("east", "west", "south") and v < 0.08:
            return GOLD
        return None
    foot = P(PK2, decal(("north",), lambda f, u, v: NAIL if v > 0.45 and int(u * 4) % 2 == 1 and (u * 4) % 1 > 0.2 else None))
    quad_legs(m, 6.6, -9.5, 9.5, 17, 8, 6.8, 6.4, P(PK, decal(("north", "east", "west"), lambda f, u, v: GOLD if v > 0.9 else None)),
              P(PK, decal(("north", "south", "east", "west"), knee)), foot, [7.2, 2.2, 7.2], hind_up_w=7.4)
    bx(m, "tail", [0, 22.4, 16.2], [1.0, 11.4, 1.0], P(PK, decal(SIDES_ALL, lambda f, u, v: GOLD if 0.3 < v < 0.38 else None)))
    bx(m, "tail", [0, 15.8, 16.2], [1.8, 2.6, 1.8], P(PK2))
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
    return A


# ------------------------------------------------------------------ Round Deer
def round_deer():
    """Round Deer as the manga draws it (it has not been coloured in the anime yet: white as on the page, the
    screen-toned lower legs a soft grey): a towering, heavy-bodied white deer on long thick legs, a long face with FOUR
    eyes (two pairs, ringed pupils), small ears standing up at the top of its head above wide, fine-pronged antlers
    spreading out to the sides, a necklace of white orbs round its throat (it turns as it heals) and its seal (the
    Jewel of Resuscitation: a ring with a curved line through it) on the left of its neck. Faces -z."""
    m = M.Model()
    m.bones = quad_rig(4.8, -8.0, 8.0, 25, 12, neck=[0, 30, -9], head=[0, 40, -11], jaw=[0, 37.4, -15], tail=[0, 30, 11],
                       extra={"halo": ([0, 35.6, -12.0], "neck"), "earR": ([1.6, 45.2, -11.0], "head"), "earL": ([-1.6, 45.2, -11.0], "head")})
    W_, W2, GREY, ANT, HOOF, ORB = (240, 240, 236), (212, 212, 208), (172, 172, 176), (236, 232, 222), (60, 60, 64), (246, 246, 244)
    lines = lambda f, u, v: W2 if ((u * 9 + v * 2) % 1 < 0.04 and v > 0.3) else None  # noqa: E731
    # the great body: deep, round-shouldered
    bx(m, "body", [0, 30.0, 0.0], [12.6, 13.6, 22.0], P(W_, decal(("east", "west"), lines)), hires=2)
    bx(m, "body", [0, 37.4, -1.0], [10.6, 1.6, 18.0], P(W_))
    bx(m, "body", [0, 22.6, 0.0], [10.6, 1.6, 18.0], P(W2))
    bx(m, "body", [0, 30.0, -11.6], [10.6, 11.0, 1.6], P(W_))
    bx(m, "body", [0, 30.0, 11.6], [10.6, 11.0, 1.6], P(W_))

    def seal(face, u, v):   # the Jewel of Resuscitation on the left of the neck
        if face == "west":
            x, y = u - 0.5, v - 0.55
            r = math.hypot(x, y * 0.8)
            if abs(r - 0.2) < 0.035:
                return INK
            if r < 0.2 and abs(y - 0.3 * math.sin(x * 9)) < 0.03:
                return INK
        return None
    bxp(m, "neck", [0, 35.0, -10.4], [6.4, 12.0, 6.4], P(W_, decal(("west",), seal)), [-18, 0, 0], [0, 30, -9], hires=3)

    def face_p(face, u, v):
        if face == "north":   # four eyes, two pairs, each a ring round a ring round a dot
            for ex, ey in ((0.2, 0.2), (0.8, 0.2), (0.27, 0.43), (0.73, 0.43)):
                d = math.hypot((u - ex) * 1.1, v - ey)
                if d < 0.11:
                    if d < 0.03 or abs(d - 0.065) < 0.016 or d > 0.093:
                        return INK
                    return (250, 250, 246)
        if face in ("east", "west"):
            if v > 0.9:
                return INK
        return None
    bx(m, "head", [0, 42.0, -12.4], [6.4, 6.8, 6.4], P(W_, decal(("north", "east", "west"), face_p)), hires=5)

    def muzzle_p(face, u, v):
        if face == "north" and abs(abs(u - 0.5) - 0.18) < 0.06 and 0.2 < v < 0.45:
            return INK                                            # nostrils
        if face in ("north", "east", "west") and v > 0.86:
            return INK
        if face == "up" and abs(u - 0.5) < 0.04:
            return W2
        return None
    bx(m, "head", [0, 40.2, -18.6], [4.4, 4.2, 7.0], P(W_, decal(("north", "east", "west", "up"), muzzle_p)), hires=3)
    bx(m, "jaw", [0, 37.6, -17.8], [3.6, 1.2, 5.6], P(W2))
    for sx, ear in ((1, "earR"), (-1, "earL")):   # small ears standing up at the top of the head
        bxp(m, ear, [sx * 1.7, 47.0, -11.0], [1.6, 3.8, 0.8], P(W_, decal(("north",), lambda f, u, v: W2 if 0.3 < u < 0.7 and v > 0.2 else None)),
            [0, 0, sx * -10], [sx * 1.6, 45.2, -11.0])
        bx(m, ear, [sx * 2.0, 49.2, -11.0], [0.8, 1.0, 0.6], P(W_))
        # the antlers: a long beam out to the side and up, with fine tines all along it, forked at the tips
        base = [sx * 3.2, 44.0, -11.6]
        beam = [base]
        for i in range(1, 6):
            beam.append([sx * (3.2 + i * 2.6), 44.0 + i * 1.3 + (i * i) * 0.12, -11.6 - i * 0.3])
        for a, b in zip(beam, beam[1:]):
            d = [b[j] - a[j] for j in range(3)]
            S.obox(m, "head", [(a[j] + b[j]) / 2 for j in range(3)], [1.3, math.sqrt(sum(x * x for x in d)) + 0.6, 1.3], P(ANT), d)
        for i, L in ((1, 3.4), (2, 4.6), (3, 5.2), (4, 4.6), (5, 3.8)):
            p0 = beam[i]
            S.obox(m, "head", [p0[0] + sx * 0.3, p0[1] + L / 2, p0[2]], [0.9, L, 0.9], P(ANT), [sx * 0.15, 1, -0.1])
            S.obox(m, "head", [p0[0] + sx * 0.9, p0[1] + L + 0.6, p0[2]], [0.7, 1.8, 0.7], P(ANT), [sx * 0.8, 1, 0])
            S.obox(m, "head", [p0[0] - sx * 0.3, p0[1] + L + 0.6, p0[2]], [0.7, 1.6, 0.7], P(ANT), [-sx * 0.6, 1, 0])
        S.obox(m, "head", [beam[-1][0] + sx * 1.2, beam[-1][1] + 0.6, beam[-1][2]], [0.9, 2.6, 0.9], P(ANT), [sx, 0.4, 0])
    # the necklace of orbs round the throat
    orb = P(ORB, decal(SIDES_ALL, lambda f, u, v: (200, 200, 204) if (u < 0.12 or u > 0.88 or v < 0.12 or v > 0.88) else None))
    for i in range(10):
        a = i * math.pi / 5 + math.pi / 10
        bx(m, "halo", [math.sin(a) * 5.2, 35.6, -12.0 - math.cos(a) * 5.2], [2.2, 2.2, 2.2], orb, hires=2)
    for i in range(10):
        a = i * math.pi / 5
        bx(m, "halo", [math.sin(a) * 5.2, 35.6, -12.0 - math.cos(a) * 5.2], [0.8, 0.5, 0.8], P((170, 170, 176)))
    hoof = P(HOOF)
    tone = decal(("north", "south", "east", "west"), lambda f, u, v: M.dark(GREY, 0.88) if (int(u * 8) + int(v * 10)) % 2 == 0 else None)
    quad_legs(m, 4.8, -8.0, 8.0, 25, 12, 5.0, 3.8, P(W_), P(GREY, tone), hoof, [4.0, 2.2, 4.4], hind_up_w=5.8)
    bx(m, "tail", [0, 29.0, 12.2], [2.6, 4.0, 1.8], P(W_), rot=[20, 0, 0])
    pool_parts(m)
    return m

def deer_anims(k):
    p = lambda v: round(v * k, 3)  # noqa: E731
    A = {}
    A["idle"] = clip(None, {
        "neck": {"rotation": [wave(3.2, 3), 0, 0]}, "head": {"rotation": [wave(3.2, 3, 60), wave(5.0, 10), 0]},
        "earR": {"rotation": [0, 0, wave(1.9, 8)]}, "earL": {"rotation": [0, 0, wave(2.3, -8)]},
        "halo": {"rotation": [0, f"{LT} * 12.0", 0]},
        "body": {"position": [0, wave(3.2, p(0.2)), 0]}, "tail": {"rotation": [wave(1.2, 10), 0, 0]}}, loop=True)
    W = 0.6
    walk = gait(W, k, fa=26, ha=24, fold=40, bob=0.6, head=3.0, tail=(10, 8))
    walk["halo"] = {"rotation": [0, f"{LT} * 30.0", 0]}
    A["walk"] = clip(W, walk, loop=True)
    A["atk1"] = clip(0.8, {   # a butt with its spreading antlers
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
        "halo": {"rotation": K((0, 0, 0, 0), (1.8, 0, 540, 0)),
                 "scale": K((0, 1, 1, 1), (0.4, 1.25, 1.25, 1.25), (0.7, 1.12, 1.12, 1.12), (1.0, 1.25, 1.25, 1.25), (1.3, 1.12, 1.12, 1.12), (1.8, 1, 1, 1))},
        "neck": {"rotation": K((0, 0, 0, 0), (0.4, -18, 0, 0), (1.4, -18, 0, 0), (1.8, 0, 0, 0))},
        "head": {"rotation": K((0, 0, 0, 0), (0.4, -16, 0, 0), (1.4, -16, 0, 0), (1.8, 0, 0, 0))},
        "earR": {"rotation": K((0, 0, 0, 0), (0.4, 0, 0, 20), (1.4, 0, 0, 20), (1.8, 0, 0, 0))},
        "earL": {"rotation": K((0, 0, 0, 0), (0.4, 0, 0, -20), (1.4, 0, 0, -20), (1.8, 0, 0, 0))}})
    return A


# ------------------------------------------------------------------ Piercing Ox
def piercing_ox():
    """Piercing Ox as the manga draws it (black ink; the anime has not coloured it yet): a huge, robust, boulder-like
    black ox with a great hump, its head carried low; short white horns curving out and up, a white plate across the
    brow bearing its seal (the Cloth of the Bees: a ring with an X and ticks round it, like a clock face), white
    staring eyes, a white muzzle bared in a grin of big square teeth, and a long thin tail with a tuft. Faces -z."""
    m = M.Model()
    m.bones = quad_rig(5.4, -8.0, 9.0, 16, 7, neck=[0, 23, -10], head=[0, 23, -14], jaw=[0, 15.6, -18], tail=[0, 26, 14])
    BK, BK2, BK3, WH, WH2, HORN = (36, 36, 42), (26, 26, 30), (58, 58, 66), (238, 238, 234), (190, 190, 186), (236, 230, 210)
    hide = P(BK, shag(BK3, every=8, n=3))
    bx(m, "body", [0, 22.0, -4.0], [15.4, 16.4, 14.0], hide, hires=1)              # the great chest and shoulders
    bx(m, "body", [0, 31.4, -5.0], [12.6, 3.4, 11.0], hide)                         # the hump
    bx(m, "body", [0, 21.4, 7.4], [13.4, 13.6, 10.8], hide)                         # the hindquarters
    bx(m, "body", [0, 28.6, 7.0], [10.6, 1.6, 8.6], hide)
    bx(m, "body", [0, 13.2, -1.0], [11.0, 1.6, 18.0], P(BK2))                       # the belly
    bx(m, "neck", [0, 22.4, -11.8], [11.6, 11.6, 4.0], hide)

    def face_p(face, u, v):
        if face == "north":
            for ex in (0.2, 0.8):   # white, staring eyes
                d = math.hypot((u - ex) * 1.1, (v - 0.6) * 1.3)
                if d < 0.14:
                    return WH if d < 0.1 else INK
        return None
    bx(m, "head", [0, 20.2, -17.0], [10.6, 10.0, 7.6], P(BK, decal(("north",), face_p), shag(BK3, every=8)), hires=3)

    def seal(face, u, v):   # the brow plate: the Cloth of the Bees, a ring with an X in it and ticks round it
        if face != "north":
            return INK if face in ("east", "west") and (v < 0.12 or v > 0.88) else None
        if u < 0.04 or u > 0.96 or v < 0.08 or v > 0.92:
            return INK
        x, y = (u - 0.5) * 2.6, v - 0.5
        r = math.hypot(x, y)
        if abs(r - 0.36) < 0.035:
            return INK
        if r < 0.33 and (abs(x - y) < 0.04 or abs(x + y) < 0.04):
            return INK
        a = math.atan2(y, x) * 6 / math.pi
        if 0.36 < r < 0.44 and abs(a - round(a)) < 0.12:
            return INK
        return None
    bx(m, "head", [0, 24.0, -20.9], [9.6, 3.6, 0.6], P(WH, decal(("north", "east", "west"), seal)), hires=5)

    def muzzle_p(face, u, v):   # a white muzzle, the lips drawn back from a row of big square teeth
        if face == "north":
            if 0.4 < v < 0.9:
                if abs(v - 0.65) < 0.03 or (u * 6) % 1 < 0.08:
                    return (120, 118, 110)
                return (250, 250, 244)
            if v >= 0.9 or 0.34 < v <= 0.4:
                return INK
            if abs(abs(u - 0.5) - 0.22) < 0.06 and v < 0.25:
                return INK                                        # nostrils
        if face in ("east", "west"):
            uu = u if face == "west" else 1 - u
            if uu < 0.3 and 0.4 < v < 0.9:
                return (250, 250, 244) if (uu * 4) % 1 > 0.1 else (120, 118, 110)
        return None
    bx(m, "head", [0, 15.8, -19.6], [8.8, 5.6, 4.6], P(WH, decal(("north", "east", "west"), muzzle_p)), hires=4)
    bx(m, "jaw", [0, 12.6, -19.0], [7.6, 1.6, 4.0], P(WH2))
    for sx in (1, -1):    # horns: short, curving out from the skull and up
        bx(m, "head", [sx * 6.4, 24.6, -16.2], [3.4, 2.6, 2.8], P(HORN))
        bxp(m, "head", [sx * 8.4, 26.6, -16.4], [2.2, 3.8, 2.2], P(HORN), [0, 0, sx * -24], [sx * 7.8, 24.8, -16.4])
        bxp(m, "head", [sx * 8.6, 29.6, -17.2], [1.4, 2.8, 1.4], P(M.light(HORN, 0.3)), [-26, 0, sx * 10], [sx * 8.8, 28.2, -16.6])
        bxp(m, "head", [sx * 6.0, 21.6, -14.2], [2.6, 1.2, 1.8], P(BK), [0, 0, sx * 28], [sx * 5.4, 21.6, -14.2])   # ears
    hoof = P((22, 22, 26), decal(("north",), lambda f, u, v: (60, 60, 66) if abs(u - 0.5) < 0.06 else None))
    quad_legs(m, 5.4, -8.0, 9.0, 16, 7, 5.4, 4.2, hide, hide, hoof, [4.8, 2.0, 5.0], hind_up_w=6.0)
    # the long thin tail with its tuft
    bxp(m, "tail", [0, 22.0, 15.4], [0.8, 9.0, 0.8], P(BK2), [12, 0, 0], [0, 26, 14.6])
    bxp(m, "tail", [0, 16.4, 16.2], [1.0, 4.0, 0.9], P(BK2), [4, 0, 0], [0, 18, 16.2])
    for sx in (-1, 0, 1):
        spike(m, "tail", [sx * 0.3, 14.6, 16.2], [sx * 0.3, -1, 0.1], 3.2, 1.4, P(BK3))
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
    bx(m, "body", [0, 4.6, 0.8], [5.6, 5.4, 6.8], P(W_, fur(W2, every=5)), hires=2)
    bx(m, "body", [0, 7.4, 1.4], [4.6, 0.8, 5.0], P(W_))
    bx(m, "body", [0, 3.8, -1.8], [4.2, 3.8, 2.0], P(W_))                       # chest

    RED_EYE = (210, 40, 46)

    def face_p(face, u, v):   # the anime's rabbits: small red eyes, a tiny grumpy 'ㅅ' of a mouth, no pink nose
        if face == "north":
            x = u - 0.5
            if abs(abs(x) - (v - 0.6) * 0.5) < 0.035 and 0.6 < v < 0.72:
                return (70, 76, 96)
            if abs(x) < 0.025 and 0.68 < v < 0.8:
                return (70, 76, 96)
            if abs(v - 0.82 + abs(x) * 0.4) < 0.025 and abs(x) < 0.12:
                return (70, 76, 96)
            for ex in (0.18, 0.82):
                d = math.hypot(u - ex, v - 0.42)
                if d < 0.085:
                    return RED_EYE if d < 0.06 else (60, 24, 30)
        if face in ("east", "west"):
            uu = u if face == "west" else 1 - u
            d = math.hypot(uu - 0.24, v - 0.42)
            if d < 0.1:
                return RED_EYE if d < 0.07 else (60, 24, 30)
        return None
    bx(m, "head", [0, 7.4, -3.0], [4.2, 3.8, 3.8], P(W_, decal(("north", "east", "west"), face_p)), hires=4)
    for sx, ear in ((1, "earR"), (-1, "earL")):
        bxp(m, ear, [sx * 1.0, 12.4, -2.6], [1.8, 7.0, 0.8], P(W_, decal(("north",), lambda f, u, v: (238, 196, 206) if 0.3 < u < 0.7 and 0.12 < v < 0.92 else None)),
            [-6, 0, sx * -8], [sx * 1.0, 9.0, -2.6], hires=3)
        bxp(m, ear, [sx * 1.0, 16.4, -2.6], [1.0, 1.4, 0.7], P(W_), [-6, 0, sx * -8], [sx * 1.0, 9.0, -2.6])   # the pointed tip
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
        "halo": {"rotation": K((0, 0, 0, 0), (0.7, 0, 120, 0)),
                 "scale": K((0, 1, 1, 1), (0.25, 1.18, 1.18, 1.18), (0.7, 1, 1, 1))},
        "neck": {"rotation": K((0, 0, 0, 0), (0.25, -10, 0, 0), (0.7, 0, 0, 0))},
        "head": {"rotation": K((0, 0, 0, 0), (0.25, -8, 0, 0), (0.45, 6, 0, 0), (0.7, 0, 0, 0))}})
    return E


def creatures():
    """Pose numbers follow the companions' brains in main.js (PET moves and the techniques), per shikigami."""
    out = {}
    out["nue"] = spec_for(nue, 1.4, "Nue", nue_anims(1.4), height=30 * 1.4, pool=0.01,   # it flies: no pool in the air
                          poses={1: "atk1", 2: "special", 3: "atk2"})                     # talons, lightning bolt, dive
    toad_a = dict(toad_anims(1.8), **{k: v for k, v in extra_anims(1.8).items() if k in ("slap", "grab")})
    out["toad"] = spec_for(toad, 1.8, "Toad", toad_a, height=18 * 1.8, pool=26,
                           poses={1: "atk1", 2: "slap", 3: "grab", 4: "atk2"})            # tongue, slap, tongue grab, slam
    out["great_serpent"] = spec_for(great_serpent, 2.6, "Great Serpent", serpent_anims(2.6), height=50 * 2.6, pool=40,
                                    poses={1: "atk1", 2: "atk1", 3: "atk2"})              # bite, bite, the grab (coil)
    out["max_elephant"] = spec_for(max_elephant, 2.2, "Max Elephant", elephant_anims(2.2), height=46 * 2.2, pool=46,
                                   poses={1: "special", 2: "special", 3: "atk2", 4: "atk1"})   # flood, flood, the drop
    deer_a = dict(deer_anims(1.6), heal=extra_anims(1.6)["heal"])
    out["round_deer"] = spec_for(round_deer, 1.6, "Round Deer", deer_a, height=50 * 1.6, pool=36,
                                 poses={1: "heal", 2: "atk1", 3: "special", 4: "atk2"})  # small heal, headbutt, big heal
    ox_a = dict(ox_anims(1.7), stomp=extra_anims(1.7)["stomp"])
    out["piercing_ox"] = spec_for(piercing_ox, 1.7, "Piercing Ox", ox_a, height=34 * 1.7, pool=40,
                                  poses={1: "atk1", 2: "stomp", 3: "atk2"})               # horns, stomp, the charge
    tiger_a = dict(tiger_anims(1.8), bite=extra_anims(1.8)["bite"])
    out["tiger_funeral"] = spec_for(tiger_funeral, 1.8, "Tiger Funeral", tiger_a, height=26 * 1.8, pool=36,
                                    poses={1: "atk1", 2: "bite", 3: "atk2", 4: "special"})  # claw, bite, pounce, roar
    out["rabbit_escape"] = spec_for(rabbit, 0.85, "Rabbit Escape", rabbit_anims(0.85), height=12, pool=10)
    for name, fn, size, label, howl in (("divine_dog_white", divine_dog_white, 1.1, "Divine Dog: White", False),
                                        ("divine_dog_black", divine_dog_black, 1.1, "Divine Dog: Black", False),
                                        ("divine_dog_totality", divine_dog_totality, 1.5, "Divine Dog: Totality", True)):
        a = dict(dog_anims(size, howl), claw=extra_anims(size)["claw"])
        poses = {1: "atk1", 2: "claw", 3: "atk2"}                                         # bite, claw, pounce
        if howl:
            poses[4] = "special"                                                          # Totality's howl
        out[name] = spec_for(fn, size, label, a, height=(38 if howl else 30) * size, pool=40 if howl else 32, poses=poses)
    return out


CREATURES = creatures()
