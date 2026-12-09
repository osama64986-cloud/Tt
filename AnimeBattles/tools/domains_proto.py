"""Domain expansions and Hollow Purple drawn by single effect entities: flat, painted 2D sprite planes (soft glows,
gradients, swirls, lightning) on a few bones, animated by keyframes and molang. No blocks, no particles needed.

  ab:domain_void           Gojo's Unlimited Void (wired to Gojo's domain in main.js)
  ab:domain_shrine         Sukuna's Malevolent Shrine, OPEN (no barrier): the shrine rises behind him over a pool of
                           blood, and Cleave / Dismantle slashes rain over a wide area (wired to Sukuna)
  ab:domain_shrine_closed  the same shrine inside a dark red barrier dome (wired to Sukuna)
  ab:fx_purple             Hollow Purple (PROTOTYPE ONLY: not used by the gameplay script)

Every model faces -z (the way the fighters' models face), so the script spawns it with the caster's yaw. The domains
have three stages run by an animation controller: open (plays once), hold (loops on query.life_time), and collapse,
entered when the script sets the synced int property ab:dphase to 1 (the domain ended or was broken); the script
removes the entity 1.4 s later.

All textures are 256 px atlases painted here (tools/fx_paint.py). Materials: entity_alphatest for the solid
painted parts, entity_alphablend for the glows, drawn in bone order (glows after the solids, big before small).
"""
import json
import math
import os
import random

import numpy as np

from fx_paint import Canvas, glow_lines, hexc, jagged, noise, ramp_layer, smooth

U = 16.0            # model units per block
TEX = 256


# ------------------------------------------------------------------ geometry helpers
def _face(reg, flip=False, inset=0.25):
    """a face's uv, pulled in a quarter texel all round so the edge never samples the neighbouring region"""
    x, y, w, h = reg
    x, y, w, h = x + inset, y + inset, w - 2 * inset, h - 2 * inset
    return {"uv": [x + w, y] if flip else [x, y], "uv_size": [-w, h] if flip else [w, h]}


def _r(v):
    return [round(float(a), 3) for a in v]


def quad(center, w, h, reg, rot=None, pivot=None):
    """a flat sprite: a zero-thickness cube in its XY plane, painted on both sides; the back shows the front as if
    through glass, so neighbouring sprites (sky panels, glyph rings) stay continuous from either side"""
    c = {"origin": _r([center[0] - w / 2, center[1] - h / 2, center[2]]), "size": _r([w, h, 0]),
         "uv": {"north": _face(reg), "south": _face(reg, True)}}
    if rot:
        c["rotation"] = _r(rot)
        c["pivot"] = _r(pivot or center)
    return c


def box(center, size, reg, rot=None, pivot=None):
    c = {"origin": _r([center[i] - size[i] / 2 for i in range(3)]), "size": _r(size),
         "uv": {f: _face(reg) for f in ("north", "south", "east", "west", "up", "down")}}
    if rot:
        c["rotation"] = _r(rot)
        c["pivot"] = _r(pivot or center)
    return c


def cross(center, size, reg, planes=4):
    """a round glow seen from the side at any angle: upright sprites crossed through one centre (like a flower)"""
    rots = [None, [0, 90, 0], [0, 45, 0], [0, -45, 0], [90, 0, 0]][:planes]
    return [quad(center, size, size, reg, rot=r, pivot=center) for r in rots]


def orb(center, size, reg, n=6):
    """a round silhouette from any side angle: n upright sprites fanned evenly round the vertical axis"""
    return [quad(center, size, size, reg, rot=[0, k * 180.0 / n, 0] if k else None, pivot=center) for k in range(n)]


def bone(name, pivot, cubes=None, parent="root", rotation=None):
    b = {"name": name, "pivot": _r(pivot)}
    if parent:
        b["parent"] = parent
    if rotation:
        b["rotation"] = _r(rotation)
    if cubes:
        b["cubes"] = cubes
    return b


def geo_file(ident, bones, w, h, off_y):
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": ident, "texture_width": TEX, "texture_height": TEX,
                        "visible_bounds_width": w, "visible_bounds_height": h, "visible_bounds_offset": [0, off_y, 0]},
        "bones": bones}]}


def _k(pairs):
    return {str(round(t, 3)): v for t, v in pairs}


def S(v):
    return [v] * 3


SEAMLESS = ("sky", "seed", "floor", "trench", "wall", "barrier", "pool", "wood", "roof", "pillar", "stone", "skulls", "horn", "mouth", "mouth2", "bone")


def atlas(regions):
    """paints the regions {name: ((x, y, w, h), painter)} into one 256 px image; a sprite's outer texel ring is
    cleared, so a neighbour's pixels never bleed onto its edges"""
    from PIL import Image
    im = Image.new("RGBA", (TEX, TEX), (0, 0, 0, 0))
    for name, (reg, fn) in regions.items():
        x, y, w, h = reg
        tile = fn(w, h)
        if name not in SEAMLESS:
            a = np.asarray(tile).copy()
            a[0, :, 3] = a[-1, :, 3] = a[:, 0, 3] = a[:, -1, 3] = 0
            tile = Image.fromarray(a, "RGBA")
        im.paste(tile, (x, y))
    return im


# ------------------------------------------------------------------ shared painters
def p_glow_ball(stops, swirl=None, seed=1):
    def fn(w, h):
        cv = Canvas(w, h)
        r, th = cv.polar()
        cv.over(ramp_layer(cv, r, stops))
        if swirl:
            col, n, amt = swirl
            s = 0.5 + 0.5 * np.sin(th * n + np.log(np.maximum(r, 0.02)) * 9.0)
            band = smooth(0.6, 1.0, s) * smooth(0.62, 0.12, r) * smooth(0.0, 0.1, r)
            cv.add(cv.layer(col, band * amt))
        return cv.done()
    return fn


def p_ring(core, glow, r0=0.86, width=0.035, inner_fade=None, sparkle=0, seed=3):
    def fn(w, h):
        cv = Canvas(w, h)
        r, th = cv.polar()
        if inner_fade:
            col, a = inner_fade
            cv.over(cv.layer(col, smooth(r0 - 0.45, r0, r) * (r < r0) * a))
        cv.add(cv.layer(glow, np.exp(-((r - r0) / (width * 3.2)) ** 2) * 0.85))
        cv.add(cv.layer(core, np.exp(-((r - r0) / width) ** 2)))
        if sparkle:
            rng = random.Random(seed)
            for _ in range(sparkle):
                a, rr = rng.uniform(0, 2 * math.pi), r0 + rng.uniform(-0.05, 0.05)
                d = np.hypot(r * np.cos(th) - rr * math.cos(a), r * np.sin(th) - rr * math.sin(a))
                cv.add(cv.layer(core, np.exp(-(d / 0.035) ** 2)))
        return cv.done()
    return fn


def p_star(core, glow, rays=4, long=0.95, thin=0.05, halo=0.35, rot=0.0):
    """a sparkle: a hot point, a soft halo, and `rays` thin tapering spikes"""
    def fn(w, h):
        cv = Canvas(w, h)
        r, th = cv.polar()
        cv.add(cv.layer(glow, np.exp(-(r / halo) ** 2) * 0.8))
        for k in range(rays):
            a = rot + k * 2 * math.pi / rays
            L = long if k % 2 == 0 else long * 0.6
            along = r * np.cos(th - a)
            perp = np.abs(r * np.sin(th - a))
            m = (along > 0) * np.exp(-(perp / (thin * np.maximum(1 - along / L, 0) + 1e-3)) ** 2) * np.clip(1 - along / L, 0, 1)
            cv.add(cv.layer(core, m))
        cv.add(cv.layer(core, np.exp(-(r / 0.08) ** 2)))
        return cv.done()
    return fn


def p_crack(core, glow, seed=5, n=7, width=0.55):
    """glass breaking: long jagged cracks running out from a point, with short splinters off them"""
    def fn(w, h):
        cv = Canvas(w, h)
        rng = random.Random(seed)
        cx, cy = w * 0.5, h * 0.5
        lines = []
        for k in range(n):
            a = k * 2 * math.pi / n + rng.uniform(-0.3, 0.3)
            L = rng.uniform(0.7, 0.98) * w * 0.5
            main = jagged((cx, cy), (cx + math.cos(a) * L, cy + math.sin(a) * L), rng, depth=4, rough=0.16)
            lines.append(main)
            for _ in range(2):
                i = rng.randrange(4, len(main) - 2)
                p0 = main[i]
                b = a + rng.choice([-1, 1]) * rng.uniform(0.5, 1.1)
                l2 = rng.uniform(0.1, 0.22) * w
                lines.append(jagged(p0, (p0[0] + math.cos(b) * l2, p0[1] + math.sin(b) * l2), rng, depth=3, rough=0.2))
        glow_lines(cv, lines, core, glow, width=width, glow=1.0, glow_alpha=0.45)
        r, _ = cv.polar()
        cv.add(cv.layer(core, np.exp(-(r / 0.07) ** 2) * 0.9))
        return cv.done()
    return fn


