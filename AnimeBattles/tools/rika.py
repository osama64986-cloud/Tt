"""Rika Orimoto, the Queen of Curses, as Yuta Okkotsu's companion (main.js PET[CR.rika]) and her partial manifestation
(one giant arm that strikes from behind him: CR.rikaArm). Creatures of their own (constructs.CREATURES), built on
shadow_kit.Shade (a lit body and an unlit glow model on the same bones). Face -z.

Fifth design (v5), in the clean, calm style of Mahoraga (summons.mahoraga). What makes Mahoraga read as smooth: a few
LARGE, well-proportioned blocks (most of them axis-aligned, so the light falls on only a few face directions), one flat
clean colour per material with a soft ramp and no speckle, and every detail (muscles, ridges, the grin) PAINTED as thin
crisp lines instead of being built from small lumps. Rika v4 had the opposite: ~400 small boxes turned every which way
(octagon spins), each face cel-shaded by its own direction and stippled with noise, so every cube edge showed.

How v5 applies it to a curved creature:
- every part is a few big boxes: "plus-section" pairs (a wide and a deep box crossed, a chamfered octagon) stacked into
  lathe-like slabs for the head's egg, the torso and the limbs - few face directions, a calm silhouette;
- SOLID 3-D PAINTING: each texel is coloured from its real position in the model (sbox): the shading comes from the
  normal of the IDEAL smooth shape (ellipsoid / capsule) the boxes stand for, not from the box face, so the light rolls
  smoothly over the box edges and the seams between overlapping boxes vanish; the lobe stripes, ribs and spots are
  defined in 3-D too, so they run on unbroken from one box to the next;
- round and pointed things are painted with transparency (the material is alpha-tested): the eye's iris, its lids and
  socket, the needle fangs, the claws and the ragged hair and smoke ends are crisp curves, not stacked cubes.

The body (kept from v4, which the user liked): a huge HUNCHED curse, the torso tipped far forward over a deep ribcage,
very long thick arms ending in big clawed hands resting on the ground, below the belly a black smoky tail, long black
hair falling from the back of the head over her hunched back. The head: an egg of white lobes (a garlic bulb, dark
meridian lines) with ONE great round EYE in the middle of its front - white, a red iris ring, a dark pupil - that is
CLOSED by default (two lids, rolling about the eyeball's centre, so they open in an almond and then a round shape) and
opens when she appears and when she roars; below it a big maw: lobed upper and lower lips, pink gums, rows of
interlocking needle fangs, a dark throat and a tongue, the lower jaw dropping to open it.

Mouth / eye bones: jaw (the lower jaw), lipU / lipL (the lips: snarl, grin), tongue, eye (the eyeball, scaled to
widen), iris (looks around, dilates), lidU / lidL (the lids, rotate about the eye's centre).

Animations and controllers go in files of their own (RP/animations/yuta_rika.animation.json,
RP/animation_controllers/yuta_rika.animation_controllers.json): idle (breathing, the jaw working, lips twitching),
walk, atk1 / atk2 (claw rakes with a snarl and a snapping bite), grab (pose 4: hands up, maw gaping, slam), special
(pose 3: the roar, the eye snapping open), appear (claws first, she rises, the eye opens and looks round, then closes)
and vanish."""
import math

import sculpt as S
from shadow_kit import Shade, track, anim, sinw

# ------------------------------------------------------------------ palette (the anime's: white, lavender shade, ink)
HI, MID, SHD, DEEP = (242, 240, 250), (204, 198, 228), (156, 146, 188), (104, 94, 138)
INK, SPOT = (56, 48, 76), (98, 88, 122)
SMK, SMK2, SMK3 = (20, 16, 28), (44, 34, 62), (78, 62, 108)            # the black smoke of her lower body
HAIR, HAIR2, HAIR3 = (14, 12, 20), (34, 30, 48), (58, 52, 80)          # long black hair
THROAT, THROAT2, GUM, GUM2 = (40, 5, 14), (92, 14, 32), (204, 84, 110), (150, 44, 72)
TOOTH, TOOTH2, TOOTH3 = (252, 250, 240), (222, 216, 200), (150, 140, 132)
TONGUE, TONGUE2 = (220, 116, 144), (168, 66, 98)
CLAW, CLAW2 = (40, 32, 52), (92, 80, 110)
SCLERA, SCL2 = (252, 251, 248), (206, 200, 214)
IRIS, IRIS2, PUPIL = (214, 34, 46), (126, 10, 24), (20, 8, 14)
RING = (230, 236, 250)
LIGHT = S.norm([0.0, 1.0, -0.62])        # the key light: above and in front (x = 0, so both halves match)


def V(*a):
    return [float(x) for x in a]


def _h(x, y, s):
    v = (x * 374761393 + y * 668265263 + s * 2147483647) & 0xFFFFFFFF
    v = ((v ^ (v >> 13)) * 1274126177) & 0xFFFFFFFF
    return (v & 0xFFFF) / 65535.0


def _h3(i, j, k, s):
    return _h(i * 92821 + k * 7919, j * 31337 + k * 104729, s)


def _mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(len(a)))


def sm(e0, e1, x):
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0)))
    return t * t * (3 - 2 * t)


def dot(a, b):
    return a[0] * b[0] + a[1] * b[1] + a[2] * b[2]


# ------------------------------------------------------------------ solid 3-D painting
_LOC = {"north": lambda u, v: (0.5 - u, 0.5 - v, -0.5), "south": lambda u, v: (u - 0.5, 0.5 - v, 0.5),
        "east": lambda u, v: (0.5, 0.5 - v, 0.5 - u), "west": lambda u, v: (-0.5, 0.5 - v, u - 0.5),
        "up": lambda u, v: (u - 0.5, 0.5, v - 0.5), "down": lambda u, v: (u - 0.5, -0.5, 0.5 - v)}
_FN = {"north": (0, 0, -1), "south": (0, 0, 1), "east": (1, 0, 0), "west": (-1, 0, 0), "up": (0, 1, 0), "down": (0, -1, 0)}


def axes(d, spin=0.0, width=None):
    """the world directions of a box's local x / y / z, exactly as sculpt.orient builds them"""
    Y = S.norm(d)
    Xa = None
    if width is not None:
        Xa = S.sub(width, S.mul(Y, S.dot(width, Y)))
        Xa = S.norm(Xa) if S.length(Xa) > 1e-4 else None
    if Xa is None:
        ref = [0, 0, 1] if abs(Y[2]) < 0.9 else [1, 0, 0]
        Xa = S.norm(S.vcross(Y, ref))
    Z = S.vcross(Xa, Y)
    if spin:
        c, s_ = math.cos(math.radians(spin)), math.sin(math.radians(spin))
        Xa, Z = S.add(S.mul(Xa, c), S.mul(Z, -s_)), S.add(S.mul(Xa, s_), S.mul(Z, c))
    return Xa, Y, Z


def sbox(m, bone, center, size, fn, d=(0, 1, 0), width=None, hires=2, spin=0.0):
    """A box whose every texel is painted by fn(p, n, lp) from its position p in the model, the face normal n and its
    position lp in the box's own frame (x across, y along d, z through; centred). fn returns a colour or None (cut)."""
    size = [max(0.25, round(s * 4) / 4) for s in size]
    Xa, Y, Z = axes(d, spin, width)

    def paint(face, img):
        w, h = img.size
        px = img.load()
        fl = _FN[face]
        n = [Xa[i] * fl[0] + Y[i] * fl[1] + Z[i] * fl[2] for i in range(3)]
        for j in range(h):
            for i in range(w):
                l = _LOC[face]((i + 0.5) / w, (j + 0.5) / h)
                lp = (l[0] * size[0], l[1] * size[1], l[2] * size[2])
                p = [center[k] + Xa[k] * lp[0] + Y[k] * lp[1] + Z[k] * lp[2] for k in range(3)]
                c = fn(p, n, lp)
                px[i, j] = (0, 0, 0, 0) if c is None else tuple(c[:3]) + (255,)
    S.obox(m, bone, center, size, paint, d, spin, width)
    m.cubes[-1]["hires"] = hires


def plus(m, bone, center, ra, rb, L, fn, d, width, k=0.45, hires=2, n=3):
    """a rounded section of length L along d: a wide box, a deep one and a corner box crossed (a voxel ellipse);
    n=2: only the wide and the deep one"""
    sbox(m, bone, center, [2 * ra, L, 2 * rb * k], fn, d, width, hires)
    sbox(m, bone, center, [2 * ra * k, L, 2 * rb], fn, d, width, hires)
    if n > 2:
        sbox(m, bone, center, [2 * ra * 0.8, L, 2 * rb * 0.8], fn, d, width, hires)


# ------------------------------------------------------------------ ideal shapes (their normals shade the boxes)
def ell(c, ax, r):
    """ellipsoid normal: centre c, orthonormal axes ax (3), radii r (3)"""
    def nrm(p):
        q = S.sub(p, c)
        g = [0.0, 0.0, 0.0]
        for a, rr in zip(ax, r):
            k = dot(q, a) / (rr * rr)
            g = [g[i] + a[i] * k for i in range(3)]
        return S.norm(g) if S.length(g) > 1e-6 else [0, 1, 0]
    return nrm


