import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
"""Effect definitions: each returns a list of finished RGBA frames (CELL x CELL)."""
import math
from fxlib import Frame, StarSpec, draw_star, make_sparks, draw_sparks, crescent, spike, band, taper, diamond

D2R = math.pi / 180


def _seq(pal, keys, draw):
    out = []
    for i, k in enumerate(keys):
        F = Frame(pal)
        draw(F, i, k)
        out.append(F.finish())
    return out


# ------------------------------------------------------------------ PUNCH (style F family)
def punch_star(pal, n=8, R=0.62, hw=0.085, short=0.52, seed=1, cx=0.0, cy=0.0,
               bias=0.10, bias_dir=0.0, echo=True, light=False):
    """Standard style-F timeline. 6 frames (5 for light)."""
    sp = StarSpec(n=n, R=R, hw=hw, short=short, seed=seed, bias=bias, bias_dir=bias_dir)
    ep = StarSpec(n=n, R=R * 0.46, hw=hw * 0.80, short=0.5, hole=0.30, seed=seed + 7, rot=sp.rot + math.pi / n,
                  bias=bias, bias_dir=bias_dir)
    sparks = make_sparks(seed + 3, 7 if not light else 5, bias_dir, math.pi, bias=0.25)
    ex, ey = cx - 0.22, cy - 0.25  # echo star offset (up/back) breaks the symmetry

    if light:
        #       scale width hollow alpha  spark(dist,size,life)
        keys = [(0.55, 1.30, 0.00, 1.00, None),
                (1.00, 1.00, 0.00, 1.00, None),
                (1.07, 0.82, 0.22, 0.88, (0.62, 0.11, 1.0)),
                (1.12, 0.64, 0.42, 0.60, (0.78, 0.09, 0.7)),
                (1.16, 0.50, 0.58, 0.32, (0.90, 0.06, 0.4))]
        ekeys = [None] * 5
    else:
        keys = [(0.55, 1.30, 0.00, 1.00, None),
                (1.00, 1.00, 0.00, 1.00, None),
                (1.05, 0.88, 0.08, 1.00, (0.66, 0.12, 1.0)),
                (1.10, 0.74, 0.26, 0.88, (0.78, 0.11, 0.85)),
                (1.14, 0.60, 0.44, 0.62, (0.88, 0.09, 0.6)),
                (1.17, 0.48, 0.60, 0.34, (0.95, 0.06, 0.35))]
        ekeys = [None, None, (1.0, 1.0, 0.0, 1.0), (1.12, 0.8, 0.3, 0.8), (1.2, 0.6, 0.6, 0.45), None]
        if not echo:
            ekeys = [None] * 6

    def draw(F, i, k):
        sc, w, ho, al, spk = k
        F.group(al, lambda F, do, di: draw_star(F, do, di, sp, cx, cy, sc, w, ho, shorts=(i > 0)))
        e = ekeys[i]
        if e:
            F.group(e[3], lambda F, do, di: draw_star(F, do, di, ep, ex, ey, e[0], e[1], e[2], shorts=False))
        if spk:
            F.group(min(1, al + 0.1), lambda F, do, di: draw_sparks(F, do, di, sparks, cx, cy, spk[0], spk[1], spk[2]))
    return _seq(pal, keys, draw)


def P1(pal):  # 8 spikes, the standard
    return punch_star(pal, n=8, R=0.62, hw=0.085, seed=11)


def P2(pal):  # 6 chunkier spikes
    return punch_star(pal, n=6, R=0.62, hw=0.105, short=0.55, seed=23)


def P3(pal):  # 10 thin spikes
    return punch_star(pal, n=10, R=0.64, hw=0.058, short=0.46, seed=37)


