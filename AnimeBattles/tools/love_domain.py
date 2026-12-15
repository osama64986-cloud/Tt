"""Yuta Okkotsu's Domain Expansion: Authentic Mutual Love (ab:domain_love) - one painted effect entity, no blocks, built
like Gojo's Unlimited Void (tools/domains.py: the same dome of sky panels, the same seed sphere swelling out of the
caster's hand sign, the same collapse: the sky shatters like glass and falls away).

After the manga (ch. 268-) and the wiki's "Authentic Mutual Love" image: a dim, desolate field under a dusky red sky,
with countless katanas stuck in the ground at every angle as far as the eye goes, and great pale rings (the ring motif:
Yuta's promise to Rika) hanging in the sky. Every sword holds a technique he has copied; he draws one from the ground
and uses it (main.js: the sure hit is a copied-technique strike).

Files of its own: RP/animations/yuta_domain.animation.json, RP/animation_controllers/yuta_domain.animation_controllers.json,
RP/render_controllers/yuta_domain.render_controllers.json (+ entity, geometry, texture). Light: 64 sky panels, 36
swords (two crossed sprites each), 3 rings, one floor - about 190 flat quads."""
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw

from fx_paint import Canvas, glow_lines, hexc, noise, ramp_layer, smooth
from domains import (U, S, _k, bone, quad, geo_file, dome_panels, dome_shatter, sphere_quads, p_crack, p_ring, atlas,
                     bp_entity, rp_entity, render_controller, domain_controller, _dump, DOME_LATS)

L_R = 15.0
REG = {"sky": (0, 0, 256, 96), "floor": (0, 96, 128, 128), "cap": (128, 96, 64, 64), "seed": (192, 96, 64, 64),
       "sword": (128, 160, 16, 64), "sword2": (144, 160, 16, 64), "ring": (160, 160, 64, 64), "crack": (224, 160, 32, 32),
       "glow": (224, 192, 32, 32), "dust": (128, 224, 64, 32)}
BLEND = ["rings", "glows", "cracks", "dust"]
SKY_TOP, SKY_MID, SKY_LOW = hexc("#1a0a14"), hexc("#5a1620"), hexc("#c2503a")


def p_sky(w, h):
    """dusk: a deep wine-dark zenith down to a smouldering red-orange band at the horizon, streaks of torn cloud"""
    cv = Canvas(w, h)
    v, u = cv.v, cv.u
    cv.over(ramp_layer(cv, v, [(0, SKY_TOP), (0.35, hexc("#3a0e1a")), (0.7, SKY_MID), (0.9, SKY_LOW), (1.0, hexc("#e07a4a"))]))
    n1 = noise(cv.W, cv.H, 5, 91, octaves=5, periodic_x=True)
    n2 = noise(cv.W, cv.H, 9, 92, octaves=4, periodic_x=True)
    streak = smooth(0.55, 0.85, n1) * np.exp(-((v - 0.62) / 0.18) ** 2)
    cv.over(cv.layer(hexc("#22080e"), streak * 0.55))
    cv.add(cv.layer(hexc("#ff9a60"), smooth(0.6, 0.95, n2) * np.exp(-((v - 0.86) / 0.08) ** 2) * 0.35))
    rng = random.Random(93)   # faint dust motes
    for k in range(90):
        x, y = rng.uniform(0, w), rng.uniform(0, h * 0.7)
        d = np.hypot(cv.u * w - x, cv.v * h - y)
        cv.add(cv.layer(hexc("#ffd2b0"), np.exp(-(d / 0.35) ** 2) * rng.uniform(0.15, 0.4)))
    cv.px[..., 3] = 1.0
    return cv.done()