# ================================================================== HOLLOW PURPLE (prototype)
# Lapse Blue swells in Gojo's left hand (swirling lines sucked into it), Reversal Red in his right (rays thrown off
# it); he brings them together in front of him: a white-violet flash and a ring of shock, the purple sphere of
# imaginary mass forms (layered glows, a ring and crackling arcs), tears forward 40 blocks and leaves an erased trench
# with glowing rims that burn out.
P_REG = {
    "blue": (0, 0, 64, 64), "swirl": (64, 0, 64, 64), "red": (128, 0, 64, 64), "rays": (192, 0, 64, 64),
    "flash": (0, 64, 64, 64), "pglow": (64, 64, 64, 64), "pbody": (128, 64, 64, 64), "pring": (192, 64, 64, 64),
    "arc1": (0, 128, 64, 32), "arc2": (0, 160, 64, 32), "shock": (64, 128, 64, 64), "trench": (128, 128, 32, 64),
    "wall": (160, 128, 32, 64), "tail": (192, 128, 64, 32),
}


def p_swirl(w, h):
    cv = Canvas(w, h)
    rng = random.Random(9)
    lines = []
    for k in range(7):
        a0 = k * 2 * math.pi / 7 + rng.uniform(-0.2, 0.2)
        pts = []
        for i in range(40):
            f = i / 39
            rr = 0.98 - 0.7 * f
            a = a0 + f * 2.6
            pts.append((w / 2 + math.cos(a) * rr * w / 2, h / 2 + math.sin(a) * rr * h / 2))
        lines.append(pts)
    glow_lines(cv, lines, hexc("#f0fbff"), hexc("#4aa2ff"), width=0.9, glow=1.6, glow_alpha=1.0)
    r, _ = cv.polar()
    cv.px *= (smooth(0.2, 0.42, r) * smooth(1.0, 0.7, r))[..., None]
    return cv.done()


def p_rays(w, h):
    cv = Canvas(w, h)
    r, th = cv.polar()
    rng = random.Random(4)
    for k in range(16):
        a = k * 2 * math.pi / 16 + rng.uniform(-0.12, 0.12)
        L = rng.uniform(0.6, 1.0)
        along = r * np.cos(th - a)
        perp = np.abs(r * np.sin(th - a))
        taper = np.clip(1 - (along - 0.3) / (L - 0.3), 0, 1)
        m = (along > 0.28) * np.exp(-(perp / (0.045 * taper + 1e-3)) ** 2) * taper
        cv.add(cv.layer(hexc("#ff3a2a"), np.minimum(m * 2.2, 1) * 0.9))
        cv.add(cv.layer(hexc("#ffe2d6"), m * 0.9))
    cv.add(cv.layer(hexc("#ff2a2a"), np.exp(-((r - 0.32) / 0.07) ** 2) * 0.7))
    return cv.done()


def p_flash(w, h):
    cv = Canvas(w, h)
    r, th = cv.polar()
    cv.add(cv.layer(hexc("#b27bff"), np.exp(-(r / 0.55) ** 2) * 0.75))
    cv.add(cv.layer(hexc("#fbf3ff"), np.exp(-(r / 0.2) ** 2)))
    for k in range(8):
        a = k * math.pi / 4 + 0.1
        L = 1.0 if k % 2 == 0 else 0.6
        along = r * np.cos(th - a)
        perp = np.abs(r * np.sin(th - a))
        taper = np.clip(1 - along / L, 0, 1)
        cv.add(cv.layer(hexc("#ffffff"), (along > 0) * np.exp(-(perp / (0.06 * taper + 1e-3)) ** 2) * taper))
    return cv.done()


def p_pbody(w, h):
    cv = Canvas(w, h)
    r, th = cv.polar()
    cv.over(ramp_layer(cv, r, [(0, hexc("#fffaff")), (0.18, hexc("#f2e2ff")), (0.36, hexc("#c993ff")), (0.6, hexc("#9446ff")),
                                (0.78, hexc("#7b30f2")), (0.86, hexc("#a46cff", 0.9)), (0.94, hexc("#7a34ff", 0.45)), (1.0, hexc("#6a1fd6", 0.0))]))
    s = 0.5 + 0.5 * np.sin(th * 5 + r * 14.0)
    cv.add(cv.layer(hexc("#ffffff"), smooth(0.7, 1.0, s) * smooth(0.8, 0.3, r) * smooth(0.15, 0.3, r) * 0.35))
    return cv.done()


def p_arc(seed):
    def fn(w, h):
        cv = Canvas(w, h)
        rng = random.Random(seed)
        main = jagged((1, h * 0.5), (w - 1, h * rng.uniform(0.35, 0.65)), rng, depth=5, rough=0.28)
        lines = [main]
        for _ in range(3):
            i = rng.randrange(8, len(main) - 8)
            p0 = main[i]
            lines.append(jagged(p0, (p0[0] + rng.uniform(6, 14), p0[1] + rng.choice([-1, 1]) * rng.uniform(5, 11)), rng, depth=3, rough=0.35))
        glow_lines(cv, lines, hexc("#fdf8ff"), hexc("#a35cff"), width=0.55, glow=1.5, glow_alpha=1.0)
        u = cv.u
        cv.px *= (smooth(0.0, 0.08, u) * smooth(1.0, 0.92, u))[..., None]
        return cv.done()
    return fn


def p_trench(w, h):
    cv = Canvas(w, h)
    x = np.abs(cv.u - 0.5) * 2         # 0 centre .. 1 edge across the trench
    n = noise(cv.W, cv.H, 3, 21, periodic_y=True)
    cv.over(ramp_layer(cv, x + (n - 0.5) * 0.12, [(0, hexc("#07030d")), (0.42, hexc("#140826")), (0.54, hexc("#3a1470")),
                                                     (0.6, hexc("#c58bff")), (0.66, hexc("#7a2cf0")), (0.74, hexc("#2a1030", 0.9)),
                                                     (0.9, hexc("#1d0f14", 0.5)), (1.0, hexc("#1d0f14", 0.0))]))
    em = noise(cv.W, cv.H, 6, 22, periodic_y=True)
    cv.add(cv.layer(hexc("#8a3cff"), smooth(0.72, 0.85, em) * (x < 0.5) * 0.45))
    return cv.done()


def p_wall(w, h):
    cv = Canvas(w, h)
    v = cv.v
    n = noise(cv.W, cv.H, 4, 31, periodic_x=True)
    a = smooth(0.0, 1.0, v) ** 1.6 * (0.75 + 0.25 * n)
    cv.over(ramp_layer(cv, v, [(0, hexc("#7a2cf0")), (0.7, hexc("#a66bff")), (1.0, hexc("#efe0ff"))]))
    cv.px *= a[..., None]
    return cv.done()


def p_tail(w, h):
    cv = Canvas(w, h)
    y = np.abs(cv.v - 0.5) * 2
    f = cv.u * smooth(1.0, 0.9, cv.u)   # bright at the sphere's end, fading out behind it
    cv.add(cv.layer(hexc("#8b3dff"), smooth(1.0, 0.0, y) ** 1.5 * f ** 1.4 * 0.85))
    cv.add(cv.layer(hexc("#f1e2ff"), smooth(0.35, 0.0, y) * f ** 2.5))
    return cv.done()


def purple_texture(path):
    R = P_REG
    blue = p_glow_ball([(0, hexc("#f4fdff")), (0.12, hexc("#bfeaff")), (0.3, hexc("#4aa8ff")), (0.48, hexc("#1640e0")),
                        (0.53, hexc("#9fe2ff")), (0.58, hexc("#3b7dff", 0.7)), (1.0, hexc("#2a5bff", 0.0))],
                       swirl=(hexc("#e0f6ff"), 3, 0.55))
    red = p_glow_ball([(0, hexc("#fff4f2")), (0.12, hexc("#ffc6be")), (0.3, hexc("#ff4a42")), (0.48, hexc("#c8081c")),
                       (0.53, hexc("#ff9a86")), (0.58, hexc("#ff2a2a", 0.7)), (1.0, hexc("#ff1a2a", 0.0))])
    pglow = p_glow_ball([(0, hexc("#e4ccff", 0.55)), (0.4, hexc("#a060ff", 0.5)), (0.62, hexc("#7f34ff", 0.3)), (0.85, hexc("#6a1fd6", 0.08)), (1.0, hexc("#5a12c8", 0.0))])
    im = atlas({
        "blue": (R["blue"], blue), "swirl": (R["swirl"], p_swirl), "red": (R["red"], red), "rays": (R["rays"], p_rays),
        "flash": (R["flash"], p_flash), "pglow": (R["pglow"], pglow), "pbody": (R["pbody"], p_pbody),
        "pring": (R["pring"], p_ring(hexc("#fbf2ff"), hexc("#9b4dff"), r0=0.84, width=0.03, sparkle=10)),
        "arc1": (R["arc1"], p_arc(11)), "arc2": (R["arc2"], p_arc(29)),
        "shock": (R["shock"], p_ring(hexc("#f6ecff"), hexc("#a56aff"), r0=0.88, width=0.04, inner_fade=(hexc("#b98cff"), 0.35))),
        "trench": (R["trench"], p_trench), "wall": (R["wall"], p_wall), "tail": (R["tail"], p_tail),
    })
    im.save(path)


