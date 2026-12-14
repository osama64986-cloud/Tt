"""Sukuna's cuts as flat 2D paintings, the way the anime draws them (hand-painted pictures on flat planes):

  ab:fx_cut     Dismantle: a rough, pixelated white crescent (jagged ink edge, brush gaps, splinters) with a black ink outline and a dark-red glow, a faint red
                after-image trailing behind it. It flicks open to full width in a frame, then thins out to nothing.
  ab:fx_cleave  Cleave: two or three dead-straight hair-thin cuts crossing on the target, white with a black edge and a
                red flash, opening in a frame and closing again.

Both are turned by the script: it faces them along the cut (yaw) and sets two synced int properties, ab:roll (the
blade's tilt, 15 degrees a step) and ab:size (a quarter of a block a step), so one entity type draws every slash.
Built from constructs.build_creatures, next to the Ten Shadows' effects (tools/shiki_fx.py)."""
import json
import math
import os
import random

from PIL import Image, ImageDraw, ImageFilter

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


# ------------------------------------------------------------------ the rough, pixelated look (the user's pick)
# Painted big with a jagged, broken ink edge, brush gaps and splinters flying off, then shrunk with no smoothing so it
# reads as chunky pixels like the rest of Minecraft.
PIX = 6   # one texture pixel = PIX painted pixels


def _arc_y(a, H):
    m = math.cos(math.radians(62))
    return (math.cos(a) - m) / (1 - m) * H * 0.6


def rough_crescent(seed, ink=(15, 5, 8), body=(255, 255, 255), core=(255, 236, 230), glow=(210, 20, 30),
                   chips=((255, 255, 255), (200, 20, 30)), alpha=1.0, W=768, H=192, thin=1.0):
    rnd = random.Random(seed)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, by, R = W / 2, H * 0.9, W * 0.62

    def edge(lift, jag):
        out = []
        for k in range(61):
            a = math.radians(-62 + 124 * k / 60)
            env = max(0.0, 1 - (abs(a) / math.radians(62)) ** 1.3)
            out.append((cx + math.sin(a) * R + rnd.uniform(-3, 3), by - _arc_y(a, H) - env * lift + rnd.uniform(-jag, jag) * env))
        return out

    inner = edge(0, 0)
    for col, lift, jag in ((ink, H * 0.20 * thin, 9 * thin), (body, H * 0.13 * thin, 6 * thin), (core, H * 0.05 * thin, 3 * thin)):
        d.polygon(edge(lift, jag) + inner[::-1], fill=col + (255,))
    for _ in range(4):   # brush breaks through the blade
        a = math.radians(-62 + 124 * rnd.randint(8, 52) / 60)
        x, y = cx + math.sin(a) * R, by - _arc_y(a, H)
        d.polygon([(x - 4, y + 6), (x + 10, y - H * 0.25), (x + 16, y - H * 0.25), (x + 2, y + 6)], fill=(0, 0, 0, 0))
    for _ in range(14):  # splinters
        a = math.radians(-62 + 124 * rnd.randint(4, 56) / 60)
        x, y = cx + math.sin(a) * R, by - _arc_y(a, H) - rnd.uniform(0, H * 0.2 * thin)
        L = rnd.uniform(15, 45) * thin
        ang = a + rnd.uniform(-0.5, 0.5) - math.pi / 2
        d.line([(x, y), (x + math.cos(ang) * L * 0.3 + rnd.uniform(-20, 20), y - L * 0.6)],
               fill=(chips[0] if rnd.random() < 0.6 else chips[1]) + (255,), width=rnd.choice([2, 3, 4]))
    return _pixelate(img, glow, alpha)


def rough_line(seed, W=768, H=72, thin=1.0, ink=(15, 5, 8), core=(255, 236, 230), glow=(210, 20, 30),
               chips=((255, 255, 255), (200, 20, 30))):
    rnd = random.Random(seed)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    m = H / 2

    def lens(half, jag, col):
        top = [(8 + (W - 16) * k / 40, m - half * math.sin(math.pi * k / 40) ** 0.7 + rnd.uniform(-jag, jag)) for k in range(41)]
        bot = [(8 + (W - 16) * k / 40, m + half * math.sin(math.pi * k / 40) ** 0.7 + rnd.uniform(-jag, jag) * 0.4) for k in range(40, -1, -1)]
        d.polygon(top + bot, fill=col + (255,))
    lens(H * 0.26 * thin, 5 * thin, ink)
    lens(H * 0.16 * thin, 3 * thin, (255, 255, 255))
    lens(H * 0.06 * thin, 1 * thin, core)
    for _ in range(3):
        x = rnd.uniform(W * 0.2, W * 0.8)
        d.polygon([(x, 0), (x + 8, 0), (x + 2, H), (x - 6, H)], fill=(0, 0, 0, 0))
    for _ in range(8):
        x = rnd.uniform(W * 0.1, W * 0.9)
        d.line([(x, m), (x + rnd.uniform(-30, 30), m + rnd.choice([-1, 1]) * rnd.uniform(14, 30) * thin)],
               fill=(chips[0] if rnd.random() < 0.6 else chips[1]) + (255,), width=3)
    return _pixelate(img, glow, 1.0)


