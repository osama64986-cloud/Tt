"""Five gallery pictures for the CurseForge page, built only from the pack's own
textures: a meadow, a flower garden, the underground, a little house, and the
nether.  1920x1080, no text.  Output: dist/curseforge/gallery/."""
import math
import os

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import showcase as SC

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
B = os.path.join(ROOT, "pack", "textures", "blocks")
OUT = os.path.join(ROOT, "dist", "curseforge", "gallery")
W, H = 1920, 1080

GRASS = (121, 192, 90)
FOLIAGE = (89, 174, 48)
BIRCH = (128, 167, 85)
SPRUCE = (97, 153, 97)
WATER = (63, 118, 228)


def tex(name, tint=None, frame=0):
    for ext in (".png", ".tga"):
        p = os.path.join(B, name + ext)
        if os.path.exists(p):
            t = Image.open(p).convert("RGBA")
            w = t.width
            t = t.crop((0, frame * w, w, frame * w + w))
            if t.size != (16, 16):
                t = t.resize((16, 16), Image.NEAREST)
            if tint:
                a = np.array(t).astype(float)
                a[..., :3] *= np.array(tint) / 255.0
                t = Image.fromarray(a.clip(0, 255).astype(np.uint8))
            return t
    raise FileNotFoundError(name)


def water_tex(frame=0):
    """Our water as the game shows it: the grey ripple texture tinted with the
    biome's water colour, slightly see-through."""
    t = np.array(tex("water_still_grey", WATER, frame)).astype(float)
    t[..., 3] = 225
    return Image.fromarray(t.astype(np.uint8))


def lava_tex(frame=0):
    return tex("lava_still", None, frame)


class Scene(SC.Iso):
    """Cubes plus standing plant sprites, drawn back to front."""

    def __init__(self, L):
        super().__init__(L)
        self.sprites = []
        self.slabs = []

    def plant(self, x, y, z, img, top=None):
        self.sprites.append((x, y, z, img, top))

    def render(self, size, off, bg):
        canvas = Image.new("RGBA", size, bg)
        L = self.L
        items = [(c[0] + c[2], c[1], 0, c) for c in self.cubes] + [(s[0] + s[2], s[1], 1, s) for s in self.sprites]
        for _, _, kind, it in sorted(items, key=lambda k: (k[0], k[1], k[2])):
            if kind == 0:
                x, y, z, top, side, front = it
                p = self.screen(x, y + 1, z)
                ux, uz, down = (L * 0.866, L * 0.5), (-L * 0.866, L * 0.5), (0, L)
                self.face(canvas, top, p, ux, uz, off)
                self.face(canvas, SC.shade(front, 0.78), self.screen(x, y + 1, z + 1), ux, down, off)
                self.face(canvas, SC.shade(side, 0.62), self.screen(x + 1, y + 1, z), uz, down, off)
            else:
                x, y, z, img, top = it
                bx, by = self.screen(x + 0.5, y, z + 0.5)
                s = int(L * 1.25)
                spr = img.resize((s, s), Image.NEAREST)
                canvas.alpha_composite(spr, (int(bx + off[0] - s / 2), int(by + off[1] - s + L * 0.18)))
                if top is not None:
                    spr2 = top.resize((s, s), Image.NEAREST)
                    canvas.alpha_composite(spr2, (int(bx + off[0] - s / 2), int(by + off[1] - 2 * s + L * 0.18)))
        return canvas


def sky(top=(118, 178, 245), bottom=(206, 232, 255)):
    bg = Image.new("RGBA", (W, H))
    a = np.zeros((H, W, 4), np.uint8)
    t = np.linspace(0, 1, H)[:, None]
    for k in range(3):
        a[..., k] = (top[k] + (bottom[k] - top[k]) * t).astype(np.uint8)
    a[..., 3] = 255
    return Image.fromarray(a)