# Gojo's hands in his purple_split / purple_join poses (model coordinates in blocks, measured on gojo_eyes with the
# preview renderer): left hand (+x) holds Blue, right hand (-x) Red; in purple_join the right hand points ahead.
P_BLUE = (0.98, 1.36, -0.62)
P_RED = (-0.96, 1.36, -0.64)
P_JOIN = (-0.22, 1.40, -1.25)
P_DIST = 40.0


def purple_geometry():
    bl, rd, jn = ([c * U for c in p] for p in (P_BLUE, P_RED, P_JOIN))
    g = [0.0, 0.0, jn[2]]
    R = P_REG
    bones = [{"name": "root", "pivot": [0, 0, 0]},
             # the trench and its burning rims (drawn first: they lie under everything)
             bone("trench", g, [quad([0, 0.08, jn[2] - 8], 5.2 * U, 16, R["trench"], rot=[90, 0, 0])]),
             bone("shock", g, [quad([0, 0.12, jn[2]], 2 * U, 2 * U, R["shock"], rot=[90, 0, 0])]),
             bone("blue", bl, cross(bl, 0.8 * U, R["blue"])),
             bone("bswa", bl, [quad(bl, 1.35 * U, 1.35 * U, R["swirl"])], parent="blue"),
             bone("bswb", bl, [quad(bl, 1.35 * U, 1.35 * U, R["swirl"], rot=[0, 90, 0])], parent="blue"),
             bone("red", rd, cross(rd, 0.8 * U, R["red"])),
             bone("rraa", rd, [quad(rd, 1.6 * U, 1.6 * U, R["rays"])], parent="red"),
             bone("rrab", rd, [quad(rd, 1.6 * U, 1.6 * U, R["rays"], rot=[0, 90, 0])], parent="red"),
             bone("shot", jn),
             bone("pbody", jn, cross(jn, 2.8 * U, R["pbody"]), parent="shot"),
             bone("pring0", jn, [quad(jn, 3.3 * U, 3.3 * U, R["pring"])], parent="shot"),
             bone("pring1", jn, [quad(jn, 3.1 * U, 3.1 * U, R["pring"], rot=[0, 90, 0])], parent="shot")]
    rng = random.Random(3)
    for k in range(6):
        reg = R["arc1"] if k % 2 == 0 else R["arc2"]
        bones.append(bone(f"arc{k}", jn, [quad([jn[0] + 1.25 * U, jn[1], jn[2]], 1.9 * U, 0.95 * U, reg)], parent="shot",
                          rotation=[rng.uniform(-70, 70), rng.uniform(0, 360), rng.uniform(0, 360)]))
    # the haze last: it lies over the sphere's body instead of hiding it
    bones.append(bone("pglow", jn, cross(jn, 4.0 * U, R["pglow"]), parent="shot"))
    bones.append(bone("tail", jn, [quad([jn[0], jn[1], jn[2] + 3 * U], 6 * U, 1.6 * U, R["tail"], rot=[0, 90, 0]),
                               quad([jn[0], jn[1], jn[2] + 3 * U], 6 * U, 1.6 * U, R["tail"], rot=[90, 90, 0])], parent="shot"))
    # the trench's burning rims after the sphere: they lie over it in front and behind it at the back
    bones.append(bone("rims", g, [quad([sx * 2.5 * U, 0.6 * U, jn[2] - 8], 16, 1.2 * U, R["wall"], rot=[0, 90, 0]) for sx in (-1, 1)]))
    bones.append(bone("flash", jn, cross(jn, 3.2 * U, R["flash"])))
    bones.append(bone("shockv", jn, [quad(jn, 2.4 * U, 2.4 * U, R["shock"])]))
    return geo_file("geometry.ab.fx_purple", bones, 96, 16, 4)


def purple_animations():
    bl, rd, jn = ([c * U for c in p] for p in (P_BLUE, P_RED, P_JOIN))
    D = P_DIST * U
    LT = "query.life_time"
    to_join = lambda p: [round(jn[0] - p[0], 2), round(jn[1] - p[1], 2), round(jn[2] - p[2], 2)]
    a = {
        "blue": {"scale": _k([(0, S(0)), (0.25, S(1.25)), (0.4, S(0.95)), (0.55, S(1.05)), (1.08, S(1.0)), (1.16, S(0.7)), (1.2, S(0))]),
                 "position": _k([(0, [0, 0, 0]), (0.95, [0, 0, 0]), (1.15, to_join(bl))]),
                 "rotation": [0, f"{LT} * 220.0", 0]},
        "bswa": {"rotation": [0, 0, f"-{LT} * 520.0"], "scale": S(f"0.85 + math.mod({LT} * 2.0, 1.0) * -0.35 + 0.35")},
        "bswb": {"rotation": [f"{LT} * 480.0", 0, 0]},
        "red": {"scale": _k([(0, S(0)), (0.25, S(1.25)), (0.4, S(0.95)), (0.55, S(1.05)), (1.08, S(1.0)), (1.16, S(0.7)), (1.2, S(0))]),
                "position": _k([(0, [0, 0, 0]), (0.95, [0, 0, 0]), (1.15, to_join(rd))]),
                "rotation": [0, f"-{LT} * 200.0", 0]},
        "rraa": {"rotation": [0, 0, f"{LT} * 160.0"], "scale": S(f"0.7 + math.mod({LT} * 2.5, 1.0) * 0.55")},
        "rrab": {"rotation": [f"-{LT} * 140.0", 0, 0], "scale": S(f"0.7 + math.mod({LT} * 2.5 + 0.5, 1.0) * 0.55")},
        "flash": {"scale": _k([(0, S(0)), (1.12, S(0)), (1.18, S(1.5)), (1.26, S(1.1)), (1.45, S(0))]),
                  "rotation": [0, 0, f"{LT} * 90.0"]},
        "shockv": {"scale": _k([(0, S(0)), (1.14, S(0)), (1.16, S(0.5)), (1.45, S(2.6)), (1.46, S(0))])},
        "shock": {"scale": _k([(0, S(0)), (1.15, S(0)), (1.17, [0.6, 1, 0.6]), (1.7, [5, 1, 5]), (1.71, S(0))])},
        "shot": {"scale": _k([(0, S(0)), (1.15, S(0)), (1.3, S(1.2)), (1.42, S(0.85)), (1.6, S(1.0)), (2.9, S(2.3)), (3.0, S(2.7)), (3.25, S(0))]),
                 "position": _k([(0, [0, 0, 0]), (1.6, [0, 0, 0]), (2.9, [0, 0.4 * U, -D]), (3.25, [0, 0.4 * U, -D - 1.5 * U])])},
        "tail": {"scale": _k([(0, [1, 1, 0]), (1.6, [1, 1, 0]), (1.8, [1, 1, 1]), (2.9, [1, 1, 1]), (3.0, [1, 1, 0])])},
        "pglow": {"scale": S(f"1.0 + math.sin({LT} * 1440.0) * 0.06")},
        "pbody": {"rotation": [0, f"{LT} * 300.0", 0]},
        "pring0": {"rotation": [f"{LT} * 210.0", f"{LT} * 330.0", 0]},
        "pring1": {"rotation": [0, f"-{LT} * 260.0", f"{LT} * 190.0"]},
        "trench": {"scale": _k([(0, [0, 1, 0]), (1.6, [0, 1, 0]), (1.62, [0.6, 1, 0.5]), (2.9, [1.0, 1, D / 16]), (3.6, [1.0, 1, D / 16]),
                                (4.6, [0.0, 1, D / 16])])},
        "rims": {"scale": _k([(0, [0, 0, 0]), (1.6, [0, 0, 0]), (1.62, [0.6, 1, 0.5]), (2.9, [1.0, 1, D / 16]), (3.2, [1.0, 1.25, D / 16]),
                              (3.9, [1.0, 0.0, D / 16])])},
    }
    for k in range(6):  # crackling: each arc flashes on a few frames out of every cycle, at its own rhythm
        a[f"arc{k}"] = {"scale": S(f"math.mod(math.floor({LT} * {14 + 3 * k}.0 + {k * 0.37:.2f}), 3.0) == 0.0 ? 1.0 : 0.0"),
                        "rotation": [0, f"math.floor({LT} * {14 + 3 * k}.0) * 97.0", 0]}
    return {"animation.ab.fx_purple.fire": {"loop": "hold_on_last_frame", "animation_length": 4.6, "bones": a}}


# ------------------------------------------------------------------ entities and pack plumbing
def bp_entity(ident, prop=True):
    d = {"identifier": ident, "is_spawnable": False, "is_summonable": True}
    if prop:
        d["properties"] = {"ab:dphase": {"type": "int", "range": [0, 1], "default": 0, "client_sync": True}}
    return {"format_version": "1.21.60", "minecraft:entity": {
        "description": d,
        "components": {
            "minecraft:type_family": {"family": ["ab_vfx", "inanimate"]},
            "minecraft:collision_box": {"width": 0.01, "height": 0.01},
            "minecraft:physics": {"has_gravity": False, "has_collision": False},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
            "minecraft:health": {"value": 1, "max": 1},
            "minecraft:knockback_resistance": {"value": 1},
            "minecraft:fire_immune": True}}}