def p_floor(w, h):
    """dry, dark reddish earth, cracked, darker toward the rim"""
    cv = Canvas(w, h)
    r, th = cv.polar()
    cv.over(ramp_layer(cv, r, [(0, hexc("#4a2a26")), (0.5, hexc("#3a201e")), (0.85, hexc("#26141a")), (1.0, hexc("#1e1016"))]))
    n = noise(cv.W, cv.H, 8, 95, octaves=5)
    cv.over(cv.layer(hexc("#1a0c0e"), smooth(0.62, 0.8, n) * 0.5))
    cv.add(cv.layer(hexc("#8a4a3a"), smooth(0.3, 0.1, n) * 0.25))
    rng = random.Random(96)
    lines = []
    for k in range(26):
        a, r0 = rng.uniform(0, 6.28), rng.uniform(0.1, 0.8)
        x, y = w / 2 + math.cos(a) * r0 * w / 2, h / 2 + math.sin(a) * r0 * h / 2
        pts = [(x, y)]
        for j in range(4):
            a += rng.uniform(-0.8, 0.8)
            x, y = x + math.cos(a) * rng.uniform(3, 7), y + math.sin(a) * rng.uniform(3, 7)
            pts.append((x, y))
        lines.append(pts)
    lay = Canvas(w, h)
    glow_lines(lay, lines, hexc("#0c0406"), hexc("#0c0406"), width=0.45, glow=0.4, glow_alpha=0.3, core_alpha=0.8)
    cv.over(lay.px)
    cv.px *= (r < 0.995)[..., None]
    return cv.done()


def p_cap(w, h):
    cv = Canvas(w, h)
    r, th = cv.polar()
    cv.over(ramp_layer(cv, r, [(0, hexc("#0e0408")), (0.6, hexc("#160810")), (1.0, SKY_TOP)]))
    cv.px *= (r < 1.0)[..., None]
    return cv.done()


def p_seed(w, h):
    """the swelling domain: near-black with currents of Rika's violet and a dusky red"""
    cv = Canvas(w, h)
    n = noise(cv.W, cv.H, 3, 97, octaves=4, periodic_x=True, periodic_y=True)
    cv.over(cv.layer(hexc("#07030a"), np.ones((cv.H, cv.W))))
    cv.add(cv.layer(hexc("#5a1e7a"), smooth(0.55, 0.9, n) * 0.4))
    cv.add(cv.layer(hexc("#7a1a22"), smooth(0.62, 0.92, 1 - n) * 0.3))
    return cv.done()


def p_sword(wrap, guard):
    """a katana stuck point-down in the ground, seen flat: the hilt at the top (dark wrap with its diamonds, a round
    guard), the long steel blade down to the bottom edge, its spine dark and its edge bright"""
    def fn(w, h):
        im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        px = im.load()
        for y in range(h):
            for x in range(w):
                c = None
                dx = x - (w - 1) / 2
                if y < 3:
                    c = (206, 166, 72) if abs(dx) < 2 else None                          # kashira
                elif y < 15:
                    if abs(dx) < 2.2:
                        c = wrap if (abs(dx) + abs(y % 4 - 1.5)) > 1.6 else (36, 16, 20)                   # tsuka
                elif y < 17:
                    c = guard if abs(dx) < 6 else None                                 # tsuba
                elif y < 18:
                    c = (200, 190, 150) if abs(dx) < 2 else None                       # habaki
                else:
                    half = 2.1 * (1 - (y - 18) / (h - 18) * 0.35)
                    if abs(dx + 0.3) <= half:
                        q = (dx + 0.3 + half) / (2 * half)
                        wave = 0.6 + 0.07 * math.sin(y * 0.9)            # the misty hamon above the edge (as Yuta's katana)
                        c = (90, 92, 104) if q < 0.3 else (250, 252, 255) if q > 0.86 else (226, 232, 244) if q > wave else (170, 176, 190)
                if c:
                    px[x, y] = c + (255,)
        return im
    return fn


