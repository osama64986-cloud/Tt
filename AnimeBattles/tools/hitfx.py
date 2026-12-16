"""W1: hit sparks on every melee contact, and Black Flash, as flat 2D sprite flipbooks drawn by small effect entities.

The approved designs (tools/hitfx_src/, made by tools/hitfx_src/design/*.py; notes in design/NOTES.md) are horizontal
strips of 8 cells (128 px), frames in cells 0..N-1, 60% opacity baked into the alpha. Each design is one entity type:

  ab:hitfx_p1 .. p5   punch sparks: P1 8 spikes, P2 6 chunky, P3 10 thin, P4 directional (finisher / launcher), P5 combo x3
  ab:hitfx_pl, ph     P-light (weak hits), P-heavy (the charged heavy strike)
  ab:hitfx_k1f/k1s .. k4f/k4s   kick sparks, front (straight) and side (rising roundhouse) versions:
                      K1 swoosh (light / fast kicks), K2 fan (knock-back / launcher kicks), K3 rings (air-pressure kicks),
                      K4 crescent (the main kick spark)
  ab:hitfx_bf         Black Flash: black lightning outlined in red, red sparks, a warped (distorted) shock ring, 8 frames

How they draw (the render setup the fx2d phone fix proved, tools/fx2d.py):
  * material entity_alphatest. The 60% opacity becomes an ordered 4x4 dither of fully opaque pixels (60% of them),
    so the sprite stays see-through like the design without needing a blended material.
  * INT properties only (ab:skin tint 0 white / 1 gold / 2 red / 3 purple / 4 blue; ab:sz size in tenths, default 10 =
    the design size; ab:rl roll in degrees). Every default draws the spark
    correctly with no value from the script at all.
  * The flipbook is frame swapping: one flat plane per frame (two faces, the same cell of the strip), each shown only
    while math.floor(query.life_time * 20) is its frame (exactly 50 ms per frame, the design's timing, smooth at any
    render rate: life_time is the client's own clock). After the last frame every plane is hidden.
  * The plane's pivot is the design's contact anchor, so the script places the entity exactly on the fist / foot /
    blade tip; the client turns it to its own camera (query.camera_rotation) and the script rolls it (ab:rl) so the blast points along the hit
    (no negative scale: a mirrored plane can be culled).
  * Generous visible bounds; a 1 s timer despawns the entity by itself if the script ever loses track of it.

Files (all of their own): RP/models/entity/hitfx_*.geo.json, RP/entity/hitfx_*.entity.json,
RP/animations/hitfx.animation.json, RP/render_controllers/hitfx.render_controllers.json, BP/entities/hitfx_*.json,
RP/textures/entity/hitfx/<type>/<tint>.png. Called once from build.py: hitfx.build(RP, BP).

Run on its own for a contact sheet: python3 tools/hitfx.py <out.png>"""
import json
import math
import os
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "hitfx_src")
CELL, SLOTS = 128, 8
TINTS = ["white", "gold", "red", "purple", "blue"]
LT = "query.life_time"


def _side(r):
    d = -30 * math.pi / 180
    return (-r * math.cos(d), -r * math.sin(d))


# name: (source strip, frames, quad size in blocks, contact anchor in -1..1 cell units (x right, y down))
# Sizes: the design sizes x ~1.22 (a 0.7-block punch read small in game: punches 0.85, light 0.65, heavy and kicks bigger)
TYPES = {
    "p1": ("P1_star8", 6, 0.85, (0.0, 0.0)),
    "p2": ("P2_star6", 6, 0.85, (0.0, 0.0)),
    "p3": ("P3_star10", 6, 0.85, (0.0, 0.0)),
    "p4": ("P4_directional", 6, 0.95, (-0.34, 0.04)),
    "p5": ("P5_combo3", 7, 0.9, (0.0, 0.0)),
    "pl": ("PL_light", 5, 0.65, (0.0, 0.0)),
    "ph": ("PH_heavy", 7, 1.25, (0.0, 0.0)),
    "k1f": ("K1_swoosh_front", 6, 1.15, (-0.12, 0.0)),
    "k1s": ("K1_swoosh_side", 6, 1.15, (-0.12, 0.0)),
    "k2f": ("K2_fan_front", 7, 1.35, (-0.42, 0.0)),
    "k2s": ("K2_fan_side", 7, 1.35, _side(0.42)),
    "k3f": ("K3_rings_front", 6, 1.25, (-0.30, 0.0)),
    "k3s": ("K3_rings_side", 6, 1.25, _side(0.30)),
    "k4f": ("K4_crescent_front", 6, 1.25, (-0.40, 0.0)),
    "k4s": ("K4_crescent_side", 6, 1.25, _side(0.40)),
    "bf": (None, 8, 2.4, (0.0, 0.0)),
}
BF_CELL = 256

