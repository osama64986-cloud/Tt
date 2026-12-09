"""Sukuna's cuts as flat 2D paintings, the way the anime draws them (hand-painted pictures on flat planes):

  ab:fx_cut     Dismantle: a thin, razor-sharp white crescent with a black ink outline and a dark-red glow, a faint red
                after-image trailing behind it. It flicks open to full width in a frame, then thins out to nothing.
  ab:fx_cleave  Cleave: two or three dead-straight hair-thin cuts crossing on the target, white with a black edge and a
                red flash, opening in a frame and closing again.

Both are turned by the script: it faces them along the cut (yaw) and sets two synced int properties, ab:roll (the
blade's tilt, 15 degrees a step) and ab:size (a quarter of a block a step), so one entity type draws every slash.
Built from constructs.build_creatures, next to the Ten Shadows' effects (tools/shiki_fx.py)."""
import json
import math
import os

from PIL import Image, ImageFilter

from shiki_fx import LT, Atlas, Canvas, Geo, clampf

INK = (12, 6, 8)
WHITE = (255, 255, 255)
CORE = (255, 250, 246)
BLOOD = (200, 16, 28)
GLOW = (230, 40, 48)


def _glow(pic, col, radius, strength):
    """A soft halo of `col` round the painting's alpha, under it."""
    a = pic.getchannel("A").filter(ImageFilter.GaussianBlur(radius))
    a = a.point(lambda v: min(255, int(v * strength)))
    halo = Image.new("RGBA", pic.size, col + (0,))
    halo.putalpha(a)
    halo.alpha_composite(pic)
    return halo


def crescent(w, h, col_out=INK, col_body=WHITE, col_core=CORE, thick=0.17, glow=GLOW):
    """A thin crescent blade across the picture, tips at its left and right edges, bulging upward."""
    c = Canvas(w, h)
    cx, by = w / 2, h * 0.88
    R = w * 0.62

    def arc(t_scale, lift):  # the inner edge (lift 0) and the outer edge, thickest in the middle
        pts = []
        for k in range(41):
            a = math.radians(-62 + 124 * k / 40)
            x = cx + math.sin(a) * R
            env = max(0.0, 1 - (abs(a) / math.radians(62)) ** 1.6)
            y = by - (math.cos(a) - math.cos(math.radians(62))) / (1 - math.cos(math.radians(62))) * h * 0.60
            pts.append((x, y - env * lift * t_scale))
        return pts

    def blade(t, col):
        top = arc(1.0, h * t)
        bot = arc(0.0, 0)
        c.poly(top + bot[::-1], col)

    blade(thick * 1.0 + 0.05, col_out)   # the ink outline
    blade(thick * 0.85, col_body)        # the white body
    blade(thick * 0.30, col_core)        # the bright core
    pic = c.image(blur=0.35)
    return _glow(pic, glow, 3.5, 1.6) if glow else pic


def ghost(w, h):
    """The after-image: the same blade, red and see-through."""
    pic = crescent(w, h, col_out=(90, 4, 10), col_body=BLOOD, col_core=(255, 120, 120), thick=0.15, glow=None)
    a = pic.getchannel("A").point(lambda v: int(v * 0.55))
    pic.putalpha(a)
    return pic


def line_cut(w, h):
    """One straight hair-thin cut, sharp at both ends, white with a black edge and a red glow."""
    c = Canvas(w, h)
    m = h / 2
    def lens(half, col):
        pts = [(2 + (w - 4) * k / 30, m - half * math.sin(math.pi * k / 30) ** 0.7) for k in range(31)]
        pts += [(2 + (w - 4) * k / 30, m + half * math.sin(math.pi * k / 30) ** 0.7) for k in range(30, -1, -1)]
        c.poly(pts, col)
    lens(h * 0.24, INK)
    lens(h * 0.16, WHITE)
    lens(h * 0.06, CORE)
    return _glow(c.image(blur=0.3), GLOW, 3.0, 1.8)


ROLL = "query.property('ab:roll') * 15.0"
SIZE = "query.property('ab:size') * 0.25"


