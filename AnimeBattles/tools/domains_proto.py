"""PROTOTYPE (not wired into the add-on until the user approves): domain expansions drawn by one 3D effect entity
instead of placed blocks.

ab:domain_void — Gojo's Unlimited Void. A dome of night-sky panels (radius R blocks) with a mirror-dark floor,
three bands of stars, rings of streaming information circling the inside, a white core high overhead and a pale
pulse that sweeps the floor (the sure-hit). Three stages, played by an animation controller:

  open      (2.2 s) a black seed swells out of Gojo's hand sign and swallows the arena; the dome grows out of it;
            the stars, the streams and the core switch on one after another
  hold      (loops) the sky turns slowly, the streams race round, the core breathes, the floor pulses
  collapse  (1.3 s) set by the synced int ab:dphase = 1: the dome splits into its meridian strips, which fall away
            outwards and fade; the stars and the streams blink out; the core flashes and is gone

The script (main.js) spawns it on the ground under Gojo, sets ab:dphase 1 when the domain ends or is broken, and
removes it 1.4 s later. Everything is one entity: no blocks, no particles needed for the shape.
"""
import json
import math
import os
import random

from PIL import Image, ImageDraw

R = 15.0            # dome radius, blocks
U = 16.0            # model units per block
N_MER = 20          # meridian strips (each one bone, so the collapse can throw them apart)
LATS = [0, 14, 28, 42, 56, 70, 84]   # latitude band edges, degrees
TEX = 64

# texture regions (x, y, w, h)
SKY, STAR, STREAM, CORE, PULSE, SEED, FLOOR, RIM = (0, 0, 16, 16), (16, 0, 4, 4), (20, 0, 4, 4), (24, 0, 4, 4), \
    (28, 0, 4, 4), (32, 0, 8, 8), (0, 16, 16, 16), (40, 0, 4, 4)
NEBULA, BAND = (44, 0, 4, 4), (48, 0, 4, 4)


def texture(path):
    random.seed(7)
    im = Image.new("RGBA", (TEX, TEX), (0, 0, 0, 0))
    px = im.load()
    x0, y0, w, h = SKY      # deep space: near-black navy, a faint violet haze, pin-point stars
    for y in range(h):
        for x in range(w):
            haze = 0.5 + 0.5 * math.sin((x * 0.7 + y * 0.4))
            px[x0 + x, y0 + y] = (int(6 + 8 * haze), int(6 + 4 * haze), int(18 + 16 * haze), 255)
    for _ in range(9):
        x, y = random.randrange(w), random.randrange(h)
        c = random.choice([(230, 240, 255), (160, 200, 255), (255, 255, 255)])
        px[x0 + x, y0 + y] = (*c, 255)
    x0, y0, w, h = FLOOR    # the floor: a dark mirror with faint ripples of blue
    for y in range(h):
        for x in range(w):
            r = math.hypot(x - 7.5, y - 7.5)
            v = 0.5 + 0.5 * math.sin(r * 1.6)
            px[x0 + x, y0 + y] = (int(8 + 10 * v), int(10 + 14 * v), int(24 + 26 * v), 255)
    def fill(reg, col):
        x0, y0, w, h = reg
        for y in range(h):
            for x in range(w):
                px[x0 + x, y0 + y] = col
    fill(STAR, (255, 255, 255, 255))
    fill(STREAM, (178, 226, 255, 230))
    fill(CORE, (255, 255, 255, 255))
    fill(PULSE, (150, 214, 255, 150))
    fill(RIM, (196, 160, 255, 255))
    fill(NEBULA, (70, 50, 150, 70))
    fill(BAND, (60, 90, 170, 60))
    x0, y0, w, h = SEED     # the swelling darkness: black with a violet edge
    for y in range(h):
        for x in range(w):
            v = 1 - math.hypot(x - 3.5, y - 3.5) / 5
            px[x0 + x, y0 + y] = (int(8 + 30 * v), int(3 + 8 * v), int(18 + 50 * v), 255)
    im.save(path)