def caps(pts):
    """capsule chain normal: radial from the nearest point of the polyline pts (ends rounded)"""
    def nrm(p):
        best, bn = 1e9, [0, 1, 0]
        for a, b in zip(pts, pts[1:]):
            ab = S.sub(b, a)
            t = max(0.0, min(1.0, dot(S.sub(p, a), ab) / max(1e-6, dot(ab, ab))))
            q = S.add(a, S.mul(ab, t))
            dd = S.length(S.sub(p, q))
            if dd < best:
                best, bn = dd, S.sub(p, q)
        return S.norm(bn) if S.length(bn) > 1e-6 else [0, 1, 0]
    return nrm


def lit(n, base=None, dark=0.0):
    """the soft cel ramp: lit white, a lavender half-tone, the deep shade underneath"""
    hi, mid, shd, deep = base or (HI, MID, SHD, DEEP)
    l = dot(n, LIGHT) - dark
    if l > 0.35:
        return _mix(mid, hi, sm(0.35, 0.62, l))
    if l > -0.2:
        return _mix(shd, mid, sm(-0.2, 0.3, l))
    return _mix(deep, shd, sm(-0.85, -0.2, l))


def spots(p, c, dens=0.16, cell=3.4, seed=1, col=SPOT, rmax=0.62):
    """round dark spots placed in 3-D (so they run across the box seams)"""
    i, j, k = int(math.floor(p[0] / cell)), int(math.floor(p[1] / cell)), int(math.floor(p[2] / cell))
    if _h3(i, j, k, seed) > dens:
        return c
    o = [(i + 0.3 + 0.4 * _h3(i, j, k, seed + 1)) * cell, (j + 0.3 + 0.4 * _h3(i, j, k, seed + 2)) * cell,
         (k + 0.3 + 0.4 * _h3(i, j, k, seed + 3)) * cell]
    r = rmax * (0.5 + 0.5 * _h3(i, j, k, seed + 4)) * cell * 0.4
    dd = S.length(S.sub(p, o))
    if dd < r:
        return _mix(c, col, 0.85 * sm(r, r * 0.6, dd))
    return c


def skin(shape, sp=0.12, seed=1, extra=None, dark=0.0):
    """pale skin over an ideal shape: the cel ramp from the shape's normal, clean round spots, optional painted lines"""
    def fn(p, n, lp):
        nn = shape(p)
        c = lit(nn, dark=dark)
        if sp:
            c = spots(p, c, sp, seed=seed)
        if extra:
            c = extra(p, nn, c)
        return c
    return fn


# ------------------------------------------------------------------ the head's frame
H = V(0, 36.4, -14.6)                      # the head's centre
F = S.norm(V(0, -0.22, -1))                # the way the face looks (forward, a little down)
X = V(1, 0, 0)
U = S.norm(S.vcross(X, F))                 # the head's "up"


def HL(x, u, f):
    """a point in the head's frame: x right, u up, f forward"""
    return S.add(H, S.add(S.mul(X, x), S.add(S.mul(U, u), S.mul(F, f))))


def hq(p):
    q = S.sub(p, H)
    return dot(q, X), dot(q, U), dot(q, F)


def HD(x, u, f):
    return S.norm(S.add(S.mul(X, x), S.add(S.mul(U, u), S.mul(F, f))))


# the eye: centre (in the head frame), its radius, the bore it shows through
EX, EU, EF = 0.0, 4.2, 3.4
ER, RH = 3.2, 2.85
E = HL(EX, EU, EF)

PIV = {"root": [0, 0, 0], "pool": [0, 0, 0], "tail": [0, 15, 3], "tail2": [0, 4.5, 8], "body": [0, 15, 3],
       "head": [0, 33, -7], "jaw": HL(0, -3.0, -3.4), "lipU": HL(0, 0.0, 3.8), "lipL": HL(0, -8.0, 3.6), "tongue": HL(0, -5.8, -1.0),
       "eye": E, "iris": HL(EX, EU, EF + 3.0), "lidU": E, "lidL": E, "crown": HL(0, 10.5, -1), "hair": HL(0, 1.5, -6.0),
       "rightArm": [9.6, 32.2, -1.5], "leftArm": [-9.6, 32.2, -1.5], "rightFore": [14.4, 19.4, -5.2], "leftFore": [-14.4, 19.4, -5.2],
       "rightHand": [13.8, 6.6, -11.0], "leftHand": [-13.8, 6.6, -11.0],
       "rightFing": [13.8, 3.4, -15.6], "leftFing": [-13.8, 3.4, -15.6]}
PAR = {"pool": "root", "tail": "root", "tail2": "tail", "body": "root", "head": "body", "jaw": "head", "lipU": "head",
       "lipL": "jaw", "tongue": "jaw", "eye": "head", "iris": "eye", "lidU": "eye", "lidL": "eye", "crown": "head",
       "hair": "head", "rightArm": "body", "leftArm": "body", "rightFore": "rightArm", "leftFore": "leftArm",
       "rightHand": "rightFore", "leftHand": "leftFore", "rightFing": "rightHand", "leftFing": "leftHand"}

NLOBE = 14                                 # the bulb's lobes round its upright axis


CRAN = dict(c=(0.0, 3.6, 0.0), r=(8.2, 9.4, 8.0))     # the bulb (cranium) ellipsoid, head frame
JAWE = dict(c=(0.0, -7.0, 0.6), r=(7.0, 6.6, 6.6))    # the lower jaw's
NLOBE = 12                                             # lobes round the upright axis (= tiles per row)


def lobes(part):
    """the bulb's surface: white lobes like a garlic's (one per tile), each rounding into lavender toward the dark
    meridian crease between it and the next; a dark rim and a white ring of lobe round the eye's socket; the faces that
    look into the mouth are the palate / the floor of the mouth"""
    e_ = CRAN if part != "jaw" else JAWE
    shp = ell(HL(*e_["c"]), [X, U, F], list(e_["r"]))
    cf = e_["c"][2]

    def fn(p, n, lp):
        x, u, f = hq(p)
        nn = shp(p)
        de = math.hypot(x - EX, u - EU)
        if part != "jaw" and de < RH and f > EF - 0.6:
            return None                           # the bore the eye shows through
        c = lit(nn)
        th = math.atan2(x, f - cf) / (2 * math.pi) * NLOBE + 0.5
        k = th - math.floor(th)                   # 0 .. 1 across one lobe
        e = abs(k - 0.5) * 2                      # 1 at its edges
        c = _mix(c, _mix(SHD, DEEP, 0.35), 0.6 * sm(0.45, 1.0, e))
        rho = max(1.0, math.hypot(x, f - cf))
        if e > 1 - (0.17 / rho) / (math.pi / NLOBE):
            c = _mix(c, INK, 0.75)
        if part != "jaw":
            if de < RH + 0.45:
                c = _mix(INK, DEEP, sm(RH, RH + 0.45, de))      # the socket's dark rim
            elif de < RH + 1.5:
                c = _mix(_mix(HI, MID, 0.3 * sm(0, 1, -dot(nn, LIGHT))), c, sm(RH + 1.05, RH + 1.5, de))  # the white ring
        if part == "lipU" and u < -1.5 and dot(n, U) < -0.3:
            c = _mix(c, GUM2, 0.7)                               # the lip's pink inner rim
        if part == "lipL" and u > -6.4 and dot(n, U) > 0.3:
            c = _mix(c, GUM2, 0.7)
        return spots(p, c, 0.09, seed=7 if part != "jaw" else 8)
    return fn


def shell(m, e_, rows, bones, part_of, down=False, thick=2.2, cap=True):
    """an ellipsoid shell of flat tiles laid tangent to it (a low-poly sphere): NLOBE tiles round each row, each tile
    one lobe; rows = polar bands in degrees from the top pole (or from the bottom one, `down`)"""
    c0, (rx, ru, rf) = e_["c"], e_["r"]
    sg = -1 if down else 1

    def P(ph, th):
        ph, th = math.radians(ph), math.radians(th)
        return [c0[0] + rx * math.sin(ph) * math.sin(th), c0[1] + sg * ru * math.cos(ph), c0[2] + rf * math.sin(ph) * math.cos(th)]
    for r0, r1 in rows:
        for i in range(NLOBE):
            th = i * 360.0 / NLOBE
            th_ = (th + 180) % 360 - 180
            bone = bones(r0, th_)
            a, b = P(r0, th), P(r1, th)
            mid = [(a[j] + b[j]) / 2 for j in range(3)]
            l, r = P((r0 + r1) / 2, th - 180.0 / NLOBE), P((r0 + r1) / 2, th + 180.0 / NLOBE)
            wdt = math.dist(l, r) * 1.16 + 0.3
            hgt = math.dist(a, b) + 0.7
            dm = [b[j] - a[j] for j in range(3)]
            dw = [r[j] - l[j] for j in range(3)]
            nrm = S.norm(S.vcross(dw, dm))
            out = [mid[j] - c0[j] for j in range(3)]
            if dot(nrm, out) < 0:
                nrm = S.mul(nrm, -1)
            cen = [mid[j] + nrm[j] * (0.25 - thick / 2) for j in range(3)]
            w = S.add(S.mul(X, dw[0]), S.mul(F, dw[2]))
            d = S.add(S.mul(X, dm[0]), S.add(S.mul(U, dm[1]), S.mul(F, dm[2])))
            sbox(m, bone, HL(*cen), [wdt, hgt, thick], lobes(part_of(bone)), d, w)
    if cap:
        ph = rows[0][0]
        rr = max(rx, rf) * math.sin(math.radians(ph)) * 1.1 + 0.4
        cu = c0[1] + sg * (ru * math.cos(math.radians(ph)) - 0.9)
        for sp in (0, 45):
            sbox(m, bones(0, 0), HL(c0[0], cu, c0[2]), [2 * rr * 0.83, 2.0, 2 * rr * 0.83], lobes(part_of(bones(0, 0))), U, X, spin=sp)