def P4(pal):  # directional / off-centre: sits on the contact point, blasts forward (+x)
    sp = StarSpec(n=9, R=0.56, hw=0.075, short=0.5, seed=41, bias=0.55, bias_dir=0.0, jitter=0.12, rot=0.0)
    cx, cy = -0.34, 0.04
    sparks = make_sparks(5, 8, 0.0, math.pi * 0.45)
    # forward streaks (thin speed spikes in the hit direction)
    streaks = [(-14, 0.9, 0.030), (-5, 1.0, 0.024), (6, 0.95, 0.028), (15, 0.85, 0.022)]
    keys = [(0.55, 1.3, 0.0, 1.0, None, 0.5),
            (1.00, 1.0, 0.0, 1.0, None, 1.0),
            (1.05, 0.85, 0.12, 1.0, (0.70, 0.13, 1.0), 1.0),
            (1.10, 0.70, 0.38, 0.9, (0.95, 0.12, 0.85), 0.7),
            (1.14, 0.55, 0.62, 0.7, (1.12, 0.09, 0.6), 0.4),
            (1.17, 0.40, 0.84, 0.45, (1.25, 0.06, 0.35), 0.0)]

    def draw(F, i, k):
        sc, w, ho, al, spk, st = k
        F.group(al, lambda F, do, di: draw_star(F, do, di, sp, cx, cy, sc, w, ho, shorts=(i > 0)))
        if st > 0:
            def s(F, do, di):
                for ang, ln, hw in streaks:
                    r1 = 1.28 * ln * min(1, 0.6 + 0.4 * sc)
                    r0 = 0.30 + (r1 - 0.30) * (1 - st) * 0.9 + 0.12 * i
                    spike(F, do, di, cx, cy, ang * D2R, r0, r1, hw * w, core=True, waist=0.25)
            F.group(al, s)
        if spk:
            F.group(al, lambda F, do, di: draw_sparks(F, do, di, sparks, cx, cy, spk[0], spk[1], spk[2]))
    return _seq(pal, keys, draw)


def P5(pal):  # quick-combo stack of three small stars, popping one tick apart-ish (7 frames)
    stars = [(StarSpec(n=8, R=0.40, hw=0.07, seed=51), -0.30, -0.22, 0),
             (StarSpec(n=7, R=0.40, hw=0.07, seed=52), 0.22, -0.06, 2),
             (StarSpec(n=8, R=0.46, hw=0.075, seed=53), -0.04, 0.26, 4)]
    life = [(0.55, 1.3, 0.0, 1.0), (1.0, 1.0, 0.0, 1.0), (1.08, 0.75, 0.40, 0.85), (1.14, 0.5, 0.72, 0.5)]
    sparks = make_sparks(55, 6)

    def draw(F, i, k):
        for sp, cx, cy, t0 in stars:
            j = i - t0
            if 0 <= j < len(life):
                sc, w, ho, al = life[j]
                F.group(al, lambda F, do, di, sp=sp, cx=cx, cy=cy: draw_star(F, do, di, sp, cx, cy, sc, w, ho, shorts=j > 0))
        if i >= 5:
            F.group(0.9, lambda F, do, di: draw_sparks(F, do, di, sparks, -0.04, 0.26, 0.55 + 0.15 * (i - 5), 0.10, 1 - 0.4 * (i - 5)))
    return _seq(pal, range(7), draw)


def PL(pal):  # light hit: smaller, 5 frames, no echo star
    return punch_star(pal, n=8, R=0.50, hw=0.075, short=0.48, seed=61, light=True)