def _uv(reg):
    x, y, w, h = reg
    return {f: {"uv": [x, y], "uv_size": [w, h]} for f in ("north", "south", "east", "west", "up", "down")}


def _cube(center, size, reg, rot=None, pivot=None):
    c = {"origin": [round(center[i] - size[i] / 2, 3) for i in range(3)], "size": [round(s, 3) for s in size], "uv": _uv(reg)}
    if rot:
        c["rotation"] = rot
        c["pivot"] = [round(v, 3) for v in (pivot or center)]
    return c


def geometry():
    r = R * U
    bones = [{"name": "root", "pivot": [0, 0, 0]}, {"name": "dome", "parent": "root", "pivot": [0, 0, 0]}]
    step = 360.0 / N_MER
    for i in range(N_MER):
        cubes = []
        for a, b in zip(LATS, LATS[1:]):
            mid = math.radians((a + b) / 2)
            wid = 2 * math.pi * r * math.cos(mid) / N_MER * 1.16
            hgt = r * math.radians(b - a) * 1.12
            ctr = [0.0, r * math.sin(mid), r * math.cos(mid)]
            cubes.append(_cube(ctr, [wid, hgt, 3.0], SKY, rot=[math.degrees(mid), 0, 0]))
        bones.append({"name": f"m{i}", "parent": "dome", "pivot": [0, 0, 0], "rotation": [0, round(i * step, 2), 0], "cubes": cubes})
    top = math.radians(LATS[-1])
    bones.append({"name": "cap", "parent": "dome", "pivot": [0, r, 0],
                  "cubes": [_cube([0, r * math.sin(top) - 1.0, 0], [2 * r * math.cos(top) * 1.9, 3.0, 2 * r * math.cos(top) * 1.9], SKY)]})
    # the floor: a disc of strips, the dark mirror
    strips, n = [], 12
    for k in range(n):
        z0 = -r + (2 * r) * k / n
        zc = z0 + r / n
        half = math.sqrt(max(r * r - zc * zc, 0)) * 1.02
        strips.append(_cube([0, 0.4, zc], [2 * half, 0.8, 2 * r / n + 0.2], FLOOR))
    bones.append({"name": "floor", "parent": "root", "pivot": [0, 0, 0], "cubes": strips})
    # stars: three shells turning at different speeds
    random.seed(11)
    for s in range(3):
        cubes = []
        for _ in range(46):
            th = random.uniform(0, 2 * math.pi)
            ph = math.asin(random.uniform(0.08, 0.98))
            rr = r * random.uniform(0.82, 0.95)
            p = [rr * math.cos(ph) * math.cos(th), rr * math.sin(ph), rr * math.cos(ph) * math.sin(th)]
            sz = random.choice([2.0, 2.6, 3.4, 4.6])
            cubes.append(_cube(p, [sz, sz, sz], STAR, rot=[0, round(math.degrees(th), 1), 45]))
        bones.append({"name": f"stars{s}", "parent": "root", "pivot": [0, 0, 0], "cubes": cubes})
    # streams of information: three tilted rings of dashes racing round
    for k, (tilt, rad, hgt) in enumerate([(14, 0.62, 0.34), (-22, 0.72, 0.42), (34, 0.5, 0.5)]):
        cubes = []
        for j in range(28):
            th = 2 * math.pi * j / 28
            p = [r * rad * math.cos(th), 0, r * rad * math.sin(th)]
            cubes.append(_cube(p, [1.0, 1.0, 9.0 + 5 * (j % 3)], STREAM, rot=[0, round(-math.degrees(th), 1), 0], pivot=p))
        bones.append({"name": f"tilt{k}", "parent": "root", "pivot": [0, r * hgt, 0], "rotation": [tilt, k * 40, 0]})
        bones.append({"name": f"ring{k}", "parent": f"tilt{k}", "pivot": [0, r * hgt, 0],
                      "cubes": [dict(c, origin=[c["origin"][0], c["origin"][1] + r * hgt, c["origin"][2]],
                                     pivot=[c["pivot"][0], c["pivot"][1] + r * hgt, c["pivot"][2]]) for c in cubes]})
    # a galaxy band: a tilted belt of pale blue light across the whole sky (additive glow)
    random.seed(23)
    band = []
    for j in range(64):
        th = 2 * math.pi * j / 64 + random.uniform(-0.03, 0.03)
        for layer in range(2):
            rr = r * (0.9 - 0.03 * layer)
            off = random.uniform(-1, 1) * r * 0.06
            p = [rr * math.cos(th), off, rr * math.sin(th)]
            band.append(_cube(p, [1.5, random.uniform(8, 20), random.uniform(14, 26)], NEBULA if layer else BAND,
                              rot=[0, round(-math.degrees(th), 1), 0], pivot=p))
    bones.append({"name": "gtilt", "parent": "root", "pivot": [0, 0, 0], "rotation": [28, 0, 12]})
    bones.append({"name": "ringgalaxy", "parent": "gtilt", "pivot": [0, 0, 0], "cubes": band})
    # the core: a white point of light high overhead, with a halo
    cy = r * 0.66
    bones.append({"name": "core", "parent": "root", "pivot": [0, cy, 0], "cubes": [
        _cube([0, cy, 0], [18, 18, 18], CORE, rot=[45, 0, 45]), _cube([0, cy, 0], [13, 13, 13], CORE, rot=[0, 45, 0])]})
    halo = []
    for j in range(24):
        th = 2 * math.pi * j / 24
        p = [26 * math.cos(th), cy, 26 * math.sin(th)]
        halo.append(_cube(p, [1.2, 1.2, 7.5], RIM, rot=[0, round(-math.degrees(th), 1), 0], pivot=p))
    bones.append({"name": "halo", "parent": "root", "pivot": [0, cy, 0], "cubes": halo})
    # the sure-hit pulse: a ring that sweeps out over the floor
    ring = []
    for j in range(36):
        th = 2 * math.pi * j / 36
        p = [16 * math.cos(th), 1.4, 16 * math.sin(th)]
        ring.append(_cube(p, [0.6, 0.5, 3.2], PULSE, rot=[0, round(-math.degrees(th), 1), 0], pivot=p))
    bones.append({"name": "pulse", "parent": "root", "pivot": [0, 1.4, 0], "cubes": ring})
    # the seed of darkness that swells out of the hand sign (not under the dome's growth)
    seed = []
    for k, rot in enumerate([[0, 0, 0], [0, 45, 0], [45, 0, 0], [0, 0, 45], [0, 22.5, 0], [0, 67.5, 0], [22.5, 0, 0], [0, 0, 22.5]]):
        seed.append(_cube([0, 22, 0], [24, 24, 24], SEED, rot=rot, pivot=[0, 22, 0]))
    bones.append({"name": "seed", "pivot": [0, 22, 0], "cubes": seed})
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.ab.domain_void", "texture_width": TEX, "texture_height": TEX,
                        "visible_bounds_width": 2 * R + 6, "visible_bounds_height": R + 6, "visible_bounds_offset": [0, R / 2, 0]},
        "bones": bones}]}