def octa(m, bone, center, ra, rb, L, fn, d, width, hires=2, bars=4):
    """a round prism of length L along d (radii ra across `width`, rb through): `bars` boxes crossed at even angles,
    each giving two opposite faces of the polygon (4 bars: an octagon, 3: a hexagon)"""
    for k_ in range(bars):
        sp = 180.0 / bars * k_
        a = math.radians(sp)
        r = 1.0 / math.sqrt((math.cos(a) / ra) ** 2 + (math.sin(a) / rb) ** 2)
        sbox(m, bone, center, [2 * r, L, 2 * r * math.tan(math.pi / (2 * bars)) * 1.04], fn, d, width, hires, spin=sp)


def hbox(m, bone, x, u, f, size, fn, hires=2, wdir=None):
    """a box in the head's frame (its height along the head's up), optionally turned to run along wdir (x, f)"""
    w = X if wdir is None else S.norm(S.add(S.mul(X, wdir[0]), S.mul(F, wdir[1])))
    sbox(m, bone, HL(x, u, f), size, fn, U, w, hires)


def arc_parts(r_front, f_front, x_turn, f_back):
    """the front and the two side pieces of a U-shaped arc (teeth rows, lips) round the maw, seen from above:
    (centre x, centre f, length, width direction) - each piece's painted front faces outward"""
    out = [(0.0, f_front, 2 * x_turn, (1, 0))]
    for s_ in (1, -1):
        dx, df = r_front - x_turn, f_back - f_front
        L = math.hypot(dx, df)
        out.append((s_ * (x_turn + dx / 2), f_front + df / 2, L, (dx / L, s_ * df / L) if s_ > 0 else (dx / L, -df / L)))
    return out


def teeth_fn(width, height, n, seed, lower=False, gum=1.0):
    """painted in the plate's own frame: the pink gum band (scalloped between the teeth), long pointed fangs of
    uneven length, ivory with a shaded flank and a fine dark outline; cut out between them"""
    tw = width / n

    def fn(p, nrm, lp):
        x, y = lp[0], lp[1]
        if lower:
            y = -y
        top = height / 2
        k = int(math.floor((x + width / 2) / tw))
        k = max(0, min(n - 1, k))
        cx = -width / 2 + (k + 0.5) * tw
        dx = x - cx
        L = (height - gum) * (0.62 + 0.38 * _h(k, seed, 3)) * (1.0 if (k % 2 == 0) else 0.82)
        g = top - gum - 0.25 * math.cos(math.pi * dx / tw * 2)      # the gum line arches between teeth
        if y > g:
            return _mix(GUM, GUM2, sm(top, g, y) * 0.8 + 0.2 * (abs(dx) / tw))
        s = (g - y) / L                                              # 0 at the root .. 1 at the tip
        if s > 1:
            return None
        half = tw * 0.46 * (1 - s) ** 0.85
        if abs(dx) > half:
            return None
        if abs(dx) > half - 0.13:
            return TOOTH3
        c = TOOTH if dx < half * 0.15 else TOOTH2
        return _mix(c, TOOTH2, 0.4 * sm(0.35, 0.0, s))
    return fn


def lip_fn(lower=False):
    """a lip: a fat lobe rolled round the maw - white on top, rolling into lavender, a pink-red inner edge"""
    def fn(p, n, lp):
        x, u, f = hq(p)
        nn = S.norm(S.add(n, S.mul(U, -0.5 if lower else 0.5)))
        c = lit(S.norm(S.add(nn, S.mul(F, 0.6))))
        edge = (lp[1] > 0) if lower else (lp[1] < 0)
        dd = abs(lp[1]) / max(0.5, 1.2)
        if edge and dd > 0.72:
            c = _mix(c, GUM2, 0.75)
        elif edge and dd > 0.58:
            c = _mix(c, INK, 0.7)
        return spots(p, c, 0.07, seed=11)
    return fn


def _head(k):
    m = k.m
    # ---- the bulb and the lower jaw: shells of tangent tiles, one lobe each. The bulb's lowest front tiles are the
    # upper lip (bone lipU: they lift in a snarl), the jaw's highest front tiles the lower lip (lipL)
    shell(m, CRAN, ((22, 50), (50, 78), (78, 104), (104, 126)), lambda r0, th: "lipU" if r0 >= 104 and abs(th) < 70 else "head",
          lambda b_: "lipU" if b_ == "lipU" else "cran")
    shell(m, JAWE, ((24, 62), (62, 99)), lambda r0, th: "lipL" if r0 >= 62 and abs(th) < 70 else "jaw",
          lambda b_: "lipL" if b_ == "lipL" else "jaw", down=True)
    # the roof and the floor of the mouth (they close the shells)
    hbox(m, "head", 0, -1.4, 0.4, [12.4, 0.6, 12.0], lambda p, n, lp: _mix(THROAT2, THROAT, sm(5, -3, hq(p)[2])) if dot(n, U) < 0 else SHD)
    hbox(m, "jaw", 0, -6.3, 0.6, [11.2, 0.6, 11.2], lambda p, n, lp: _mix(GUM2, THROAT, sm(5, -3, hq(p)[2])) if dot(n, U) > 0 else SHD)
    # ---- inside the maw: the dark throat at its back, the cheek walls, the tongue on the floor
    hbox(m, "head", 0, -4.4, -1.8, [11.2, 7.6, 0.5], lambda p, n, lp: _mix(THROAT, (14, 2, 6), sm(-1, 3, -lp[1]) * 0.6 + 0.4 * (abs(lp[0]) > 4)))
    cheek_skin = skin(ell(HL(0, -3.5, 0), [X, U, F], [7.0, 6.0, 7.0]), 0.08, seed=12)
    for s_ in (1, -1):
        hbox(m, "head", s_ * 5.9, -4.8, 0.8, [0.5, 7.2, 4.4],
             lambda p, n, lp, s_=s_: cheek_skin(p, n, lp) if dot(n, X) * s_ > 0.9 else _mix(THROAT2, THROAT, sm(3, -2, hq(p)[2])))
    tg = lambda p, n, lp: _mix(TONGUE, TONGUE2, sm(0.3, 1.0, abs(lp[0]) / 2.2) * 0.8) if abs(lp[0]) > 0.18 else TONGUE2  # noqa: E731
    hbox(m, "tongue", 0, -5.7, 1.4, [4.6, 1.2, 5.6], tg, wdir=(1, 0))
    hbox(m, "tongue", 0, -5.4, 4.3, [3.8, 1.1, 1.8], tg, wdir=(1, 0))
    # ---- the fangs: an upper and a lower row, each a U round the maw (front + two sides), interlocking
    for (x, f, L, wd), n in zip(arc_parts(6.3, 6.5, 3.6, 2.2), (5, 3, 3)):
        hbox(m, "head", x, -3.1, f, [L + 0.3, 5.0, 0.25], teeth_fn(L + 0.3, 5.0, n, 1 + int(f)), hires=4, wdir=wd)
    for (x, f, L, wd), n in zip(arc_parts(6.0, 6.15, 3.4, 2.0), (4, 3, 3)):
        hbox(m, "jaw", x, -5.3, f, [L + 0.3, 5.0, 0.25], teeth_fn(L + 0.3, 5.0, n, 7 + int(f), lower=True), hires=4, wdir=wd)
    _eye(k)
    _crown(k)
    _hair(k)