# ------------------------------------------------------------------ 60% opacity under the alpha test
_BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16.0


def dithered(img):
    """The strip as entity_alphatest draws it: each pixel fully there or fully gone, kept with probability equal to
    its alpha (an ordered 4x4 Bayer threshold), so the 60% design alpha becomes 60% screen coverage. The colour of a
    dropped pixel is kept (no dark fringe if the GPU filters)."""
    a = np.asarray(img.convert("RGBA")).astype(np.float32)
    h, w = a.shape[:2]
    thr = np.tile(_BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]
    al = a[..., 3] / 255.0
    a[..., 3] = np.where(al > thr, 255, 0)
    return Image.fromarray(a.astype(np.uint8), "RGBA")


# ------------------------------------------------------------------ Black Flash painting
BF_BLACK, BF_INK = (8, 4, 6), (0, 0, 0)
BF_RED, BF_RED2, BF_HOT = (220, 18, 28), (150, 6, 14), (255, 96, 80)


def _bolt(rnd, x0, y0, ang, length, segs, jag):
    """A lightning zig-zag: each segment swings to the other side of the main direction (sharp corners)."""
    pts = [(x0, y0)]
    x, y = x0, y0
    side = rnd.choice((-1, 1))
    for i in range(segs):
        a = ang + side * rnd.uniform(0.35, 1.0) * jag
        side = -side
        step = length / segs * rnd.uniform(0.75, 1.25)
        x += math.cos(a) * step
        y += math.sin(a) * step
        pts.append((x, y))
    return pts


def _taper(d, pts, w0, w1, col):
    """A bolt as one sharp polygon per segment, its width tapering from w0 at the root to w1 at the tip (mitre-less:
    every segment is its own quad, joints overlap, corners stay hard)."""
    n = len(pts) - 1
    for i in range(n):
        (xa, ya), (xb, yb) = pts[i], pts[i + 1]
        dx, dy = xb - xa, yb - ya
        L = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / L, dx / L
        wa = (w0 + (w1 - w0) * i / n) / 2
        wb = (w0 + (w1 - w0) * (i + 1) / n) / 2
        # extend each quad a little past its ends so the zig-zag joints close
        ex, ey = dx / L * wa * 0.6, dy / L * wa * 0.6
        d.polygon([(xa - ex + nx * wa, ya - ey + ny * wa), (xb + ex + nx * wb, yb + ey + ny * wb),
                   (xb + ex - nx * wb, yb + ey - ny * wb), (xa - ex - nx * wa, ya - ey - ny * wa)], fill=col)