def _k(pairs):
    return {str(round(t, 3)): v for t, v in pairs}


def animations():
    A = {}
    rings = [f"ring{k}" for k in range(3)]
    stars = [f"stars{s}" for s in range(3)]
    o = {
        "seed": {"scale": _k([(0, [0.05] * 3), (0.25, [0.9] * 3), (0.6, [3.2] * 3), (0.95, [5.6] * 3), (1.15, [5.0] * 3), (1.35, [0.0] * 3), (2.2, [0.0] * 3)]),
                 "rotation": _k([(0, [0, 0, 0]), (1.7, [0, 260, 0])])},
        "dome": {"scale": _k([(0, [0.0] * 3), (0.7, [0.02] * 3), (1.25, [0.85] * 3), (1.42, [1.04] * 3), (1.55, [1.0] * 3)])},
        "floor": {"scale": _k([(0, [0.0, 1, 0.0]), (0.7, [0.05, 1, 0.05]), (1.4, [1.0, 1, 1.0])])},
        "core": {"scale": _k([(0, [0.0] * 3), (1.55, [0.0] * 3), (1.75, [2.6] * 3), (2.0, [1.0] * 3)])},
        "halo": {"scale": _k([(0, [0.0] * 3), (1.65, [0.0] * 3), (2.0, [1.0] * 3)])},
        "pulse": {"scale": _k([(0, [0.0] * 3), (2.0, [0.0] * 3), (2.01, [1.0] * 3)])},
    }
    for k, b in enumerate(stars):
        t0 = 1.25 + 0.15 * k
        o[b] = {"scale": _k([(0, [0.0] * 3), (t0, [0.0] * 3), (t0 + 0.25, [1.25] * 3), (t0 + 0.4, [1.0] * 3)])}
    for k, b in enumerate(rings):
        t0 = 1.5 + 0.12 * k
        o[b] = {"scale": _k([(0, [0.0] * 3), (t0, [0.0] * 3), (t0 + 0.3, [1.0] * 3)])}
    o["ringgalaxy"] = {"scale": _k([(0, [0.0] * 3), (1.35, [0.0] * 3), (1.8, [1.0] * 3)])}
    A["open"] = {"loop": "hold_on_last_frame", "animation_length": 2.2, "bones": o}
    LT = "query.life_time"
    h = {f"stars{s}": {"rotation": [0, f"{LT} * {[2.5, -1.6, 4.0][s]}", 0],
                       "scale": [f"1.0 + math.sin({LT} * {[160, 210, 130][s]}.0) * 0.18"] * 3} for s in range(3)}
    for k in range(3):
        h[f"ring{k}"] = {"rotation": [0, f"{LT} * {[70, -95, 120][k]}.0", 0]}
    h["ringgalaxy"] = {"rotation": [0, f"{LT} * 6.0", 0]}
    h["core"] = {"rotation": [0, f"{LT} * 40.0", 0], "scale": [f"1.0 + math.sin({LT} * 240.0) * 0.12"] * 3}
    h["halo"] = {"rotation": [0, f"-{LT} * 25.0", 0]}
    pt = f"math.mod({LT}, 2.0)"
    h["pulse"] = {"scale": [f"0.2 + {pt} * 7.0", f"1.0 - {pt} * 0.45", f"0.2 + {pt} * 7.0"]}
    A["hold"] = {"loop": True, "bones": h}
    # collapse: each strip falls away outwards, tumbling, and shrinks; everything else blinks out
    random.seed(5)
    c = {}
    step = 360.0 / N_MER
    for i in range(N_MER):
        yaw = math.radians(i * step)
        d = random.uniform(5, 9) * U
        dx, dz = math.sin(yaw) * d, math.cos(yaw) * d   # (a bone's yaw turns its +z towards +x)
        sp = random.uniform(-40, 40)
        c[f"m{i}"] = {"position": _k([(0, [0, 0, 0]), (0.15, [0, 0, 0]), (1.3, [-round(dx, 1), -random.uniform(1, 4) * U, round(dz, 1)])]),
                      "rotation": _k([(0, [0, 0, 0]), (0.15, [0, 0, 0]), (1.3, [random.uniform(-35, -10), 0, sp])]),
                      "scale": _k([(0, [1, 1, 1]), (0.6, [1, 1, 1]), (1.3, [0.0, 0.0, 0.0])])}
    c["cap"] = {"position": _k([(0, [0, 0, 0]), (1.0, [0, 3 * U, 0])]), "scale": _k([(0, [1] * 3), (0.5, [1] * 3), (1.0, [0] * 3)])}
    for k in range(3):
        c[f"stars{k}"] = {"scale": _k([(0, [1] * 3), (0.1 + 0.08 * k, [1.4] * 3), (0.35 + 0.08 * k, [0] * 3)])}
        c[f"ring{k}"] = {"scale": _k([(0, [1] * 3), (0.3, [0] * 3)])}
    c["ringgalaxy"] = {"scale": _k([(0, [1] * 3), (0.2, [1.1] * 3), (0.45, [0] * 3)])}
    c["core"] = {"scale": _k([(0, [1] * 3), (0.12, [3.4] * 3), (0.4, [0] * 3)])}
    c["halo"] = {"scale": _k([(0, [1] * 3), (0.2, [3.0] * 3), (0.4, [0] * 3)])}
    c["pulse"] = {"scale": _k([(0, [1] * 3), (0.1, [0] * 3)])}
    c["floor"] = {"scale": _k([(0, [1] * 3), (0.5, [1] * 3), (1.3, [0, 1, 0])])}
    A["collapse"] = {"loop": "hold_on_last_frame", "animation_length": 1.3, "bones": c}
    return {f"animation.ab.domain_void.{k}": v for k, v in A.items()}