def _eye(k):
    """the great eye: a white eyeball behind a round bore in the front of the bulb, the iris and pupil on a disc of
    their own (it looks round and dilates), two lids that roll about the eyeball's centre to close it"""
    m = k.m

    def white(p, n, lp):
        x, u, f = hq(p)
        de = math.hypot(x - EX, u - EU) / RH
        if dot(n, F) < 0.9:
            return SCL2
        c = _mix(SCLERA, SCL2, sm(0.55, 1.0, de))
        return _mix(c, (226, 170, 182), 0.5 * sm(0.86, 1.0, de))
    hbox(m, "eye", EX, EU, EF + 2.4, [2 * ER, 2 * ER, 1.0], white)

    def iris(p, n, lp):
        r = math.hypot(lp[0], lp[1])
        if r > 1.66:
            return None
        if r > 1.42:
            return _mix(IRIS2, INK, 0.5)
        if math.hypot(lp[0] + 0.3, lp[1] - 0.34) < 0.2:
            return (255, 255, 255)                                    # the gleam
        if r < 0.74:
            return PUPIL if r < 0.66 else _mix(PUPIL, IRIS2, 0.6)
        a = math.atan2(lp[1], lp[0])
        streak = 0.2 * (0.5 + 0.5 * math.sin(a * 14))
        return _mix(IRIS, IRIS2, sm(0.8, 1.42, r) * 0.8 + streak * sm(0.8, 1.3, r))
    hbox(m, "iris", EX, EU, EF + 3.0, [3.5, 3.5, 0.25], iris, hires=8)

    def lid(upper):
        def fn(p, n, lp):
            x, u, f = hq(p)
            xr, ur = (x - EX) / RH, u - EU
            de = math.hypot(x - EX, ur)
            if de > RH + 0.3:
                return None
            e = (-0.35 - 0.95 * xr * xr) if upper else (0.15 + 0.95 * xr * xr)   # the lid's edge (upper: an arch)
            dist = (ur - e) if upper else (e - ur)
            if dist < 0:
                return None
            if dist < 0.2:
                return INK                                            # the lash line
            c = lit(S.norm(S.add(F, S.mul(U, 0.35 * (1 if upper else -1) + 0.4 * ur / RH))))
            if dist < 0.6:
                c = _mix(c, SHD, 0.55)                                # the rolled rim of the lid
            return _mix(c, DEEP, 0.6 * sm(RH - 0.6, RH + 0.2, de))   # shaded into the socket
        return fn
    hbox(m, "lidU", EX, EU + 1.4, EF + 3.5, [2 * RH + 0.8, 3.6, 0.25], lid(True), hires=4)
    hbox(m, "lidL", EX, EU - 1.4, EF + 3.2, [2 * RH + 0.8, 3.6, 0.25], lid(False), hires=4)


def _crown(k):
    """fat white tendrils curling up and back out of the top of the bulb, spotted, their tips rolled over"""
    m = k.m
    for j, (phi, ln_, up) in enumerate(((-62, 0.85, 0.9), (-28, 1.0, 1.15), (0, 1.1, 1.3), (28, 1.0, 1.15), (62, 0.85, 0.9))):
        a = math.radians(phi)
        sa, ca = math.sin(a), math.cos(a)
        b0 = HL(sa * 4.4, 10.4 - abs(sa) * 1.2, -1.5 * ca)
        o = S.norm(S.add(S.mul(X, sa * 0.9), S.mul(F, -1.0)))
        R_ = 3.6 * ln_
        pts = [S.add(b0, S.add(S.mul(o, R_ * (1 - math.cos(math.radians(al)))), S.mul(U, R_ * up * math.sin(math.radians(al)))))
               for al in (0, 55, 110, 165, 215)]
        shp = caps(pts)
        for q in range(len(pts) - 1):
            r = 2.0 - 0.36 * q
            d = S.sub(pts[q + 1], pts[q])
            c = S.add(pts[q], S.mul(d, 0.5))
            if q < 2:
                octa(m, "crown", c, r, r, S.length(d) + 1.0 * r, skin(shp, 0.14, seed=30 + j), d, X, bars=3)
            else:
                sbox(m, "crown", c, [2 * r * 0.9, S.length(d) + 1.0 * r, 2 * r * 0.9], skin(shp, 0.14, seed=30 + j), d, X, spin=45)


def hair_fn(L, wdt, last, seed):
    """black hair: strands painted down the lock (a soft violet sheen across it), the end cut ragged into strands"""
    def fn(p, n, lp):
        x, y = lp[0], lp[1]
        t = (L / 2 - y) / L                                   # 0 at the top .. 1 at the end
        if last:
            cut = 0.55 + 0.32 * abs(math.sin(x * 1.7 + seed)) + 0.12 * abs(math.sin(x * 4.3 + seed * 2))
            if t > cut:
                return None
        sheen = 0.5 + 0.5 * math.sin(x * 2.2 + seed * 1.3)
        c = _mix(HAIR, HAIR3, 0.55 * sheen * sm(-0.2, 0.6, dot(n, LIGHT) + 0.3))
        if abs(math.sin(x * 5.1 + seed)) > 0.9:
            c = _mix(c, HAIR2, 0.8)
        return c
    return fn


def _hair(k):
    """long black hair: a heavy mass falling from the back of the bulb over her hunched back (three broad locks, the
    side ones wrapping round her shoulders), and locks hanging beside the head; strands painted, ends ragged"""
    m = k.m
    cols = [(0, [HL(0, 2.2, -7.0), V(0, 37.6, -0.6), V(0, 32.0, 6.4), V(0, 20.5, 10.6)], 9.6, X),
            (1, [HL(4.8, 1.6, -6.2), V(8.0, 36.2, 0.4), V(10.0, 30.2, 4.8), V(11.2, 19.0, 6.6)], 7.4, S.norm(V(0.82, 0, -0.57))),
            (-1, [HL(-4.8, 1.6, -6.2), V(-8.0, 36.2, 0.4), V(-10.0, 30.2, 4.8), V(-11.2, 19.0, 6.6)], 7.4, S.norm(V(0.82, 0, 0.57)))]
    for j, pts, wdt, w in cols:
        for i in range(3):
            a, b = pts[i], pts[i + 1]
            d = S.sub(b, a)
            L = S.length(d) + 1.6
            sbox(m, "hair", S.add(a, S.mul(d, 0.5)), [wdt - 0.6 * i, L, 0.9], hair_fn(L, wdt, i == 2, 3 + j * 5 + i), d, w)
    for s_ in (1, -1):   # locks beside the head, falling past the jaw
        for j, (xo, fo, ln) in enumerate(((7.4, -2.0, 15.0), (6.4, -4.6, 18.0))):
            a = HL(s_ * xo, 0.5, fo)
            b = S.add(a, V(s_ * 1.2, -ln, 1.5))
            mid = S.add(S.mul(S.add(a, b), 0.5), V(s_ * 0.8, 0, 0))
            for i, (p0, p1) in enumerate(((a, mid), (mid, b))):
                d = S.sub(p1, p0)
                L = S.length(d) + 1.2
                sbox(m, "hair", S.add(p0, S.mul(d, 0.5)), [3.4 - 0.6 * i, L, 0.8], hair_fn(L, 3.4, i == 1, 20 + j + s_), d,
                     S.norm(V(0.3, 0, -s_)))


# ------------------------------------------------------------------ the body
def smoke_fn(shape, seed=1):
    """her black smoke: near-black violet, a soft violet sheen where it faces the light, faint swirling wisps"""
    def fn(p, n, lp):
        nn = shape(p)
        l = dot(nn, LIGHT)
        c = _mix(SMK, SMK2, sm(0.0, 0.8, l))
        w = math.sin(p[0] * 0.9 + p[1] * 0.55 + seed) + math.sin(p[2] * 0.8 - p[1] * 0.4 + seed * 2)
        if abs(w) < 0.07:
            c = _mix(c, SMK3, 0.35)
        return c
    return fn


def _hand(k, hand, fing, wr, pd, s_, q=1.0, ring=False):
    """a big bony hand from the wrist `wr` along `pd`: a broad palm, four long fingers (two joints and a hooked dark
    claw, painted as a cut-out blade) curling over, and the thumb. Fingers on their own bone (pivot at the knuckles)."""
    m = k.m
    pd = S.norm(pd)
    side = S.norm(S.vcross(pd, V(0, 0, 1))) if abs(pd[2]) < 0.9 else X
    if side[0] < 0:
        side = S.mul(side, -1)
    nrm = S.norm(S.vcross(side, pd))         # the back of the hand
    if nrm[1] < 0 and pd[1] > 0.5:
        nrm = S.mul(nrm, -1)
    kn = S.add(wr, S.mul(pd, 5.8 * q))
    palm = caps([S.add(wr, S.mul(pd, 1.0 * q)), S.add(kn, S.mul(pd, -0.8 * q))])
    pc = S.add(wr, S.mul(pd, 3.0 * q))
    sbox(m, hand, pc, [7.0 * q, 6.4 * q, 2.4 * q], skin(palm, 0.1, seed=21), pd, side)
    sbox(m, hand, S.add(pc, S.mul(nrm, 0.3 * q)), [5.4 * q, 7.0 * q, 3.2 * q], skin(palm, 0.1, seed=21), pd, side)
    lens = [(3.8, 3.2), (4.4, 3.8), (4.4, 3.8), (3.6, 3.0)]
    for i in range(4):
        off = (i - 1.5) * 1.75 * q
        sp = (i - 1.5) * 0.2
        base = S.add(kn, S.mul(side, off * s_))
        d1 = S.norm(S.add(pd, S.mul(side, sp * s_)))
        d2 = S.norm(S.add(d1, S.mul(nrm, -0.7)))
        d3 = S.norm(S.add(d1, S.mul(nrm, -1.7)))
        L1, L2 = lens[i][0] * q, lens[i][1] * q
        p1 = S.add(base, S.mul(d1, L1))
        p2 = S.add(p1, S.mul(d2, L2))
        shp = caps([base, p1, p2])
        r = 0.78 * q
        for a, b, rr in ((base, p1, r), (p1, p2, r * 0.88)):
            d = S.sub(b, a)
            sbox(m, fing, S.add(a, S.mul(d, 0.5)), [2 * rr, S.length(d) + rr, 2 * rr], skin(shp, 0.08, seed=30 + i), d, side)
        _claw(m, fing, p2, d3, side, 3.0 * q, 1.2 * q)
        if ring and i == 2:   # Yuta's ring on her left ring finger
            k.glow(fing, S.add(base, S.mul(d1, 1.3 * q)), [2.0 * q, 0.7 * q, 2.0 * q], RING, (255, 255, 255))
    tb = S.add(S.add(wr, S.mul(pd, 2.0 * q)), S.mul(side, -3.6 * q * s_))
    dt = S.norm(S.add(S.add(pd, S.mul(side, -0.8 * s_)), S.mul(nrm, -0.5)))
    t1 = S.add(tb, S.mul(dt, 3.4 * q))
    d = S.sub(t1, tb)
    sbox(m, hand, S.add(tb, S.mul(d, 0.5)), [1.9 * q, S.length(d) + 1.4 * q, 1.9 * q], skin(caps([tb, t1]), 0.08, seed=50), d, side)
    _claw(m, hand, t1, S.norm(S.add(dt, S.mul(nrm, -0.9))), side, 2.6 * q, 1.1 * q)