def bf_frames(cell=BF_CELL, seed=11):
    """Black Flash as the anime draws it: the instant of impact, space bends round the fist. A hard black star at the
    contact (red at its edge, a red-white flash inside on the first frames), sharp BLACK lightning zig-zags outlined in
    red crackling out of it and forking, red shards flung out, and warped red/black rings (the distortion, drawn
    twice a little apart like a torn image) rippling away. Frame 1 pops, 2-3 peak, 4-8 break up and fade."""
    SS = 3
    N = cell * SS
    c = N / 2
    frames = []
    rnd0 = random.Random(seed)
    bolts = []   # (angle, length factor, seed) shared by all frames so the bolts grow and break up coherently
    for i in range(7):
        a = i * 2 * math.pi / 7 + rnd0.uniform(-0.3, 0.3)
        bolts.append((a, rnd0.uniform(0.7, 1.0), rnd0.randrange(1 << 20)))
    shards = [(rnd0.uniform(0, 2 * math.pi), rnd0.uniform(0.3, 1.0), rnd0.uniform(0.6, 1.4)) for _ in range(30)]
    # per frame: (bolt reach 0..1, bolt width, break-up 0..1, ring radii, alpha, star size)
    plan = [(0.45, 1.25, 0.0, [0.16], 1.0, 0.75), (0.9, 1.15, 0.0, [0.3], 1.0, 1.1), (1.0, 1.0, 0.05, [0.46, 0.22], 1.0, 1.0),
            (1.0, 0.8, 0.3, [0.6, 0.38], 0.95, 0.75), (0.96, 0.62, 0.5, [0.72, 0.54], 0.85, 0.5),
            (0.92, 0.48, 0.68, [0.82, 0.68], 0.7, 0.3), (0.88, 0.36, 0.82, [0.9], 0.5, 0.0), (0.85, 0.26, 0.93, [0.96], 0.3, 0.0)]
    R = N * 0.47
    for fi, (reach, wid, brk, rings, alpha, star) in enumerate(plan):
        img = Image.new("RGBA", (N, N), (0, 0, 0, 0))
        glow = [0.5, 0.62, 0.5, 0.3, 0.14, 0.0, 0.0, 0.0][fi]
        if glow:   # the inverted, dark-red field the impact throws over everything for an instant
            yy, xx = np.mgrid[0:N, 0:N]
            rr_ = np.hypot((xx - c) / (R * 1.08), (yy - c) / (R * 0.92)) / (0.42 + 0.1 * fi)
            a = np.clip(1.0 - rr_, 0, 1) ** 0.8 * glow * 255
            field = np.zeros((N, N, 4), np.uint8)
            field[..., 0], field[..., 1], field[..., 2] = 70, 0, 10
            field[..., 3] = a.astype(np.uint8)
            img = Image.fromarray(field, "RGBA")
        d = ImageDraw.Draw(img)
        # the distortion: wobbly broken rings, red then black a little outside it (the picture tearing)
        for rr in rings:
            for k, (col, off, w) in enumerate(((BF_RED, 0.0, 2.6), (BF_BLACK, 0.03, 2.0))):
                pts = []
                for j in range(97):
                    t = j / 96 * 2 * math.pi
                    wob = 1 + 0.08 * math.sin(t * 5 + fi * 1.3) + 0.04 * math.sin(t * 11 - fi * 2.1)
                    r = R * (rr + off) * wob
                    pts.append((c + math.cos(t) * r * 1.08, c + math.sin(t) * r * 0.92))
                gap = 1.7 * fi + rr * 5
                on = [math.cos(j / 96 * 2 * math.pi * 3 + gap) > -0.45 for j in range(97)]
                for j in range(96):
                    if on[j] and on[j + 1]:
                        d.line([pts[j], pts[j + 1]], fill=col + (255,), width=max(1, int(w * SS * (1.3 - rr * 0.6))))
        # the bolts: a red rim (drawn wider), the black bolt over it; forks off the middle
        for ang, lf, sd in bolts:
            rnd = random.Random(sd)
            L = R * reach * lf
            main = _bolt(rnd, c, c, ang, L, 5, 0.75)
            forks = [_bolt(rnd, *main[j], ang + rnd.choice((-1, 1)) * rnd.uniform(0.45, 0.9), L * rnd.uniform(0.3, 0.45), 3, 0.8)
                     for j in (2, 3)]
            for P, w0 in [(main, 1.0)] + [(f, 0.5) for f in forks]:
                cut = int(round(brk * (len(P) - 1)))   # breaking up from the root outward
                P = P[cut:]
                if len(P) < 2:
                    continue
                W0, W1 = 7.0 * SS * wid * w0, 1.4 * SS * wid * w0
                _taper(d, P, W0 + 3.0 * SS, W1 + 2.4 * SS, BF_RED + (255,))
                _taper(d, P, W0, W1, BF_BLACK + (255,))
        # the black star at the contact
        if star > 0:
            spikes = []
            for j in range(18):
                a = j * math.pi / 9 + 0.25
                r = R * (0.26 if j % 2 == 0 else 0.09) * star * (1.0 + 0.3 * math.sin(j * 7.3))
                spikes.append((c + math.cos(a) * r, c + math.sin(a) * r))
            grow = [(c + (x - c) * 1.18, c + (y - c) * 1.18) for x, y in spikes]
            d.polygon(grow, fill=BF_RED + (255,))
            d.polygon(spikes, fill=BF_INK + (255,))
            if fi <= 1:   # the flash inside the first frames: a small red-white burst, not a disc
                fl = []
                for j in range(12):
                    a = j * math.pi / 6
                    r = R * (0.1 if j % 2 == 0 else 0.04) * (1.4 - fi * 0.4)
                    fl.append((c + math.cos(a) * r, c + math.sin(a) * r))
                d.polygon(fl, fill=BF_HOT + (255,))
                d.polygon([(c + (x - c) * 0.45, c + (y - c) * 0.45) for x, y in fl], fill=(255, 236, 228, 255))
        # red shards flung out (sharp slivers pointing away)
        for sa, sr, sz in shards:
            r = R * (0.3 + 0.8 * sr * min(1.0, (fi + 1) / 4.0))
            if r > R * 1.02 or fi == 0:
                continue
            x, y = c + math.cos(sa) * r, c + math.sin(sa) * r
            ln = SS * 7 * sz * (1.15 - fi / 9)
            wd = SS * 1.3 * sz
            ca, sa_ = math.cos(sa), math.sin(sa)
            col = BF_HOT if int(sa * 10) % 3 == 0 else BF_RED
            d.polygon([(x + ca * ln, y + sa_ * ln), (x - sa_ * wd, y + ca * wd), (x - ca * ln * 0.3, y - sa_ * ln * 0.3),
                       (x + sa_ * wd, y - ca * wd)], fill=col + (255,))
        img = img.resize((cell, cell), Image.LANCZOS)
        arr = np.asarray(img).astype(np.float32)
        arr[..., 3] *= alpha
        frames.append(Image.fromarray(arr.astype(np.uint8), "RGBA"))
    return frames