def p_glow(w, h):
    cv = Canvas(w, h)
    r, _ = cv.polar()
    cv.add(cv.layer(hexc("#c070ff"), np.exp(-(r / 0.45) ** 2) * 0.8))
    cv.add(cv.layer(hexc("#ffffff"), np.exp(-(r / 0.12) ** 2)))
    return cv.done()


def p_dust(w, h):
    """a low haze of red dust over the field"""
    cv = Canvas(w, h)
    n = noise(cv.W, cv.H, 4, 98, octaves=3, periodic_x=True)
    a = smooth(0.0, 0.3, cv.v) * smooth(1.0, 0.5, cv.v) * (0.3 + 0.4 * n)
    cv.add(cv.layer(hexc("#b0503a"), a * 0.6))
    return cv.done()


def texture(path):
    R = REG
    im = atlas({
        "sky": (R["sky"], p_sky), "floor": (R["floor"], p_floor), "cap": (R["cap"], p_cap), "seed": (R["seed"], p_seed),
        "sword": (R["sword"], p_sword((112, 26, 34), (206, 166, 72))), "sword2": (R["sword2"], p_sword((30, 28, 36), (206, 166, 72))),
        "ring": (R["ring"], p_ring(hexc("#fff2e6"), hexc("#ffb48a"), r0=0.86, width=0.03)),
        "crack": (R["crack"], p_crack(hexc("#ffffff"), hexc("#ff9a80"), seed=7, width=0.8)),
        "glow": (R["glow"], p_glow), "dust": (R["dust"], p_dust),
    })
    im.save(path)


N_SWORDS = 36
RINGS = [  # psi, latitude, size (blocks), spin speed
    (20, 34, 11, 6), (150, 26, 8, -9), (260, 44, 14, 4)]


def _swords(seed=111):
    """sword positions: spread over the field, more toward the rim, none on the centre where the fighters stand"""
    rng = random.Random(seed)
    out = []
    while len(out) < N_SWORDS:
        a, r = rng.uniform(0, 2 * math.pi), math.sqrt(rng.uniform(0.06, 0.92)) * L_R * 0.95
        if r < 3.2:
            continue
        out.append((r * math.sin(a), r * math.cos(a), rng.uniform(0, 180), rng.uniform(-24, 24), rng.uniform(-18, 18),
                    rng.uniform(2.4, 3.4), rng.random() < 0.3))
    return out