def controller():
    return {"controller.animation.ab.domain_void": {"initial_state": "open", "states": {
        "open": {"animations": ["open", "hold"], "transitions": [{"collapse": "query.property('ab:dphase') == 1"}]},
        "collapse": {"animations": ["open", "hold", "collapse"]}}}}


def bp_entity():
    return {"format_version": "1.21.60", "minecraft:entity": {
        "description": {"identifier": "ab:domain_void", "is_spawnable": False, "is_summonable": True,
                        "properties": {"ab:dphase": {"type": "int", "range": [0, 1], "default": 0, "client_sync": True}}},
        "components": {
            "minecraft:type_family": {"family": ["ab_vfx", "inanimate"]},
            "minecraft:collision_box": {"width": 0.01, "height": 0.01},
            "minecraft:physics": {"has_gravity": False, "has_collision": False},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
            "minecraft:health": {"value": 1, "max": 1},
            "minecraft:knockback_resistance": {"value": 1},
            "minecraft:fire_immune": True}}}


def rp_entity():
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "ab:domain_void",
        "materials": {"default": "entity_alphatest", "glow": "entity_alphablend"},
        "textures": {"default": "textures/entity/vfx/domain_void"},
        "geometry": {"default": "geometry.ab.domain_void"},
        "animations": {"open": "animation.ab.domain_void.open", "hold": "animation.ab.domain_void.hold",
                       "collapse": "animation.ab.domain_void.collapse", "ctrl": "controller.animation.ab.domain_void"},
        "scripts": {"animate": ["ctrl"]},
        "render_controllers": ["controller.render.ab.domain_void"]}}}


