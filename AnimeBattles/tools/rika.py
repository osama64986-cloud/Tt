"""Rika Orimoto, the Queen of Curses, as Yuta Okkotsu's companion (main.js PET[CR.rika]) and her partial manifestation
(one giant arm that strikes from behind him: CR.rikaArm). Creatures of their own (constructs.CREATURES), built like
Jinwoo's shadows (shadow_kit.Shade: a lit body and an unlit glow model on the same bones). Face -z.

Third design, after the JJK 0 film (key art "Cursed Rika", "Rika emerges", "full power unleashed", "Rika full
manifestation"); no single eye. Sculpted from many turned segments, not boxes:
- a huge HUNCHED curse (~5.5 blocks), the torso tipped far forward, a deep ribcage whose pale rib ridges arch across
  the front, a hump of back muscle, round deltoids; below the belly the body turns to black smoke that trails off in a
  curling tail over the ground;
- enormous long arms (shoulder, biceps, bony elbow, a heavy forearm) ending in big hands whose four long fingers (three
  joints each, dark claws) and thumb rest on the ground;
- the head thrust forward on a thick neck: a bulb of thick, ridged, dark-spotted white lobes (like petals) that open in
  front round a GAPING maw - pink-red gums, a dark red throat, the tongue, long separate fangs in an upper and a lower
  row (the lower half of the bulb is the jaw: it drops to open the mouth); a crown of thick spotted tendrils curls up and
  back out of its top, and long stringy black hair falls from its back over her hunched shoulders.
Textures are painted with a soft light-to-lavender gradient, dark stipples and ink edges (the anime's cel look).

Animations and controllers go in files of their own (RP/animations/yuta_rika.animation.json,
RP/animation_controllers/yuta_rika.animation_controllers.json): idle (heavy breathing, swaying, the jaw working, the
tendrils and hair moving), walk (a lumbering lean, the arms swinging, knuckles brushing the ground), atk1 / atk2 (right /
left claw swipes), grab (both hands raised and slammed down together), special (the roar: she rears up, arms spread,
the maw gaping), appear (the claws break out of the ground first, then she rises) and vanish (she sinks)."""
import math

import sculpt as S
from models import _put
from shadow_kit import Shade, P, streaks, track, anim, sinw

SK, SK2, SK3 = (240, 238, 248), (176, 164, 214), (104, 90, 142)   # pale skin, its lavender shade, the deep shade
INK = (52, 44, 70)                                                  # the anime's line colour
SPOT = (78, 68, 100)                                                # dark stipples / spots
LOBE, LOBE2 = (247, 246, 251), (196, 190, 216)                      # the head's lobes and their ridges
TAIL, TAIL2 = (20, 15, 27), (58, 46, 78)                            # the black smoky lower body
MANE, MANE2 = (14, 12, 20), (44, 38, 60)                            # the long black hair
THROAT, THROAT2, GUM = (52, 6, 18), (104, 16, 36), (198, 74, 102)
TOOTH, TOOTH2, TONGUE = (250, 248, 238), (204, 198, 184), (222, 120, 148)
CLAW = (50, 42, 62)
CREASE = (70, 60, 96)                                              # the deep shade between the head's lobes
RING = (230, 236, 250)
SIDES = ("north", "south", "east", "west")


def _h(x, y, s):
    v = (x * 374761393 + y * 668265263 + s * 2147483647) & 0xFFFFFFFF
    v = ((v ^ (v >> 13)) * 1274126177) & 0xFFFFFFFF
    return (v & 0xFFFF) / 65535.0


def _mix(a, b, t):
    t = max(0.0, min(1.0, t))
    return tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def _tone(v):
    """0 -> the lit skin, 0.5 -> the lavender shade, 1 -> the deep shade"""
    return _mix(SK, SK2, v * 2) if v < 0.5 else _mix(SK2, SK3, (v - 0.5) * 2)


FL = {"up": -0.12, "north": 0.04, "east": 0.12, "west": 0.12, "south": 0.22, "down": 0.6}