def rp_entity(ident, name, anims, animate, blend_bones):
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": ident,
        "materials": {"default": "entity_alphatest", "glow": "entity_alphablend"},
        "textures": {"default": f"textures/entity/vfx/{name}"},
        "geometry": {"default": f"geometry.ab.{name}"},
        "animations": anims, "scripts": {"animate": animate},
        "render_controllers": [f"controller.render.ab.{name}"]}}}


def render_controller(name, blend_bones):
    return {f"controller.render.ab.{name}": {
        "geometry": "Geometry.default", "textures": ["Texture.default"],
        "materials": [{"*": "Material.default"}] + [{b: "Material.glow"} for b in blend_bones],
        "ignore_lighting": True}}


def _merge(RP, rel, key, val):
    p = os.path.join(RP, rel)
    d = json.load(open(p))
    d[key].update(val)
    json.dump(d, open(p, "w"), indent=1)


def _dump(obj, path):
    json.dump(obj, open(path, "w"), indent=1)


def purple_write(AB):
    RP, BP = os.path.join(AB, "RP"), os.path.join(AB, "BP")
    os.makedirs(os.path.join(RP, "textures/entity/vfx"), exist_ok=True)
    purple_texture(os.path.join(RP, "textures/entity/vfx/fx_purple.png"))
    _dump(purple_geometry(), os.path.join(RP, "models/entity/fx_purple.geo.json"))
    _dump(bp_entity("ab:fx_purple", prop=False), os.path.join(BP, "entities/fx_purple.json"))
    blend = ["*"]
    rp = rp_entity("ab:fx_purple", "fx_purple", {"fire": "animation.ab.fx_purple.fire"}, ["fire"], blend)
    rp["minecraft:client_entity"]["description"]["materials"] = {"default": "entity_alphablend"}
    _dump(rp, os.path.join(RP, "entity/fx_purple.entity.json"))
    _merge(RP, "animations/ab.animation.json", "animations", purple_animations())
    _merge(RP, "render_controllers/ab.render_controllers.json", "render_controllers",
           {"controller.render.ab.fx_purple": {"geometry": "Geometry.default", "textures": ["Texture.default"],
                                               "materials": [{"*": "Material.default"}], "ignore_lighting": True}})


# ------------------------------------------------------------------ a barrier dome of sky panels (shared)
DOME_N, DOME_LATS = 16, [0, 18, 36, 54, 72]


def dome_panels(prefix, R, sky, parent="dome"):
    """16 x 4 flat panels on a hemisphere of radius R blocks, each its own bone (pivot at its centre) so the
    collapse can throw every piece of glass its own way; the sky region (x, y, 256 wide, 96 high) is painted
    seamless round the dome, twice"""
    r = R * U
    sx, sy, sw, sh = sky
    pw, ph = sw // 8, sh // 4
    bones, info = [], []
    for i in range(DOME_N):
        psi = i * 360.0 / DOME_N
        for j, (a, b) in enumerate(zip(DOME_LATS, DOME_LATS[1:])):
            mid, half = math.radians((a + b) / 2), math.radians((b - a) / 2)
            rc = r * math.cos(half)
            ctr = [rc * math.cos(mid) * math.sin(math.radians(psi)), rc * math.sin(mid), rc * math.cos(mid) * math.cos(math.radians(psi))]
            w = 2 * r * math.cos(math.radians(a)) * math.sin(math.pi / DOME_N) * 1.05
            h = 2 * r * math.sin(half) * 1.04
            reg = (sx + (i % 8) * pw, sy + (3 - j) * ph, pw, ph)
            name = f"{prefix}{i}_{j}"
            bones.append(bone(name, ctr, [quad(ctr, w, h, reg, rot=[math.degrees(mid), psi, 0])], parent=parent))
            info.append((name, psi, (a + b) / 2, ctr))
    return bones, info


def dome_shatter(info, seed, t0=0.18, t1=1.25):
    """collapse keys for the panels: each flies out along its normal, drops, tumbles and shrinks"""
    rng = random.Random(seed)
    out = {}
    for name, psi, lat, ctr in info:
        d = rng.uniform(3, 7) * U
        nx, ny, nz = (math.cos(math.radians(lat)) * math.sin(math.radians(psi)), math.sin(math.radians(lat)),
                      math.cos(math.radians(lat)) * math.cos(math.radians(psi)))
        st = t0 + rng.uniform(0, 0.25)
        end = [round(nx * d, 1), round(ny * d * 0.4 - rng.uniform(2, 5) * U, 1), round(nz * d, 1)]
        out[name] = {"position": _k([(0, [0, 0, 0]), (st, [0, 0, 0]), (t1, end)]),
                     "rotation": _k([(0, [0, 0, 0]), (st, [0, 0, 0]), (t1, [rng.uniform(-120, 120), rng.uniform(-60, 60), rng.uniform(-120, 120)])]),
                     "scale": _k([(0, S(1)), (st, S(1)), (st + 0.05, S(0.92)), (t1 - 0.25, S(0.6)), (t1, S(0))])}
    return out


def sphere_quads(center, rad, reg, n=12, lats=(-80, -60, -40, -20, 0, 20, 40, 60, 80)):
    """a closed sphere of flat panels round `center` (model units): smooth from outside, dark all round inside"""
    out = []
    for i in range(n):
        psi = (i + 0.5) * 360.0 / n
        for a, b in zip(lats, lats[1:]):
            mid, half = math.radians((a + b) / 2), math.radians((b - a) / 2)
            rc = rad * math.cos(half)
            p = [center[0] + rc * math.cos(mid) * math.sin(math.radians(psi)), center[1] + rc * math.sin(mid),
                 center[2] + rc * math.cos(mid) * math.cos(math.radians(psi))]
            w = 2 * rad * math.cos(mid) * math.sin(math.pi / n) * 1.14
            out.append(quad(p, w, 2 * rad * math.sin(half) * 1.06, reg, rot=[math.degrees(mid), psi, 0]))
    for sgn in (-1, 1):
        cap = 1.45 * rad * math.cos(math.radians(lats[-1]))
        for yaw in (0, 45):
            out.append(quad([center[0], center[1] + sgn * rad * math.sin(math.radians(lats[-1])) * 0.99, center[2]], cap, cap, reg, rot=[90, yaw, 0]))
    return out


def sky_points(n, R, seed, lat=(8, 62)):
    rng = random.Random(seed)
    pts = []
    for _ in range(n):
        psi = rng.uniform(0, 360)
        la = math.degrees(math.asin(rng.uniform(math.sin(math.radians(lat[0])), math.sin(math.radians(lat[1])))))
        pts.append((psi, la))
    return pts


def facing_quad(psi, lat, rad, size, reg, h=None):
    """a sprite on the inside of a sphere of radius rad (model units), turned to face its centre"""
    p = [rad * math.cos(math.radians(lat)) * math.sin(math.radians(psi)), rad * math.sin(math.radians(lat)),
         rad * math.cos(math.radians(lat)) * math.cos(math.radians(psi))]
    return quad(p, size, h or size, reg, rot=[lat, psi, 0])


def ring_quads(radius, y, n, height, reg_of):
    """a ring of n upright sprites round the y axis, facing its centre (a band of light / of glyphs)"""
    out = []
    for j in range(n):
        psi = (j + 0.5) * 360.0 / n
        p = [radius * math.sin(math.radians(psi)), y, radius * math.cos(math.radians(psi))]
        w = 2 * radius * math.sin(math.pi / n) * 1.02
        out.append(quad(p, w, height, reg_of(j), rot=[0, psi, 0]))
    return out


# ================================================================== UNLIMITED VOID
# A dome (radius 15) of deep space: an indigo-black sky of violet and blue nebulae, a dusty galaxy band and
# thousands of pin-point stars, with streams of light running up into a white light at the zenith (the "infinite
# information"); a dark mirror floor; sparkling stars; rings of glyph-strips (streams of information) racing round;
# a sure-hit pulse sweeping the floor. Open: a smooth black sphere with a violet rim swells out of Gojo's hand sign
# and swallows the arena; inside it the dome is revealed and switches on. Collapse: cracks run through the sky and
# it shatters like glass, the pieces flying out and falling away.
V_R = 15.0
V_REG = {"sky": (0, 0, 256, 96), "floor": (0, 96, 128, 128), "cap": (128, 96, 64, 64), "seed": (192, 96, 64, 64),
         "spark": (128, 160, 32, 32), "spark2": (160, 160, 32, 32), "crack": (192, 160, 64, 64), "pulse": (128, 192, 64, 64),
         "glyph_a": (0, 224, 128, 16), "glyph_b": (0, 240, 128, 16), "beam": (192, 224, 16, 32)}
V_SKY_TOP = hexc("#0c0b26")