def PH(pal):
    """Heavy / charged strike: 7 frames, hold on peak, broken shock ring, counter-rotating echo star."""
    sp = StarSpec(n=12, R=0.64, hw=0.07, short=0.55, shw=0.05, seed=71, alt=0.32, bias=0.12)
    ep = StarSpec(n=8, R=0.36, hw=0.075, short=0.5, seed=72, rot=sp.rot + 0.2)
    sparks = make_sparks(73, 12, 0.0, math.pi, bias=0.15)
    ring_segs = [(-60, -15), (0, 40), (60, 110), (135, 170), (190, 235), (255, 300)]

    def ring(F, do, di, rad, thick):
        for a0, a1 in ring_segs:
            crescent(F, do, di, (0, 0), rad, a0 * D2R, a1 * D2R, thick, head=0.5, inner=False)

    #       scale width hollow alpha  echo(scale,w,hollow,alpha) ring(rad,thick,alpha) spark
    keys = [(0.45, 1.5, 0.0, 1.0, None, (0.22, 0.035, 1.0), None),
            (1.00, 1.1, 0.0, 1.0, None, (0.40, 0.030, 0.9), None),
            (1.03, 1.0, 0.0, 1.0, (1.0, 1.0, 0.0, 1.0), (0.58, 0.026, 0.85), (0.60, 0.12, 1.0)),
            (1.07, 0.85, 0.20, 1.0, (1.08, 0.85, 0.2, 0.9), (0.74, 0.020, 0.7), (0.72, 0.12, 0.9)),
            (1.10, 0.72, 0.34, 0.85, (1.15, 0.7, 0.4, 0.7), (0.86, 0.014, 0.5), (0.82, 0.10, 0.75)),
            (1.13, 0.6, 0.48, 0.6, (1.2, 0.55, 0.6, 0.4), None, (0.90, 0.08, 0.55)),
            (1.15, 0.48, 0.6, 0.32, None, None, (0.96, 0.05, 0.35))]

    def draw(F, i, k):
        sc, w, ho, al, e, rg, spk = k
        if rg:
            F.group(rg[2], lambda F, do, di: ring(F, do, di, rg[0], rg[1]))
        F.group(al, lambda F, do, di: draw_star(F, do, di, sp, 0, 0, sc, w, ho, shorts=i > 0, spin=-0.04 * i))
        if e:
            F.group(e[3], lambda F, do, di: draw_star(F, do, di, ep, 0, 0, e[0], e[1], e[2], shorts=True, spin=0.06 * i))
        if spk:
            F.group(al, lambda F, do, di: draw_sparks(F, do, di, sparks, 0, 0, spk[0], spk[1], spk[2]))
    return _seq(pal, keys, draw)


PUNCHES = [
    ("P1", "P1_star8", P1, "8 spikes - default jab/straight"),
    ("P2", "P2_star6", P2, "6 chunky spikes - alternate for hit 2"),
    ("P3", "P3_star10", P3, "10 thin spikes - fast / crisp hits"),
    ("P4", "P4_directional", P4, "off-centre, blasts in hit direction - finisher / launcher"),
    ("P5", "P5_combo3", P5, "three small stars stacked - rapid combo"),
    ("P-light", "PL_light", PL, "small, 5 frames - light / chip hit"),
    ("P-heavy", "PH_heavy", PH, "12 spikes, hold + shock ring - charged heavy strike"),
]


# ------------------------------------------------------------------ KICKS
# Kick cells represent a 1.0 block quad. Contact point slightly behind centre; energy goes along `d`.