def skin(shade=0.0, spots=0.05, fade=None, ink=False, seed=1, grad=0.4, ribs=0):
    """Her skin: a soft gradient from the light into the lavender shade down each face, a stippled grain of dark
    specks, ink lines at the long edges; `fade`: below that fraction the skin turns into black smoke (ragged);
    `ribs`: that many pale rib ridges (a dark groove under each) across the side faces."""
    def p(face, img):
        w, h = img.size
        px = img.load()
        for y in range(h):
            t = y / max(1, h - 1) if face not in ("up", "down") else 0.5
            for x in range(w):
                v = FL[face] + shade + grad * t + (_h(x, y, seed) - 0.5) * 0.14
                c = _tone(v)
                if spots and _h(x // 2 + 11, y // 2 * 3 + 5, seed + 7) < spots * (0.5 + t) * 1.4:
                    c = _mix(c, SPOT, 0.55) if _h(x, y, seed + 3) < 0.35 else _mix(c, SK3, 0.6)
                if ribs and face in SIDES and h >= 6:
                    k = (t * ribs) % 1.0
                    if k < 0.18:
                        c = _mix(SK, (255, 255, 255), 0.4)
                    elif k < 0.32:
                        c = _mix(c, INK, 0.55)
                if ink and face in SIDES and w >= 4 and h >= 4 and (x == 0 or x == w - 1):
                    c = _mix(c, INK, 0.55)
                if fade is not None and face != "up" and t > fade + 0.12 * math.sin(x * 1.9 + seed):
                    c = TAIL if (x + y) % 4 else TAIL2
                px[x, y] = c + (255,)
    return p


def lobe(seed=1, spots=0.07, ink=True):
    """One of the head's lobes / tendrils: bright white and rounded (lavender toward its edges), ridged in bands across
    its length, a few dark spots, an ink rim"""
    def p(face, img):
        w, h = img.size
        px = img.load()
        for y in range(h):
            t = y / max(1, h - 1) if face not in ("up", "down") else 0.4
            for x in range(w):
                e = abs(x + 0.5 - w / 2) / max(1.0, w / 2)
                v = FL[face] * 0.7 + 0.12 * t + 0.75 * e * e + (_h(x, y, seed) - 0.5) * 0.08
                if face in SIDES and h >= 5 and y % 4 == 3:
                    v += 0.35
                c = _mix(LOBE, LOBE2, v)
                if v > 1.0:
                    c = _mix(LOBE2, SK3, v - 1.0)
                if _h(x // 2 + 3, y // 2 + 1, seed + 9) < spots:
                    c = SPOT
                if ink and face in SIDES and w >= 4 and (x == 0 or x == w - 1):
                    c = _mix(c, INK, 0.7)
                px[x, y] = c + (255,)
    return p


def plain(col, col2=None, every=3):
    def p(face, img):
        w, h = img.size
        px = img.load()
        for y in range(h):
            for x in range(w):
                c = col
                if col2 and (x + 2 * y) % every == 0:
                    c = col2
                if face == "down":
                    c = _mix(c, (0, 0, 0), 0.3)
                px[x, y] = c + (255,)
    return p


def tooth(face, img):
    w, h = img.size
    px = img.load()
    for y in range(h):
        for x in range(w):
            c = TOOTH if face in ("north", "up", "west") else TOOTH2
            if face in SIDES and (x == 0 or x == w - 1) and w > 1:
                c = TOOTH2
            px[x, y] = c + (255,)


def claw_seg(face, img):
    """the last joint of a finger: skin into a dark claw"""
    w, h = img.size
    px = img.load()
    for y in range(h):
        t = y / max(1, h - 1)
        for x in range(w):
            px[x, y] = (_tone(FL[face] + 0.2 * t) if t < 0.35 else _mix(CLAW, (20, 16, 26), t - 0.35)) + (255,)


def rib(face, img):
    """a rib: bright white, a dark groove along its lower edge"""
    w, h = img.size
    px = img.load()
    for y in range(h):
        for x in range(w):
            c = _mix(LOBE, LOBE2, FL[face] * 0.8 + (_h(x, y, 5) - 0.5) * 0.1)
            if face in SIDES and w >= 3 and x == w - 1:
                c = SK2
            px[x, y] = c + (255,)


def smoke(seed=1):
    def p(face, img):
        w, h = img.size
        px = img.load()
        for y in range(h):
            for x in range(w):
                c = TAIL2 if _h(x, y // 2, seed) < 0.22 else TAIL
                px[x, y] = c + (255,)
    return p


def hairp(face, img):
    w, h = img.size
    px = img.load()
    for y in range(h):
        for x in range(w):
            c = MANE2 if x % 2 == 0 and _h(x, y // 3, 4) < 0.5 else MANE
            px[x, y] = c + (255,)


# ------------------------------------------------------------------ helpers
def seg(m, bone, a, b, r0, r1, paint, spins=(0, 45), ext=0.5, flat=None, width=None, hires=None):
    """one limb segment from a to b (a round section from boxes turned about its axis, or `flat` thick)"""
    d = S.sub(b, a)
    L = S.length(d)
    r = (r0 + r1) / 2
    c = S.add(a, S.mul(d, 0.5))
    if flat:
        S.obox(m, bone, c, [2 * r, L + ext, flat], paint, d, 0, width)
        if hires:
            m.cubes[-1]["hires"] = hires
        return
    for sp in spins:
        S.obox(m, bone, c, [2 * r * 0.92, L + ext, 2 * r * 0.92], paint, d, sp, width)
        if hires:
            m.cubes[-1]["hires"] = hires


def chain(m, bone, pts, radii, paints, spins=(0, 45), alt=False, **kw):
    for i in range(len(pts) - 1):
        p = paints[i] if isinstance(paints, (list, tuple)) else paints
        sp = ((spins[0] + 45 * (i % 2)),) if alt else spins
        seg(m, bone, pts[i], pts[i + 1], radii[i], radii[i + 1], p, sp, **kw)


def ellip(m, bone, center, radii, axis, paint, slices=3, spins=(0, 45), hires=None):
    n0 = len(m.cubes)
    S.blob(m, bone, center, radii, paint, slices=slices, axis=axis, spins=spins)
    if hires:
        for c in m.cubes[n0:]:
            c["hires"] = hires


def V(*a):
    return [float(x) for x in a]


# ------------------------------------------------------------------ the full manifestation
H = V(0, 36.2, -14.8)                      # the centre of the head's bulb
F = S.norm(V(0, -0.28, -1))                # the way the maw faces (forward, a little down)
X = V(1, 0, 0)
U = S.norm(S.vcross(X, F))                 # the bulb's "up"
M = S.add(H, S.mul(F, 5.2))                # the centre of the mouth opening
MA, MB = 6.4, 8.0                          # its half width / half height

PIV = {"root": [0, 0, 0], "pool": [0, 0, 0], "tail": [0, 15, 3], "tail2": [0, 4.5, 8], "body": [0, 15, 3],
       "head": [0, 33, -7], "jaw": S.add(H, S.add(S.mul(F, -1.5), S.mul(U, -1.0))), "crown": S.add(H, S.mul(U, 6.0)),
       "hair": S.add(H, S.mul(F, -6.0)),
       "rightArm": [9.6, 32.2, -1.5], "leftArm": [-9.6, 32.2, -1.5], "rightFore": [14.4, 19.4, -5.2], "leftFore": [-14.4, 19.4, -5.2],
       "rightHand": [13.8, 6.6, -11.0], "leftHand": [-13.8, 6.6, -11.0],
       "rightFing": [13.8, 3.4, -15.6], "leftFing": [-13.8, 3.4, -15.6]}
PAR = {"pool": "root", "tail": "root", "tail2": "tail", "body": "root", "head": "body", "jaw": "head", "crown": "head",
       "hair": "head", "rightArm": "body", "leftArm": "body", "rightFore": "rightArm", "leftFore": "leftArm",
       "rightHand": "rightFore", "leftHand": "leftFore", "rightFing": "rightHand", "leftFing": "leftHand"}


def _hand(k, hand, fing, wr, pd, s_, q=1.0, ring=False, splay=1.0, curl=1.0):
    """A big bony hand from the wrist `wr` along `pd`: the palm, the knuckles, four long three-jointed fingers that
    curl over (the last joint a dark claw) and the thumb. Fingers on their own bone (`fing`, pivot at the knuckles)."""
    pd = S.norm(pd)
    side = S.norm(S.vcross(pd, V(0, 0, 1))) if abs(pd[2]) < 0.9 else X
    if side[0] < 0:
        side = S.mul(side, -1)
    nrm = S.norm(S.vcross(side, pd))         # the back of the hand
    if nrm[1] < 0 and pd[1] > 0.5:
        nrm = S.mul(nrm, -1)
    S.obox(k.m, hand, S.add(wr, S.mul(pd, 2.8 * q)), [6.6 * q, 6.0 * q, 2.6 * q], skin(0.05, 0.04, seed=21), pd, 0, side)
    kn = S.add(wr, S.mul(pd, 5.6 * q))
    lens = [(3.6, 3.0, 2.8), (4.2, 3.6, 3.0), (4.2, 3.6, 3.0), (3.4, 2.8, 2.6)]
    for i in range(4):
        off = (i - 1.5) * 1.65 * q
        sp = (i - 1.5) * 0.22 * splay
        base = S.add(kn, S.add(S.mul(side, off * s_), S.mul(pd, 0.4 * q)))
        d1 = S.norm(S.add(pd, S.mul(side, sp * s_)))
        d2 = S.norm(S.add(S.add(d1, S.mul(nrm, -0.55 * curl)), V(0, 0, 0)))
        d3 = S.norm(S.add(d1, S.mul(nrm, -1.5 * curl)))
        L1, L2, L3 = [v * q for v in lens[i]]
        p1 = S.add(base, S.mul(d1, L1))
        p2 = S.add(p1, S.mul(d2, L2))
        p3 = S.add(p2, S.mul(d3, L3))
        r = 0.72 * q
        seg(k.m, fing, base, p1, r * 1.05, r, skin(0.05, 0.03, seed=30 + i), (45,), ext=0.7)
        seg(k.m, fing, p1, p2, r, r * 0.85, skin(0.1, 0.03, seed=40 + i), (45,), ext=0.6)
        S.obox(k.m, fing, S.add(p2, S.mul(d3, L3 / 2)), [1.25 * q, L3 + 0.3, 1.25 * q], claw_seg, d3, 45)
        if ring and i == 2:   # Yuta's ring on her left ring finger
            k.glow(fing, S.add(base, S.mul(d1, 1.3 * q)), [1.9 * q, 0.7 * q, 1.9 * q], RING, (255, 255, 255))
    tb = S.add(S.add(wr, S.mul(pd, 2.2 * q)), S.mul(side, -3.4 * q * s_))
    dt = S.norm(S.add(S.add(pd, S.mul(side, -0.7 * s_)), S.mul(nrm, -0.5)))
    t1 = S.add(tb, S.mul(dt, 3.2 * q))
    seg(k.m, hand, tb, t1, 0.95 * q, 0.8 * q, skin(0.1, 0.03, seed=50), (45,))
    dt2 = S.norm(S.add(dt, S.mul(nrm, -0.9)))
    S.obox(k.m, hand, S.add(t1, S.mul(dt2, 1.4 * q)), [1.3 * q, 3.0 * q, 1.3 * q], claw_seg, dt2, 45)


def _arm(k, arm, fore, hand, fing, sh, el, wr, pd, s_, q=1.0, ring=False, delt=True, smoke_root=False):
    """shoulder -> elbow -> wrist, a heavy muscled limb with a bony elbow, then the hand"""
    up = S.norm(S.sub(sh, el))
    out = S.norm(V(s_, 0, 0))
    fwd = S.norm(S.vcross(up, out)) if s_ > 0 else S.norm(S.vcross(out, up))
    if fwd[2] > 0:
        fwd = S.mul(fwd, -1)
    if delt:
        ellip(k.m, arm, S.add(sh, S.mul(out, 0.6)), [4.8 * q, 4.4 * q, 4.6 * q], S.norm(S.add(up, S.mul(out, 0.5))),
              skin(-0.05, 0.03, seed=60), slices=2)
    mid = S.add(S.mul(S.add(sh, el), 0.5), S.mul(out, 0.5 * q))
    if smoke_root:
        seg(k.m, arm, sh, mid, 3.4 * q, 3.2 * q, skin(0.05, 0.06, fade=0.45, seed=61))
    else:
        seg(k.m, arm, sh, mid, 3.8 * q, 3.4 * q, skin(0.05, 0.03, seed=61))
    seg(k.m, arm, mid, el, 3.4 * q, 2.8 * q, skin(0.1, 0.05, seed=62))
    # the biceps and triceps, bulging out of the upper arm
    S.obox(k.m, arm, S.add(S.add(S.mul(S.add(sh, el), 0.5), S.mul(fwd, 2.0 * q)), S.mul(up, -0.8 * q)), [4.4 * q, 7.6 * q, 2.6 * q],
           skin(0.0, 0.03, seed=63), S.sub(sh, el), 0, out)
    S.obox(k.m, arm, S.add(S.mul(S.add(sh, el), 0.5), S.mul(fwd, -2.2 * q)), [3.8 * q, 8.0 * q, 2.2 * q],
           skin(0.18, 0.04, seed=64), S.sub(sh, el), 0, out)
    S.obox(k.m, fore, S.add(el, S.mul(fwd, -0.6 * q)), [4.2 * q, 3.6 * q, 4.2 * q], skin(0.2, 0.06, seed=65), S.sub(sh, el), 45)  # the elbow
    fm = S.add(S.mul(el, 0.62), S.mul(wr, 0.38))
    seg(k.m, fore, el, fm, 3.3 * q, 3.0 * q, skin(0.08, 0.05, seed=66))
    seg(k.m, fore, fm, wr, 3.0 * q, 2.1 * q, skin(0.14, 0.07, seed=67))
    fdir = S.norm(S.sub(el, wr))
    S.obox(k.m, fore, S.add(S.add(S.mul(el, 0.7), S.mul(wr, 0.3)), S.mul(out, 1.6 * q)), [3.0 * q, 7.0 * q, 3.6 * q],
           skin(0.04, 0.04, seed=68), fdir, 0, out)        # the forearm's muscle, swelling on the outer side
    _hand(k, hand, fing, wr, pd, s_, q, ring)


def lobe2(seed=1, spots=0.05, dark=0.0):
    """A smooth fat lobe / tendril of the head: bright white along its crown, rolling into lavender at its flanks and
    toward its far end, a few irregular dark spots (no bands)."""
    def p(face, img):
        w, h = img.size
        px = img.load()
        for y in range(h):
            t = y / max(1, h - 1) if face not in ("up", "down") else 0.5
            for x in range(w):
                e = abs(x + 0.5 - w / 2) / max(1.0, w / 2)
                v = FL[face] * 0.8 + dark + 0.25 * t + 1.2 * e ** 2.5 + (_h(x, y, seed) - 0.5) * 0.06
                c = _mix(LOBE, LOBE2, v) if v <= 1.0 else _mix(LOBE2, SK3, (v - 1.0) * 1.5)
                if spots and _h(x // 3 + 7, y // 3 + 3, seed + 9) < spots and _h(x, y, seed + 2) < 0.85:
                    c = _mix(SPOT, c, 0.12)
                px[x, y] = c + (255,)
    return p


DIAG = False
LIGHT_DIR = S.norm(V(0, 1.0, -0.35))   # the key light: from above and in front (x = 0, so mirroring cannot flip it)


def _axes(d, spin=0.0, width=None):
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


def cel(d, spin=0.0, width=None, seed=1, spots=0.04, dark=0.0, base=None):
    """Cel shading like the film's: each face of the box is lit by where it really faces (white toward the key light,
    lavender away from it, a deep violet underneath), a soft run toward `dark` along the box, irregular dark spots."""
    Xa, Y, Z = _axes(d, spin, width)
    nrm = {"east": Xa, "west": S.mul(Xa, -1), "up": Y, "down": S.mul(Y, -1), "north": S.mul(Z, -1), "south": Z}
    hi, mid, lo = base or (LOBE, (178, 170, 206), (104, 92, 146))

    def p(face, img):
        w, h = img.size
        px = img.load()
        if DIAG:
            for y in range(h):
                for x in range(w):
                    px[x, y] = {"north": (255, 0, 0), "south": (0, 255, 0), "east": (0, 0, 255), "west": (255, 255, 0), "up": (255, 255, 255), "down": (0, 0, 0)}[face] + (255,)
            return
        l = S.dot(nrm[face], LIGHT_DIR)
        for y in range(h):
            t = y / max(1, h - 1) if face not in ("up", "down") else 0.5
            for x in range(w):
                v = 0.5 - 0.75 * l + dark * t + (_h(x, y, seed) - 0.5) * 0.04
                c = hi if v < 0.38 else _mix(hi, mid, (v - 0.38) * 5) if v < 0.58 else mid if v < 0.8 else _mix(mid, lo, (v - 0.8) * 4)
                if spots and _h(x // 4 + 7, y // 4 + 3, seed + 9) < spots and _h(x, y, seed + 2) < 0.9:
                    c = _mix(SPOT, c, 0.1)
                px[x, y] = c + (255,)
    return p


def cseg(m, bone, a, b, r, seed, spots=0.04, dark=0.0, spins=(0, 45), ext=1.2, hires=2, base=None):
    """a round segment of a lobe / tendril from a to b, cel-shaded by where each face points"""
    d = S.sub(b, a)
    c = S.add(a, S.mul(d, 0.5))
    for sp in spins:
        S.obox(m, bone, c, [2 * r * 0.92, S.length(d) + ext, 2 * r * 0.92], cel(d, sp, None, seed, spots, dark, base), d, sp)
        if hires:
            m.cubes[-1]["hires"] = hires


def grad(c0, c1):
    """a flat colour running from c0 at the start of the box (its +y top) to c1"""
    def p(face, img):
        w, h = img.size
        px = img.load()
        for y in range(h):
            t = y / max(1, h - 1) if face not in ("up", "down") else 0.5
            for x in range(w):
                c = _mix(c0, c1, t + (_h(x, y, 3) - 0.5) * 0.12)
                if face == "down":
                    c = _mix(c, (0, 0, 0), 0.25)
                px[x, y] = c + (255,)
    return p


def fang(face, img):
    """a long fang: ivory at the root, a whiter tip, a shaded flank"""
    w, h = img.size
    px = img.load()
    for y in range(h):
        for x in range(w):
            c = TOOTH if face in ("north", "up", "west") else TOOTH2
            if face in SIDES and w > 2 and x == w - 1:
                c = _mix(TOOTH2, INK, 0.25)
            px[x, y] = c + (255,)


def _L(x, u, f):
    """a point in the head's frame: x right, u the bulb's up, f the way the maw faces"""
    return S.add(H, S.add(S.mul(X, x), S.add(S.mul(U, u), S.mul(F, f))))


AX, AU, AF = 8.6, 11.0, 8.4                # the bulb's half width / half height / half depth
MU = -1.6                                  # the maw's centre, below the bulb's middle


def _rim(th):
    """a point on the lip of the maw (a tall egg, widest above the middle) and its inward direction"""
    c, s = math.cos(th), math.sin(th)
    x = MA * c * (1.0 + 0.16 * s)
    u = MU + MB * s
    f = AF * math.sqrt(max(0.06, 1 - (x / AX) ** 2 - (u / AU) ** 2)) + 0.3
    inw = S.norm(S.add(S.mul(X, -c), S.mul(U, -s)))
    return _L(x, u, f), inw


def _head(k):
    # ---- the maw: a deep funnel of dark red throat from the lips back into the head, the gums round its rim
    n = 18
    T = _L(0, MU - 0.5, 1.6)                 # the deepest point of the throat
    for i in range(n):
        th0, th1 = 2 * math.pi * i / n, 2 * math.pi * (i + 1) / n
        thm = (th0 + th1) / 2
        bone = "jaw" if math.sin(thm) < -0.3 else "head"
        p0, _ = _rim(th0)
        p1, _ = _rim(th1)
        pm, inw = _rim(thm)
        ln = S.length(S.sub(p1, p0))
        # the gum: a thick pink-red lip just inside the rim
        S.obox(k.m, bone, S.add(pm, S.add(S.mul(inw, 0.8), S.mul(F, -1.5))), [ln + 0.5, 2.6, 1.6],
               grad(GUM, THROAT2), F, 0, S.sub(p1, p0))
        # the wall of the throat, running down into the dark
        a = S.add(pm, S.add(S.mul(inw, 0.9), S.mul(F, -1.6)))
        d = S.sub(T, a)
        S.obox(k.m, bone, S.add(a, S.mul(d, 0.5)), [ln * 0.9 + 0.6, S.length(d) + 0.4, 0.7], grad(THROAT2, (22, 3, 9)),
               S.mul(d, -1), 0, S.sub(p1, p0))
    S.obox(k.m, "head", _L(0, MU - 0.5, 1.4), [7, 9, 0.8], plain((22, 3, 9), (40, 5, 14), 5), F, 0, X)
    # the tongue, lolling in the bottom of the throat
    tg = [_L(0, MU - 4.8, 2.4), _L(0, MU - 5.8, 4.4), _L(0, MU - 6.2, 6.0)]
    for i in range(2):
        for sp in (0, 45):
            seg(k.m, "jaw", tg[i], tg[i + 1], 2.0 - 0.3 * i, 1.6 - 0.3 * i, plain(TONGUE, (190, 90, 118), 4), (sp,), ext=0.8)
    # ---- the fangs: many long needle fangs all round the lips, interlocking (upper ones point down, lower ones up)
    for row, bone, cnt, t0, t1 in ((1, "head", 12, 6, 174), (-1, "jaw", 11, 192, 348)):
        for j in range(cnt):
            th = math.radians(t0 + (t1 - t0) * (j + 0.5) / cnt)
            base, inw = _rim(th)
            base = S.add(base, S.add(S.mul(inw, 0.7), S.mul(F, -0.5)))
            side = abs(math.cos(th))
            d = S.norm(S.add(S.add(S.mul(inw, 0.8), S.mul(U, -row * 0.45)), S.mul(F, 0.1)))
            L = (2.8 + 1.6 * side + 1.4 * _h(j, row + 5, 3)) * (1.0 if row > 0 else 0.9)
            for q, (w_, f0, f1) in enumerate(((1.05, 0.0, 0.55), (0.55, 0.5, 1.0))):
                S.obox(k.m, bone, S.add(base, S.mul(d, L * (f0 + f1) / 2)), [w_, L * (f1 - f0) + 0.25, w_ * 0.9], fang, d, 0,
                       S.vcross(d, F))
    # ---- the lobes: thick smooth white lobes peeled round the bulb like an onion's, rolling out of the lips at the
    # front (framing the maw) and closing together at the back over a dark core (the creases between them)
    ellip(k.m, "head", _L(0, 0.8, -2.8), [AX * 0.84, AU * 0.84, AF * 0.64], F, plain(CREASE, INK, 5), slices=3)
    nl = 8
    for i in range(nl):
        th = math.radians(90 + i * 360 / nl)
        c, s = math.cos(th), math.sin(th)
        bone = "jaw" if s < -0.3 else "head"
        rp, inw = _rim(th)
        x0, u0, f0 = (S.dot(S.sub(rp, H), v) for v in (X, U, F))
        psi0 = math.atan2(math.hypot(x0 / AX, u0 / AU), f0 / AF)
        pts = [S.add(rp, S.add(S.mul(inw, 0.2), S.mul(F, -0.6)))]
        for q in range(1, 8):
            psi = psi0 + (math.radians(165) - psi0) * (q / 7) ** 0.9
            sp_ = math.sin(psi)
            kk = 0.93 - 0.05 * q / 7
            pts.append(_L(AX * sp_ * c * kk, (AU * sp_ * s + 1.2 * (1 - sp_)) * kk, AF * math.cos(psi) * kk))
        for q in range(len(pts) - 1):
            t = q / (len(pts) - 2)
            r = [2.3, 2.7, 2.9, 2.95, 2.9, 2.7, 2.3][q] * (1.06 if abs(s) > 0.9 else 1.0)
            cseg(k.m, bone, pts[q], pts[q + 1], r * 0.8, 80 + i * 7 + q, 0.06 if q else 0.0, 0.15 * t, ext=1.2)
    # ---- the crown: fat spotted tendrils curling up and back out of the top of the bulb, the tips rolling over
    for j, (phi, ln_, up) in enumerate(((-54, 0.9, 1.0), (-18, 1.05, 1.3), (18, 1.05, 1.3), (54, 0.9, 1.0))):
        a = math.radians(phi)
        sa, ca = math.sin(a), math.cos(a)
        b0 = _L(sa * 4.6, AU * 0.72, -AF * 0.3 - 1.2 * ca)
        o = S.norm(S.add(S.mul(X, sa * 0.8), S.mul(F, -1.0)))
        R_ = 3.8 * ln_
        ctr = [S.add(b0, S.add(S.mul(o, R_ * (1 - math.cos(math.radians(al)))), S.mul(U, R_ * up * math.sin(math.radians(al)))))
               for al in (0, 40, 80, 120, 160, 200, 238)]
        pts = ctr
        m_ = len(pts) - 1
        for q in range(m_):
            t = q / max(1, m_ - 1)
            r = 2.0 - 1.15 * t
            sps = (0, 45) if q < 4 else ((45 * (q % 2)),)
            cseg(k.m, "crown", pts[q], pts[q + 1], r, 120 + j * 9 + q, 0.07, 0.0, sps, ext=0.9, hires=None)
    # ---- the long black hair: a heavy mane of stringy locks falling from the back of the bulb over her hunched back
    for j, xo in enumerate((-6.4, -4.8, -3.2, -1.6, 0.0, 1.6, 3.2, 4.8, 6.4)):
        s0 = _L(xo, 3.0 - abs(xo) * 0.35, -5.4)
        ln = 2.6 * ((j * 2) % 3)
        pts = [s0, V(xo * 1.25, 40.0 - abs(xo) * 0.5, 1.0), V(xo * 1.55, 31.5, 10.0 + abs(xo) * 0.15), V(xo * 1.8, 20.0 + ln, 12.0)]
        for i in range(3):
            seg(k.m, "hair", pts[i], pts[i + 1], 1.25 - 0.1 * i, 1.1 - 0.3 * i, hairp, flat=0.9, width=X, ext=1.6)


def _rika():
    k = Shade(PIV, PAR)
    # ---- the smoke: below the belly she turns black and trails off in a tail curling over the ground
    tp = [V(0, 15.5, 3), V(0, 10, 5), V(0.5, 4.5, 8)]
    chain(k.m, "tail", tp, [5.6, 4.6, 3.6], [smoke(1), smoke(2)])
    tp2 = [V(0.5, 4.5, 8), V(-1.5, 2.0, 13), V(1.5, 1.6, 18), V(4.5, 3.0, 21.5)]
    seg(k.m, "tail2", tp2[0], tp2[1], 3.6, 2.6, smoke(3))
    chain(k.m, "tail2", tp2[1:], [2.6, 1.6, 0.6], [smoke(4), smoke(5)], spins=(45,))
    # ---- the torso: tipped far forward, the deep ribcage, the belly fading to smoke, the hump of the back
    W, C = V(0, 16, 3.5), V(0, 26.8, -1.8)
    A = S.norm(S.sub(C, W))
    Ft = S.norm(S.vcross(X, A))           # the front of the torso (forward and down)
    if Ft[2] > 0:
        Ft = S.mul(Ft, -1)
    ellip(k.m, "body", S.add(W, S.mul(A, 3.0)), [5.8, 5.6, 5.4], A, skin(0.1, 0.08, fade=0.55, seed=2), slices=2)
    ellip(k.m, "body", C, [8.5, 8.4, 6.8], A, skin(0.22, 0.05, seed=3), slices=4)
    ellip(k.m, "body", S.add(C, S.add(S.mul(A, 5.4), S.mul(Ft, -3.8))), [8.6, 4.2, 5.2], A, skin(-0.05, 0.03, seed=4), slices=2)
    for s_ in (1, -1):   # the pectorals, heavy over the ribs
        S.obox(k.m, "body", S.add(C, S.add(S.mul(A, 4.6), S.add(S.mul(Ft, 5.0), S.mul(X, s_ * 3.2)))), [5.9, 4.2, 2.6],
               skin(0.0, 0.02, seed=5), A, 0, X)
    # the ribs: bold pale ridges arching from the sternum round to the sides (chevrons), dark grooves between them
    S.obox(k.m, "body", S.add(C, S.add(S.mul(A, -1.4), S.mul(Ft, 6.6))), [1.8, 12.0, 1.4], rib, A, 0, X)
    for i, t in enumerate((3.0, 0.6, -1.8, -4.2, -6.6)):
        rr = 6.6 * math.sqrt(max(0.3, 1 - (t / 9.5) ** 2))
        wid = 8.4 * math.sqrt(max(0.3, 1 - (t / 10.5) ** 2))
        for s_ in (1, -1):
            dirn = S.norm(S.add(S.mul(X, s_), S.mul(A, -0.36)))
            cen = S.add(C, S.add(S.mul(A, t - 1.0), S.add(S.mul(Ft, rr - 0.5), S.mul(X, s_ * wid * 0.45))))
            S.obox(k.m, "body", cen, [1.7, wid * 1.0, 1.5], rib, dirn, 0, A)
            if i in (1, 2):   # and round the side
                cen2 = S.add(C, S.add(S.mul(A, t - 2.8), S.add(S.mul(Ft, rr * 0.2), S.mul(X, s_ * wid * 0.98))))
                S.obox(k.m, "body", cen2, [1.5, 7.0, 1.4], rib, S.norm(S.add(Ft, S.mul(A, 0.35))), 0, X)
    # the neck, thick and thrust forward
    seg(k.m, "body", V(0, 30.0, -3.5), V(0, 33.6, -10.0), 4.6, 4.0, skin(0.2, 0.04, seed=8))
    _head(k)
    # ---- the arms: very long and thick, the elbows out, the big clawed hands resting on the ground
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
    smoke at its root turning into the pale muscled upper arm, the bony elbow, the heavy forearm and her big clawed
    hand, the long fingers hooked forward, the ring on her finger. It rises straight up (y up), the hand at the top."""
    k = Shade(ARM_PIV, ARM_PAR)
    chain(k.m, "arm", [V(0, 0.2, 0), V(0.4, 3.4, 0.3), V(0, 6.5, 0)], [6.0, 4.8, 3.8], [smoke(11), smoke(12)])
    for i, a in enumerate((20, 140, 260)):   # torn wisps of smoke round it
        r = math.radians(a)
        S.obox(k.m, "arm", V(math.cos(r) * 4.2, 2.6, math.sin(r) * 4.2), [1.8, 5.0, 1.8], smoke(13), (math.cos(r) * 0.4, 1, math.sin(r) * 0.4), 45)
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
    (tick 9), the roar peaks at 0.45 s. Rest pose = the model as built (hunched, the hands on the ground)."""
    def idle(ph):  # heavy breathing, a slow sway, the jaw working, the tendrils and the hair drifting
        br = sinw(ph, 1, 2)
        return {"root": {"position": [sinw(ph, 0.6, 1, 0.25), 0.8 + sinw(ph, 0.8, 2), 0]},
                "body": {"rotation": [2 * br, sinw(ph, 3, 1, 0.2), sinw(ph, 2.5, 1, 0.25)],
                         "scale": [1 + 0.025 * br, 1 + 0.012 * br, 1 + 0.03 * br]},
                "head": {"rotation": [-2 * br + sinw(ph, 2, 1, 0.1), sinw(ph, 8, 1, 0.3), sinw(ph, 4, 1, 0.6)]},
                "jaw": {"rotation": [5 + 4 * max(0.0, sinw(ph, 1, 2, 0.1)) + sinw(ph, 1.5, 3), 0, 0]},
                "crown": {"rotation": [sinw(ph, 6, 1, 0.4), sinw(ph, 4, 1, 0.1), sinw(ph, 5, 1, 0.6)]},
                "hair": {"rotation": [sinw(ph, 5, 1, 0.5), sinw(ph, 3, 1, 0.2), sinw(ph, 6, 1, 0.7)]},
                "rightArm": {"rotation": [-1.5 * br, 0, sinw(ph, 2, 1, 0.3)]}, "leftArm": {"rotation": [-1.5 * br, 0, -sinw(ph, 2, 1, 0.3)]},
                "rightFore": {"rotation": [sinw(ph, 2, 1, 0.2), 0, 0]}, "leftFore": {"rotation": [sinw(ph, 2, 1, 0.7), 0, 0]},
                "rightFing": {"rotation": [sinw(ph, 10, 2), 0, 0]}, "leftFing": {"rotation": [sinw(ph, 10, 2, 0.5), 0, 0]},
                "tail": {"rotation": [sinw(ph, 4, 1, 0.1), sinw(ph, 10), 0]},
                "tail2": {"rotation": [sinw(ph, 8, 1, 0.3), sinw(ph, 20, 1, 0.25), 0]}}

    def walk(ph):  # lumbering on: a deeper lean, the shoulders rolling, the long arms swinging, knuckles brushing
        sw = sinw(ph, 1)
        return {"root": {"position": [0, 1.2 + 1.4 * abs(math.sin(2 * math.pi * ph)), 0]},
                "body": {"rotation": [8 + sinw(ph, 2, 2), sinw(ph, 7), sinw(ph, 5)]},
                "head": {"rotation": [-6 + sinw(ph, 3, 2), -sinw(ph, 7), -sinw(ph, 3)]},
                "jaw": {"rotation": [8 + sinw(ph, 5, 2), 0, 0]},
                "crown": {"rotation": [6 + sinw(ph, 6, 2, 0.2), 0, sinw(ph, 6)]},
                "hair": {"rotation": [14 + sinw(ph, 6, 2, 0.2), 0, sinw(ph, 6, 1, 0.2)]},
                "rightArm": {"rotation": [-26 * sw - 4, 0, 4]}, "leftArm": {"rotation": [26 * sw - 4, 0, -4]},
                "rightFore": {"rotation": [-10 - 10 * max(0.0, sw), 0, 0]}, "leftFore": {"rotation": [-10 - 10 * max(0.0, -sw), 0, 0]},
                "rightHand": {"rotation": [16 * sw, 0, 0]}, "leftHand": {"rotation": [-16 * sw, 0, 0]},
                "rightFing": {"rotation": [12 + 10 * sw, 0, 0]}, "leftFing": {"rotation": [12 - 10 * sw, 0, 0]},
                "tail": {"rotation": [10 + sinw(ph, 5), sinw(ph, 16), 0]},
                "tail2": {"rotation": [14 + sinw(ph, 8, 1, 0.3), sinw(ph, 28, 1, 0.25), 0]}}
    # atk1: the right claw reared high, the maw opening; then raked down and across, the jaw snapping shut
    atk1 = anim(0.6, {
        "root": {"position": track([(0, Z), (0.18, [0, 3.0, 0], "out"), (0.3, [0, -0.6, -2.0], "in"), (0.6, Z)])},
        "rightArm": R((0, Z), (0.18, [-104, 14, 26], "out"), (0.3, [-40, -10, -22], "in"), (0.42, [-30, -12, -24]), (0.6, Z)),
        "rightFore": R((0, Z), (0.18, [-40, 0, 0]), (0.3, [-8, 0, 0], "in"), (0.6, Z)),
        "rightHand": R((0, Z), (0.18, [-30, 0, 0]), (0.3, [30, 0, 0], "in"), (0.6, Z)),
        "rightFing": R((0, Z), (0.18, [-30, 0, 0]), (0.3, [40, 0, 0], "in"), (0.6, Z)),
        "leftArm": R((0, Z), (0.18, [-12, 0, -10]), (0.3, [8, 0, -6]), (0.6, Z)),
        "body": R((0, Z), (0.18, [-12, 22, 6], "out"), (0.3, [14, -18, -4], "in"), (0.42, [12, -16, -3]), (0.6, Z)),
        "head": R((0, Z), (0.18, [-10, -12, 0]), (0.3, [-2, 14, 0]), (0.6, Z)),
        "jaw": R((0, [5, 0, 0]), (0.18, [34, 0, 0]), (0.27, [36, 0, 0]), (0.34, [2, 0, 0], "in"), (0.6, [5, 0, 0])),
        "crown": R((0, Z), (0.18, [-10, 0, 0]), (0.34, [12, 0, 0]), (0.6, Z)),
        "hair": R((0, Z), (0.18, [-12, 0, 0]), (0.34, [16, 0, 0]), (0.6, Z)),
        "tail": R((0, Z), (0.3, [10, -20, 0]), (0.6, Z)),
    })
    # atk2: the left claw swung out wide, then swept across in a backhand rake, the body twisting with it
    atk2 = anim(0.6, {
        "root": {"position": track([(0, Z), (0.18, [0, 2.0, 0], "out"), (0.3, [0, -0.4, -1.6], "in"), (0.6, Z)])},
        "leftArm": R((0, Z), (0.18, [-46, 10, 72], "out"), (0.3, [-58, -10, -24], "in"), (0.42, [-54, -12, -28]), (0.6, Z)),
        "leftFore": R((0, Z), (0.18, [-30, 0, 0]), (0.3, [-6, 0, 0], "in"), (0.6, Z)),
        "leftHand": R((0, Z), (0.18, [-20, 0, 0]), (0.3, [24, 0, 0], "in"), (0.6, Z)),
        "leftFing": R((0, Z), (0.18, [-30, 0, 0]), (0.3, [40, 0, 0], "in"), (0.6, Z)),
        "rightArm": R((0, Z), (0.18, [-8, 0, 14]), (0.3, [-14, 0, 8]), (0.6, Z)),
        "body": R((0, Z), (0.18, [0, -26, -6], "out"), (0.3, [10, 26, 4], "in"), (0.42, [9, 22, 3]), (0.6, Z)),
        "head": R((0, Z), (0.18, [-8, 14, 0]), (0.3, [-8, -14, 0]), (0.6, Z)),
        "jaw": R((0, [5, 0, 0]), (0.18, [30, 0, 0]), (0.3, [6, 0, 0]), (0.6, [5, 0, 0])),
        "crown": R((0, Z), (0.18, [0, 0, 12]), (0.3, [0, 0, -12]), (0.6, Z)),
        "hair": R((0, Z), (0.18, [0, 0, 12]), (0.3, [0, 0, -14]), (0.6, Z)),
        "tail": R((0, Z), (0.3, [8, 24, 0]), (0.6, Z)),
    })
    # grab: both hands raised over her head, the maw gaping - then slammed down together onto the foe, clutching
    grab = anim(0.9, {
        "root": {"position": track([(0, Z), (0.3, [0, 4.0, 1.5], "out"), (0.45, [0, -1.5, -4.0], "in"), (0.7, [0, -1.0, -3.5]), (0.9, Z)])},
        "body": R((0, Z), (0.3, [-22, 0, 0], "out"), (0.45, [22, 0, 0], "in"), (0.7, [18, 0, 0]), (0.9, Z)),
        "head": R((0, Z), (0.3, [-14, 0, 0]), (0.45, [-4, 0, 0]), (0.9, Z)),
        "jaw": R((0, [5, 0, 0]), (0.3, [44, 0, 0], "out"), (0.5, [40, 0, 0]), (0.62, [4, 0, 0], "in"), (0.9, [5, 0, 0])),
        "rightArm": R((0, Z), (0.3, [-118, 0, -10], "out"), (0.45, [-30, 0, -12], "in"), (0.7, [-26, 0, -12]), (0.9, Z)),
        "leftArm": R((0, Z), (0.3, [-118, 0, 10], "out"), (0.45, [-30, 0, 12], "in"), (0.7, [-26, 0, 12]), (0.9, Z)),
        "rightFore": R((0, Z), (0.3, [-30, 0, 0]), (0.45, [-4, 0, 0], "in"), (0.9, Z)),
        "leftFore": R((0, Z), (0.3, [-30, 0, 0]), (0.45, [-4, 0, 0], "in"), (0.9, Z)),
        "rightFing": R((0, Z), (0.3, [-40, 0, 0]), (0.45, [10, 0, 0]), (0.55, [60, 0, 0]), (0.75, [60, 0, 0]), (0.9, Z)),
        "leftFing": R((0, Z), (0.3, [-40, 0, 0]), (0.45, [10, 0, 0]), (0.55, [60, 0, 0]), (0.75, [60, 0, 0]), (0.9, Z)),
        "crown": R((0, Z), (0.3, [-14, 0, 0]), (0.45, [16, 0, 0]), (0.9, Z)),
        "hair": R((0, Z), (0.3, [-16, 0, 0]), (0.45, [20, 0, 0]), (0.9, Z)),
        "tail": R((0, Z), (0.3, [-10, 0, 0]), (0.45, [14, 0, 0]), (0.9, Z)),
    })
    # special: the roar - she rears up, the head thrown back, the maw gaping wide, the arms flung out, shaking
    shake = [(0.3 + 0.07 * i, 3 if i % 2 else -3) for i in range(1, 8)]
    special = anim(1.0, {
        "root": {"position": track([(0, Z), (0.3, [0, 5.0, 2.0], "out"), (0.8, [0, 5.0, 2.0]), (1.0, Z)])},
        "body": R((0, Z), (0.3, [-26, 0, 0], "out"), *[(t, [-28, 0, v]) for t, v in shake], (0.9, [-14, 0, 0]), (1.0, Z)),
        "head": R((0, Z), (0.3, [-22, 0, 0], "out"), *[(t, [-24, v * 1.6, 0]) for t, v in shake], (1.0, Z)),
        "jaw": R((0, [5, 0, 0]), (0.3, [58, 0, 0], "out"), (0.85, [60, 0, 0]), (1.0, [5, 0, 0])),
        "crown": R((0, Z), (0.3, [-22, 0, 0]), (0.45, [-18, 0, 8]), (0.6, [-22, 0, -8]), (0.75, [-18, 0, 6]), (1.0, Z)),
        "hair": R((0, Z), (0.3, [-26, 0, 0]), (0.45, [-20, 0, 8]), (0.6, [-26, 0, -8]), (0.75, [-20, 0, 6]), (1.0, Z)),
        "rightArm": R((0, Z), (0.3, [-40, 0, -70], "out"), (0.8, [-44, 0, -74]), (1.0, Z)),
        "leftArm": R((0, Z), (0.3, [-40, 0, 70], "out"), (0.8, [-44, 0, 74]), (1.0, Z)),
        "rightFore": R((0, Z), (0.3, [-30, 0, 0]), (0.8, [-34, 0, 0]), (1.0, Z)),
        "leftFore": R((0, Z), (0.3, [-30, 0, 0]), (0.8, [-34, 0, 0]), (1.0, Z)),
        "rightFing": R((0, Z), (0.3, [-40, 0, 0]), (1.0, Z)), "leftFing": R((0, Z), (0.3, [-40, 0, 0]), (1.0, Z)),
        "tail": R((0, Z), (0.3, [-12, 0, 0]), (0.8, [-10, 0, 0]), (1.0, Z)),
        "tail2": R((0, Z), (0.3, [24, 0, 0]), (0.5, [24, 16, 0]), (0.7, [24, -16, 0]), (1.0, Z)),
    })
    # appear: the pool spreads; her claws break out of the ground first, grip its rim, and she hauls herself up out
    # of it - the bulb bowed, then lifting, the maw opening
    D = -80 * U16
    appear = anim(1.0, {
        "pool": {"scale": track([(0, 0.0), (0.15, 1.15, "out"), (0.25, 1.0), (0.8, 1.0), (1.0, 0.0, "in")])},
        "root": {"position": track([(0, [0, D, 0]), (0.1, [0, D, 0]), (0.32, [0, -54 * U16, 0], "out"), (0.45, [0, -50 * U16, 0]),
                                    (0.85, [0, 2.0, 0], "out"), (1.0, [0, 0.8, 0])])},
        "body": R((0, [18, 0, 0]), (0.45, [18, 0, 0]), (0.9, [-4, 0, 0]), (1.0, Z)),
        "head": R((0, [24, 0, 0]), (0.55, [24, 0, 0]), (1.0, Z)),
        "jaw": R((0, [5, 0, 0]), (0.7, [36, 0, 0]), (1.0, [5, 0, 0])),
        "rightArm": R((0, [-168, 0, 14]), (0.32, [-168, 0, 14]), (0.5, [-110, 0, 34], "out"), (0.85, [-20, 0, 10]), (1.0, Z)),
        "leftArm": R((0, [-168, 0, -14]), (0.32, [-168, 0, -14]), (0.5, [-110, 0, -34], "out"), (0.85, [-20, 0, -10]), (1.0, Z)),
        "rightFore": R((0, [-10, 0, 0]), (0.5, [-30, 0, 0]), (1.0, Z)), "leftFore": R((0, [-10, 0, 0]), (0.5, [-30, 0, 0]), (1.0, Z)),
        "rightFing": R((0, [-40, 0, 0]), (0.3, [-40, 0, 0]), (0.45, [50, 0, 0]), (0.8, [40, 0, 0]), (1.0, Z)),
        "leftFing": R((0, [-40, 0, 0]), (0.3, [-40, 0, 0]), (0.45, [50, 0, 0]), (0.8, [40, 0, 0]), (1.0, Z)),
        "crown": R((0, [30, 0, 0]), (0.6, [30, 0, 0]), (1.0, Z)),
        "hair": R((0, [30, 0, 0]), (0.6, [30, 0, 0]), (1.0, Z)),
    })
    # vanish: she sinks back into the pool, the claws reaching up last
    vanish = anim(0.4, {
        "pool": {"scale": track([(0, 0.0), (0.08, 1.0, "out"), (0.36, 1.0), (0.4, 0.0)])},
        "root": {"position": track([(0, [0, 0.8, 0]), (0.06, [0, 2.4, 0]), (0.38, [0, -80 * U16, 0], "in"), (0.4, [0, -80 * U16, 0])])},
        "body": R((0, Z), (0.36, [22, 0, 0])),
        "head": R((0, Z), (0.36, [20, 0, 0])),
        "jaw": R((0, [5, 0, 0]), (0.2, [30, 0, 0]), (0.36, [10, 0, 0])),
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