def p_void_sky(w, h):
    cv = Canvas(w, h)
    v, u = cv.v, cv.u
    cv.over(ramp_layer(cv, v, [(0, V_SKY_TOP), (0.2, hexc("#03030c")), (0.55, hexc("#010104")), (0.85, hexc("#020208")), (1.0, hexc("#05040f"))]))
    n1 = noise(cv.W, cv.H, 3, 41, octaves=5, periodic_x=True)
    n2 = noise(cv.W, cv.H, 4, 42, octaves=5, periodic_x=True)
    n3 = noise(cv.W, cv.H, 6, 43, octaves=4, periodic_x=True)
    band_c = 0.52 + 0.22 * np.sin(u * 2 * math.pi + 0.6)
    band = np.exp(-((v - band_c) / 0.16) ** 2)
    cv.add(cv.layer(hexc("#2a1560"), smooth(0.62, 0.92, n1) * 0.18 * band))
    cv.add(cv.layer(hexc("#5f8cff"), band * (0.18 + 0.4 * smooth(0.4, 0.9, n3))))
    cv.add(cv.layer(hexc("#dff2ff"), np.exp(-((v - band_c) / 0.05) ** 2) * (0.3 + 0.5 * smooth(0.5, 0.9, n2))))
    rng = random.Random(44)
    for k in range(700):       # pin-point stars, thicker in the galaxy band
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        bc = 0.52 + 0.22 * math.sin(x / w * 2 * math.pi + 0.6)
        if rng.random() > 0.35 + 0.65 * math.exp(-((y / h - bc) / 0.18) ** 2):
            continue
        b = rng.uniform(0.35, 0.8) if rng.random() < 0.9 else 1.0
        col = rng.choice([hexc("#ffffff"), hexc("#cfe6ff"), hexc("#e8d8ff"), hexc("#a8dcff")])
        d = np.hypot(cv.u * w - x, cv.v * h - y)
        cv.add(cv.layer(col, np.exp(-(d / 0.42) ** 2) * b))
    # streams of light running up towards the zenith (the meridians of the dome all meet there)
    lines = []
    for k in range(18):
        x = rng.uniform(0, w)
        y0, y1 = rng.uniform(0.25, 0.95) * h, rng.uniform(-0.1, 0.3) * h
        lines.append([(x, y0), (x + rng.uniform(-1.5, 1.5), y1)])
    lay = Canvas(w, h)
    glow_lines(lay, lines, hexc("#e8f6ff"), hexc("#3f8cff"), width=0.35, glow=0.9, glow_alpha=0.5, core_alpha=0.55)
    lay.px *= smooth(1.0, 0.1, cv.v)[..., None] * 0.9
    cv.add(lay.px)
    cv.px[..., 3] = 1.0
    return cv.done()


def p_void_floor(w, h):
    cv = Canvas(w, h)
    r, th = cv.polar()
    cv.over(ramp_layer(cv, r, [(0, hexc("#0e1638")), (0.3, hexc("#04060f")), (0.75, hexc("#020205")), (1.0, hexc("#04040c"))]))
    n0 = noise(cv.W, cv.H, 4, 50)
    cv.add(cv.layer(hexc("#5f86ff"), (0.5 + 0.5 * np.cos(r * 46 + n0 * 9)) ** 8 * smooth(1.0, 0.15, r) * 0.16))
    rng = random.Random(51)
    for k in range(320):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        d = np.hypot(cv.u * w - x, cv.v * h - y)
        cv.add(cv.layer(hexc("#cfe2ff"), np.exp(-(d / 0.45) ** 2) * rng.uniform(0.3, 0.9)))
    cv.px *= (r < 0.995)[..., None]
    return cv.done()


def p_void_cap(w, h):
    cv = Canvas(w, h)
    r, th = cv.polar()
    cv.over(ramp_layer(cv, r, [(0, hexc("#ffffff")), (0.08, hexc("#eaf7ff")), (0.2, hexc("#8fc8ff")), (0.42, hexc("#2a3a9a")),
                                (0.7, hexc("#10103a")), (1.0, V_SKY_TOP)]))
    rays = (0.5 + 0.5 * np.cos(th * 12)) ** 10 * smooth(0.9, 0.1, r)
    cv.add(cv.layer(hexc("#b8e0ff"), rays * 0.35))
    cv.px *= (r < 1.0)[..., None]
    return cv.done()


def p_void_seed(w, h):
    """the swelling darkness: near-black, with faint violet currents"""
    cv = Canvas(w, h)
    n = noise(cv.W, cv.H, 3, 55, octaves=4, periodic_x=True, periodic_y=True)
    cv.over(cv.layer(hexc("#020107"), np.ones((cv.H, cv.W))))
    cv.add(cv.layer(hexc("#22125e"), smooth(0.55, 0.9, n) * 0.4))
    cv.add(cv.layer(hexc("#14226e"), smooth(0.62, 0.92, 1 - n) * 0.25))
    return cv.done()


def p_glyphs(seed, core, glow):
    """a strip of streaming information: a band of light carrying two rows of bold little glyphs"""
    def fn(w, h):
        cv = Canvas(w, h)
        v = cv.v
        cv.add(cv.layer(glow, np.exp(-((v - 0.5) / 0.3) ** 2) * 0.28))
        cv.add(cv.layer(core, np.exp(-((v - 0.5) / 0.04) ** 2) * 0.25))
        rng = random.Random(seed)
        segs = []
        for row in (h * 0.3, h * 0.7):
            x = rng.uniform(0, 3)
            while x < w - 5:
                y0, y1 = row - 2.2, row + 2.2
                kind = rng.randrange(8)
                if kind == 0:
                    segs += [[(x, y0), (x, y1)], [(x, y1), (x + 2.5, y1)]]
                elif kind == 1:
                    segs += [[(x, y0), (x + 3, y0)], [(x + 1.5, y0), (x + 1.5, y1)]]
                elif kind == 2:
                    segs += [[(x, y0), (x + 3, y0)], [(x + 3, y0), (x + 3, y1)], [(x, y1), (x + 3, y1)]]
                elif kind == 3:
                    segs += [[(x, row), (x + 3, row)], [(x + 1.5, y0), (x + 1.5, y1)]]
                elif kind == 4:
                    segs += [[(x, y0), (x, y1)], [(x + 2.5, y0), (x + 2.5, y1)], [(x, row), (x + 2.5, row)]]
                elif kind == 5:
                    segs.append([(x, row), (x + 0.6, row)])
                elif kind == 6:
                    segs += [[(x, y1), (x + 1.5, y0)], [(x + 1.5, y0), (x + 3, y1)]]
                else:
                    x += 3
                x += rng.uniform(4.5, 6.5)
        glow_lines(cv, segs, core, glow, width=0.75, glow=0.9, glow_alpha=0.75)
        return cv.done()
    return fn


def p_beam(w, h):
    """a thread of light falling from the zenith: bright at the top, thinning out below"""
    cv = Canvas(w, h)
    y = np.abs(cv.u - 0.5) * 2
    f = smooth(0.0, 0.08, cv.v) * smooth(1.0, 0.35, cv.v)
    cv.add(cv.layer(hexc("#3f8cff"), np.exp(-(y / 0.45) ** 2) * f * 0.7))
    cv.add(cv.layer(hexc("#f2fbff"), np.exp(-(y / 0.1) ** 2) * f))
    return cv.done()


def void_texture(path):
    R = V_REG
    im = atlas({
        "sky": (R["sky"], p_void_sky), "floor": (R["floor"], p_void_floor), "cap": (R["cap"], p_void_cap), "seed": (R["seed"], p_void_seed),
        "spark": (R["spark"], p_star(hexc("#ffffff"), hexc("#7ec8ff"), rays=4, long=0.95, thin=0.07, halo=0.3)),
        "spark2": (R["spark2"], p_star(hexc("#f6eeff"), hexc("#a58bff"), rays=6, long=0.7, thin=0.06, halo=0.28, rot=0.3)),
        "crack": (R["crack"], p_crack(hexc("#ffffff"), hexc("#8fd6ff"), seed=5, width=0.8)),
        "pulse": (R["pulse"], p_ring(hexc("#eaf8ff"), hexc("#4aa8ff"), r0=0.9, width=0.03, inner_fade=(hexc("#4a8cff"), 0.25))),
        "glyph_a": (R["glyph_a"], p_glyphs(61, hexc("#eaf8ff"), hexc("#3f9cff"))),
        "glyph_b": (R["glyph_b"], p_glyphs(62, hexc("#f4ecff"), hexc("#9a6cff"))),
        "beam": (R["beam"], p_beam),
    })
    im.save(path)


V_RINGS = [  # radius, height (blocks), tilt x, tilt z, glyph strip, speed (deg / s)
    (8.0, 5.2, 12, 4, "glyph_a", 34), (10.5, 7.6, -16, 8, "glyph_b", -24), (6.5, 10.0, 22, -10, "glyph_a", 46), (12.6, 3.6, -4, -6, "glyph_b", 16)]