def fx_cut():
    at = Atlas(256, 128)
    blade = at.add(crescent(256, 64))
    after = at.add(ghost(256, 64))
    g = Geo("fx_cut", at)
    g.bone("root", parent=None)
    g.bone("tilt")
    b = g.bone("blade", parent="tilt")
    # 2 blocks wide at size 4 (scale 1.0): the crescent stands across the cut, facing along it (models face -z)
    g.plane(b, (0, 0, 0), (32, 8), blade, "z")
    a = g.bone("after", parent="tilt")
    g.plane(a, (0, -1.5, 6), (30, 7.5), after, "z")
    g.plane(a, (0, -3, 12), (27, 6.8), after, "z")
    T = 0.9   # long enough for a flying Dismantle (about 0.75 s); a cut that stays put is removed sooner by the script
    anim = {
        "root": {"scale": [SIZE] * 3},
        "tilt": {"rotation": [0, 0, ROLL]},
        # flicks open to full width in a frame, holds, then thins out to a hairline and is gone
        "blade": {"scale": [f"0.35 + 0.75 * {clampf(f'{LT} / 0.06')}", f"{clampf(f'({T} - {LT}) / 0.25')}", 1]},
        "after": {"scale": [f"{clampf(f'({LT} - 0.03) / 0.08')}", f"{clampf(f'({T} - 0.1 - {LT}) / 0.2')}", 1]},
    }
    return g, {"animation.ab.fx_cut.cut": {"loop": "hold_on_last_frame", "animation_length": T, "bones": anim}}, (6, 6, [0, 0, 0])


def fx_cleave():
    at = Atlas(256, 32)
    ln = at.add(line_cut(256, 24))
    g = Geo("fx_cleave", at)
    g.bone("root", parent=None)
    g.bone("tilt")
    anim = {"root": {"scale": [SIZE] * 3}, "tilt": {"rotation": [0, 0, ROLL]}}
    # three cuts through the same point at their own angles, opening one after another
    for k, (ang, off, t0) in enumerate(((0, 0, 0.0), (58, 1.5, 0.05), (-47, -1.2, 0.1))):
        b = g.bone(f"c{k}", parent="tilt", pivot=(0, 0, 0), rotation=(0, 0, ang))
        g.plane(b, (0, off, -0.5 * k), (36, 3.4), ln, "z")
        anim[f"c{k}"] = {"scale": [f"{clampf(f'({LT} - {t0}) / 0.05')}", f"{clampf(f'(0.42 - {LT}) / 0.18')}", 1]}
    return g, {"animation.ab.fx_cleave.cut": {"loop": "hold_on_last_frame", "animation_length": 0.42, "bones": anim}}, (6, 6, [0, 0, 0])


FX = {"fx_cut": fx_cut, "fx_cleave": fx_cleave}


def build(RP, BP, rc_all, an_all):
    tdir = os.path.join(RP, "textures", "entity", "fx")
    os.makedirs(tdir, exist_ok=True)
    for name, fn in FX.items():
        geo, anims, bounds = fn()
        with open(os.path.join(RP, "models", "entity", f"{name}.geo.json"), "w") as f:
            json.dump(geo.json(bounds), f, indent=1)
        geo.atlas.img.save(os.path.join(tdir, f"{name}.png"))
        an_all.update(anims)
        ident = f"ab:{name}"
        bp = {"format_version": "1.21.60", "minecraft:entity": {
            "description": {"identifier": ident, "is_spawnable": False, "is_summonable": True,
                            "properties": {"ab:roll": {"type": "int", "range": [0, 11], "default": 0, "client_sync": True},
                                           "ab:size": {"type": "int", "range": [1, 20], "default": 4, "client_sync": True}}},
            "components": {
                "minecraft:type_family": {"family": ["ab_vfx", "inanimate"]},
                "minecraft:collision_box": {"width": 0.01, "height": 0.01},
                "minecraft:physics": {"has_gravity": False, "has_collision": False},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
                "minecraft:health": {"value": 1, "max": 1},
                "minecraft:knockback_resistance": {"value": 1},
                "minecraft:fire_immune": True},
            "events": {"minecraft:entity_spawned": {}}}}
        with open(os.path.join(BP, "entities", f"{name}.json"), "w") as f:
            json.dump(bp, f, indent=1)
        amap = {k.split(".")[-1]: k for k in anims}
        client = {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
            "identifier": ident,
            "materials": {"default": "entity_alphablend"},
            "textures": {"default": f"textures/entity/fx/{name}"},
            "geometry": {"default": f"geometry.ab.{name}"},
            "animations": amap,
            "scripts": {"animate": list(amap)},
            "render_controllers": [f"controller.render.ab.{name}"]}}}
        with open(os.path.join(RP, "entity", f"{name}.entity.json"), "w") as f:
            json.dump(client, f, indent=1)
        rc_all[f"controller.render.ab.{name}"] = {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}],
                                                  "textures": ["Texture.default"], "ignore_lighting": True}


if __name__ == "__main__":   # quick look at the paintings: python3 tools/sukuna_fx.py <out dir>
    import sys
    out = sys.argv[1] if len(sys.argv) > 1 else "."
    for name, fn in FX.items():
        g, _, _ = fn()
        bg = Image.new("RGBA", g.atlas.img.size, (110, 120, 140, 255))
        bg.alpha_composite(g.atlas.img)
        bg.resize((bg.width * 3, bg.height * 3), Image.NEAREST).save(os.path.join(out, f"{name}.png"))
