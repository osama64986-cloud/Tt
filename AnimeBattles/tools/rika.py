"""Rika Orimoto, the Queen of Curses, as Yuta Okkotsu's companion (main.js PET[CR.rika]) and her partial manifestation
(one giant arm that strikes from behind him: CR.rikaArm). Creatures of their own (constructs.CREATURES), built like
Jinwoo's shadows (shadow_kit.Shade: a lit body and an unlit glow model on the same bones). Face -z.

After the anime (JJK 0 "Cursed Rika" key art, "Rika emerges", "full power unleashed"; Culling Game "Rika restrains
Yuji"), not a thin skeleton: a hunched, HEAVY giant (~5 blocks) of pale white skin with a stippled grain and
lavender-grey shading; broad muscular shoulders and a deep chest whose ribs run in pale ridges across the whole front
down to the belly; no legs - below the ribs the body turns black and trails off into a long smoky tail that curls over
the ground. Very long, thick arms (the hands rest near the ground when she hunches) ending in big hands with long
bony fingers and dark claws; Yuta's ring on her left ring finger. The head: a big bulb of white, vertically ridged
"petals" (like a garlic bulb / hood) with one large staring eye (white, red ring) at its front, a crown of thick
white, dark-spotted tendrils curling out of its top and back; under the bulb a huge VERTICAL mouth - a long oval maw
lined all round with long fangs, dark red inside, the pink tongue - hanging down over the chest; long black hair
falls from under the bulb down her back.

Animations and controllers go in files of their own (RP/animations/yuta_rika.animation.json,
RP/animation_controllers/yuta_rika.animation_controllers.json): idle (floating and drifting, breathing, the tendrils
and tail swaying), walk (gliding, leaning in, the arms trailing), atk1 (right claw raised and raked down, the jaw
snapping), atk2 (left claw backhand), special (the roar: she rears up, the maw gaping, arms flung wide, shaking),
appear (she pours up out of a black pool) and vanish (she sinks back)."""
import math

import sculpt as S
from models import _put
from shadow_kit import (Shade, P, hline, vline, rim_bottom, rim_top, streaks, FRONT, SIDES4, track, anim, sinw)

SK, SK2, SK3 = (236, 235, 242), (170, 164, 190), (78, 70, 98)        # pale skin, its lavender shade, ink lines
STIP = (222, 220, 232)                                              # the stippled grain of her skin
HOOD, HOOD2 = (244, 244, 248), (150, 146, 170)                      # the bulb's petals, the dark gaps between them
TEND, TEND2 = (232, 232, 238), (92, 86, 110)                        # the tendrils, their dark spots
TAIL, TAIL2 = (20, 16, 26), (54, 46, 66)                            # the black smoky lower body
MANE, MANE2 = (16, 14, 22), (44, 40, 60)                            # the long black hair
MOUTH, MOUTH2, GUM = (56, 8, 18), (110, 22, 36), (170, 60, 80)
TOOTH, TOOTH2, TONGUE = (248, 244, 232), (196, 188, 172), (214, 120, 140)
CLAW = (44, 38, 52)
EYE_W, EYE_R, EYE_P = (250, 248, 244), (214, 36, 52), (24, 8, 12)
RING = (230, 236, 250)


def stipple(col=STIP, mod=9):
    def f(face, px, w, h, base):
        if face in ("up", "down"):
            return
        for y in range(h):
            for x in range(w):
                if (x * 5 + y * 11) % mod == 0 and (x + y) % 3:
                    _put(px, w, h, x, y, col)
    return f


def ribs(n, faces=("north", "east", "west"), y0=0.1, y1=0.95, arch=0.14):
    """her ribs: pale ridges arching across the front (a dark line under each, a light one over it), the sternum
    between them; on the sides they slant down toward the back"""
    def f(face, px, w, h, base):
        if face not in faces:
            return
        for i in range(n):
            fy = y0 + (y1 - y0) * i / max(1, n - 1)
            for x in range(w):
                dx = abs(x - (w - 1) / 2) / max(1, (w - 1) / 2)
                if face == "north":
                    if dx < 0.08:
                        continue
                    y = int(h * (fy - arch * (1 - dx) * 0.5 + arch * 0.5 * dx * dx))
                else:
                    y = int(h * fy + (x / max(1, w - 1) - 0.5) * (2 if face == "east" else -2) * h * 0.04)
                _put(px, w, h, x, y, SK3)
                _put(px, w, h, x, y - 1, SK)
                _put(px, w, h, x, y + 1, SK2)
        if face == "north":
            for y in range(int(h * y0), int(h * y1)):
                _put(px, w, h, int((w - 1) / 2), y, SK2)
    return f