def void_geometry():
    R, reg = V_R, V_REG
    r = R * U
    bones = [{"name": "root", "pivot": [0, 0, 0]}]
    sy = 1.5 * U
    bones.append(bone("seed", [0, sy, 0], sphere_quads([0, sy, 0], 1.0 * U, reg["seed"])))
    bones.append(bone("dome", [0, 0, 0]))
    panels, info = dome_panels("v", R, reg["sky"])
    bones += panels
    top = math.radians(DOME_LATS[-1])
    cy = r * math.sin(top) * 0.985
    bones.append(bone("cap", [0, cy, 0], [quad([0, cy, 0], 2 * r * math.cos(top) * 1.12, 2 * r * math.cos(top) * 1.12, reg["cap"], rot=[90, 0, 0])], parent="dome"))
    bones.append(bone("floor", [0, 0, 0], [quad([0, 0.06, 0], 2 * r * 1.01, 2 * r * 1.01, reg["floor"], rot=[90, 0, 0])]))
    for s in range(3):
        pts = sky_points(16, R, 70 + s)
        bones.append(bone(f"stars{s}", [0, 0, 0], [facing_quad(psi, la, r * 0.93, (1.3 + 0.5 * ((k * 7 + s) % 3)) * U,
                                                                 reg["spark"] if (k + s) % 3 else reg["spark2"]) for k, (psi, la) in enumerate(pts)]))
    for k, (rad, y, tx, tz, g, sp) in enumerate(V_RINGS):
        gx, gy = reg[g][0], reg[g][1]
        bones.append(bone(f"tilt{k}", [0, y * U, 0], rotation=[tx, 0, tz]))
        bones.append(bone(f"ring{k}", [0, y * U, 0], ring_quads(rad * U, y * U, 16, 1.1 * U, lambda j, gx=gx, gy=gy: (gx + (j % 4) * 32, gy, 32, 16)),
                          parent=f"tilt{k}"))
    # the light at the zenith: a big sparkle under the cap and a halo ring turning round it
    zy = cy - 1.2 * U
    bones.append(bone("core", [0, zy, 0], cross([0, zy, 0], 5.5 * U, reg["spark"], planes=4)))
    # beams: light falling from the zenith in long threads
    rng = random.Random(81)
    beams = []
    for k in range(10):
        psi, rad = rng.uniform(0, 360), rng.uniform(0.35, 0.8) * r
        p = [rad * math.sin(math.radians(psi)), r * 0.45, rad * math.cos(math.radians(psi))]
        beams.append(quad(p, 0.45 * U, 8 * U, reg["beam"], rot=[0, psi, rng.uniform(-10, 10)]))
    bones.append(bone("beams", [0, 0, 0], beams))
    bones.append(bone("pulse", [0, 0.2, 0], [quad([0, 0.2, 0], 2 * U, 2 * U, reg["pulse"], rot=[90, 0, 0])]))
    # cracks across the sky, shown only as it breaks
    cr = []
    for k in range(12):
        psi, la = k * 30 + (k % 2) * 12, 18 + (k % 3) * 16
        cr.append(facing_quad(psi, la, r * 0.95, 9.5 * U, reg["crack"]))    # seen from inside
        cr.append(facing_quad(psi, la, r * 1.03, 10 * U, reg["crack"]))     # and from outside
    cr.append(quad([0, cy - 2, 0], 8 * U, 8 * U, reg["crack"], rot=[90, 0, 0]))
    bones.append(bone("cracks", [0, 0, 0], cr))
    return geo_file("geometry.ab.domain_void", bones, 2 * R + 10, R + 6, R / 2), info


V_BLEND = ["stars*", "ring*", "core", "beams", "pulse", "cracks"]


def void_animations(info):
    A = {}
    o = {
        "seed": {"scale": _k([(0, S(0.05)), (0.15, S(0.6)), (0.45, S(2.6)), (0.8, S(8)), (1.06, S(15.8)), (1.12, S(15.8)), (1.13, S(0))]),
                 "rotation": _k([(0, [0, 0, 0]), (1.13, [0, 120, 0])])},
        "dome": {"scale": _k([(0, S(0)), (1.05, S(0)), (1.06, S(1))])},
        "floor": {"scale": _k([(0, S(0)), (1.05, S(0)), (1.06, S(1))])},
        "core": {"scale": _k([(0, S(0)), (1.35, S(0)), (1.55, S(2.2)), (1.8, S(1))])},
        "beams": {"scale": _k([(0, [1, 0, 1]), (1.5, [1, 0, 1]), (1.9, [1, 1, 1])])},
        "pulse": {"scale": _k([(0, S(0)), (2.0, S(0)), (2.01, S(1))])},
    }
    for k in range(3):
        t0 = 1.32 + 0.12 * k
        o[f"stars{k}"] = {"scale": _k([(0, S(0)), (t0, S(0)), (t0 + 0.2, S(1.4)), (t0 + 0.35, S(1))])}
    for k in range(len(V_RINGS)):
        t0 = 1.5 + 0.1 * k
        o[f"ring{k}"] = {"scale": _k([(0, S(0)), (t0, S(0)), (t0 + 0.35, S(1))])}
    A["open"] = {"loop": "hold_on_last_frame", "animation_length": 2.2, "bones": o}
    LT = "query.life_time"
    h = {f"stars{s}": {"scale": S(f"1.0 + math.sin({LT} * {[170, 230, 140][s]}.0 + {s * 60}) * 0.22")} for s in range(3)}
    for k, (_, _, _, _, _, sp) in enumerate(V_RINGS):
        h[f"ring{k}"] = {"rotation": [0, f"{LT} * {sp}.0", 0]}
    h["dome"] = {"rotation": [0, f"{LT} * 3.0", 0]}
    h["core"] = {"rotation": [0, f"{LT} * 30.0", 0], "scale": S(f"1.0 + math.sin({LT} * 220.0) * 0.1")}
    h["beams"] = {"rotation": [0, f"{LT} * 8.0", 0]}
    h["cracks"] = {"scale": S("query.property('ab:dphase')")}   # only while it breaks
    pt = f"math.mod({LT}, 2.0)"
    h["pulse"] = {"scale": [f"0.3 + {pt} * 7.2", "1.0", f"0.3 + {pt} * 7.2"]}
    A["hold"] = {"loop": True, "bones": h}
    c = dome_shatter(info, 5, t0=0.32, t1=1.3)
    c["cracks"] = {"scale": _k([(0, S(0)), (0.03, S(0.35)), (0.14, S(1.0)), (0.38, S(1.0)), (0.42, S(0))])}
    c["cap"] = {"position": _k([(0, [0, 0, 0]), (0.25, [0, 0, 0]), (1.2, [0, -4 * U, 0])]),
                "rotation": _k([(0, [0, 0, 0]), (0.25, [0, 0, 0]), (1.2, [40, 0, 25])]),
                "scale": _k([(0, S(1)), (0.25, S(1)), (1.2, S(0))])}
    for k in range(3):
        c[f"stars{k}"] = {"scale": _k([(0, S(1)), (0.1 + 0.06 * k, S(1.5)), (0.3 + 0.06 * k, S(0))])}
    for k in range(len(V_RINGS)):
        c[f"ring{k}"] = {"scale": _k([(0, S(1)), (0.25, [1.25, 0, 1.25])])}
    c["beams"] = {"scale": _k([(0, S(1)), (0.2, [1, 0, 1])])}
    c["core"] = {"scale": _k([(0, S(1)), (0.12, S(3.0)), (0.4, S(0))])}
    c["pulse"] = {"scale": _k([(0, S(1)), (0.1, S(0))])}
    c["floor"] = {"scale": _k([(0, S(1)), (0.5, S(1)), (1.3, [0, 1, 0])])}
    A["collapse"] = {"loop": "hold_on_last_frame", "animation_length": 1.3, "bones": c}
    return {f"animation.ab.domain_void.{k}": v for k, v in A.items()}


def domain_controller(name):
    return {f"controller.animation.ab.{name}": {"initial_state": "open", "states": {
        "open": {"animations": ["open", "hold"], "transitions": [{"collapse": "query.property('ab:dphase') == 1"}]},
        "collapse": {"animations": ["open", "hold", "collapse"]}}}}


def domain_write(AB, name, ident, tex_fn, geo, anims, blend):
    RP, BP = os.path.join(AB, "RP"), os.path.join(AB, "BP")
    os.makedirs(os.path.join(RP, "textures/entity/vfx"), exist_ok=True)
    tex_fn(os.path.join(RP, f"textures/entity/vfx/{name}.png"))
    _dump(geo, os.path.join(RP, f"models/entity/{name}.geo.json"))
    _dump(bp_entity(ident), os.path.join(BP, f"entities/{name}.json"))
    _dump(rp_entity(ident, name, {"open": f"animation.ab.{name}.open", "hold": f"animation.ab.{name}.hold",
                                  "collapse": f"animation.ab.{name}.collapse", "ctrl": f"controller.animation.ab.{name}"},
                    ["ctrl"], blend), os.path.join(RP, f"entity/{name}.entity.json"))
    _merge(RP, "animations/ab.animation.json", "animations", anims)
    _merge(RP, "animation_controllers/ab.animation_controllers.json", "animation_controllers", domain_controller(name))
    _merge(RP, "render_controllers/ab.render_controllers.json", "render_controllers", render_controller(name, blend))

# ------------------------------------------------------------------ Malevolent Shrine (open domain, no barrier)
SH_REG = {"roof": (0, 0, 128, 64), "wood": (128, 0, 64, 64), "skulls": (192, 0, 64, 64), "pool": (0, 64, 128, 128),
          "slash": (128, 64, 128, 32), "slash2": (128, 96, 128, 32), "mouth": (128, 128, 64, 64), "glow": (192, 128, 64, 64),
          "stone": (0, 192, 64, 64), "eye": (64, 192, 32, 32), "bone": (96, 192, 32, 32), "horn": (64, 224, 64, 32)}