def bf_strip():
    s = Image.new("RGBA", (SLOTS * BF_CELL, BF_CELL), (0, 0, 0, 0))
    for i, f in enumerate(bf_frames()):
        s.alpha_composite(f, (i * BF_CELL, 0))
    # transparent pixels keep a dark red so the dither / filtering never shows a light fringe
    a = np.asarray(s).astype(np.uint8).copy()
    m = a[..., 3] == 0
    a[m, 0], a[m, 1], a[m, 2] = 60, 0, 6
    return Image.fromarray(a, "RGBA")


def bf_dithered(img):
    """Black Flash is solid where it is painted solid (the anime draws it hard and black), dithered only where it fades."""
    a = np.asarray(img.convert("RGBA")).astype(np.float32)
    h, w = a.shape[:2]
    thr = np.tile(_BAYER, (h // 4 + 1, w // 4 + 1))[:h, :w]
    al = a[..., 3] / 255.0
    a[..., 3] = np.where(al >= 0.9, 255, np.where(al > thr * 0.9, 255, 0))
    return Image.fromarray(a.astype(np.uint8), "RGBA")


def strips(name):
    """{tint: strip image as drawn in game} for one type."""
    src = TYPES[name][0]
    if src is None:
        return {"white": bf_dithered(bf_strip())}
    out = {}
    for t in TINTS:
        f = os.path.join(SRC, f"{src}.png" if t == "white" else f"{src}_{t}.png")
        out[t] = dithered(Image.open(f))
    return out


# ------------------------------------------------------------------ geometry, animation, entities
def geometry(name):
    src, n, quad, (ax, ay) = TYPES[name]
    cell = BF_CELL if src is None else CELL
    S = round(16 * quad, 4)                  # plane edge in model units (16 per block)
    u = (ax + 1) / 2                         # anchor as a fraction of the cell from its left / top edge
    v = (ay + 1) / 2
    x0, y0 = round(-u * S, 4), round(-(1 - v) * S, 4)
    # root: camera billboard + size, spin: roll in the picture plane (the script turns a directional spark's blast along the hit;
    # no negative scale anywhere), flip: Black Flash's squash and stretch; the contact anchor sits on the shared pivot
    bones = [{"name": "root", "pivot": [0, 0, 0]}, {"name": "spin", "parent": "root", "pivot": [0, 0, 0]},
             {"name": "flip", "parent": "spin", "pivot": [0, 0, 0]}]
    for k in range(n):
        rect = {"uv": [k * cell, 0], "uv_size": [cell, cell]}
        bones.append({"name": f"f{k}", "parent": "flip", "pivot": [0, 0, 0], "cubes": [
            {"origin": [x0, y0, round(-0.01 * k, 4)], "size": [S, S, 0], "uv": {"north": dict(rect), "south": dict(rect)}}]})
    return {"format_version": "1.12.0", "minecraft:geometry": [{
        "description": {"identifier": f"geometry.ab.hitfx_{name}", "texture_width": SLOTS * cell, "texture_height": cell,
                        "visible_bounds_width": 8, "visible_bounds_height": 8, "visible_bounds_offset": [0, 0, 0]},
        "bones": bones}]}


def animation(name):
    n = TYPES[name][1]
    fr = f"math.floor({LT} * 20.0)"
    sz = "(math.max(query.property('ab:sz'), 1) * 0.1)"
    # a true billboard, on every client: the root turns to that client's own camera (pitch, then yaw; the entity is
    # spawned with yaw 0 and its body yaw is taken back out), so the spark is never seen edge-on or as a slanted sheet
    face = ["-query.camera_rotation(0)", "query.camera_rotation(1) + 180.0 - query.body_y_rotation", 0]
    bones = {"root": {"rotation": face, "scale": [sz] * 3},
             "spin": {"rotation": [0, 0, "query.property('ab:rl')"]}}
    if name == "bf":   # space bends at the impact: the sprite squashes and stretches against itself for the first frames
        wob = f"math.sin({LT} * 4300.0) * 0.16 * math.clamp(1.0 - {LT} / 0.25, 0.0, 1.0)"
        bones["flip"] = {"scale": [f"1.0 + {wob}", f"1.0 - {wob}", 1]}
    for k in range(n):
        s = f"({fr} == {k} ? 1.0 : 0.0)"
        bones[f"f{k}"] = {"scale": [s, s, s]}
    return {f"animation.ab.hitfx_{name}.play": {"loop": True, "bones": bones}}


def bp_entity(name):
    i = lambda lo, hi, dv: {"type": "int", "range": [lo, hi], "default": dv, "client_sync": True}   # noqa: E731
    return {"format_version": "1.21.60", "minecraft:entity": {
        "description": {"identifier": f"ab:hitfx_{name}", "is_spawnable": False, "is_summonable": True,
                        "properties": {"ab:skin": i(0, len(TINTS) - 1, 0), "ab:sz": i(0, 400, 10),
                                       "ab:rl": i(-360, 360, 0)}},
        "component_groups": {"ab:despawn": {"minecraft:instant_despawn": {}}},
        "components": {
            "minecraft:type_family": {"family": ["ab_vfx", "inanimate"]},
            "minecraft:collision_box": {"width": 0.01, "height": 0.01},
            "minecraft:physics": {"has_gravity": False, "has_collision": False},
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
            "minecraft:health": {"value": 1, "max": 1},
            "minecraft:knockback_resistance": {"value": 1},
            "minecraft:fire_immune": True,
            "minecraft:timer": {"looping": False, "time": 1.0, "time_down_event": {"event": "ab:despawn"}}},
        "events": {"minecraft:entity_spawned": {}, "ab:despawn": {"add": {"component_groups": ["ab:despawn"]}}}}}


def client_entity(name, keys):
    an = f"animation.ab.hitfx_{name}.play"
    return {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": f"ab:hitfx_{name}",
        "materials": {"default": "entity_alphatest"},
        "textures": {f"s{i}": f"textures/entity/hitfx/{name}/{k}" for i, k in enumerate(keys)},
        "geometry": {"default": f"geometry.ab.hitfx_{name}"},
        "animations": {"play": an},
        "scripts": {"animate": ["play"]},
        "render_controllers": [f"controller.render.ab.hitfx_{name}"]}}}