def fade_dark(col=TAIL, start=0.5):
    """the skin turning to black smoke toward the bottom (ragged)"""
    def f(face, px, w, h, base):
        if face in ("up",):
            return
        for y in range(h):
            t = y / max(1, h - 1)
            for x in range(w):
                if t > start + 0.18 * math.sin(x * 1.7) * (1 - start):
                    _put(px, w, h, x, y, col if (x + y) % 5 else TAIL2)
    return f


def maw(upper):
    """the front of the huge vertical mouth, one half (upper: the bulb's half, its fangs pointing down; lower: the
    jaw's half, fangs pointing up): pale lips with an ink rim round a long oval opening, long fangs all along the
    rim, gums, then the dark red throat"""
    def f(face, px, w, h, base):
        if face != "north":
            return
        n = 7
        for y in range(h):
            v = (h - 0.5 - y) / h if upper else (y + 0.5) / h       # 0 at the lips' meeting line, 1 at the far end
            for x in range(w):
                u = (x + 0.5 - w / 2) / (w / 2)
                r = math.sqrt((u / 0.78) ** 2 + (v / 0.96) ** 2)
                if r >= 1.08:
                    continue
                if r >= 1.0:
                    _put(px, w, h, x, y, SK3)
                    continue
                ang = math.atan2(v, u)                                  # 0..pi along the rim
                k = (ang / math.pi * n) % 1.0
                tooth = (0.52 if 0.25 < ang / math.pi < 0.75 else 0.44) * (1 - abs(2 * k - 1)) ** 0.9
                if 1 - r < tooth:
                    edge = 1 - r > tooth - 0.06 or abs(2 * k - 1) > 0.86
                    _put(px, w, h, x, y, TOOTH2 if edge else TOOTH)
                elif 1 - r < 0.1:
                    _put(px, w, h, x, y, GUM)
                else:
                    _put(px, w, h, x, y, MOUTH2 if r > 0.62 else MOUTH)
    return f


def petal_lines(face, px, w, h, base):
    """a petal of the bulb: an ink line down each edge, a soft shade along one side"""
    if face in ("up", "down"):
        return
    for y in range(h):
        _put(px, w, h, 0, y, HOOD2)
        _put(px, w, h, w - 1, y, HOOD2)
        _put(px, w, h, w - 2, y, (214, 212, 226))