def kick_K1(pal, side=False):
    """Swoosh + star: motion trail into a compact style-F star."""
    d = -32 * D2R if side else 0.0
    cx, cy = -0.12, 0.0
    sp = StarSpec(n=8, R=0.42, hw=0.075, short=0.5, seed=81, bias=0.25, bias_dir=d)
    ep = StarSpec(n=8, R=0.22, hw=0.08, seed=82, rot=sp.rot + math.pi / 8)
    sparks = make_sparks(83, 8, d, math.pi * 0.6)
    # side: crescent around a centre below-left, sweeping up to the contact point
    arc_c, arc_r = (cx - 0.08, cy + 0.62), 0.66
    a_tail, a_head = 150 * D2R, 268 * D2R
    lines = [(-0.42, 0.75, 0.030), (-0.30, 1.0, 0.040), (0.30, 0.9, 0.038), (0.42, 0.65, 0.028)]
    keys = [  # star(sc,w,ho,al) trail(grow,erode,al) spark
        ((0.5, 1.3, 0, 1), (0.75, 0.0, 1.0), None),
        ((1.0, 1.0, 0, 1), (1.0, 0.15, 1.0), None),
        ((1.06, 0.85, 0.10, 1), (1.0, 0.45, 0.9), (0.50, 0.11, 1.0)),
        ((1.1, 0.72, 0.28, 0.88), (1.0, 0.70, 0.7), (0.66, 0.10, 0.85)),
        ((1.14, 0.6, 0.45, 0.62), (1.0, 0.88, 0.4), (0.80, 0.08, 0.6)),
        ((1.17, 0.48, 0.6, 0.34), None, (0.90, 0.06, 0.35))]
    ekeys = [None, None, (1.0, 1.0, 0, 1), (1.12, 0.8, 0.3, 0.8), (1.2, 0.6, 0.6, 0.45), None]

    def draw(F, i, k):
        st, tr, spk = k
        if tr:
            g, er, al = tr
            if side:
                F.group(al, lambda F, do, di: crescent(F, do, di, arc_c, arc_r, a_tail, a_head, 0.085,
                                                     head=0.82, erode=er, grow=g))
            else:
                def L(F, do, di):
                    for off, ln, hw in lines:
                        x1 = cx - 0.16
                        x0 = x1 - 0.80 * ln * g
                        x0 = x0 + (x1 - x0) * er
                        if x1 - x0 > 0.03:
                            spike(F, do, di, x1, cy + off, math.pi, 0.0, x1 - x0, hw, core=True, waist=0.15)
                F.group(al, L)
        F.group(st[3], lambda F, do, di: draw_star(F, do, di, sp, cx, cy, st[0], st[1], st[2], shorts=i > 0))
        e = ekeys[i]
        if e:
            F.group(e[3], lambda F, do, di: draw_star(F, do, di, ep, cx + 0.22 * math.cos(d), cy + 0.22 * math.sin(d) - 0.05,
                                                      e[0], e[1], e[2], shorts=False))
        if spk:
            F.group(st[3], lambda F, do, di: draw_sparks(F, do, di, sparks, cx, cy, spk[0], spk[1], spk[2]))
    return _seq(pal, keys, draw)


def kick_K2(pal, side=False):
    """Wide fan: cone of long spikes along the kick direction + impact arc + back spikes."""
    d = -30 * D2R if side else 0.0
    cx, cy = -0.42 * math.cos(d), -0.42 * math.sin(d)
    import random
    rng = random.Random(91 + side)
    fan = []
    n = 11
    lo, hi = (-62, 48) if not side else (-70, 40)  # side: spread skewed toward the sweep
    for j in range(n):
        t = j / (n - 1)
        a = (lo + (hi - lo) * t) * D2R + rng.uniform(-3, 3) * D2R
        mid = 1 - abs(2 * t - 1)
        ln = (0.72 + 0.55 * mid ** 0.8) * (1 + rng.uniform(-0.12, 0.12)) * (0.82 if j % 2 else 1.0)
        hw = 0.050 + 0.030 * mid
        fan.append((d + a, ln, hw))
    back = [(d + math.pi + a * D2R, l) for a, l in ((-35, 0.30), (0, 0.22), (38, 0.28))]
    inner_fan = [(d + (a * D2R), l) for a, l in ((-40, 0.55), (-18, 0.75), (4, 0.82), (24, 0.65), (44, 0.45))]
    sparks = make_sparks(93, 10, d, math.pi * 0.45)
    # scale widths hollow alpha arc(rad,al) spark
    keys = [(0.55, 1.4, 0.0, 1.0, (0.16, 1.0), None),
            (1.00, 1.0, 0.0, 1.0, (0.24, 1.0), None),
            (1.06, 0.85, 0.10, 1.0, (0.30, 0.85), (0.95, 0.13, 1.0)),
            (1.11, 0.72, 0.32, 0.92, (0.36, 0.6), (1.10, 0.12, 0.85)),
            (1.15, 0.58, 0.56, 0.75, (0.42, 0.35), (1.22, 0.10, 0.6)),
            (1.18, 0.45, 0.76, 0.5, None, (1.32, 0.07, 0.4)),
            (1.20, 0.32, 0.90, 0.28, None, None)]
    r0b = 0.12

    def draw(F, i, k):
        sc, w, ho, al, arc, spk = k
        if arc:
            F.group(arc[1], lambda F, do, di: crescent(F, do, di, (cx, cy), arc[0], d - 70 * D2R, d + 70 * D2R,
                                                       0.030, head=0.5, inner=False))

        def fanf(F, do, di):
            for a, l in inner_fan:
                r1 = r0b + l * sc * 0.62
                rs = r0b + (r1 - r0b) * min(1, ho * 1.2)
                F.poly(di, diamond(cx, cy, a + 0.5 * (fan[1][0] - fan[0][0]), rs, r1, 0.04 * w * sc), F.pal["inner"])
            for a, l, hw in fan:
                r1 = min(1.28, r0b + l * sc)
                spike(F, do, di, cx, cy, a, r0b + (r1 - r0b) * ho, r1, hw * w * (1 - 0.4 * ho), core=True, waist=0.22)
        F.group(al, fanf)
        if spk:
            F.group(al, lambda F, do, di: draw_sparks(F, do, di, sparks, cx, cy, spk[0], spk[1], spk[2]))
    return _seq(pal, keys, draw)