def _claw(m, bone, root, d, side, L, w):
    """a long hooked claw: a cut-out blade seen side-on (its flat faces along `side`), dark, a lighter back edge"""
    def fn(p, n, lp):
        y = lp[1] + L / 2                       # 0 at the root .. L at the tip
        t = y / L
        hook = 0.32 * w * t * t                 # the tip curls down
        half = w / 2 * (1 - t) ** 0.7
        x = lp[2] + hook
        if t > 1 or abs(x) > half:
            return None
        return CLAW2 if x > half - 0.22 else _mix(CLAW, (20, 16, 28), t)
    c = S.add(root, S.mul(d, L / 2 - 0.3))
    sbox(m, bone, c, [0.6, L, w + 0.8], fn, d, side, hires=4)


def _arm(k, arm, fore, hand, fing, sh, el, wr, pd, s_, q=1.0, ring=False, delt=True, smoke_root=False):
    """shoulder -> elbow -> wrist: a heavy muscled limb (one smooth capsule's shading over all its boxes), the hand"""
    m = k.m
    up = S.norm(S.sub(sh, el))
    out = S.norm(V(s_, 0, 0))
    fwd = S.norm(S.vcross(up, out)) if s_ > 0 else S.norm(S.vcross(out, up))
    if fwd[2] > 0:
        fwd = S.mul(fwd, -1)
    shp = caps([sh, el, wr])

    def muscle(p, nn, c):        # the line between biceps and triceps, down the outer side of the upper arm
        q_ = S.sub(p, sh)
        t = dot(q_, S.mul(up, -1)) / max(1e-3, S.length(S.sub(el, sh)))
        if 0.2 < t < 0.85 and abs(dot(nn, fwd) + 0.15) < 0.09 and dot(nn, out) > 0:
            return _mix(c, INK, 0.55)
        return c
    sk = skin(shp, 0.1, seed=61, extra=muscle)
    if delt:   # the round deltoid capping the shoulder
        dc = S.add(sh, S.mul(out, 0.8 * q))
        ds = ell(dc, axes(up, 0, out), [4.9 * q, 4.6 * q, 4.7 * q])
        octa(m, arm, dc, 4.8 * q, 4.7 * q, 8.6 * q, skin(ds, 0.1, seed=60), fwd, out)
    if smoke_root:
        d = S.sub(el, sh)
        mid = S.add(sh, S.mul(d, 0.25))
        sbox(m, arm, mid, [6.4 * q, S.length(d) * 0.5, 6.4 * q], smoke_fn(shp, 3), d, out)
    d = S.sub(el, sh)
    c = S.add(sh, S.mul(d, 0.5))
    octa(m, arm, c, 3.7 * q, 3.7 * q, S.length(d) + 1.0 * q, sk, d, out)
    sbox(m, arm, S.add(c, S.mul(fwd, 1.6 * q)), [5.0 * q, S.length(d) * 0.62, 3.6 * q], sk, d, out)        # biceps
    sbox(m, fore, S.add(el, S.mul(fwd, -0.4 * q)), [5.0 * q, 4.4 * q, 5.0 * q], sk, d, out)              # the elbow
    fm = S.add(S.mul(el, 0.55), S.mul(wr, 0.45))
    d1, d2 = S.sub(fm, el), S.sub(wr, fm)
    octa(m, fore, S.add(el, S.mul(d1, 0.5)), 3.4 * q, 3.4 * q, S.length(d1) + 1.4 * q, sk, d1, out)
    octa(m, fore, S.add(fm, S.mul(d2, 0.5)), 2.7 * q, 2.6 * q, S.length(d2) + 1.2 * q, sk, d2, out)
    _hand(k, hand, fing, wr, pd, s_, q, ring)


def _torso(k):
    m = k.m
    W, C = V(0, 16, 3.5), V(0, 26.8, -1.8)
    A = S.norm(S.sub(C, W))
    Ft = S.norm(S.vcross(X, A))           # the front of the torso (forward and down)
    if Ft[2] > 0:
        Ft = S.mul(Ft, -1)
    T = lambda t, f=0.0: S.add(W, S.add(S.mul(A, t), S.mul(Ft, f)))  # noqa: E731
    shp = ell(T(10.5, 0.4), [X, A, Ft], [9.0, 12.5, 7.4])

    def ribs(p, nn, c):
        q = S.sub(p, W)
        t, x, fr = dot(q, A), dot(q, X), dot(nn, Ft)
        if t < 3.0 + 1.6 * math.sin(x * 0.9) + 0.8 * math.sin(x * 2.3 + p[2]):     # the belly turns to smoke
            return _mix(SMK, SMK2, 0.3 * sm(0.4, 1.0, dot(nn, LIGHT)))
        if fr > -0.35 and 4.0 < t < 15.6 and abs(x) > 1.0:
            r = (t + 0.05 * x * x) / 2.9
            kk = r - math.floor(r)
            if kk < 0.13:
                return _mix(c, INK, 0.7)                         # the groove under each rib
            if kk < 0.45:
                return _mix(c, HI, 0.45 * sm(0.13, 0.25, kk))    # the rib's lit ridge
            return _mix(c, SHD, 0.3 * sm(0.45, 1.0, kk))
        if fr > 0.2 and abs(x) < 0.45 and 3.6 < t < 16:
            return _mix(c, INK, 0.6)                             # the sternum line
        return c
    sk = skin(shp, 0.1, seed=3, extra=ribs)
    for t0, t1, a, b, fs in ((-1.5, 4.8, 5.6, 5.0, 0.0), (4.2, 9.4, 7.0, 6.0, 0.4), (8.8, 14.6, 8.4, 6.8, 0.6),
                             (14.0, 18.4, 8.8, 6.2, 0.2), (17.8, 20.6, 6.8, 4.8, -0.4)):
        octa(m, "body", T((t0 + t1) / 2, fs), a, b, t1 - t0 + 0.6, sk, A, X)
    # the neck, thick and thrust forward
    n0, n1 = V(0, 30.5, -3.0), V(0, 33.6, -9.6)
    d = S.sub(n1, n0)
    octa(m, "body", S.add(n0, S.mul(d, 0.5)), 4.4, 4.4, S.length(d) + 3.0, skin(caps([n0, n1]), 0.08, seed=8), d, X)


def _tail(k):
    """below the belly she turns to black smoke trailing off in a tail that curls over the ground"""
    m = k.m
    tp = [V(0, 15.5, 3), V(0, 10, 5), V(0.5, 4.5, 8)]
    shp = caps(tp)
    for a, b, r in ((tp[0], tp[1], 5.4), (tp[1], tp[2], 4.4)):
        d = S.sub(b, a)
        octa(m, "tail", S.add(a, S.mul(d, 0.5)), r, r, S.length(d) + 2.0, smoke_fn(shp, 1), d, X)
    tp2 = [V(0.5, 4.5, 8), V(-1.5, 2.2, 13), V(1.5, 1.8, 18), V(4.5, 3.0, 21.5)]
    shp2 = caps(tp2)
    for i, r in enumerate((3.4, 2.4, 1.4)):
        a, b = tp2[i], tp2[i + 1]
        d = S.sub(b, a)
        sbox(m, "tail2", S.add(a, S.mul(d, 0.5)), [2 * r, S.length(d) + r, 2 * r], smoke_fn(shp2, 2 + i), d, X)


def _rika():
    k = Shade(PIV, PAR)
    _tail(k)
    _torso(k)
    _head(k)
    for s_, arm, fore, hand, fing in ((1, "rightArm", "rightFore", "rightHand", "rightFing"), (-1, "leftArm", "leftFore", "leftHand", "leftFing")):
        _arm(k, arm, fore, hand, fing, PIV[arm], PIV[fore], PIV[hand], V(0, -0.58, -0.82), s_, 1.0, ring=(s_ == -1))
    k.pool(11)
    return k


def rika():
    return _rika().m


def rika_glow():
    return _rika().g


# ------------------------------------------------------------------ the partial manifestation: one giant arm
ARM_PIV = {"root": [0, 0, 0], "pool": [0, 0, 0], "arm": [0, 3, 0], "fore": [0.6, 17, -0.6], "hand": [0, 30, -2.2], "fing": [0, 36, -4.4]}
ARM_PAR = {"pool": "root", "arm": "root", "fore": "arm", "hand": "fore", "fing": "hand"}