def spots(col, every=11):
    def f(face, px, w, h, base):
        for y in range(h):
            for x in range(w):
                if (x * 3 + y * 5) % every == 0 and (x // 2 + y // 3) % 2 == 0:
                    _put(px, w, h, x, y, col)
    return f


PIV = {"root": [0, 0, 0], "pool": [0, 0, 0], "tail": [0, 15, 1], "tail2": [0, 6, 6], "body": [0, 15, 0], "head": [0, 31, -5],
       "jaw": [0, 30.5, -9], "hair": [0, 40, -7], "rightArm": [10.5, 29.5, -1], "leftArm": [-10.5, 29.5, -1],
       "rightFore": [13.5, 17.5, -3], "leftFore": [-13.5, 17.5, -3], "rightHand": [14, 6, -5.5], "leftHand": [-14, 6, -5.5]}
PAR = {"pool": "root", "tail": "root", "tail2": "tail", "body": "root", "head": "body", "jaw": "head", "hair": "head",
       "rightArm": "body", "leftArm": "body", "rightFore": "rightArm", "leftFore": "leftArm", "rightHand": "rightFore", "leftHand": "leftFore"}

SKIN = P(SK, stipple())
SKIN_SH = P(SK2, stipple(SK3, 13))


def _hand(k, bone, w, s_, ring=False, scale=1.0, curl=1.0, up=False):
    """a big bony hand: the palm, four long two-jointed fingers ending in dark claws, the thumb; `w` the wrist,
    s_ = +1 right / -1 left. The fingers hang down (or point up, `up`) and curl forward (-z)."""
    sy = 1 if up else -1
    q = scale
    palm = [w[0] + 0.2 * s_ * q, w[1] + sy * 2.2 * q, w[2] - 0.6 * q]
    S.obox(k.m, bone, palm, [4.8 * q, 4.4 * q, 2.4 * q], SKIN, (0, sy, -0.15))
    for i in range(4):
        fx = palm[0] + (i - 1.5) * 1.15 * q * s_
        spread = (i - 1.5) * 0.18 * s_
        base = [fx, palm[1] + sy * 2.0 * q, palm[2] - 0.2 * q]
        L1, L2 = (4.2 if i in (1, 2) else 3.6) * q, (3.6 if i in (1, 2) else 3.0) * q
        d1 = S.norm([spread, sy, -0.35 * curl])
        mid = S.add(base, S.mul(d1, L1))
        S.obox(k.m, bone, S.add(base, S.mul(d1, L1 / 2)), [0.95 * q, L1 + 0.5 * q, 1.05 * q], SKIN, d1)
        d2 = S.norm([spread * 1.3, sy, -1.1 * curl])
        S.obox(k.m, bone, S.add(mid, S.mul(d2, L2 / 2)), [0.8 * q, L2 + 0.3 * q, 0.9 * q],
               P(SK, stipple(), rim_bottom(CLAW, SIDES4, max(1, int(3 * q))) if not up else rim_top(CLAW, SIDES4, max(1, int(3 * q)))), d2)
        if ring and i == 2:   # Yuta's ring on her left ring finger
            k.glow(bone, S.add(base, S.mul(d1, 1.2 * q)), [1.35 * q, 0.6 * q, 1.45 * q], RING, (255, 255, 255))
    tb = [palm[0] - 2.4 * q * s_, palm[1] - sy * 0.6 * q, palm[2] - 0.6 * q]          # the thumb, on the inner side
    dt = S.norm([-0.45 * s_, sy, -0.8])
    S.obox(k.m, bone, S.add(tb, S.mul(dt, 1.8 * q)), [1.0 * q, 3.8 * q, 1.1 * q], P(SK, stipple(), rim_bottom(CLAW, SIDES4, 2) if not up else rim_top(CLAW, SIDES4, 2)), dt)


def _rika():
    k = Shade(PIV, PAR)
    # ---- the tail: below the ribs she turns to black smoke that curls back over the ground
    S.curve_tube(k.m, "tail", [[0, 15.5, 0.8], [0, 10.5, 2.4], [0.4, 6.5, 5.6]], 4.6, 3.2, [P(TAIL, streaks(TAIL2, 4)), P(TAIL2)],
                 n=2, spins=(0, 45))
    S.curve_tube(k.m, "tail2", [[0.4, 6.5, 5.6], [-1.2, 3.4, 9.5], [0.8, 2.0, 13.5], [3.0, 3.4, 16.5]], 3.0, 0.5,
                 [P(TAIL), P(TAIL2, streaks(TAIL, 3))], n=1, spins=(0, 45))
    for i, (x, y, z) in enumerate(((3.6, 11, 2), (-3.4, 10, 3), (2.0, 6, 8.5))):   # torn wisps of smoke
        S.obox(k.m, "tail" if i < 2 else "tail2", [x, y, z], [1.6, 4.6, 1.6], P(TAIL2), (x * 0.15, 1, 0.3), 45)
    # ---- the torso: heavy and hunched, the deep ribbed chest pushed forward, broad muscular shoulders
    S.obox(k.m, "body", [0, 16.5, 0.6], [9.5, 4.5, 6.8], P(SK, stipple(), fade_dark(TAIL, 0.35)), (0, 1, 0))          # the waist
    S.obox(k.m, "body", [0, 20.2, -0.2], [12.0, 5.4, 8.0], P(SK, stipple(), ribs(3, y0=0.15, y1=0.8, arch=0.1)), (0, 1, -0.12))  # the belly
    S.obox(k.m, "body", [0, 25.6, -1.6], [17.0, 7.8, 9.8], P(SK, stipple(), ribs(4, y0=0.12, y1=0.9)), (0, 1, -0.3))      # the ribcage
    S.obox(k.m, "body", [0, 28.6, -4.6], [14.5, 3.4, 3.0], P(SK, stipple(), rim_bottom(SK3)), (0, 1, -0.3))             # the pectorals
    for s_ in (1, -1):  # the shoulders: big rounded deltoids (two boxes turned 45 apart)
        for sp in (0, 45):
            S.obox(k.m, "body", [s_ * 9.6, 29.6, -1.4], [6.8, 6.4, 6.8], SKIN if sp == 0 else SKIN_SH, (s_ * 0.35, 1, 0), sp)
    S.obox(k.m, "body", [0, 30.8, 1.4], [13.0, 4.0, 7.2], SKIN_SH, (0, 1, 0.5))                                   # the hunched back
    for i, y in enumerate((29.4, 25.6, 21.8)):  # the spine's knobs
        S.obox(k.m, "body", [0, y, 3.9 - i * 0.6], [2.2, 2.4, 1.8], P(SK2), (0, 1, 0.2), 45)
    S.obox(k.m, "body", [0, 31.0, -4.0], [6.4, 5.6, 6.0], SKIN_SH, (0, 0.6, -1))                                  # the neck, thrust forward
    # ---- the head: the ridged bulb, its one great eye, the tendrils, and the long vertical maw under it
    hc = [0, 39.4, -9.6]
    S.obox(k.m, "head", hc, [10.0, 10.0, 10.0], P(HOOD, streaks(HOOD2, 4)))                                       # the bulb's core
    for i in range(7):  # the petals: vertical ridged slabs round its front and sides, leaning in at the top
        a = math.radians((i - 3) * 27)
        n_ = [math.sin(a), 0, -math.cos(a)]
        c = S.add(hc, [n_[0] * 5.0, -0.2, n_[2] * 5.0])
        S.obox(k.m, "head", c, [3.0, 10.0, 1.6], P(HOOD, petal_lines), S.norm([-n_[0] * 0.22, 1, -n_[2] * 0.22]), 0, [math.cos(a), 0, math.sin(a)])
    for sp in (0, 45):  # the crown of the bulb
        S.obox(k.m, "head", [0, 44.6, -9.6], [7.6, 1.8, 7.6], P(HOOD, streaks(HOOD2, 3)), (0, 1, 0), sp)
    k.glow("head", [0, 40.6, -15.35], [4.6, 4.0, 0.4], EYE_W)                                                    # the eye: the white,
    k.glow("head", [0, 40.6, -15.6], [2.8, 2.8, 0.4], EYE_R, (240, 90, 90))                                     # the red ring,
    k.glow("head", [0, 40.6, -15.85], [1.2, 1.4, 0.3], EYE_P)                                                   # the pupil
    hp = P(TEND, spots(TEND2), rim_bottom(TEND2))
    for i in range(8):  # the tendrils: thick, white, spotted, curling out of the top and back of the bulb
        a = math.radians(-160 + i * 320 / 7)
        dx, dz = math.sin(a), -math.cos(a)
        b0 = [dx * 3.2, 43.8, -9.6 + dz * 3.2]
        out = 7.0 + (i % 2) * 1.6
        S.curve_tube(k.m, "hair", [b0, [dx * 6.0, 47.0 - (i % 2), -9.6 + dz * 6.0], [dx * out, 45.4, -9.6 + dz * out],
                                   [dx * (out + 1.4), 41.8 - (i % 3), -9.6 + dz * (out + 1.4)]],
                     1.35, 0.8, [hp], n=1, spins=(45,), knuckles=True)
    mp = P(MANE, streaks(MANE2, 3))
    for i in range(5):  # the long black hair falling from under the bulb down her back
        x = (i - 2) * 2.6
        S.curve_tube(k.m, "head", [[x, 36.0, -5.0], [x * 1.3, 31.0, 1.0], [x * 1.5, 22.0, 4.2 + (i % 2)], [x * 1.6, 14.0, 5.6]],
                     1.4, 0.7, [mp], n=1, flat=0.35, width=[1, 0, 0])
    # the maw, upper half (on the bulb): its front plate with the fangs, the cheeks, the throat behind
    S.obox(k.m, "head", [0, 32.6, -14.6], [10.0, 5.6, 1.0], P(SK, maw(True)))
    k.m.cubes[-1]["hires"] = 2
    S.obox(k.m, "head", [0, 32.6, -11.8], [8.0, 5.4, 5.4], P(MOUTH))
    for s_ in (1, -1):
        S.obox(k.m, "head", [s_ * 5.0, 32.6, -12.0], [1.6, 6.2, 5.6], SKIN_SH, (0, 1, 0), s_ * 8)
    # lower half (the jaw): its fangs, the cheeks, the throat and the tongue
    S.obox(k.m, "jaw", [0, 26.8, -14.0], [9.2, 6.6, 1.0], P(SK, maw(False)))
    k.m.cubes[-1]["hires"] = 2
    S.obox(k.m, "jaw", [0, 27.2, -11.4], [7.6, 6.2, 5.0], P(MOUTH))
    S.obox(k.m, "jaw", [0, 25.8, -12.4], [4.4, 1.2, 3.6], P(TONGUE, rim_bottom(MOUTH2)))
    for s_ in (1, -1):
        S.obox(k.m, "jaw", [s_ * 4.7, 27.0, -11.6], [1.5, 6.8, 5.0], SKIN_SH, (0, 1, 0), -s_ * 8)
    S.obox(k.m, "jaw", [0, 23.4, -11.8], [7.4, 1.6, 4.6], SKIN_SH)                                                 # the chin
    # ---- the arms: very long and thick, muscled, the elbows out; big clawed hands near the ground
    for s_, arm, fore, hand in ((1, "rightArm", "rightFore", "rightHand"), (-1, "leftArm", "leftFore", "leftHand")):
        sh, el, wr = PIV[arm], PIV[fore], PIV[hand]
        S.tube(k.m, arm, [[sh[0], sh[1] - 1.0, sh[2]], el], [3.2, 2.6], [SKIN], spins=(0, 45))
        S.obox(k.m, arm, S.add(S.mul(S.add(sh, el), 0.5), [s_ * 0.4, 0.5, -1.4]), [3.8, 6.4, 2.6], SKIN_SH, S.sub(sh, el))   # the biceps
        S.obox(k.m, fore, el, [4.4, 3.6, 4.4], SKIN_SH, (0, 1, 0), 45)                                             # the elbow
        S.tube(k.m, fore, [el, wr], [2.9, 2.0], [SKIN], spins=(0, 45))
        S.obox(k.m, fore, S.add(S.mul(S.add(el, wr), 0.5), [s_ * 0.6, 2.4, -0.8]), [3.0, 6.0, 2.6], SKIN, S.sub(el, wr))   # forearm muscle
        _hand(k, hand, wr, s_, ring=(s_ == -1))
    k.pool(10)
    return k


def rika():
    return _rika().m


def rika_glow():
    return _rika().g


# ------------------------------------------------------------------ the partial manifestation: one giant arm
ARM_PIV = {"root": [0, 0, 0], "pool": [0, 0, 0], "arm": [0, 2, 0], "fore": [0, 17, 0], "hand": [0, 31, -1]}
ARM_PAR = {"pool": "root", "arm": "root", "fore": "arm", "hand": "fore"}


def _rika_arm():
    """Rika's arm tearing up out of the black pool behind Yuta: black smoke at its root, a thick muscled pale upper arm,
    the elbow, the long forearm and her big clawed hand, the fingers hooked forward, the ring on her finger. It rises
    straight up (y up), the hand at the top."""
    k = Shade(ARM_PIV, ARM_PAR)
    S.curve_tube(k.m, "arm", [[0, 0.2, 0], [0.4, 3.0, 0.3], [0, 6.0, 0]], 5.6, 3.6, [P(TAIL, streaks(TAIL2, 4)), P(TAIL2)], n=1, spins=(0, 45))
    for i, a in enumerate((0, 120, 240)):  # torn wisps of smoke round it
        r = math.radians(a)
        S.obox(k.m, "arm", [math.cos(r) * 4.0, 2.4, math.sin(r) * 4.0], [1.6, 4.4, 1.6], P(TAIL2), (math.cos(r) * 0.4, 1, math.sin(r) * 0.4), 45)
    S.tube(k.m, "arm", [[0, 4.0, 0], [0, 17.0, 0]], [3.6, 3.0], [P(SK, stipple(), fade_dark(TAIL, 0.82))], spins=(0, 45))
    S.obox(k.m, "arm", [0, 11.0, -1.8], [4.6, 7.4, 3.0], SKIN_SH)                                                  # the biceps
    S.obox(k.m, "fore", [0, 17.0, 0], [5.4, 4.2, 5.4], SKIN_SH, (0, 1, 0), 45)                                    # the elbow
    S.tube(k.m, "fore", [[0, 17.0, 0], [0, 30.0, -1]], [3.3, 2.4], [SKIN], spins=(0, 45))
    S.obox(k.m, "fore", [0, 21.0, -1.4], [3.8, 6.6, 3.0], SKIN)                                                    # forearm muscle
    _hand(k, "hand", [0, 30.6, -1], 1, ring=True, scale=1.35, curl=1.3, up=True)
    k.pool(6)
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


def _rika_anims():
    """Timed to her brain in main.js (PET[CR.rika]): atk1 / atk2 land at 0.3 s (tick 6), the roar peaks at 0.45 s.
    Rest pose = the model as built (hunched, the hands near the ground); everything below is relative to it."""
    def idle(ph):  # floating and drifting a little, the chest heaving, the tendrils and the tail swaying
        return {"root": {"position": [sinw(ph, 1.2, 1, 0.25), 1.6 + sinw(ph, 1.4), 0]},
                "body": {"rotation": [10 + sinw(ph, 2.5), sinw(ph, 4, 1, 0.2), sinw(ph, 2.5, 1, 0.25)],
                         "scale": [1 + sinw(ph, 0.02, 2), 1 + sinw(ph, 0.015, 2), 1 + sinw(ph, 0.02, 2)]},
                "head": {"rotation": [-8 + sinw(ph, 3, 1, 0.1), sinw(ph, 9, 1, 0.3), sinw(ph, 4, 1, 0.6)]},
                "jaw": {"rotation": [4 + max(0.0, sinw(ph, 8, 2)), 0, 0]},
                "hair": {"rotation": [sinw(ph, 5, 1, 0.4), sinw(ph, 4, 1, 0.1), sinw(ph, 4, 1, 0.6)]},
                "rightArm": {"rotation": [-12 + sinw(ph, 5), 0, 6 + sinw(ph, 3, 1, 0.3)]},
                "leftArm": {"rotation": [-12 + sinw(ph, 5, 1, 0.5), 0, -6 - sinw(ph, 3, 1, 0.3)]},
                "rightFore": {"rotation": [-16 + sinw(ph, 6, 1, 0.2), 0, 0]}, "leftFore": {"rotation": [-16 + sinw(ph, 6, 1, 0.7), 0, 0]},
                "rightHand": {"rotation": [10 + sinw(ph, 10, 2), 0, 0]}, "leftHand": {"rotation": [10 + sinw(ph, 10, 2, 0.5), 0, 0]},
                "tail": {"rotation": [sinw(ph, 5, 1, 0.1), sinw(ph, 12), 0]},
                "tail2": {"rotation": [sinw(ph, 10, 1, 0.3), sinw(ph, 22, 1, 0.25), 0]}}

    def walk(ph):  # gliding forward, leaning into it, the long arms trailing and swinging, the tail whipping
        return {"root": {"position": [0, 2.4 + sinw(ph, 1.0, 2), 0]},
                "body": {"rotation": [26 + sinw(ph, 3, 2), sinw(ph, 6), sinw(ph, 3)]},
                "head": {"rotation": [-20 + sinw(ph, 3, 2), -sinw(ph, 6), 0]},
                "jaw": {"rotation": [10 + sinw(ph, 6, 2), 0, 0]},
                "hair": {"rotation": [18 + sinw(ph, 6, 2), 0, sinw(ph, 5)]},
                "rightArm": {"rotation": [22 + sinw(ph, 22), 0, 10]}, "leftArm": {"rotation": [22 - sinw(ph, 22), 0, -10]},
                "rightFore": {"rotation": [-30 + sinw(ph, 12, 1, 0.25), 0, 0]}, "leftFore": {"rotation": [-30 - sinw(ph, 12, 1, 0.25), 0, 0]},
                "rightHand": {"rotation": [20, 0, 0]}, "leftHand": {"rotation": [20, 0, 0]},
                "tail": {"rotation": [20 + sinw(ph, 6), sinw(ph, 18), 0]},
                "tail2": {"rotation": [26 + sinw(ph, 10, 1, 0.3), sinw(ph, 32, 1, 0.25), 0]}}
    # atk1: the right claw reared high over her head (the maw opening), then raked down across the enemy, the jaw
    # snapping shut on the blow, the whole body following through
    atk1 = anim(0.6, {
        "root": {"position": track([(0, Z), (0.18, [0, 3.0, 0], "out"), (0.3, [0, 0.4, 0], "in"), (0.6, Z)])},
        "rightArm": R((0, Z), (0.18, [-140, 0, 30], "out"), (0.3, [-45, 0, -12], "in"), (0.42, [-38, 0, -14]), (0.6, Z)),
        "rightFore": R((0, Z), (0.18, [-50, 0, 0]), (0.3, [-12, 0, 0], "in"), (0.6, Z)),
        "rightHand": R((0, Z), (0.18, [-40, 0, 0]), (0.3, [40, 0, 0], "in"), (0.6, Z)),
        "leftArm": R((0, Z), (0.18, [-20, 0, -18]), (0.3, [10, 0, -8]), (0.6, Z)),
        "body": R((0, Z), (0.18, [-8, 22, 6], "out"), (0.3, [26, -20, -4], "in"), (0.42, [24, -16, -3]), (0.6, Z)),
        "head": R((0, Z), (0.18, [-14, -12, 0]), (0.3, [-6, 14, 0]), (0.6, Z)),
        "jaw": R((0, Z), (0.18, [30, 0, 0]), (0.28, [32, 0, 0]), (0.34, [0, 0, 0], "in"), (0.6, Z)),
        "hair": R((0, Z), (0.18, [-12, 0, 0]), (0.34, [16, 0, 0]), (0.6, Z)),
        "tail": R((0, Z), (0.3, [12, -22, 0]), (0.6, Z)),
    })
    # atk2: the left arm flung out wide, then swept across in a backhand, the body twisting with it
    atk2 = anim(0.6, {
        "leftArm": R((0, Z), (0.18, [-30, 0, -85], "out"), (0.3, [-88, 0, 10], "in"), (0.42, [-84, 0, 16]), (0.6, Z)),
        "leftFore": R((0, Z), (0.18, [-30, 0, 0]), (0.3, [-6, 0, 0], "in"), (0.6, Z)),
        "leftHand": R((0, Z), (0.18, [-20, 0, 0]), (0.3, [24, 0, 0], "in"), (0.6, Z)),
        "rightArm": R((0, Z), (0.18, [-10, 0, 20]), (0.3, [-20, 0, 10]), (0.6, Z)),
        "body": R((0, Z), (0.18, [6, -28, -6], "out"), (0.3, [18, 28, 4], "in"), (0.42, [16, 24, 3]), (0.6, Z)),
        "head": R((0, Z), (0.18, [-10, 14, 0]), (0.3, [-12, -14, 0]), (0.6, Z)),
        "jaw": R((0, Z), (0.18, [26, 0, 0]), (0.3, [8, 0, 0]), (0.6, Z)),
        "hair": R((0, Z), (0.18, [0, 0, 12]), (0.3, [0, 0, -14]), (0.6, Z)),
        "tail": R((0, Z), (0.3, [10, 26, 0]), (0.6, Z)),
    })
    # special: the roar - she rears up, the head thrown back, the great maw gaping, the arms flung wide, shaking
    shake = [(0.3 + 0.07 * i, [0, 0, 3 if i % 2 else -3]) for i in range(1, 8)]
    special = anim(1.0, {
        "root": {"position": track([(0, Z), (0.3, [0, 4.0, 0], "out"), (0.8, [0, 4.0, 0]), (1.0, Z)])},
        "body": R((0, Z), (0.3, [-16, 0, 0], "out"), *[(t, [-18, 0, v[2]]) for t, v in shake], (0.9, [-10, 0, 0]), (1.0, Z)),
        "head": R((0, Z), (0.3, [-26, 0, 0], "out"), *[(t, [-30, v[2] * 1.4, 0]) for t, v in shake], (1.0, Z)),
        "jaw": {"rotation": track([(0, Z), (0.3, [48, 0, 0], "out"), (0.85, [50, 0, 0]), (1.0, Z)]),
                "position": track([(0, Z), (0.3, [0, -3.0, -1.0], "out"), (0.85, [0, -3.0, -1.0]), (1.0, Z)])},
        "hair": R((0, Z), (0.3, [-24, 0, 0]), (0.45, [-18, 0, 8]), (0.6, [-24, 0, -8]), (0.75, [-18, 0, 6]), (1.0, Z)),
        "rightArm": R((0, Z), (0.3, [-40, 0, 72], "out"), (0.8, [-44, 0, 76]), (1.0, Z)),
        "leftArm": R((0, Z), (0.3, [-40, 0, -72], "out"), (0.8, [-44, 0, -76]), (1.0, Z)),
        "rightFore": R((0, Z), (0.3, [-34, 0, 0]), (0.8, [-38, 0, 0]), (1.0, Z)),
        "leftFore": R((0, Z), (0.3, [-34, 0, 0]), (0.8, [-38, 0, 0]), (1.0, Z)),
        "rightHand": R((0, Z), (0.3, [-30, 0, 0]), (1.0, Z)), "leftHand": R((0, Z), (0.3, [-30, 0, 0]), (1.0, Z)),
        "tail": R((0, Z), (0.3, [-14, 0, 0]), (0.8, [-12, 0, 0]), (1.0, Z)),
        "tail2": R((0, Z), (0.3, [28, 0, 0]), (0.5, [28, 16, 0]), (0.7, [28, -16, 0]), (1.0, Z)),
    })
    # appear: the pool spreads and she pours up out of it - the arms first, hooking over its rim, then the bulb,
    # bowed, rising and lifting to look, the maw opening
    appear = anim(0.9, {
        "pool": {"scale": track([(0, 0.0), (0.2, 1.1, "out"), (0.3, 1.0), (0.7, 1.0), (0.9, 0.0, "in")])},
        "root": {"position": track([(0, [0, -88, 0]), (0.08, [0, -88, 0]), (0.72, [0, 3.0, 0], "out"), (0.9, [0, 1.6, 0])])},
        "body": R((0, [30, 0, 0]), (0.4, [30, 0, 0]), (0.85, [10, 0, 0])),
        "head": R((0, [20, 0, 0]), (0.45, [20, 0, 0]), (0.9, [-8, 0, 0])),
        "jaw": R((0, Z), (0.55, [34, 0, 0]), (0.9, [4, 0, 0])),
        "rightArm": R((0, [-150, 0, 20]), (0.35, [-150, 0, 20]), (0.65, [-30, 0, 30], "out"), (0.9, [-12, 0, 6])),
        "leftArm": R((0, [-150, 0, -20]), (0.35, [-150, 0, -20]), (0.65, [-30, 0, -30], "out"), (0.9, [-12, 0, -6])),
        "hair": R((0, [30, 0, 0]), (0.6, [30, 0, 0]), (0.9, Z)),
    })
    # vanish: she sinks back into the pool, the arms reaching up last
    vanish = anim(0.5, {
        "pool": {"scale": track([(0, 0.0), (0.1, 1.0, "out"), (0.45, 1.0), (0.5, 0.0)])},
        "root": {"position": track([(0, [0, 1.6, 0]), (0.08, [0, 3.0, 0]), (0.45, [0, -88, 0], "in"), (0.5, [0, -88, 0])])},
        "body": R((0, Z), (0.45, [26, 0, 0])),
        "head": R((0, Z), (0.45, [18, 0, 0])),
        "rightArm": R((0, Z), (0.45, [-150, 0, 16])), "leftArm": R((0, Z), (0.45, [-150, 0, -16])),
    })
    return {"idle": anim(None, _cyc(3.0, idle), True), "walk": anim(None, _cyc(1.2, walk), True), "atk1": atk1, "atk2": atk2,
            "special": special, "appear": appear, "vanish": vanish}


def _arm_anims():
    """The arm: it tears up out of the pool behind Yuta (0.3 s), sways, the fingers flexing; pose 1 - drawn back,
    then brought down over his shoulder onto the enemy (the blow lands at 0.3 s, tick 6), the claws raking."""
    def idle(ph):
        return {"arm": {"rotation": [sinw(ph, 5), 0, sinw(ph, 4, 1, 0.2)]}, "fore": {"rotation": [-12 + sinw(ph, 6, 1, 0.3), 0, 0]},
                "hand": {"rotation": [8 + sinw(ph, 10, 2), 0, 0]}}
    atk1 = anim(0.6, {
        "arm": R((0, Z), (0.15, [-22, 0, 6], "out"), (0.3, [62, 0, 0], "in"), (0.45, [58, 0, 0]), (0.6, [40, 0, 0])),
        "fore": R((0, Z), (0.15, [-34, 0, 0]), (0.3, [18, 0, 0], "in"), (0.6, [10, 0, 0])),
        "hand": R((0, Z), (0.15, [-30, 0, 0]), (0.3, [40, 0, 0], "in"), (0.45, [52, 0, 0]), (0.6, [30, 0, 0])),
    })
    appear = anim(0.35, {
        "pool": {"scale": track([(0, 0.0), (0.12, 1.1, "out"), (0.35, 1.0)])},
        "root": {"position": track([(0, [0, -70, 0]), (0.3, [0, 0, 0], "out"), (0.35, Z)])},
        "hand": R((0, [50, 0, 0]), (0.35, Z)),
    })
    vanish = anim(0.4, {
        "root": {"position": track([(0, Z), (0.4, [0, -70, 0], "in")])},
        "pool": {"scale": track([(0, 1.0), (0.35, 1.0), (0.4, 0.0)])},
    })
    return {"idle": anim(None, _cyc(2.0, idle), True), "atk1": atk1, "appear": appear, "vanish": vanish}


OWN_FILE = ("rika", "rika_arm")   # their animations / controllers: RP/animations/yuta_rika.animation.json (own files)
CREATURES = {
    "rika": dict(fn=rika, glow_fn=rika_glow, size=1.8, loops=["idle"], anims=_rika_anims(), poses={1: "atk1", 2: "atk2", 3: "special"},
                 walk="walk", label="Rika"),
    "rika_arm": dict(fn=rika_arm, glow_fn=rika_arm_glow, size=1.5, loops=["idle"], anims=_arm_anims(), poses={1: "atk1"},
                     label="Rika (Partial Manifestation)"),
}