def render_controller():
    return {"controller.render.ab.domain_void": {
        "geometry": "Geometry.default", "textures": ["Texture.default"],
        "materials": [{"*": "Material.default"}, {"ring*": "Material.glow"}, {"pulse": "Material.glow"}],
        "ignore_lighting": True}}


def write(AB):
    """Writes the prototype's files into the packs (called from build.py)."""
    RP, BP = os.path.join(AB, "RP"), os.path.join(AB, "BP")
    os.makedirs(os.path.join(RP, "textures/entity/vfx"), exist_ok=True)
    texture(os.path.join(RP, "textures/entity/vfx/domain_void.png"))
    json.dump(geometry(), open(os.path.join(RP, "models/entity/domain_void.geo.json"), "w"), indent=1)
    json.dump(bp_entity(), open(os.path.join(BP, "entities/domain_void.json"), "w"), indent=1)
    json.dump(rp_entity(), open(os.path.join(RP, "entity/domain_void.entity.json"), "w"), indent=1)
    for rel, key, val in (("animations/ab.animation.json", "animations", animations()),
                          ("animation_controllers/ab.animation_controllers.json", "animation_controllers", controller()),
                          ("render_controllers/ab.render_controllers.json", "render_controllers", render_controller())):
        p = os.path.join(RP, rel)
        d = json.load(open(p))
        d[key].update(val)
        json.dump(d, open(p, "w"), indent=1)


