"""Painted effect entities for single techniques (called from build.py after domains_proto.purple_write):

  ab:fx_blue        Gojo's Lapse Blue on its own: the same painted blue swirl ball as in his Hollow Purple
                    (it draws from the fx_purple texture), spinning, with two swirl discs turning round it.
  ab:fx_red         Gojo's Reversal Red on its own: the painted red ball with its spiky rays, from the same texture.
  ab:fx_blood_orb   Itadori's blood (Supernova, Blood Meteorite): a pixel-art ball of dark blood with a bright rim,
                    a ring of droplets turning round it.
  ab:fx_blood_beam  Piercing Blood: a pixel-art shaft of compressed blood, crossed planes along -z; the script
                    stretches it to the beam's reach (ab:len, blocks).

All take a synced int ab:size (a quarter of a block a step: 4 = one block across). Models face -z like the rest."""
import json
import math
import os
import random

from PIL import Image, ImageDraw

import domains_proto as dp

U = dp.U
SIZE = "query.property('ab:size') * 0.25"
LT = "query.life_time"


# ------------------------------------------------------------------ Gojo's Blue and Red (on the fx_purple texture)
def _orb_geo(ident, core, ring):
    R = dp.P_REG
    bones = [{"name": "root", "pivot": [0, 0, 0]},
             dp.bone("core", [0, 0, 0], dp.cross([0, 0, 0], 1.0 * U, R[core])),
             dp.bone("ring_a", [0, 0, 0], [dp.quad([0, 0, 0], 1.7 * U, 1.7 * U, R[ring])]),
             dp.bone("ring_b", [0, 0, 0], [dp.quad([0, 0, 0], 1.7 * U, 1.7 * U, R[ring], rot=[0, 90, 0])])]
    return dp.geo_file(f"geometry.ab.{ident}", bones, 6, 6, 0)


def _orb_anim(ident, spin):
    return {f"animation.ab.{ident}.spin": {"loop": True, "bones": {
        "root": {"scale": dp.S(SIZE)},
        "core": {"rotation": [0, f"{LT} * {spin}.0", 0], "scale": dp.S(f"1.0 + math.sin({LT} * 900.0) * 0.06")},
        "ring_a": {"rotation": [0, 0, f"-{LT} * 520.0"], "scale": dp.S(f"0.9 + math.mod({LT} * 2.0, 1.0) * 0.3")},
        "ring_b": {"rotation": [f"{LT} * 480.0", 0, 0]}}}}


# ------------------------------------------------------------------ Itadori's blood (pixel art)
B_REG = {"orb": (0, 0, 32, 32), "drop": (32, 0, 16, 16), "beam": (0, 32, 64, 16), "tip": (64, 32, 32, 16)}