def _rika_arm():
    """Rika's arm tearing up out of the black pool behind Yuta, in the same style as her full manifestation: black
    smoke at its root turning into the pale muscled upper arm, the elbow, the heavy forearm and her big clawed hand,
    the long fingers hooked forward, the ring on her finger. It rises straight up (y up), the hand at the top."""
    k = Shade(ARM_PIV, ARM_PAR)
    base = caps([V(0, 0, 0), V(0, 6.5, 0)])
    octa(k.m, "arm", V(0, 3.0, 0), 5.6, 5.6, 6.4, smoke_fn(base, 11), V(0, 1, 0), X)
    _arm(k, "arm", "fore", "hand", "fing", V(0, 4.5, 0), ARM_PIV["fore"], ARM_PIV["hand"], V(0, 0.82, -0.58), 1, 1.3, ring=True,
         delt=False, smoke_root=True)
    k.pool(7)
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
U16 = 1.8   # animation positions are in the scaled geometry's units: model units x size


def _rika_anims():
    """Timed to her brain in main.js (PET[CR.rika]): atk1 / atk2 land at 0.3 s (tick 6), the grab slams down at 0.45 s
    (tick 9), the roar peaks at 0.45 s. Rest pose = the model as built (hunched, the hands on the ground, the eye shut,
    the maw in a closed grin). Every one-shot ends at rest (appear holds its last frame for her whole life).

    The mouth: jaw (+x drops it open), lipU (-x lifts the upper lip off the gums: a snarl), lipL (+x pulls the lower lip
    down), tongue. The eye: lidU (-x rolls the upper lid up), lidL (+x rolls the lower lid down) - both about the
    eyeball's centre, so the eye opens in an almond that grows round; eye (scale: it swells), iris (position: it looks
    round; scale: the pupil dilates)."""
    OPEN_U, OPEN_L = -64.0, 74.0                 # the lids fully open
    P = lambda x, y: [round(-x * U16, 2), round(y * U16, 2), 0]  # noqa: E731  (an iris offset in model units: x to her left)

    def idle(ph):  # heavy breathing, a slow sway, the jaw working, the lips twitching, the tendrils and the hair drifting
        br = sinw(ph, 1, 2)
        tw = max(0.0, math.sin(2 * math.pi * (ph * 2 + 0.15))) ** 6        # a twitch of the upper lip, twice a cycle
        return {"root": {"position": [sinw(ph, 0.6, 1, 0.25), 0.8 + sinw(ph, 0.8, 2), 0]},
                "body": {"rotation": [2 * br, sinw(ph, 3, 1, 0.2), sinw(ph, 2.5, 1, 0.25)],
                         "scale": [1 + 0.025 * br, 1 + 0.012 * br, 1 + 0.03 * br]},
                "head": {"rotation": [-2 * br + sinw(ph, 2, 1, 0.1), sinw(ph, 8, 1, 0.3), sinw(ph, 4, 1, 0.6)]},
                "jaw": {"rotation": [3.5 + 3.5 * br + sinw(ph, 1.2, 3), 0, 0]},
                "lipU": {"rotation": [-2 - 2 * br - 9 * tw, 0, 0]},
                "lipL": {"rotation": [1.5 + 1.5 * br, 0, 0]},
                "tongue": {"rotation": [sinw(ph, 4, 2, 0.3), sinw(ph, 3, 1), 0]},
                "lidU": {"rotation": [sinw(ph, 1.2, 4), 0, 0]},
                "crown": {"rotation": [sinw(ph, 6, 1, 0.4), sinw(ph, 4, 1, 0.1), sinw(ph, 5, 1, 0.6)]},
                "hair": {"rotation": [sinw(ph, 4, 1, 0.5), sinw(ph, 2, 1, 0.2), sinw(ph, 3, 1, 0.7)]},
                "rightArm": {"rotation": [-1.5 * br, 0, sinw(ph, 2, 1, 0.3)]}, "leftArm": {"rotation": [-1.5 * br, 0, -sinw(ph, 2, 1, 0.3)]},
                "rightFore": {"rotation": [sinw(ph, 2, 1, 0.2), 0, 0]}, "leftFore": {"rotation": [sinw(ph, 2, 1, 0.7), 0, 0]},
                "rightFing": {"rotation": [sinw(ph, 10, 2), 0, 0]}, "leftFing": {"rotation": [sinw(ph, 10, 2, 0.5), 0, 0]},
                "tail": {"rotation": [sinw(ph, 4, 1, 0.1), sinw(ph, 10), 0]},
                "tail2": {"rotation": [sinw(ph, 8, 1, 0.3), sinw(ph, 20, 1, 0.25), 0]}}

    def walk(ph):  # lumbering on: a deeper lean, the shoulders rolling, the long arms swinging, the jaw hanging loose
        sw = sinw(ph, 1)
        return {"root": {"position": [0, 1.2 + 1.4 * abs(math.sin(2 * math.pi * ph)), 0]},
                "body": {"rotation": [8 + sinw(ph, 2, 2), sinw(ph, 7), sinw(ph, 5)]},
                "head": {"rotation": [-6 + sinw(ph, 3, 2), -sinw(ph, 7), -sinw(ph, 3)]},
                "jaw": {"rotation": [7 + sinw(ph, 4, 2, 0.15), 0, 0]},
                "lipU": {"rotation": [-4 + sinw(ph, 2, 2), 0, 0]}, "lipL": {"rotation": [3, 0, 0]},
                "tongue": {"rotation": [sinw(ph, 5, 2, 0.4), 0, 0]},
                "crown": {"rotation": [6 + sinw(ph, 6, 2, 0.2), 0, sinw(ph, 6)]},
                "hair": {"rotation": [8 + sinw(ph, 4, 2, 0.2), 0, sinw(ph, 4, 1, 0.2)]},
                "rightArm": {"rotation": [-26 * sw - 4, 0, 4]}, "leftArm": {"rotation": [26 * sw - 4, 0, -4]},
                "rightFore": {"rotation": [-10 - 10 * max(0.0, sw), 0, 0]}, "leftFore": {"rotation": [-10 - 10 * max(0.0, -sw), 0, 0]},
                "rightHand": {"rotation": [16 * sw, 0, 0]}, "leftHand": {"rotation": [-16 * sw, 0, 0]},
                "rightFing": {"rotation": [12 + 10 * sw, 0, 0]}, "leftFing": {"rotation": [12 - 10 * sw, 0, 0]},
                "tail": {"rotation": [10 + sinw(ph, 5), sinw(ph, 16), 0]},
                "tail2": {"rotation": [14 + sinw(ph, 8, 1, 0.3), sinw(ph, 28, 1, 0.25), 0]}}
    # atk1: a snarl as the right claw rears high, the maw opening; raked down and across - the jaw SNAPS shut (a bite)
    atk1 = anim(0.6, {
        "root": {"position": track([(0, Z), (0.18, [0, 3.0, 0], "out"), (0.3, [0, -0.6, -2.0], "in"), (0.6, Z)])},
        "rightArm": R((0, Z), (0.18, [-104, 14, 26], "out"), (0.3, [-40, -10, -22], "in"), (0.42, [-30, -12, -24]), (0.6, Z)),
        "rightFore": R((0, Z), (0.18, [-40, 0, 0]), (0.3, [-8, 0, 0], "in"), (0.6, Z)),
        "rightHand": R((0, Z), (0.18, [-30, 0, 0]), (0.3, [30, 0, 0], "in"), (0.6, Z)),
        "rightFing": R((0, Z), (0.18, [-30, 0, 0]), (0.3, [40, 0, 0], "in"), (0.6, Z)),
        "leftArm": R((0, Z), (0.18, [-12, 0, -10]), (0.3, [8, 0, -6]), (0.6, Z)),
        "body": R((0, Z), (0.18, [-12, 22, 6], "out"), (0.3, [14, -18, -4], "in"), (0.42, [12, -16, -3]), (0.6, Z)),
        "head": R((0, Z), (0.18, [-12, -12, 0]), (0.3, [4, 14, 0], "in"), (0.6, Z)),
        "jaw": R((0, Z), (0.08, [6, 0, 0]), (0.2, [38, 0, 0], "out"), (0.26, [40, 0, 0]), (0.31, [-2, 0, 0], "in"), (0.36, [3, 0, 0]), (0.6, Z)),
        "lipU": R((0, Z), (0.12, [-22, 0, 0], "out"), (0.26, [-26, 0, 0]), (0.34, [-8, 0, 0]), (0.6, Z)),
        "lipL": R((0, Z), (0.12, [14, 0, 0], "out"), (0.26, [16, 0, 0]), (0.34, [4, 0, 0]), (0.6, Z)),
        "tongue": R((0, Z), (0.2, [-14, 0, 0]), (0.3, [6, 0, 0]), (0.6, Z)),
        "crown": R((0, Z), (0.18, [-10, 0, 0]), (0.34, [12, 0, 0]), (0.6, Z)),
        "hair": R((0, Z), (0.18, [-10, 0, 0]), (0.34, [12, 0, 0]), (0.6, Z)),
        "tail": R((0, Z), (0.3, [10, -20, 0]), (0.6, Z)),
    })
    # atk2: a wide grin as the left claw swings out, then a backhand rake across, the body twisting - and a bite
    atk2 = anim(0.6, {
        "root": {"position": track([(0, Z), (0.18, [0, 2.0, 0], "out"), (0.3, [0, -0.4, -1.6], "in"), (0.6, Z)])},
        "leftArm": R((0, Z), (0.18, [-46, 10, 72], "out"), (0.3, [-58, -10, -24], "in"), (0.42, [-54, -12, -28]), (0.6, Z)),
        "leftFore": R((0, Z), (0.18, [-30, 0, 0]), (0.3, [-6, 0, 0], "in"), (0.6, Z)),
        "leftHand": R((0, Z), (0.18, [-20, 0, 0]), (0.3, [24, 0, 0], "in"), (0.6, Z)),
        "leftFing": R((0, Z), (0.18, [-30, 0, 0]), (0.3, [40, 0, 0], "in"), (0.6, Z)),
        "rightArm": R((0, Z), (0.18, [-8, 0, 14]), (0.3, [-14, 0, 8]), (0.6, Z)),
        "body": R((0, Z), (0.18, [0, -26, -6], "out"), (0.3, [10, 26, 4], "in"), (0.42, [9, 22, 3]), (0.6, Z)),
        "head": R((0, Z), (0.18, [-8, 14, -6]), (0.3, [-4, -14, 4]), (0.6, Z)),
        "jaw": R((0, Z), (0.16, [8, 0, 0]), (0.25, [30, 0, 0], "out"), (0.31, [0, 0, 0], "in"), (0.6, Z)),
        "lipU": R((0, Z), (0.14, [-16, 0, 0], "out"), (0.3, [-20, 0, 0]), (0.6, Z)),
        "lipL": R((0, Z), (0.14, [16, 0, 0], "out"), (0.3, [12, 0, 0]), (0.6, Z)),
        "crown": R((0, Z), (0.18, [0, 0, 12]), (0.3, [0, 0, -12]), (0.6, Z)),
        "hair": R((0, Z), (0.18, [0, 0, 10]), (0.3, [0, 0, -12]), (0.6, Z)),
        "tail": R((0, Z), (0.3, [8, 24, 0]), (0.6, Z)),
    })
    # grab (pose 4): both hands raised over her head, the eye half open in a glare, the maw gaping, the tongue lolling -
    # then slammed down together onto the foe, the jaw clamping shut
    grab = anim(0.9, {
        "root": {"position": track([(0, Z), (0.3, [0, 4.0, 1.5], "out"), (0.45, [0, -1.5, -4.0], "in"), (0.7, [0, -1.0, -3.5]), (0.9, Z)])},
        "body": R((0, Z), (0.3, [-22, 0, 0], "out"), (0.45, [22, 0, 0], "in"), (0.7, [18, 0, 0]), (0.9, Z)),
        "head": R((0, Z), (0.3, [-14, 0, 0]), (0.45, [-4, 0, 0]), (0.9, Z)),
        "jaw": R((0, Z), (0.3, [46, 0, 0], "out"), (0.46, [44, 0, 0]), (0.56, [-2, 0, 0], "in"), (0.62, [3, 0, 0]), (0.9, Z)),
        "lipU": R((0, Z), (0.25, [-26, 0, 0], "out"), (0.5, [-24, 0, 0]), (0.62, [-6, 0, 0]), (0.9, Z)),
        "lipL": R((0, Z), (0.25, [18, 0, 0], "out"), (0.5, [16, 0, 0]), (0.62, [4, 0, 0]), (0.9, Z)),
        "tongue": R((0, Z), (0.3, [-22, 0, 0], "out"), (0.5, [-18, 0, 0]), (0.62, Z)),
        "lidU": R((0, Z), (0.22, [OPEN_U * 0.45, 0, 0], "out"), (0.7, [OPEN_U * 0.42, 0, 0]), (0.9, Z)),
        "lidL": R((0, Z), (0.22, [OPEN_L * 0.4, 0, 0], "out"), (0.7, [OPEN_L * 0.38, 0, 0]), (0.9, Z)),
        "iris": {"position": track([(0, Z), (0.3, P(0, 0.25)), (0.45, P(0, -0.5)), (0.9, Z)]),
                 "scale": track([(0, 1.0), (0.3, 0.8), (0.9, 1.0)])},
        "rightArm": R((0, Z), (0.3, [-118, 0, -10], "out"), (0.45, [-30, 0, -12], "in"), (0.7, [-26, 0, -12]), (0.9, Z)),
        "leftArm": R((0, Z), (0.3, [-118, 0, 10], "out"), (0.45, [-30, 0, 12], "in"), (0.7, [-26, 0, 12]), (0.9, Z)),
        "rightFore": R((0, Z), (0.3, [-30, 0, 0]), (0.45, [-4, 0, 0], "in"), (0.9, Z)),
        "leftFore": R((0, Z), (0.3, [-30, 0, 0]), (0.45, [-4, 0, 0], "in"), (0.9, Z)),
        "rightFing": R((0, Z), (0.3, [-40, 0, 0]), (0.45, [10, 0, 0]), (0.55, [60, 0, 0]), (0.75, [60, 0, 0]), (0.9, Z)),
        "leftFing": R((0, Z), (0.3, [-40, 0, 0]), (0.45, [10, 0, 0]), (0.55, [60, 0, 0]), (0.75, [60, 0, 0]), (0.9, Z)),
        "crown": R((0, Z), (0.3, [-14, 0, 0]), (0.45, [16, 0, 0]), (0.9, Z)),
        "hair": R((0, Z), (0.3, [-14, 0, 0]), (0.45, [16, 0, 0]), (0.9, Z)),
        "tail": R((0, Z), (0.3, [-10, 0, 0]), (0.45, [14, 0, 0]), (0.9, Z)),
    })
    # special (pose 3): the ROAR - the great eye snaps open (the lids roll back, the eye swells, the pupil shrinks to a
    # point and trembles), she rears up, the head thrown back, the maw gaping its widest, the lips peeled off the gums,
    # the tongue thrust out, the arms flung wide, shaking; then the eye slowly closes again
    shake = [(0.3 + 0.07 * i, 3 if i % 2 else -3) for i in range(1, 8)]
    special = anim(1.0, {
        "root": {"position": track([(0, Z), (0.3, [0, 5.0, 2.0], "out"), (0.8, [0, 5.0, 2.0]), (1.0, Z)])},
        "body": R((0, Z), (0.3, [-26, 0, 0], "out"), *[(t, [-28, 0, v]) for t, v in shake], (0.9, [-14, 0, 0]), (1.0, Z)),
        "head": R((0, Z), (0.3, [-22, 0, 0], "out"), *[(t, [-24, v * 1.6, 0]) for t, v in shake], (1.0, Z)),
        "jaw": R((0, Z), (0.1, [10, 0, 0]), (0.32, [60, 0, 0], "out"), (0.82, [62, 0, 0]), (1.0, Z)),
        "lipU": R((0, Z), (0.25, [-32, 0, 0], "out"), (0.82, [-30, 0, 0]), (1.0, Z)),
        "lipL": R((0, Z), (0.25, [24, 0, 0], "out"), (0.82, [22, 0, 0]), (1.0, Z)),
        "tongue": R((0, Z), (0.3, [-26, 0, 0], "out"), (0.5, [-20, 0, 6]), (0.65, [-24, 0, -6]), (0.85, [-20, 0, 0]), (1.0, Z)),
        "lidU": R((0, Z), (0.06, [6, 0, 0]), (0.2, [OPEN_U * 1.04, 0, 0], "back"), (0.78, [OPEN_U, 0, 0]), (1.0, Z)),
        "lidL": R((0, Z), (0.06, [-5, 0, 0]), (0.2, [OPEN_L * 1.04, 0, 0], "back"), (0.78, [OPEN_L, 0, 0]), (1.0, Z)),
        "eye": {"scale": track([(0, 1.0), (0.2, 1.08, "out"), (0.4, 1.0), (1.0, 1.0)])},
        "iris": {"scale": track([(0, 1.0), (0.2, 1.12, "out"), (0.35, 0.72), (0.8, 0.74), (1.0, 1.0)]),
                 "position": track([(0, Z), (0.35, Z)] + [(0.35 + 0.06 * i, P(0.18 * (1 if i % 2 else -1), 0.1 * (1 if i % 3 else -1))) for i in range(1, 8)] + [(0.9, Z)])},
        "crown": R((0, Z), (0.3, [-22, 0, 0]), (0.45, [-18, 0, 8]), (0.6, [-22, 0, -8]), (0.75, [-18, 0, 6]), (1.0, Z)),
        "hair": R((0, Z), (0.3, [-20, 0, 0]), (0.45, [-16, 0, 6]), (0.6, [-20, 0, -6]), (0.75, [-16, 0, 4]), (1.0, Z)),
        "rightArm": R((0, Z), (0.3, [-40, 0, -70], "out"), (0.8, [-44, 0, -74]), (1.0, Z)),
        "leftArm": R((0, Z), (0.3, [-40, 0, 70], "out"), (0.8, [-44, 0, 74]), (1.0, Z)),
        "rightFore": R((0, Z), (0.3, [-30, 0, 0]), (0.8, [-34, 0, 0]), (1.0, Z)),
        "leftFore": R((0, Z), (0.3, [-30, 0, 0]), (0.8, [-34, 0, 0]), (1.0, Z)),
        "rightFing": R((0, Z), (0.3, [-40, 0, 0]), (1.0, Z)), "leftFing": R((0, Z), (0.3, [-40, 0, 0]), (1.0, Z)),
        "tail": R((0, Z), (0.3, [-12, 0, 0]), (0.8, [-10, 0, 0]), (1.0, Z)),
        "tail2": R((0, Z), (0.3, [24, 0, 0]), (0.5, [24, 16, 0]), (0.7, [24, -16, 0]), (1.0, Z)),
    })
    # appear: the pool spreads; her claws break out of the ground first, grip its rim, and she hauls herself up out of
    # it, the bulb bowed, then lifting. Once up, the great eye OPENS (an almond, then round), looks to one side, to the
    # other, at you - she grins - and it slowly closes again
    D = -80 * U16
    appear = anim(2.3, {
        "pool": {"scale": track([(0, 0.0), (0.15, 1.15, "out"), (0.25, 1.0), (0.8, 1.0), (1.0, 0.0, "in")])},
        "root": {"position": track([(0, [0, D, 0]), (0.1, [0, D, 0]), (0.32, [0, -54 * U16, 0], "out"), (0.45, [0, -50 * U16, 0]),
                                    (0.85, [0, 2.0, 0], "out"), (1.0, Z)])},
        "body": R((0, [18, 0, 0]), (0.45, [18, 0, 0]), (0.9, [-4, 0, 0]), (1.0, Z)),
        "head": R((0, [24, 0, 0]), (0.55, [24, 0, 0]), (1.0, Z), (1.3, [-6, 0, 0]), (1.5, [-6, -12, 0]), (1.75, [-6, 12, 0]),
                  (1.95, [-4, 0, 0]), (2.3, Z)),
        "jaw": R((0, Z), (0.7, [30, 0, 0]), (1.0, Z), (1.95, [4, 0, 0]), (2.3, Z)),
        "lipU": R((0, Z), (0.7, [-16, 0, 0]), (1.0, Z), (1.25, [-6, 0, 0]), (1.6, [-20, 0, 0]), (1.95, [-18, 0, 0]), (2.3, Z)),
        "lipL": R((0, Z), (0.7, [10, 0, 0]), (1.0, Z), (1.6, [14, 0, 0]), (1.95, [12, 0, 0]), (2.3, Z)),
        "lidU": R((0, Z), (1.0, Z), (1.12, [OPEN_U * 0.35, 0, 0], "out"), (1.32, [OPEN_U, 0, 0], "back"), (1.9, [OPEN_U, 0, 0]),
                  (2.05, [OPEN_U * 0.5, 0, 0], "io"), (2.3, Z, "io")),
        "lidL": R((0, Z), (1.0, Z), (1.12, [OPEN_L * 0.3, 0, 0], "out"), (1.32, [OPEN_L, 0, 0], "back"), (1.9, [OPEN_L, 0, 0]),
                  (2.05, [OPEN_L * 0.5, 0, 0], "io"), (2.3, Z, "io")),
        "eye": {"scale": track([(0, 1.0), (1.0, 1.0), (1.3, 1.06, "out"), (1.5, 1.0), (2.3, 1.0)])},
        "iris": {"position": track([(0, Z), (1.35, Z), (1.5, P(1.05, 0.1)), (1.62, P(1.05, 0.1)), (1.77, P(-1.05, 0.1)),
                                    (1.88, P(-1.05, 0.1)), (2.0, Z)]),
                 "scale": track([(0, 1.0), (1.2, 1.15), (1.5, 0.9), (2.3, 1.0)])},
        "rightArm": R((0, [-168, 0, 14]), (0.32, [-168, 0, 14]), (0.5, [-110, 0, 34], "out"), (0.85, [-20, 0, 10]), (1.0, Z)),
        "leftArm": R((0, [-168, 0, -14]), (0.32, [-168, 0, -14]), (0.5, [-110, 0, -34], "out"), (0.85, [-20, 0, -10]), (1.0, Z)),
        "rightFore": R((0, [-10, 0, 0]), (0.5, [-30, 0, 0]), (1.0, Z)), "leftFore": R((0, [-10, 0, 0]), (0.5, [-30, 0, 0]), (1.0, Z)),
        "rightFing": R((0, [-40, 0, 0]), (0.3, [-40, 0, 0]), (0.45, [50, 0, 0]), (0.8, [40, 0, 0]), (1.0, Z)),
        "leftFing": R((0, [-40, 0, 0]), (0.3, [-40, 0, 0]), (0.45, [50, 0, 0]), (0.8, [40, 0, 0]), (1.0, Z)),
        "crown": R((0, [30, 0, 0]), (0.6, [30, 0, 0]), (1.0, Z), (1.3, [-8, 0, 0]), (1.7, Z)),
        "hair": R((0, [26, 0, 0]), (0.6, [26, 0, 0]), (1.0, Z)),
    })
    # vanish: she sinks back into the pool, the maw falling open, the claws reaching up last
    vanish = anim(0.4, {
        "pool": {"scale": track([(0, 0.0), (0.08, 1.0, "out"), (0.36, 1.0), (0.4, 0.0)])},
        "root": {"position": track([(0, Z), (0.06, [0, 1.6, 0]), (0.38, [0, -80 * U16, 0], "in"), (0.4, [0, -80 * U16, 0])])},
        "body": R((0, Z), (0.36, [22, 0, 0])),
        "head": R((0, Z), (0.36, [20, 0, 0])),
        "jaw": R((0, Z), (0.2, [30, 0, 0]), (0.36, [10, 0, 0])),
        "lipU": R((0, Z), (0.2, [-14, 0, 0]), (0.36, [-4, 0, 0])),
        "rightArm": R((0, Z), (0.36, [-160, 0, 16])), "leftArm": R((0, Z), (0.36, [-160, 0, -16])),
        "rightFing": R((0, Z), (0.36, [-40, 0, 0])), "leftFing": R((0, Z), (0.36, [-40, 0, 0])),
    })
    return {"idle": anim(None, _cyc(3.2, idle), True), "walk": anim(None, _cyc(1.4, walk), True), "atk1": atk1, "atk2": atk2,
            "grab": grab, "special": special, "appear": appear, "vanish": vanish}