def geometry():
    r = L_R * U
    bones = [{"name": "root", "pivot": [0, 0, 0]}]
    sy = 1.5 * U
    bones.append(bone("seed", [0, sy, 0], sphere_quads([0, sy, 0], 1.0 * U, REG["seed"])))
    bones.append(bone("dome", [0, 0, 0]))
    panels, info = dome_panels("l", L_R, REG["sky"])
    bones += panels
    top = math.radians(DOME_LATS[-1])
    cy = r * math.sin(top) * 0.985
    bones.append(bone("cap", [0, cy, 0], [quad([0, cy, 0], 2 * r * math.cos(top) * 1.12, 2 * r * math.cos(top) * 1.12, REG["cap"], rot=[90, 0, 0])], parent="dome"))
    bones.append(bone("floor", [0, 0, 0], [quad([0, 0.06, 0], 2 * r * 1.01, 2 * r * 1.01, REG["floor"], rot=[90, 0, 0])]))
    # the swords: three groups that rise out of the ground one after another
    groups = [[], [], []]
    for k, (x, z, yaw, tx, tz, ln, red) in enumerate(_swords()):
        h = ln * U * 1.0
        w = h / 4.0
        base = [x * U, -0.4 * U, z * U]
        c = [base[0], base[1] + h / 2, base[2]]
        reg = REG["sword2"] if red else REG["sword"]
        groups[k % 3].append(quad(c, w, h, reg, rot=[tx, yaw, tz], pivot=base))
        groups[k % 3].append(quad(c, w, h, reg, rot=[tx, yaw + 90, tz], pivot=base))
    for g in range(3):
        bones.append(bone(f"swords{g}", [0, 0, 0], groups[g]))
    # glints on a few hilts (the swords that hold a technique)
    glows = []
    for k, (x, z, yaw, tx, tz, ln, red) in enumerate(_swords()[:8]):
        glows.append(quad([x * U, (ln - 0.5) * U, z * U], 1.4 * U, 1.4 * U, REG["glow"], rot=[0, yaw, 0]))
        glows.append(quad([x * U, (ln - 0.5) * U, z * U], 1.4 * U, 1.4 * U, REG["glow"], rot=[0, yaw + 90, 0]))
    bones.append(bone("glows", [0, 0, 0], glows))
    # the great rings in the sky, facing the centre
    rings = []
    for psi, lat, size, sp in RINGS:
        p = [r * 0.8 * math.cos(math.radians(lat)) * math.sin(math.radians(psi)), r * 0.8 * math.sin(math.radians(lat)),
             r * 0.8 * math.cos(math.radians(lat)) * math.cos(math.radians(psi))]
        rings.append(quad(p, size * U, size * U, REG["ring"], rot=[lat * 0.5, psi, 0]))
    bones.append(bone("rings", [0, 0, 0], rings))
    # a haze of red dust: a ring of low sprites round the rim
    dust = []
    for j in range(12):
        psi = (j + 0.5) * 30
        p = [r * 0.88 * math.sin(math.radians(psi)), 1.2 * U, r * 0.88 * math.cos(math.radians(psi))]
        dust.append(quad(p, 2 * r * 0.88 * math.sin(math.pi / 12) * 1.05, 2.4 * U, REG["dust"], rot=[0, psi, 0]))
    bones.append(bone("dust", [0, 0, 0], dust))
    cr = []
    for k in range(10):
        psi, la = k * 36 + (k % 2) * 12, 18 + (k % 3) * 16
        p = [r * 0.95 * math.cos(math.radians(la)) * math.sin(math.radians(psi)), r * 0.95 * math.sin(math.radians(la)),
             r * 0.95 * math.cos(math.radians(la)) * math.cos(math.radians(psi))]
        cr.append(quad(p, 9.5 * U, 9.5 * U, REG["crack"], rot=[la, psi, 0]))
    bones.append(bone("cracks", [0, 0, 0], cr))
    return geo_file("geometry.ab.domain_love", bones, 2 * L_R + 10, L_R + 6, L_R / 2), info