def _pixelate(img, glow, alpha):
    W, H = img.size
    halo = img
    if glow:   # a soft coloured glow under the strokes (Sukuna's red); None for a clean ink cut
        a = img.getchannel("A")
        halo = Image.new("RGBA", (W, H), glow + (0,))
        halo.putalpha(a.filter(ImageFilter.GaussianBlur(5)).point(lambda v: min(255, int(v * 1.2))))
        halo.alpha_composite(img)
    out = halo.resize((W // PIX, H // PIX), Image.NEAREST)
    if not glow:   # a clean ink cut: a one-pixel black outline all round the white stroke
        al = out.getchannel("A")
        grown = al.filter(ImageFilter.MaxFilter(3))
        ring = Image.new("RGBA", out.size, (8, 8, 8, 255))
        ring.putalpha(grown)
        ring.alpha_composite(out)
        out = ring
    if alpha < 1:
        out.putalpha(out.getchannel("A").point(lambda v: int(v * alpha)))
    return out


ROLL = "query.property('ab:roll') * 15.0"
SIZE = "query.property('ab:size') * 0.25"


# Final Yuji's cuts: the same rough pixel strokes, but thinner, pure black edges round a white middle, no red glow and
# no red after-image (Sukuna keeps his)
CLEAN = dict(ink=(8, 8, 8), core=(255, 255, 255), glow=None, chips=((255, 255, 255), (8, 8, 8)))


def fx_cut(name="fx_cut", thin=None):
    at = Atlas(128, 64)
    if thin:
        blade = at.add(rough_crescent(5, thin=thin, **CLEAN))
        after = None
    else:
        blade = at.add(rough_crescent(5))
        after = at.add(rough_crescent(8, ink=(90, 4, 10), body=(200, 16, 28), core=(255, 120, 120), glow=(120, 0, 10),
                                      chips=((200, 16, 28), (120, 0, 10)), alpha=0.55))
    g = Geo(name, at)
    g.bone("root", parent=None)
    g.bone("tilt")
    b = g.bone("blade", parent="tilt")
    # 2 blocks wide at size 4 (scale 1.0): the crescent stands across the cut, facing along it (models face -z)
    g.plane(b, (0, 0, 0), (32, 8), blade, "z")
    if after:
        a = g.bone("after", parent="tilt")
        g.plane(a, (0, -1.5, 6), (30, 7.5), after, "z")
        g.plane(a, (0, -3, 12), (27, 6.8), after, "z")
    T = 0.9   # long enough for a flying Dismantle (about 0.75 s); a cut that stays put is removed sooner by the script
    anim = {
        "root": {"scale": [SIZE] * 3},
        "tilt": {"rotation": [0, 0, ROLL]},
        # flicks open to full width in a frame, holds, then thins out to a hairline and is gone
        "blade": {"scale": [f"0.35 + 0.75 * {clampf(f'{LT} / 0.06')}", f"{clampf(f'({T} - {LT}) / 0.25')}", 1]},
    }
    if after:
        anim["after"] = {"scale": [f"{clampf(f'({LT} - 0.03) / 0.08')}", f"{clampf(f'({T} - 0.1 - {LT}) / 0.2')}", 1]}
    return g, {f"animation.ab.{name}.cut": {"loop": "hold_on_last_frame", "animation_length": T, "bones": anim}}, (6, 6, [0, 0, 0])


def fx_cleave(name="fx_cleave", thin=None):
    at = Atlas(128, 16)
    ln = at.add(rough_line(3, thin=thin, **CLEAN) if thin else rough_line(3))
    g = Geo(name, at)
    g.bone("root", parent=None)
    g.bone("tilt")
    anim = {"root": {"scale": [SIZE] * 3}, "tilt": {"rotation": [0, 0, ROLL]}}
    # three cuts through the same point at their own angles, opening one after another
    for k, (ang, off, t0) in enumerate(((0, 0, 0.0), (58, 1.5, 0.05), (-47, -1.2, 0.1))):
        b = g.bone(f"c{k}", parent="tilt", pivot=(0, 0, 0), rotation=(0, 0, ang))
        g.plane(b, (0, off, -0.5 * k), (36, 3.4), ln, "z")
        anim[f"c{k}"] = {"scale": [f"{clampf(f'({LT} - {t0}) / 0.05')}", f"{clampf(f'(0.42 - {LT}) / 0.18')}", 1]}
    return g, {f"animation.ab.{name}.cut": {"loop": "hold_on_last_frame", "animation_length": 0.42, "bones": anim}}, (6, 6, [0, 0, 0])


FX = {"fx_cut": fx_cut, "fx_cleave": fx_cleave,
      "fx_cut_y": lambda: fx_cut("fx_cut_y", 0.55), "fx_cleave_y": lambda: fx_cleave("fx_cleave_y", 0.55)}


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