def kick_K3(pal, side=False):
    """Shock rings: oval sonic-boom rings travelling along the kick + thin radial spikes."""
    d = -30 * D2R if side else 0.0
    cx, cy = -0.30 * math.cos(d), -0.30 * math.sin(d)
    sp = StarSpec(n=10, R=0.50, hw=0.04, short=0.45, shw=0.035, seed=101, bias=0.3, bias_dir=d, hole=0.25)
    sparks = make_sparks(103, 8, d, math.pi * 0.5)

    def ring(F, do, di, dist, b, thick, frac=1.0):
        c = (cx + dist * math.cos(d), cy + dist * math.sin(d))
        a = b * 0.36
        # ring is drawn as two thick-front crescents (the ring's leading face is heavier)
        span = 165 * frac
        crescent(F, do, di, c, a, -span * D2R / 1.0 * 0.5 - 0 * D2R, span * D2R * 0.5, thick, head=0.5,
                 inner=True, squash=b / a, rot=d)
        # faint back half (thin)
        crescent(F, do, di, c, a, (180 - span * 0.35) * D2R, (180 + span * 0.35) * D2R, thick * 0.35, head=0.5,
                 inner=False, squash=b / a, rot=d)

    # rings: list of (dist, b, thick, alpha) per frame
    keys = [((0.45, 1.3, 0.0, 1.0), [(0.10, 0.28, 0.05, 1.0)], None),
            ((1.0, 1.0, 0.0, 1.0), [(0.22, 0.46, 0.055, 1.0), (0.06, 0.22, 0.035, 0.9)], None),
            ((1.05, 0.85, 0.2, 1.0), [(0.40, 0.62, 0.050, 0.95), (0.20, 0.40, 0.040, 0.85)], (0.55, 0.12, 1.0)),
            ((1.09, 0.72, 0.3, 0.85), [(0.56, 0.74, 0.040, 0.8), (0.34, 0.54, 0.035, 0.7)], (0.72, 0.11, 0.85)),
            ((1.12, 0.6, 0.46, 0.58), [(0.68, 0.84, 0.028, 0.55), (0.46, 0.64, 0.026, 0.5)], (0.86, 0.09, 0.6)),
            ((1.14, 0.48, 0.6, 0.32), [(0.78, 0.90, 0.018, 0.3), (0.56, 0.72, 0.016, 0.28)], (0.96, 0.06, 0.35))]

    def draw(F, i, k):
        st, rings, spk = k
        for dist, b, th, al in rings:
            F.group(al, lambda F, do, di, dist=dist, b=b, th=th: ring(F, do, di, dist, b, th))
        F.group(st[3], lambda F, do, di: draw_star(F, do, di, sp, cx, cy, st[0], st[1], st[2], shorts=i > 0))
        if spk:
            F.group(st[3], lambda F, do, di: draw_sparks(F, do, di, sparks, cx, cy, spk[0], spk[1], spk[2]))
    return _seq(pal, keys, draw)