# ------------------------------------------------------------------ PROTOTYPE ability: Hollow Purple
# ab:fx_purple — Lapse Blue in one hand, Reversal Red in the other; they are driven together, collide in a flash of
# imaginary mass, and the purple sphere tears forward 40 blocks, scoring a glowing trench in the ground, then fades.
# One entity, one 3.4 s animation; the script only spawns it facing the target (its root's yaw is the entity's).
PTEX = 32
P_BLUE, P_RED, P_PURP, P_CORE, P_SCAR, P_ARC = (0, 0, 4, 4), (4, 0, 4, 4), (8, 0, 4, 4), (12, 0, 4, 4), (16, 0, 4, 4), (20, 0, 4, 4)


def purple_texture(path):
    im = Image.new("RGBA", (PTEX, PTEX), (0, 0, 0, 0))
    px = im.load()
    for reg, col in ((P_BLUE, (70, 140, 255, 220)), (P_RED, (255, 60, 60, 220)), (P_PURP, (150, 70, 255, 170)),
                     (P_CORE, (245, 225, 255, 255)), (P_SCAR, (90, 30, 170, 200)), (P_ARC, (225, 190, 255, 230))):
        x0, y0, w, h = reg
        for y in range(h):
            for x in range(w):
                px[x0 + x, y0 + y] = col
    im.save(path)


def _ball(c, size, reg, n=6):
    rots = [[0, 0, 0], [0, 45, 0], [45, 0, 0], [0, 0, 45], [0, 22.5, 0], [22.5, 0, 0], [0, 67.5, 0], [0, 0, 67.5]][:n]
    return [_cube(c, [size] * 3, reg, rot=r, pivot=c) for r in rots]


def purple_geometry():
    H = 1.4 * U    # chest height
    bones = [{"name": "root", "pivot": [0, 0, 0]},
             {"name": "blue", "parent": "root", "pivot": [-1.3 * U, H, 6], "cubes": _ball([-1.3 * U, H, 6], 7, P_BLUE)},
             {"name": "red", "parent": "root", "pivot": [1.3 * U, H, 6], "cubes": _ball([1.3 * U, H, 6], 7, P_RED)},
             {"name": "shot", "parent": "root", "pivot": [0, H, 10]},
             {"name": "core", "parent": "shot", "pivot": [0, H, 10], "cubes": _ball([0, H, 10], 14, P_CORE, 4)},
             {"name": "shell", "parent": "shot", "pivot": [0, H, 10], "cubes": _ball([0, H, 10], 30, P_PURP, 8)}]
    for k, rot in enumerate([[90, 0, 0], [90, 0, 60], [90, 0, -60]]):
        arc = []
        for j in range(20):
            th = 2 * math.pi * j / 20
            p = [22 * math.cos(th), H + 22 * math.sin(th), 10]
            arc.append(_cube(p, [1.0, 4.2, 1.0], P_ARC, rot=[0, 0, round(math.degrees(th), 1)], pivot=p))
        bones.append({"name": f"arc{k}", "parent": "shot", "pivot": [0, H, 10], "rotation": rot, "cubes": arc})
    # the trench: a glowing strip along the ground, grown out along +z as the sphere travels
    bones.append({"name": "scar", "parent": "root", "pivot": [0, 0, 0], "cubes": [_cube([0, 0.3, 8], [2.6 * U, 0.6, 16], P_SCAR)]})
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": "geometry.ab.fx_purple", "texture_width": PTEX, "texture_height": PTEX,
                        "visible_bounds_width": 90, "visible_bounds_height": 12, "visible_bounds_offset": [0, 3, 0]},
        "bones": bones}]}