def animations(info):
    A = {}
    o = {
        "seed": {"scale": _k([(0, S(0.05)), (0.15, S(0.6)), (0.45, S(2.6)), (0.8, S(8)), (1.06, S(15.8)), (1.12, S(15.8)), (1.13, S(0))]),
                 "rotation": _k([(0, [0, 0, 0]), (1.13, [0, -120, 0])])},
        "dome": {"scale": _k([(0, S(0)), (1.05, S(0)), (1.06, S(1))])},
        "floor": {"scale": _k([(0, S(0)), (1.05, S(0)), (1.06, S(1))])},
        "rings": {"scale": _k([(0, S(0)), (1.6, S(0)), (1.9, S(1.15)), (2.05, S(1))])},
        "glows": {"scale": _k([(0, S(0)), (2.0, S(0)), (2.2, S(1))])},
        "dust": {"scale": _k([(0, S(0)), (1.2, S(0)), (1.6, S(1))])},
    }
    for g in range(3):  # the swords rise out of the ground, one group after another
        t0 = 1.12 + 0.18 * g
        o[f"swords{g}"] = {"position": _k([(0, [0, -40, 0]), (t0, [0, -40, 0]), (t0 + 0.25, [0, 1.5, 0]), (t0 + 0.35, [0, 0, 0])]),
                           "scale": _k([(0, S(0)), (t0, S(0)), (t0 + 0.01, S(1))])}
    A["open"] = {"loop": "hold_on_last_frame", "animation_length": 2.3, "bones": o}
    LT = "query.life_time"
    h = {"rings": {"rotation": [0, f"{LT} * 4.0", 0]},
         "dome": {"rotation": [0, f"{LT} * -2.0", 0]},
         "glows": {"scale": S(f"1.0 + math.sin({LT} * 260.0) * 0.25")},
         "dust": {"rotation": [0, f"{LT} * 6.0", 0], "scale": [1, f"1.0 + math.sin({LT} * 90.0) * 0.15", 1]},
         "cracks": {"scale": S("query.property('ab:dphase')")}}
    for g in range(3):  # a faint shimmer runs through the field, one group after another
        h[f"swords{g}"] = {"position": [0, f"math.sin({LT} * 70.0 + {g * 120}) * 0.15", 0]}
    A["hold"] = {"loop": True, "bones": h}
    c = dome_shatter(info, 9, t0=0.32, t1=1.3)
    c["seed"] = {"scale": S(0)}
    c["cracks"] = {"scale": _k([(0, S(0)), (0.03, S(0.35)), (0.14, S(1.0)), (0.38, S(1.0)), (0.42, S(0))])}
    c["cap"] = {"position": _k([(0, [0, 0, 0]), (0.25, [0, 0, 0]), (1.2, [0, -4 * U, 0])]),
                "rotation": _k([(0, [0, 0, 0]), (0.25, [0, 0, 0]), (1.2, [40, 0, 25])]),
                "scale": _k([(0, S(1)), (0.25, S(1)), (1.2, S(0))])}
    c["rings"] = {"scale": _k([(0, S(1)), (0.1, S(1.3)), (0.35, S(0))])}
    c["glows"] = {"scale": _k([(0, S(1)), (0.15, S(0))])}
    c["dust"] = {"scale": _k([(0, S(1)), (0.4, [1, 0, 1])])}
    for g in range(3):
        c[f"swords{g}"] = {"position": _k([(0, [0, 0, 0]), (0.3 + 0.1 * g, [0, 0, 0]), (1.1 + 0.1 * g, [0, -40, 0])])}
    c["floor"] = {"scale": _k([(0, S(1)), (0.5, S(1)), (1.3, [0, 1, 0])])}
    A["collapse"] = {"loop": "hold_on_last_frame", "animation_length": 1.3, "bones": c}
    return {f"animation.ab.domain_love.{k}": v for k, v in A.items()}


def build(RP, BP):
    name, ident = "domain_love", "ab:domain_love"
    os.makedirs(os.path.join(RP, "textures/entity/vfx"), exist_ok=True)
    texture(os.path.join(RP, f"textures/entity/vfx/{name}.png"))
    geo, info = geometry()
    _dump(geo, os.path.join(RP, f"models/entity/{name}.geo.json"))
    _dump(bp_entity(ident, top=1), os.path.join(BP, f"entities/{name}.json"))
    amap = {k: f"animation.ab.{name}.{k}" for k in ("open", "hold", "collapse")}
    amap["ctrl"] = f"controller.animation.ab.{name}"
    _dump(rp_entity(ident, name, amap, ["ctrl"], BLEND), os.path.join(RP, f"entity/{name}.entity.json"))
    _dump({"format_version": "1.10.0", "animations": animations(info)}, os.path.join(RP, "animations/yuta_domain.animation.json"))
    _dump({"format_version": "1.10.0", "animation_controllers": domain_controller(name)},
          os.path.join(RP, "animation_controllers/yuta_domain.animation_controllers.json"))
    _dump({"format_version": "1.10.0", "render_controllers": render_controller(name, BLEND)},
          os.path.join(RP, "render_controllers/yuta_domain.render_controllers.json"))


if __name__ == "__main__":
    AB = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    build(os.path.join(AB, "RP"), os.path.join(AB, "BP"))
    print("Authentic Mutual Love built")