def _blood_texture(path):
    im = Image.new("RGBA", (128, 64), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    DARK, MID, BRIGHT, HI = (70, 0, 8, 255), (150, 6, 18, 255), (215, 24, 36, 255), (255, 150, 150, 255)
    # the ball: dark outer ring, deep red body, a bright crescent rim and a hard highlight (pixel art, no smoothing)
    d.ellipse([1, 1, 30, 30], fill=DARK)
    d.ellipse([3, 3, 28, 28], fill=MID)
    d.ellipse([5, 4, 24, 22], fill=BRIGHT)
    d.ellipse([7, 6, 22, 20], fill=MID)
    d.rectangle([9, 8, 12, 10], fill=HI)
    d.point((13, 8), fill=HI)
    rnd = random.Random(4)
    for _ in range(6):   # drips running off the bottom
        x = rnd.randint(8, 23)
        d.line([x, 24, x, 24 + rnd.randint(2, 5)], fill=DARK)
    # a droplet
    d.ellipse([35, 5, 44, 14], fill=MID)
    d.polygon([(37, 7), (39, 1), (42, 7)], fill=MID)
    d.point((38, 8), fill=HI)
    # the beam strip (u along the shaft): a bright core, deep red flanks, dark edges, with streaks
    for y in range(16):
        t = abs(y - 7.5) / 7.5
        col = HI if t < 0.15 else BRIGHT if t < 0.45 else MID if t < 0.75 else DARK
        d.line([0, 32 + y, 63, 32 + y], fill=col)
    for _ in range(14):
        x, y = rnd.randint(0, 60), rnd.randint(35, 44)
        d.line([x, y, x + rnd.randint(3, 8), y], fill=DARK if rnd.random() < 0.5 else HI)
    # the spear tip: a bright point
    d.polygon([(64, 33), (64, 46), (95, 40)], fill=BRIGHT)
    d.polygon([(64, 37), (64, 43), (90, 40)], fill=HI)
    im.save(path)


def _blood_orb_geo():
    bones = [{"name": "root", "pivot": [0, 0, 0]},
             dp.bone("core", [0, 0, 0], dp.cross([0, 0, 0], 1.0 * U, B_REG["orb"]))]
    for k in range(6):
        a = k * math.pi / 3
        bones.append(dp.bone(f"d{k}", [0, 0, 0], [dp.quad([math.cos(a) * 0.85 * U, 0, math.sin(a) * 0.85 * U], 0.3 * U, 0.3 * U, B_REG["drop"])],
                             parent="spin"))
    bones.insert(2, dp.bone("spin", [0, 0, 0]))
    return dp.geo_file("geometry.ab.fx_blood_orb", bones, 6, 6, 0)


def _blood_beam_geo():
    # one block long along -z (a crossed pair: one upright plane, the same plane rolled 90 degrees round the shaft);
    # the script's ab:len stretches the shaft, and the spear tip rides just past its end
    def pair(name, parent, zc, w, h, reg, rot_y):
        q = [dp.quad([0, 0, zc], w, h, reg, rot=[0, rot_y, 0], pivot=[0, 0, zc])]
        return [dp.bone(name, [0, 0, 0], q, parent=parent),
                dp.bone(name + "_x", [0, 0, 0], q, parent=parent, rotation=[0, 0, 90])]
    bones = [{"name": "root", "pivot": [0, 0, 0]}, dp.bone("shaft", [0, 0, 0]), dp.bone("tipmove", [0, 0, 0])]
    bones += pair("sh", "shaft", -8, 1.0 * U, 0.35 * U, B_REG["beam"], 90)
    bones += pair("tp", "tipmove", -24, 1.0 * U, 0.6 * U, B_REG["tip"], -90)
    return dp.geo_file("geometry.ab.fx_blood_beam", bones, 64, 4, 0)


ANIMS = {
    "fx_blue": _orb_anim("fx_blue", 220),
    "fx_red": _orb_anim("fx_red", -200),
    "fx_blood_orb": {"animation.ab.fx_blood_orb.spin": {"loop": True, "bones": {
        "root": {"scale": dp.S(SIZE)},
        "core": {"rotation": [0, f"{LT} * 160.0", 0], "scale": dp.S(f"1.0 + math.sin({LT} * 700.0) * 0.07")},
        "spin": {"rotation": [f"math.sin({LT} * 90.0) * 25.0", f"{LT} * 300.0", 0]}}}},
    "fx_blood_beam": {"animation.ab.fx_blood_beam.shoot": {"loop": True, "bones": {
        "root": {"scale": [SIZE, SIZE, 1]},
        "shaft": {"scale": [1, f"0.85 + math.sin({LT} * 2400.0) * 0.15", "math.max(query.property('ab:len'), 0.01)"]},
        "tipmove": {"position": [0, 0, f"-(query.property('ab:len') - 1.0) * {U}"]}}}},
}
GEOS = {"fx_blue": lambda: _orb_geo("fx_blue", "blue", "swirl"), "fx_red": lambda: _orb_geo("fx_red", "red", "rays"),
        "fx_blood_orb": _blood_orb_geo, "fx_blood_beam": _blood_beam_geo}
TEXTURE = {"fx_blue": "fx_purple", "fx_red": "fx_purple", "fx_blood_orb": "fx_blood", "fx_blood_beam": "fx_blood"}


def write(AB):
    RP, BP = os.path.join(AB, "RP"), os.path.join(AB, "BP")
    _blood_texture(os.path.join(RP, "textures/entity/vfx/fx_blood.png"))
    for name, geo in GEOS.items():
        g = geo()
        if TEXTURE[name] == "fx_blood":
            g["minecraft:geometry"][0]["description"].update({"texture_width": 128, "texture_height": 64})
        dp._dump(g, os.path.join(RP, f"models/entity/{name}.geo.json"))
        bp = dp.bp_entity(f"ab:{name}", prop=False)
        props = {"ab:size": {"type": "int", "range": [1, 40], "default": 4, "client_sync": True}}
        if name == "fx_blood_beam":
            props["ab:len"] = {"type": "int", "range": [0, 64], "default": 1, "client_sync": True}
        bp["minecraft:entity"]["description"]["properties"] = props
        bp["minecraft:entity"]["events"] = {"minecraft:entity_spawned": {}}
        dp._dump(bp, os.path.join(BP, f"entities/{name}.json"))
        anims = ANIMS[name]
        short = {k.split(".")[-1]: k for k in anims}
        rp = dp.rp_entity(f"ab:{name}", name, short, list(short), [])
        d = rp["minecraft:client_entity"]["description"]
        d["materials"] = {"default": "entity_alphablend"}
        d["textures"] = {"default": f"textures/entity/vfx/{TEXTURE[name]}"}
        dp._dump(rp, os.path.join(RP, f"entity/{name}.entity.json"))
        dp._merge(RP, "animations/ab.animation.json", "animations", anims)
        dp._merge(RP, "render_controllers/ab.render_controllers.json", "render_controllers",
                  {f"controller.render.ab.{name}": {"geometry": "Geometry.default", "textures": ["Texture.default"],
                                                    "materials": [{"*": "Material.default"}], "ignore_lighting": True}})