def purple_animations():
    D = 40 * U   # how far it flies
    a = {
        "blue": {"scale": _k([(0, [0] * 3), (0.35, [1.2] * 3), (0.9, [1.0] * 3), (1.15, [0.6] * 3), (1.2, [0] * 3)]),
                 "position": _k([(0, [0, 0, 0]), (0.85, [0, 0, 0]), (1.15, [-1.3 * U, 0, 4]), (1.2, [-1.3 * U, 0, 4])]),
                 "rotation": _k([(0, [0, 0, 0]), (1.2, [300, 500, 0])])},
        "red": {"scale": _k([(0, [0] * 3), (0.35, [1.2] * 3), (0.9, [1.0] * 3), (1.15, [0.6] * 3), (1.2, [0] * 3)]),
                "position": _k([(0, [0, 0, 0]), (0.85, [0, 0, 0]), (1.15, [1.3 * U, 0, 4]), (1.2, [1.3 * U, 0, 4])]),
                "rotation": _k([(0, [0, 0, 0]), (1.2, [-300, -500, 0])])},
        "shot": {"scale": _k([(0, [0] * 3), (1.15, [0] * 3), (1.22, [1.0] * 3), (1.4, [0.6] * 3), (1.6, [0.75] * 3),
                              (2.7, [1.7] * 3), (3.0, [1.8] * 3), (3.4, [0] * 3)]),
                 "position": _k([(0, [0, 0, 0]), (1.6, [0, 0, 0]), (2.9, [0, 0, D]), (3.4, [0, 0, D + 2 * U])])},
        "core": {"rotation": ["query.life_time * 400.0", "query.life_time * 600.0", 0]},
        "shell": {"rotation": [0, "-query.life_time * 300.0", "query.life_time * 200.0"],
                  "scale": ["1.0 + math.sin(query.life_time * 1800.0) * 0.06"] * 3},
        "arc0": {"rotation": [0, "query.life_time * 900.0", 0]},
        "arc1": {"rotation": [0, "-query.life_time * 1100.0", 0]},
        "arc2": {"rotation": [0, "query.life_time * 1300.0", 0]},
        "scar": {"scale": _k([(0, [0, 1, 0]), (1.6, [0, 1, 0]), (1.65, [1, 1, 1]), (2.9, [1.6, 1, D / 16]), (3.2, [1.6, 1, D / 16]),
                              (3.4, [1.2, 1, D / 16]), (4.6, [0, 1, D / 16])])},
    }
    return {"animation.ab.fx_purple.fire": {"loop": "hold_on_last_frame", "animation_length": 4.6, "bones": a}}


def purple_write(AB):
    RP, BP = os.path.join(AB, "RP"), os.path.join(AB, "BP")
    purple_texture(os.path.join(RP, "textures/entity/vfx/fx_purple.png"))
    json.dump(purple_geometry(), open(os.path.join(RP, "models/entity/fx_purple.geo.json"), "w"), indent=1)
    bp = bp_entity()
    bp["minecraft:entity"]["description"] = {"identifier": "ab:fx_purple", "is_spawnable": False, "is_summonable": True}
    json.dump(bp, open(os.path.join(BP, "entities/fx_purple.json"), "w"), indent=1)
    json.dump({"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": "ab:fx_purple", "materials": {"default": "entity_alphablend"},
        "textures": {"default": "textures/entity/vfx/fx_purple"}, "geometry": {"default": "geometry.ab.fx_purple"},
        "animations": {"fire": "animation.ab.fx_purple.fire"}, "scripts": {"animate": ["fire"]},
        "render_controllers": ["controller.render.ab.fx_purple"]}}}, open(os.path.join(RP, "entity/fx_purple.entity.json"), "w"), indent=1)
    for rel, key, val in (("animations/ab.animation.json", "animations", purple_animations()),
                          ("render_controllers/ab.render_controllers.json", "render_controllers",
                           {"controller.render.ab.fx_purple": {"geometry": "Geometry.default", "textures": ["Texture.default"],
                                                               "materials": [{"*": "Material.default"}], "ignore_lighting": True}})):
        p = os.path.join(RP, rel)
        d = json.load(open(p))
        d[key].update(val)
        json.dump(d, open(p, "w"), indent=1)