def build(RP, BP):
    an_all, rc_all = {}, {}
    for name in TYPES:
        st = strips(name)
        keys = list(st)
        tdir = os.path.join(RP, "textures", "entity", "hitfx", name)
        os.makedirs(tdir, exist_ok=True)
        for k, img in st.items():
            img.save(os.path.join(tdir, f"{k}.png"), optimize=True)
        with open(os.path.join(RP, "models", "entity", f"hitfx_{name}.geo.json"), "w") as f:
            json.dump(geometry(name), f, indent=1)
        with open(os.path.join(RP, "entity", f"hitfx_{name}.entity.json"), "w") as f:
            json.dump(client_entity(name, keys), f, indent=1)
        with open(os.path.join(BP, "entities", f"hitfx_{name}.json"), "w") as f:
            json.dump(bp_entity(name), f, indent=1)
        an_all.update(animation(name))
        rc_all[f"controller.render.ab.hitfx_{name}"] = {
            "arrays": {"textures": {"Array.skin": [f"Texture.s{i}" for i in range(len(keys))]}},
            "geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
            "textures": ["Array.skin[query.property('ab:skin')]" if len(keys) > 1 else "Texture.s0"], "ignore_lighting": True}
    with open(os.path.join(RP, "animations", "hitfx.animation.json"), "w") as f:
        json.dump({"format_version": "1.10.0", "animations": an_all}, f, indent=1)
    with open(os.path.join(RP, "render_controllers", "hitfx.render_controllers.json"), "w") as f:
        json.dump({"format_version": "1.10.0", "render_controllers": rc_all}, f, indent=1)


if __name__ == "__main__":
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "hitfx_sheet.png"
    rows = []
    for name in TYPES:
        st = strips(name)
        for t, img in st.items():
            if t in ("white", "gold") or name == "bf":
                rows.append((f"{name}:{t}", img.resize((1024, 128), Image.NEAREST) if img.width != 1024 else img))
    sheet = Image.new("RGBA", (1024 + 80, 140 * len(rows)), (90, 110, 140, 255))
    d = ImageDraw.Draw(sheet)
    for i, (lab, img) in enumerate(rows):
        sheet.alpha_composite(img, (80, i * 140 + 6))
        d.text((4, i * 140 + 60), lab, fill=(255, 255, 255, 255))
    sheet.save(out)