def p_sh_roof(w, h):
    cv = Canvas(w, h)
    v, u = cv.v, cv.u
    cv.over(ramp_layer(cv, v, [(0, hexc("#2a0a0e")), (0.5, hexc("#120406")), (1.0, hexc("#050102"))]))
    tiles = (0.5 + 0.5 * np.cos(u * 2 * math.pi * 14)) ** 6
    cv.add(cv.layer(hexc("#5a1018"), tiles * 0.35))
    cv.add(cv.layer(hexc("#c22a2a"), smooth(0.9, 1.0, v) * 0.7))      # red-lit eave
    cv.px[..., 3] = 1.0
    return cv.done()


def p_sh_wood(w, h):
    cv = Canvas(w, h)
    n = noise(cv.W, cv.H, 2, 91, octaves=4, periodic_x=True, periodic_y=True)
    cv.over(ramp_layer(cv, cv.u, [(0, hexc("#1a0406")), (0.5, hexc("#5e0f14")), (1.0, hexc("#1a0406"))]))
    cv.add(cv.layer(hexc("#200000"), smooth(0.4, 0.8, n) * 0.5))
    cv.px[..., 3] = 1.0
    return cv.done()


def _px_skull(d, x, y, k, rnd):
    """one pixel-art skull, k pixels across, top-left at (x, y)"""
    B, S, D, I = (226, 214, 188), (168, 150, 122), (110, 92, 72), (18, 8, 8)
    h = int(k * 1.1)
    d.ellipse([x, y, x + k - 1, y + int(k * 0.8)], fill=B)                     # cranium
    d.rectangle([x + k // 5, y + int(k * 0.55), x + k - 1 - k // 5, y + h - 1], fill=B)   # jaw
    d.ellipse([x + k // 2, y + 1, x + k - 2, y + int(k * 0.75)], fill=S)        # shade on one side
    d.ellipse([x + 1, y + 1, x + k // 2, y + int(k * 0.35)], fill=(240, 232, 212))  # highlight
    ew = max(2, k // 4)
    for ex in (x + k // 5, x + k - k // 5 - ew):                                    # eye sockets
        d.rectangle([ex, y + int(k * 0.38), ex + ew - 1, y + int(k * 0.38) + ew], fill=I)
    d.point((x + k // 2, y + int(k * 0.66)), fill=I)                               # nose
    d.point((x + k // 2 - 1, y + int(k * 0.66)), fill=I)
    for tx in range(x + k // 5 + 1, x + k - k // 5 - 1, 2):                         # teeth
        d.point((tx, y + h - 2), fill=D)
    d.line([x + k // 5, y + h - 1, x + k - 1 - k // 5, y + h - 1], fill=D)


def p_sh_skulls(w, h):
    from PIL import Image, ImageDraw
    big = Image.new("RGBA", (w, h), (24, 10, 9, 255))
    d = ImageDraw.Draw(big)
    rnd = random.Random(93)
    for _ in range(16):   # scattered bones underneath
        x, y = rnd.randrange(w), rnd.randrange(h)
        L = rnd.randint(6, 14)
        dx, dy = rnd.choice([(1, 0), (0, 1), (1, 1), (1, -1)])
        d.line([x, y, x + dx * L, y + dy * L], fill=(150, 132, 104), width=2)
        d.rectangle([x - 1, y - 1, x + 1, y + 1], fill=(190, 176, 148))
    for row in range(4):   # skulls packed in rough rows, each one whole inside the tile so the faces tile cleanly
        for col in range(4):
            k = rnd.randint(12, 15)
            x = min(w - k, max(0, col * 16 + rnd.randint(-1, 2)))
            y = min(h - int(k * 1.1), max(0, row * 16 + rnd.randint(-1, 1)))
            _px_skull(d, x, y, k, rnd)
    return big


def p_sh_pool(w, h):
    cv = Canvas(w, h)
    r, th = cv.polar()
    n = noise(cv.W, cv.H, 4, 95)
    cv.over(ramp_layer(cv, r, [(0, hexc("#6a0a10")), (0.6, hexc("#3a0408")), (0.95, hexc("#1a0204")), (1.0, hexc("#1a0204", 0.0))]))
    cv.add(cv.layer(hexc("#ff4a4a"), (0.5 + 0.5 * np.cos(r * 40 + n * 8)) ** 12 * 0.25 * smooth(1.0, 0.3, r)))
    cv.px *= smooth(1.0, 0.9, r)[..., None]
    return cv.done()


def p_sh_slash(seed):
    def f(w, h):
        cv = Canvas(w, h)
        u, v = cv.u, cv.v
        rng = random.Random(seed)
        bend = 0.25 * rng.uniform(0.6, 1.0)
        c = 0.5 + bend * (1 - (2 * u - 1) ** 2) - bend / 2
        th = 0.11 * np.sin(np.clip(u, 0, 1) * math.pi) ** 0.7
        d = np.abs(v - c)
        cv.add(cv.layer(hexc("#ff2a3a"), np.exp(-(d / (th * 2.2 + 1e-3)) ** 2) * 0.7))
        cv.add(cv.layer(hexc("#ffffff"), smooth(1.0, 0.55, d / (th + 1e-3))))
        return cv.done()
    return f


def p_sh_mouth(w, h):
    """the shrine's maw: a dark throat, red gums, rows of long pointed fangs top and bottom and a tongue (pixel art)"""
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([2, 6, w - 3, h - 7], fill=(120, 8, 16, 255))          # gums
    d.ellipse([7, 14, w - 8, h - 15], fill=(16, 2, 4, 255))          # the throat
    d.ellipse([w // 2 - 9, h - 26, w // 2 + 9, h - 14], fill=(170, 30, 44, 255))   # tongue
    d.line([w // 2, h - 25, w // 2, h - 16], fill=(110, 10, 22, 255))
    n = 7
    for k in range(n):   # fangs: the middle ones longest
        cx = 9 + (w - 18) * (k + 0.5) / n
        L = 9 + 6 * (1 - abs(k - (n - 1) / 2) / ((n - 1) / 2))
        for top in (True, False):
            y0 = 13 if top else h - 14
            tip = y0 + L if top else y0 - L
            d.polygon([(cx - 3, y0), (cx + 3, y0), (cx, tip)], fill=(236, 226, 200, 255))
            d.line([(cx + 2, y0), (cx, tip)], fill=(170, 150, 120, 255))
    d.ellipse([w // 2 - 14, h // 2 - 3, w // 2 + 14, h // 2 + 3], fill=(230, 20, 30, 140))  # the red glow deep inside
    return im


def p_sh_bone(w, h):
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (w, h), (214, 200, 170, 255))
    d = ImageDraw.Draw(im)
    rnd = random.Random(17)
    for _ in range(18):
        x, y = rnd.randrange(w), rnd.randrange(h)
        d.line([x, y, x + rnd.randint(2, 6), y], fill=(176, 160, 128, 255))
    d.rectangle([0, h - 6, w, h], fill=(160, 140, 110, 255))
    return im


def p_sh_horn(w, h):
    """a horn's side: blood-black at the root fading to bone at the tip (u = root to tip), ridged"""
    from PIL import Image, ImageDraw
    im = Image.new("RGBA", (w, h), (0, 0, 0, 255))
    d = ImageDraw.Draw(im)
    for x in range(w):
        t = x / (w - 1)
        col = tuple(int(a + (b - a) * t) for a, b in zip((40, 4, 8), (230, 216, 186)))
        d.line([x, 0, x, h], fill=col + (255,))
        if x % 6 == 0:
            d.line([x, 0, x, h], fill=tuple(int(c * 0.7) for c in col) + (255,))
    return im


def p_sh_stone(w, h):
    cv = Canvas(w, h)
    n = noise(cv.W, cv.H, 3, 97, octaves=4, periodic_x=True, periodic_y=True)
    cv.over(ramp_layer(cv, n, [(0, hexc("#0e0606")), (1.0, hexc("#3a1a16"))]))
    cv.px[..., 3] = 1.0
    return cv.done()


def _rough_slash(seed):
    """the same rough pixel-art crescent as Sukuna's Dismantle (tools/sukuna_fx.py), so the domain's cuts match his"""
    def fn(w, h):
        import sukuna_fx
        return sukuna_fx.rough_crescent(seed).resize((w, h))
    return fn


def shrine_texture(path):
    R = SH_REG
    atlas({"roof": (R["roof"], p_sh_roof), "wood": (R["wood"], p_sh_wood), "skulls": (R["skulls"], p_sh_skulls),
           "pool": (R["pool"], p_sh_pool), "slash": (R["slash"], _rough_slash(5)), "slash2": (R["slash2"], _rough_slash(8)),
           "mouth": (R["mouth"], p_sh_mouth), "stone": (R["stone"], p_sh_stone),
           "bone": (R["bone"], p_sh_bone), "horn": (R["horn"], p_sh_horn),
           "glow": (R["glow"], p_ring(hexc("#ffd0d0"), hexc("#ff2a2a"), r0=0.8, width=0.05, inner_fade=(hexc("#a00010"), 0.3))),
           "eye": (R["eye"], p_star(hexc("#ffffff"), hexc("#ff3030"), rays=4, long=0.9, thin=0.06, halo=0.3)),
           }).save(path)


SH_Z = 7.0           # the shrine stands behind the caster (+z; models face -z)
SH_SLASH_GROUPS = 6


def shrine_geometry():
    reg = SH_REG
    z = SH_Z * U
    bones = [{"name": "root", "pivot": [0, 0, 0]}]
    bones.append(bone("pool", [0, 0, 0], [quad([0, 0.05, 0], 30 * U, 30 * U, reg["pool"], rot=[90, 0, 0])]))
    sh = []
    # bone mound: stacked skull-covered boxes
    # (cut in cells about 1.6 blocks across, so each face shows the skulls at their own size instead of stretched)
    for k, (w, hgt, y) in enumerate([(12, 1.6, 0.8), (9.5, 1.6, 2.4), (7, 1.4, 3.9)]):
        d = w * 0.8
        nx, nz = max(1, round(w / 1.6)), max(1, round(d / 1.6))
        for i in range(nx):
            for j in range(nz):
                if 0 < i < nx - 1 and 0 < j < nz - 1 and k < 2:
                    continue   # hidden inside the mound
                cx, cz = -w / 2 + (i + 0.5) * w / nx, -d / 2 + (j + 0.5) * d / nz
                sh.append(box([cx * U, y * U, z + cz * U], [w / nx * U, hgt * U, d / nz * U], reg["skulls"]))
    for x in (-2.6, 2.6):        # pillars
        for dz in (-2.0, 2.0):
            sh.append(box([x * U, 7.0 * U, z + dz * U], [0.9 * U, 6.4 * U, 0.9 * U], reg["wood"]))
    sh.append(box([0, 7.0 * U, z + 2.0 * U], [4.4 * U, 5.0 * U, 0.4 * U], reg["stone"]))      # back wall
    sh.append(quad([0, 7.2 * U, z + 1.75 * U], 4.2 * U, 4.2 * U, reg["mouth"]))                    # the maw inside
    # wide, low, dark roofs (two tiers) with upturned eaves
    for y, w, d in ((10.4, 12.0, 8.0), (12.8, 8.0, 5.6)):
        sh.append(box([0, y * U, z], [w * U, 0.5 * U, d * U], reg["roof"]))
        sh.append(box([0, (y + 0.7) * U, z], [w * 0.7 * U, 1.0 * U, d * 0.7 * U], reg["roof"]))
        for sx in (-1, 1):
            sh.append(box([sx * (w / 2 + 0.3) * U, (y + 0.3) * U, z], [1.4 * U, 0.4 * U, d * U], reg["roof"],
                          rot=[0, 0, sx * 30], pivot=[sx * (w / 2 - 0.3) * U, y * U, z]))
    sh.append(box([0, 14.3 * U, z], [1.0 * U, 1.6 * U, 1.0 * U], reg["wood"]))
    # two great horns curling up and out of the top roof, in segments that bend further each step
    for sx in (-1, 1):
        x, y, ang = sx * 2.0, 13.2, 35.0
        for k, (L, t) in enumerate(((2.0, 1.2), (1.8, 1.0), (1.6, 0.8), (1.4, 0.6), (1.1, 0.4))):
            r = math.radians(ang)
            cx, cy = x + sx * math.sin(r) * L / 2, y + math.cos(r) * L / 2
            sh.append(box([cx * U, cy * U, z], [t * U, (L + t) * U, t * U], reg["horn"], rot=[0, 0, -sx * ang], pivot=[cx * U, cy * U, z]))
            x, y, ang = x + sx * math.sin(r) * L, y + math.cos(r) * L, ang - 14   # out, then curving back up
    # bones and ribs jutting out of the skull mound
    rb = random.Random(7)
    for k in range(14):
        a = 2 * math.pi * k / 14 + rb.uniform(-0.2, 0.2)
        rad, y = rb.uniform(3.2, 5.6), rb.uniform(0.6, 3.2)
        px, pz = math.cos(a) * rad, math.sin(a) * rad * 0.8
        L = rb.uniform(1.6, 3.0)
        sh.append(box([px * U, (y + L / 2) * U, z + pz * U], [0.3 * U, L * U, 0.3 * U], reg["bone"],
                      rot=[rb.uniform(-35, 35), 0, rb.uniform(-35, 35)], pivot=[px * U, y * U, z + pz * U]))
    # fangs hanging from the lower roof's edge, in front of the maw
    for k in range(9):
        fx_ = -4.0 + k
        L = 1.0 if k % 2 else 1.6
        sh.append(box([fx_ * U, (10.1 - L / 2) * U, z - 3.9 * U], [0.35 * U, L * U, 0.35 * U], reg["bone"]))
    bones.append(bone("shrine", [0, 0, z], sh))
    bones.append(bone("eyes", [0, 7.2 * U, z], [quad([sx * 0.8 * U, 8.0 * U, z + 1.6 * U], 1.2 * U, 1.2 * U, reg["eye"]) for sx in (-1, 1)]))
    bones.append(bone("halo", [0, 7.2 * U, z + 1.5 * U], [quad([0, 7.2 * U, z + 1.5 * U], 9 * U, 9 * U, reg["glow"])]))
    rng = random.Random(101)
    for g in range(SH_SLASH_GROUPS):
        cubes = []
        for k in range(9):
            a = rng.uniform(0, 2 * math.pi)
            rad = rng.uniform(3.0, 20.0) * U
            p = [rad * math.cos(a), rng.uniform(0.6, 5.5) * U, rad * math.sin(a)]
            L = rng.uniform(3.5, 7.0) * U
            cubes.append(quad(p, L, L / 4, reg["slash" if k % 2 else "slash2"],
                              rot=[rng.uniform(-30, 30), math.degrees(-a) + rng.uniform(-40, 40), rng.uniform(-70, 70)]))
        bones.append(bone(f"slash{g}", [0, 0, 0], cubes))
    return geo_file("geometry.ab.domain_shrine", bones, 44, 23, 8)


SH_BLEND = ["slash*", "halo", "eyes", "pool"]


def shrine_animations():
    A = {}
    LT = "query.life_time"
    o = {"pool": {"scale": _k([(0, [0, 1, 0]), (0.5, S(1.1)), (0.7, S(1))])},
         "shrine": {"position": _k([(0, [0, -16 * U, 0]), (0.3, [0, -16 * U, 0]), (1.4, [0, 0.5 * U, 0]), (1.6, [0, 0, 0])]),
                    "scale": _k([(0, S(0)), (0.3, S(0)), (0.31, S(1))])},
         "eyes": {"scale": _k([(0, S(0)), (1.5, S(0)), (1.7, S(2)), (1.9, S(1))])},
         "halo": {"scale": _k([(0, S(0)), (1.4, S(0)), (1.8, S(1.4)), (2.0, S(1))])}}
    for g in range(SH_SLASH_GROUPS):
        o[f"slash{g}"] = {"scale": S(0)}
    A["open"] = {"loop": "hold_on_last_frame", "animation_length": 2.0, "bones": o}
    h = {"halo": {"rotation": [0, 0, f"{LT} * 40.0"], "scale": S(f"1.0 + math.sin({LT} * 200.0) * 0.08")},
         "eyes": {"scale": S(f"1.0 + math.sin({LT} * 300.0) * 0.2")}}
    for g in range(SH_SLASH_GROUPS):
        # each group flashes in for ~0.12 s of every 0.55 s, staggered, and only after the shrine is up
        ph = f"math.mod({LT} + {g * 0.55 / SH_SLASH_GROUPS:.3f}, 0.55)"
        h[f"slash{g}"] = {"scale": S(f"({LT} > 2.0) * ({ph} < 0.14) * (0.6 + {ph} * 4.0)"),
                          "rotation": [0, f"math.floor(({LT} + {g * 0.09:.2f}) / 0.55) * {37 + g * 23}.0", 0]}
    A["hold"] = {"loop": True, "bones": h}
    c = {"shrine": {"position": _k([(0, [0, 0, 0]), (0.3, [0, 0, 0]), (1.3, [0, -16 * U, 0])]),
                    "scale": _k([(0, S(1)), (1.2, S(1)), (1.3, S(0))])},
         "pool": {"scale": _k([(0, S(1)), (1.3, [0, 1, 0])])},
         "eyes": {"scale": _k([(0, S(1)), (0.2, S(0))])},
         "halo": {"scale": _k([(0, S(1)), (0.1, S(1.8)), (0.3, S(0))])}}
    for g in range(SH_SLASH_GROUPS):
        c[f"slash{g}"] = {"scale": _k([(0, S(1.3)), (0.06 * g + 0.1, S(1.0)), (0.06 * g + 0.25, S(0))])}
    A["collapse"] = {"loop": "hold_on_last_frame", "animation_length": 1.3, "bones": c}
    return {f"animation.ab.domain_shrine.{k}": v for k, v in A.items()}


def shrine_write(AB):
    domain_write(AB, "domain_shrine", "ab:domain_shrine", shrine_texture, shrine_geometry(), shrine_animations(), SH_BLEND)


def write(AB):
    """the Unlimited Void (called from build.py)"""
    geo, info = void_geometry()
    domain_write(AB, "domain_void", "ab:domain_void", void_texture, geo, void_animations(info), V_BLEND)
    shrine_write(AB)


def write_all(AB):
    write(AB)
    purple_write(AB)