def kick_K4(pal, side=False):
    """Proposal 'Crescent Break': a sharp C-shaped shock crescent bulging along the kick, spikes punching
    through it, compact style-F star at contact, and shards. Shares the punch family's shape language."""
    d = -30 * D2R if side else 0.0
    cx, cy = -0.40 * math.cos(d), -0.40 * math.sin(d)
    sp = StarSpec(n=8, R=0.36, hw=0.075, short=0.5, seed=111, bias=0.2, bias_dir=d)
    thru = [(-24, 1.00, 0.055), (-8, 1.22, 0.07), (9, 1.12, 0.065), (25, 0.92, 0.05)]
    shards = make_sparks(113, 9, d, math.pi * 0.42)
    sw = [(-150, 0.55), (150, 0.5)] if not side else [(-140, 0.4), (160, 0.62)]

    keys = [  # star, crescent(rad, thick, half-span deg, alpha), thru(scale, hollow), spark
        ((0.5, 1.3, 0, 1), (0.24, 0.05, 50, 1.0), (0.45, 0.0), None),
        ((1.0, 1.0, 0, 1), (0.42, 0.10, 62, 1.0), (1.0, 0.0), None),
        ((1.04, 0.9, 0.1, 1), (0.52, 0.095, 68, 1.0), (1.05, 0.12), (0.80, 0.13, 1.0)),
        ((1.08, 0.75, 0.28, 0.88), (0.60, 0.075, 72, 0.85), (1.09, 0.38), (0.98, 0.12, 0.85)),
        ((1.11, 0.6, 0.45, 0.62), (0.66, 0.05, 75, 0.6), (1.12, 0.62), (1.12, 0.10, 0.6)),
        ((1.14, 0.48, 0.6, 0.34), (0.70, 0.028, 77, 0.32), (1.14, 0.84), (1.22, 0.07, 0.38))]

    def draw(F, i, k):
        st, cr, th, spk = k
        rad, thick, span, al = cr
        F.group(al, lambda F, do, di: crescent(F, do, di, (cx, cy), rad, d - span * D2R, d + span * D2R, thick,
                                               head=0.5, inner=True, squash=1.25))

        def T(F, do, di):
            sc, ho = th
            for a, l, hw in thru:
                r0 = 0.14
                r1 = min(1.35, r0 + l * sc)
                spike(F, do, di, cx, cy, d + a * D2R, r0 + (r1 - r0) * ho, r1, hw * (1 - 0.45 * ho), core=True, waist=0.24)
        F.group(st[3], T)
        F.group(st[3], lambda F, do, di: draw_star(F, do, di, sp, cx, cy, st[0], st[1], st[2], shorts=i > 0))
        if spk:
            F.group(st[3], lambda F, do, di: draw_sparks(F, do, di, shards, cx, cy, spk[0], spk[1], spk[2]))
    return _seq(pal, keys, draw)


KICKS = [
    ("K1", "K1_swoosh", kick_K1, "motion trail (speed lines / curved crescent) into a compact star"),
    ("K2", "K2_fan", kick_K2, "wide fan of spikes along the kick + impact arc"),
    ("K3", "K3_rings", kick_K3, "oval shock rings travelling along the kick + thin spikes"),
    ("K4", "K4_crescent", kick_K4, "NEW: sharp shock crescent + spikes breaking through + star"),
]