def fit(build_scene, bgimg, fill=(0.86, 0.84)):
    """Render once to measure, then again with a block size that fills the frame,
    centred, so nothing is cut and there is no empty band."""
    sc = build_scene(40)
    big = sc.render((4000, 3000), (2000, 1200), (0, 0, 0, 0))
    x0, y0, x1, y1 = big.getbbox()
    k = min(W * fill[0] / (x1 - x0), H * fill[1] / (y1 - y0))
    L = max(8, int(40 * k))
    sc = build_scene(L)
    big = sc.render((5000, 4000), (2500, 1500), (0, 0, 0, 0))
    x0, y0, x1, y1 = big.getbbox()
    crop = big.crop((x0, y0, x1, y1))
    canvas = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    canvas.alpha_composite(crop, ((W - crop.width) // 2, (H - crop.height) // 2))
    return finish(canvas, bgimg)


def finish(scene_img, bgimg, shadow=True):
    out = bgimg.copy()
    if shadow:
        sh = Image.new("RGBA", scene_img.size, (0, 0, 0, 0))
        m = np.array(scene_img)[..., 3]
        s = np.zeros((*m.shape, 4), np.uint8)
        s[..., 3] = (m > 0) * 70
        sh = Image.fromarray(s).filter(ImageFilter.GaussianBlur(18))
        out.alpha_composite(sh, (14, 22))
    out.alpha_composite(scene_img)
    return out.convert("RGB")


# ------------------------------------------------------------------ 1 meadow
def meadow_scene(L):
    r = np.random.default_rng(3)
    sc = Scene(L)
    gt, gs, dirt, stone = tex("grass_top", GRASS), tex("grass_side_carried"), tex("dirt"), tex("stone")
    sand = tex("sand")
    water = water_tex()
    n = 14
    hgt = np.zeros((n, n), int)
    for x in range(n):
        for z in range(n):
            hgt[x, z] = 2 + int(1.3 * math.sin(x / 2.6) + 1.1 * math.cos(z / 3.1) > 0.9) + int((x - 3) ** 2 + (z - 3) ** 2 < 7)
    pond = lambda x, z: (x - 9) ** 2 + (z - 9) ** 2 < 6
    for x in range(n):
        for z in range(n):
            h = hgt[x, z]
            if pond(x, z):
                for y in range(1):
                    sc.add(x, y, z, stone)
                sc.add(x, 1, z, sand)
                sc.add(x, 2, z, water)
                continue
            for y in range(h):
                sc.add(x, y, z, stone if y == 0 else dirt)
            near = any(pond(x + dx, z + dz) for dx in (-1, 0, 1) for dz in (-1, 0, 1))
            sc.add(x, h, z, sand if near else gt, gs if not near else sand, gs if not near else sand)
    flowers = ["flower_rose", "flower_dandelion", "flower_tulip_pink", "flower_cornflower", "flower_oxeye_daisy",
               "flower_allium", "flower_blue_orchid"]

    def tree(tx, tz, log, logtop, leaves, tint, tall=4):
        base = hgt[tx, tz] + 1
        for y in range(tall):
            sc.add(tx, base + y, tz, logtop, log, log)
        lv = tex(leaves, tint)
        top = base + tall - 2
        for dx in (-2, -1, 0, 1, 2):
            for dz in (-2, -1, 0, 1, 2):
                for dy in (0, 1, 2):
                    rad = abs(dx) + abs(dz)
                    if dy == 2 and rad > 1:
                        continue
                    if dy < 2 and rad > 3:
                        continue
                    if dx == 0 and dz == 0 and dy < 2:
                        continue
                    sc.add(tx + dx, top + dy, tz + dz, lv)
    used = set()
    for (tx, tz, kind) in ((3, 3, "oak"), (10, 3, "birch"), (4, 10, "cherry")):
        if kind == "oak":
            tree(tx, tz, tex("log_oak"), tex("log_oak_top"), "leaves_oak", FOLIAGE, 4)
        elif kind == "birch":
            tree(tx, tz, tex("log_birch"), tex("log_birch_top"), "leaves_birch", BIRCH, 5)
        else:
            tree(tx, tz, tex("cherry_log_side"), tex("cherry_log_top"), "cherry_leaves", None, 4)
        for dx in (-2, -1, 0, 1, 2):
            for dz in (-2, -1, 0, 1, 2):
                used.add((tx + dx, tz + dz))
    for x in range(n):
        for z in range(n):
            if (x, z) in used or pond(x, z) or any(pond(x + dx, z + dz) for dx in (-1, 0, 1) for dz in (-1, 0, 1)):
                continue
            v = r.random()
            if v < 0.22:
                sc.plant(x, hgt[x, z] + 1, z, tex("tallgrass", GRASS))
            elif v < 0.33:
                sc.plant(x, hgt[x, z] + 1, z, tex(flowers[int(r.integers(len(flowers)))]))
            elif v < 0.37:
                sc.plant(x, hgt[x, z] + 1, z, tex("double_plant_grass_bottom", GRASS), tex("double_plant_grass_top", GRASS))
    return sc


def meadow():
    return fit(meadow_scene, sky())


# ------------------------------------------------------------------ 2 garden
def garden_scene(L):
    r = np.random.default_rng(7)
    sc = Scene(L)
    gt, gs, dirt = tex("grass_top", GRASS), tex("grass_side_carried"), tex("dirt")
    farm = tex("farmland_wet") if os.path.exists(os.path.join(B, "farmland_wet.png")) else dirt
    n = 10
    for x in range(n):
        for z in range(n):
            sc.add(x, 0, z, dirt)
            if 6 <= x <= 7 and z >= 1:
                sc.add(x, 1, z, farm, dirt, dirt)
            else:
                sc.add(x, 1, z, gt, gs, gs)
    beds = {0: ["flower_rose", "flower_tulip_red", "flower_tulip_orange", "flower_tulip_pink", "flower_tulip_white"],
            1: ["flower_dandelion", "flower_oxeye_daisy", "flower_houstonia", "flower_lily_of_the_valley"],
            2: ["flower_cornflower", "flower_allium", "flower_blue_orchid", "flower_rose_blue"]}
    for x in range(0, 5):
        for z in range(1, 9):
            row = beds[x % 3]
            if r.random() < 0.85:
                sc.plant(x, 2, z, tex(row[int(r.integers(len(row)))]))
    tall = [("double_plant_syringa_bottom", "double_plant_syringa_top"), ("double_plant_rose_bottom", "double_plant_rose_top"),
            ("double_plant_paeonia_bottom", "double_plant_paeonia_top"), ("double_plant_sunflower_bottom", "double_plant_sunflower_front")]
    for k, z in enumerate(range(1, 9, 2)):
        b, t = tall[k % 4]
        sc.plant(5, 2, z, tex(b), tex(t))
    for z in range(1, n):
        crop = ["wheat_stage_7", "carrots_stage_3", "potatoes_stage_3", "beetroots_stage_3"][z % 4]
        sc.plant(6, 2, z, tex(crop))
        sc.plant(7, 2, z, tex(["wheat_stage_5", "carrots_stage_2", "potatoes_stage_2", "beetroots_stage_2"][z % 4]))
    sc.add(8, 2, 2, tex("pumpkin_top"), tex("pumpkin_side"), tex("pumpkin_side"))
    sc.add(9, 2, 4, tex("melon_top"), tex("melon_side"), tex("melon_side"))
    sc.add(8, 2, 6, tex("hay_block_top"), tex("hay_block_side"), tex("hay_block_side"))
    sc.add(9, 2, 7, tex("hay_block_top"), tex("hay_block_side"), tex("hay_block_side"))
    sc.plant(9, 2, 1, tex("sweet_berry_bush_stage3"))
    sc.plant(8, 2, 8, tex("fern", GRASS))
    return sc


def garden():
    return fit(garden_scene, sky((140, 196, 250), (226, 240, 255)))


# ------------------------------------------------------------------ 3 underground
def underground_scene(L):
    """A stepped cliff cut open: every step shows the layers - grass and dirt, stone
    with granite/diorite/andesite/tuff bands and ores, then deepslate with its ores."""
    r = np.random.default_rng(11)
    sc = Scene(L)
    stone, deep, dtop = tex("stone"), tex("deepslate/deepslate"), tex("deepslate/deepslate_top")
    layers = ["stone_granite", "stone_diorite", "stone_andesite", "tuff"]
    ores = ["coal_ore", "iron_ore", "copper_ore", "gold_ore", "redstone_ore", "lapis_ore", "diamond_ore", "emerald_ore"]
    dores = ["deepslate/deepslate_" + o for o in ores]
    gt, gs, dirt = tex("grass_top", GRASS), tex("grass_side_carried"), tex("dirt")
    n = 12
    for x in range(n):
        for z in range(n):
            top = max(3, 11 - 2 * ((x + z) // 4))                # terraces stepping down to the front
            for y in range(top + 1):
                face = y >= top - 1 or x == n - 1 or z == n - 1
                if y <= 4:
                    t = tex(dores[int(r.integers(len(dores)))]) if face and r.random() < 0.2 else deep
                    tp = dtop
                elif y <= 8:
                    if face and r.random() < 0.18:
                        t = tex(ores[int(r.integers(len(ores)))])
                    elif y == 6 and r.random() < 0.6:
                        t = tex(layers[(x // 2 + z // 2) % len(layers)])
                    else:
                        t = stone
                    tp = t
                elif y < 11:
                    t = tp = dirt
                else:
                    t, tp = gs, gt
                if y == top:
                    if top == 3 and 8 <= x <= 10 and 8 <= z <= 10 and (x, z) != (8, 8):
                        sc.add(x, y, z, lava_tex(), deep, deep)        # a lava pool down in the deepslate
                    else:
                        sc.add(x, y, z, tp, t, t)
                else:
                    sc.add(x, y, z, t)
    return sc


def underground():
    return fit(underground_scene, sky((40, 46, 66), (86, 96, 124)))


# ------------------------------------------------------------------ 4 house
def house_scene(L):
    r = np.random.default_rng(5)
    sc = Scene(L)
    gt, gs, dirt = tex("grass_top", GRASS), tex("grass_side_carried"), tex("dirt")
    cob, planks, sbr = tex("cobblestone"), tex("planks_oak"), tex("stonebrick")
    log, logtop, glass = tex("log_oak"), tex("log_oak_top"), tex("glass")
    spruce = tex("planks_spruce")
    n = 13
    for x in range(n):
        for z in range(n):
            sc.add(x, 0, z, dirt)
            path = (x == 6 and z >= 9)
            sc.add(x, 1, z, tex("grass_path_top") if path else gt, gs, gs)
    x0, x1, z0, z1 = 3, 9, 3, 8
    for x in range(x0, x1 + 1):
        for z in range(z0, z1 + 1):
            sc.add(x, 2, z, cob)
            wall = x in (x0, x1) or z in (z0, z1)
            if not wall:
                continue
            corner = x in (x0, x1) and z in (z0, z1)
            for y in (3, 4, 5):
                if corner:
                    sc.add(x, y, z, logtop, log, log)
                elif y == 4 and ((z == z1 and x in (4, 5, 7, 8)) or (x == x1 and z in (5, 6))):
                    sc.add(x, y, z, glass)
                elif z == z1 and x == 6 and y in (3, 4):
                    continue
                else:
                    sc.add(x, y, z, planks)
    for k in range(4):                                         # stepped roof
        for x in range(x0 - 1 + k, x1 + 2 - k):
            for z in range(z0 - 1 + k, z1 + 2 - k):
                if k < 3 and not (x in (x0 - 1 + k, x1 + 1 - k) or z in (z0 - 1 + k, z1 + 1 - k)):
                    continue
                sc.add(x, 6 + k, z, spruce)
    sc.add(6, 3, z1, tex("door_spruce_lower") if os.path.exists(os.path.join(B, "door_spruce_lower.png")) else spruce)
    for x in range(1, 12):
        if r.random() < 0.6 and not (x == 6):
            sc.plant(x, 2, 11, tex(["flower_rose", "flower_dandelion", "flower_tulip_pink", "flower_cornflower"][x % 4]))
    sc.add(11, 2, 4, tex("crafting_table_top"), tex("crafting_table_side"), tex("crafting_table_front"))
    sc.add(11, 2, 6, tex("furnace_top"), tex("furnace_side"), tex("furnace_front_on"))
    sc.add(11, 2, 8, tex("barrel_top") if os.path.exists(os.path.join(B, "barrel_top.png")) else planks,
           tex("barrel_side") if os.path.exists(os.path.join(B, "barrel_side.png")) else planks,
           tex("barrel_side") if os.path.exists(os.path.join(B, "barrel_side.png")) else planks)
    sc.add(1, 2, 4, tex("bookshelf"), tex("bookshelf"), tex("bookshelf"))
    for z in range(2, 10, 2):
        sc.add(1, 2, z + 1, sbr)
    return sc


def house():
    return fit(house_scene, sky((255, 196, 150), (255, 236, 212)))


# ------------------------------------------------------------------ 5 nether
def nether_scene(L):
    r = np.random.default_rng(9)
    sc = Scene(L)
    rack = tex("netherrack")
    cn_top, cn_side = tex("crimson_nylium_top") if os.path.exists(os.path.join(B, "crimson_nylium_top.png")) else rack, tex("crimson_nylium_side")
    wn_top, wn_side = tex("warped_nylium_top") if os.path.exists(os.path.join(B, "warped_nylium_top.png")) else rack, tex("warped_nylium_side")
    soul, basalt, bst = tex("soul_sand"), tex("basalt_side"), tex("blackstone")
    n = 14
    hgt = np.full((n, n), 2)
    for x in range(n):
        for z in range(n):
            hgt[x, z] = 2 + int(math.sin(x / 2.0) + math.cos(z / 2.6) > 1.0)
    for x in range(n):
        for z in range(n):
            h = hgt[x, z]
            lava = (x - 10) ** 2 + (z - 10) ** 2 < 5
            for y in range(h):
                sc.add(x, y, z, rack)
            if lava:
                sc.add(x, h - 1, z, tex("lava_still"))
                continue
            if x + z < 12:
                sc.add(x, h, z, cn_top, cn_side, cn_side)
            elif x > 9 and z < 6:
                sc.add(x, h, z, soul)
            else:
                sc.add(x, h, z, wn_top, wn_side, wn_side)

    def fungus(tx, tz, kind):
        st = tex(f"huge_fungus/{'crimson_log_side' if kind == 'crimson' else 'warped_stem_side'}")
        stt = tex(f"huge_fungus/{'crimson_log_top' if kind == 'crimson' else 'warped_stem_top'}")
        wart = tex("nether_wart_block" if kind == "crimson" else "warped_wart_block")
        base = hgt[tx, tz] + 1
        for y in range(5):
            sc.add(tx, base + y, tz, stt, st, st)
        for dx in (-2, -1, 0, 1, 2):
            for dz in (-2, -1, 0, 1, 2):
                if abs(dx) + abs(dz) > 3:
                    continue
                sc.add(tx + dx, base + 5, tz + dz, tex("shroomlight") if (dx, dz) in ((1, 1), (-2, 0)) else wart)
        for dx in (-1, 0, 1):
            for dz in (-1, 0, 1):
                sc.add(tx + dx, base + 6, tz + dz, wart)
    fungus(3, 4, "crimson")
    fungus(10, 7, "warped")
    for (x, z) in ((7, 2), (8, 3)):
        for y in range(4):
            sc.add(x, hgt[x, z] + 1 + y, z, tex("basalt_top"), basalt, basalt)
    sc.add(1, hgt[1, 11] + 1, 11, tex("glowstone"))
    sc.add(2, hgt[2, 12] + 1, 12, bst)
    for x in range(n):
        for z in range(n):
            if r.random() < 0.12 and (x, z) not in ((3, 4), (10, 7)) and not ((x - 10) ** 2 + (z - 10) ** 2 < 5):
                p = "crimson_roots" if x + z < 12 else "warped_roots"
                if os.path.exists(os.path.join(B, p + ".png")):
                    sc.plant(x, hgt[x, z] + 1, z, tex(p))
    return sc


def nether():
    return fit(nether_scene, sky((70, 14, 18), (150, 50, 36)))


# ------------------------------------------------------------------ trees: every kind
TREES = [
    ("oak", "log_oak", "log_oak_top", "leaves_oak", FOLIAGE, "round"),
    ("birch", "log_birch", "log_birch_top", "leaves_birch", BIRCH, "round"),
    ("spruce", "log_spruce", "log_spruce_top", "leaves_spruce", SPRUCE, "cone"),
    ("jungle", "log_jungle", "log_jungle_top", "leaves_jungle", (48, 181, 24), "tall"),
    ("acacia", "log_acacia", "log_acacia_top", "leaves_acacia", (174, 164, 42), "flat"),
    ("dark_oak", "log_big_oak", "log_big_oak_top", "leaves_big_oak", FOLIAGE, "wide"),
    ("cherry", "cherry_log_side", "cherry_log_top", "cherry_leaves", None, "round"),
    ("mangrove", "mangrove_log_side", "mangrove_log_top", "mangrove_leaves", (141, 177, 39), "round"),
    ("pale_oak", "pale_oak_log_side", "pale_oak_log_top", "pale_oak_leaves", None, "wide"),
]


def grow(sc, tx, base, tz, log, logtop, lv, shape):
    tall = {"round": 4, "cone": 6, "tall": 7, "flat": 4, "wide": 4}[shape]
    for y in range(tall):
        sc.add(tx, base + y, tz, logtop, log, log)
        if shape == "wide":
            for (dx, dz) in ((1, 0), (0, 1), (1, 1)):
                sc.add(tx + dx, base + y, tz + dz, logtop, log, log)
    top = base + tall
    if shape == "cone":
        for k, rad in enumerate((2, 2, 1, 1, 0)):
            for dx in range(-rad, rad + 1):
                for dz in range(-rad, rad + 1):
                    if abs(dx) + abs(dz) <= rad + (1 if rad == 2 else 0) and not (dx == 0 and dz == 0 and k < 4):
                        sc.add(tx + dx, top - 3 + k, tz + dz, lv)
        sc.add(tx, top + 2, tz, lv)
        return
    if shape == "flat":
        for dx in range(-2, 3):
            for dz in range(-2, 3):
                if abs(dx) + abs(dz) <= 3:
                    sc.add(tx + dx, top, tz + dz, lv)
        for dx in range(-1, 2):
            for dz in range(-1, 2):
                sc.add(tx + dx, top + 1, tz + dz, lv)
        return
    ext = 1 if shape == "wide" else 0
    for dx in range(-2, 3 + ext):
        for dz in range(-2, 3 + ext):
            for dy in (-1, 0, 1):
                rad = abs(dx - ext / 2) + abs(dz - ext / 2)
                if dy == 1 and rad > 1.5 + ext:
                    continue
                if rad > 3.2 + ext:
                    continue
                if 0 <= dx <= ext and 0 <= dz <= ext and dy < 1:
                    continue
                sc.add(tx + dx, top + dy, tz + dz, lv)


def forest_scene(L):
    r = np.random.default_rng(21)
    sc = Scene(L)
    gt, gs, dirt = tex("grass_top", GRASS), tex("grass_side_carried"), tex("dirt")
    n = 18
    for x in range(n):
        for z in range(n):
            sc.add(x, 0, z, dirt)
            sc.add(x, 1, z, gt, gs, gs)
    spots = [(2 + (k % 3) * 6, 2 + (k // 3) * 6) for k in range(9)]
    for (tx, tz), (_, log, logtop, leaves, tint, shape) in zip(spots, TREES):
        grow(sc, tx, 2, tz, tex(log), tex(logtop), tex(leaves, tint), shape)
    for x in range(n):
        for z in range(n):
            if all(abs(x - tx) > 2 or abs(z - tz) > 2 for (tx, tz) in spots) and r.random() < 0.25:
                sc.plant(x, 2, z, tex("tallgrass", GRASS) if r.random() < 0.7 else tex("flower_dandelion"))
    return sc


def forest():
    return fit(forest_scene, sky((126, 186, 250), (214, 236, 255)))


# ------------------------------------------------------------------ winter
def winter_scene(L):
    r = np.random.default_rng(31)
    sc = Scene(L)
    snow, gsn, dirt, stone = tex("snow"), tex("grass_side_snowed"), tex("dirt"), tex("stone")
    ice, packed, blue = tex("ice"), tex("ice_packed"), tex("blue_ice")
    n = 14
    hgt = np.zeros((n, n), int)
    for x in range(n):
        for z in range(n):
            hgt[x, z] = 2 + int((x - 2) ** 2 + (z - 2) ** 2 < 12) + int((x - 2) ** 2 + (z - 2) ** 2 < 4)
    lake = lambda x, z: (x - 9) ** 2 + (z - 9) ** 2 < 10
    for x in range(n):
        for z in range(n):
            h = hgt[x, z]
            if lake(x, z):
                sc.add(x, 0, z, stone)
                sc.add(x, 1, z, dirt)
                sc.add(x, 2, z, blue if (x + z) % 5 == 0 else (packed if (x * z) % 3 == 0 else ice))
                continue
            for y in range(h):
                sc.add(x, y, z, stone if y == 0 else dirt)
            sc.add(x, h, z, snow, gsn, gsn)
    for (tx, tz) in ((3, 9), (6, 3), (11, 3)):
        grow(sc, tx, hgt[tx, tz] + 1, tz, tex("log_spruce"), tex("log_spruce_top"), tex("leaves_spruce", SPRUCE), "cone")
    sc.add(1, hgt[1, 1] + 1, 1, tex("powder_snow"))
    return sc


def winter():
    return fit(winter_scene, sky((170, 200, 230), (236, 244, 252)))


# ------------------------------------------------------------------ desert and badlands
def desert_scene(L):
    r = np.random.default_rng(41)
    sc = Scene(L)
    sand, ss_top, ss = tex("sand"), tex("sandstone_top"), tex("sandstone_normal")
    rsand = tex("red_sand")
    bands = ["hardened_clay_stained_orange", "hardened_clay", "hardened_clay_stained_yellow",
             "hardened_clay_stained_white", "hardened_clay_stained_brown", "hardened_clay_stained_red"]
    n = 16
    for x in range(n):
        for z in range(n):
            if x >= 9 and z <= 7:                                # badlands mesa at the back
                top = 7 + (1 if x > 11 else 0)
                for y in range(top):
                    sc.add(x, y, z, tex(bands[y % len(bands)]))
                sc.add(x, top, z, rsand)
                continue
            oasis = (x - 4) ** 2 + (z - 11) ** 2 < 7
            for y in range(2):
                sc.add(x, y, z, ss if y == 1 else ss_top)
            sc.add(x, 2, z, water_tex() if oasis else sand, ss, ss)
    for (cx, cz, h) in ((7, 4, 3), (2, 6, 2), (12, 12, 3)):
        for y in range(h):
            sc.add(cx, 3 + y, cz, tex("cactus_top"), tex("cactus_side"), tex("cactus_side"))
    for x in range(n):
        for z in range(n):
            if not (x >= 9 and z <= 7) and r.random() < 0.06 and (x - 4) ** 2 + (z - 11) ** 2 >= 7:
                sc.plant(x, 3, z, tex("deadbush"))
    for (x, z) in ((3, 9), (6, 12)):
        grow(sc, x, 3, z, tex("log_jungle"), tex("log_jungle_top"), tex("leaves_jungle", (48, 181, 24)), "round")
    return sc


def desert():
    return fit(desert_scene, sky((120, 176, 240), (250, 232, 196)))


def main():
    os.makedirs(OUT, exist_ok=True)
    for f in os.listdir(OUT):
        if f.endswith(".png"):
            os.remove(os.path.join(OUT, f))
    for k, (name, fn) in enumerate((("meadow", meadow), ("forest", forest), ("garden", garden), ("winter", winter),
                                     ("desert", desert), ("underground", underground), ("house", house),
                                     ("nether", nether)), 1):
        fn().save(os.path.join(OUT, f"{k}_{name}.png"))
        print("wrote", name)


if __name__ == "__main__":
    main()