def _arm_anims():
    """The arm: it tears up out of the pool behind Yuta, sways, the fingers flexing; pose 1 - drawn back, then
    brought down over his shoulder onto the enemy (the blow lands at 0.3 s, tick 6), the claws raking."""
    def idle(ph):
        return {"arm": {"rotation": [sinw(ph, 5), 0, sinw(ph, 4, 1, 0.2)]}, "fore": {"rotation": [-8 + sinw(ph, 6, 1, 0.3), 0, 0]},
                "hand": {"rotation": [sinw(ph, 8, 1, 0.5), 0, 0]}, "fing": {"rotation": [sinw(ph, 14, 2), 0, 0]}}
    atk1 = anim(0.6, {
        "arm": R((0, Z), (0.15, [-22, 0, 6], "out"), (0.3, [62, 0, 0], "in"), (0.45, [58, 0, 0]), (0.6, [40, 0, 0])),
        "fore": R((0, Z), (0.15, [-34, 0, 0]), (0.3, [18, 0, 0], "in"), (0.6, [10, 0, 0])),
        "hand": R((0, Z), (0.15, [-30, 0, 0]), (0.3, [30, 0, 0], "in"), (0.45, [40, 0, 0]), (0.6, [24, 0, 0])),
        "fing": R((0, Z), (0.15, [-40, 0, 0]), (0.3, [50, 0, 0], "in"), (0.45, [60, 0, 0]), (0.6, [30, 0, 0])),
    })
    appear = anim(0.35, {
        "pool": {"scale": track([(0, 0.0), (0.12, 1.1, "out"), (0.35, 1.0)])},
        "root": {"position": track([(0, [0, -70 * 1.5, 0]), (0.3, [0, 0, 0], "out"), (0.35, Z)])},
        "hand": R((0, [40, 0, 0]), (0.35, Z)),
        "fing": R((0, [-40, 0, 0]), (0.2, [-40, 0, 0]), (0.35, Z)),
    })
    vanish = anim(0.4, {
        "root": {"position": track([(0, Z), (0.4, [0, -70 * 1.5, 0], "in")])},
        "pool": {"scale": track([(0, 1.0), (0.35, 1.0), (0.4, 0.0)])},
        "fing": R((0, Z), (0.3, [-40, 0, 0])),
    })
    return {"idle": anim(None, _cyc(2.0, idle), True), "atk1": atk1, "appear": appear, "vanish": vanish}


OWN_FILE = ("rika", "rika_arm")   # their animations / controllers: RP/animations/yuta_rika.animation.json (own files)
CREATURES = {
    "rika": dict(fn=rika, glow_fn=rika_glow, size=1.8, loops=["idle"], anims=_rika_anims(),
                 poses={1: "atk1", 2: "atk2", 3: "special", 4: "grab"}, walk="walk", label="Rika"),
    "rika_arm": dict(fn=rika_arm, glow_fn=rika_arm_glow, size=1.5, loops=["idle"], anims=_arm_anims(), poses={1: "atk1"},
                     label="Rika (Partial Manifestation)"),
}
