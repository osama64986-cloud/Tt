"""Item fixes from the audit.

- leather chestplate: grey, so the game's dye colours it properly
- iron armour: toned down from near-white to the game's iron grey
- spawn eggs: every egg in its creature's two colours (base and spots), read
  from the game's own egg, so each creature's egg can be told apart again
- enchanted book: a brown leather book with a red bookmark ribbon
- filled map: a full sheet of parchment with sea and land
- nether sprouts: taller sprouts
- empty armour slots: solid outlines instead of dotted ones"""
import os

import numpy as np
from PIL import Image

from .core import N, Tex, make_ramp, shift

VAN = "/home/user/mojang/bedrock-samples/resource_pack/textures/items/"
yy, xx = np.mgrid[0:N, 0:N]


def vimg(name):
    for ext in (".png", ".tga"):
        if os.path.exists(VAN + name + ext):
            return np.array(Image.open(VAN + name + ext).convert("RGBA")).astype(float)
    return None


def item(rgb, alpha):
    rgb = np.clip(np.asarray(rgb, float), 0, 255).astype(np.uint8)
    return Tex(rgb, np.where(alpha > 0, 0.6, 0.0), alpha=np.asarray(alpha, np.uint8), rough=180, bump=0.6)


def two_colours(name):
    """The two main colours of the game's egg for this creature (simple k-means)."""
    v = vimg(name)
    if v is None:
        return None
    px = v[..., :3][v[..., 3] > 0]
    lum = px @ [0.3, 0.59, 0.11]
    px = px[(lum > 25)]                                       # drop the dark outline
    if len(px) < 8:
        return None
    rng = np.random.default_rng(1)
    c = px[rng.choice(len(px), 3, replace=False)]
    for _ in range(12):
        d = ((px[:, None, :] - c[None]) ** 2).sum(-1)
        lab = d.argmin(1)
        for k in range(3):
            if (lab == k).any():
                c[k] = px[lab == k].mean(0)
    counts = np.bincount(lab, minlength=3)
    order = np.argsort(-counts)
    a, b = c[order[0]], c[order[1]]
    if np.abs(a - b).max() < 30 and counts[order[2]] > 0:    # second cluster too close: take the third
        b = c[order[2]]
    return tuple(int(x) for x in a), tuple(int(x) for x in b)


SPOTS = [((6, 5), (7, 5), (9, 7), (10, 7), (5, 9), (6, 9), (8, 11), (9, 11), (11, 10)),
         ((5, 6), (8, 5), (9, 5), (7, 8), (10, 9), (11, 9), (6, 11), (7, 11)),
         ((6, 4), (9, 6), (10, 6), (5, 8), (6, 8), (8, 9), (7, 12), (10, 11))]


# The classic two-colour scheme of each creature's egg (base, spots).  Creatures
# not listed fall back to the two main colours of the game's own egg.
EGG = {
    "bat": ("4c3e30", "0f0f0f"), "bee": ("edc343", "43241b"), "blaze": ("f6b201", "fff87e"),
    "cat": ("efc88e", "957256"), "cave_spider": ("0c424e", "a80e0e"), "chicken": ("e8e8e8", "ff2020"),
    "cod": ("c1a76a", "e5c48b"), "cow": ("443626", "c8c8c8"), "creeper": ("0da70b", "101010"),
    "dolphin": ("223b4d", "f9f9f9"), "donkey": ("534539", "867566"), "drowned": ("8ff1d7", "799c65"),
    "elder_guardian": ("ceccba", "747693"), "enderman": ("161616", "c040ff"), "endermite": ("161616", "6e6e6e"),
    "evoker": ("959b9b", "1e1c1a"), "fox": ("e07a30", "f2f2f2"), "ghast": ("f9f9f9", "bcbcbc"),
    "glow_squid": ("095656", "85f1bc"), "goat": ("a5947c", "55493e"), "guardian": ("5a8272", "f17d30"),
    "hoglin": ("c66e55", "5f6464"), "horse": ("c09e7d", "eee500"), "husk": ("797061", "e6cc94"),
    "llama": ("c09e7d", "995f40"), "magma_cube": ("340000", "fcfc00"), "mooshroom": ("a00f10", "d0d0d0"),
    "mule": ("1b0200", "51331d"), "ocelot": ("efde7d", "564434"), "panda": ("e7e7e7", "1b1b22"),
    "parrot": ("0da70b", "ff0000"), "phantom": ("43518a", "88ff00"), "pig": ("f0a5a2", "db635f"),
    "piglin": ("995f40", "f9f3a4"), "piglin_brute": ("592a10", "f9f3a4"), "pillager": ("532f36", "959b9b"),
    "polar_bear": ("f2f2f2", "959590"), "pufferfish": ("f6b201", "37c3f2"), "rabbit": ("995f40", "734831"),
    "ravager": ("757470", "5b5049"), "salmon": ("a00f10", "0e8474"), "sheep": ("e7e7e7", "ffb5b5"),
    "shulker": ("946794", "4d3852"), "silverfish": ("6e6e6e", "303030"), "skeleton": ("c1c1c1", "494949"),
    "skeleton_horse": ("68684f", "e5e5d8"), "slime": ("51a03e", "7ebf6e"), "spider": ("342d27", "a80e0e"),
    "squid": ("223b4d", "708899"), "stray": ("617677", "dde4e6"), "strider": ("9c3436", "4d494d"),
    "tropicalfish": ("ef6915", "fff9ef"), "turtle": ("e7e7e7", "00afaf"), "vex": ("7a90a4", "e8edf1"),
    "villager": ("563c33", "bd8b72"), "vindicator": ("959b9b", "275e61"), "wandering_trader": ("456296", "eaa430"),
    "witch": ("340000", "51a03e"), "wither_skeleton": ("141414", "474d4d"), "wolf": ("d7d3d3", "ceaf96"),
    "zoglin": ("c66e55", "e6e6e6"), "zombie": ("00afaf", "799c65"), "zombie_horse": ("315234", "97c284"),
    "zombie_villager": ("563c33", "799c65"), "zombie_pigman": ("ea9393", "4c7129"), "zombified_piglin": ("ea9393", "4c7129"),
    "axolotl": ("fbc1e3", "a62d74"), "frog": ("d07444", "ffc77c"), "tadpole": ("6d533d", "160a00"),
    "allay": ("00daff", "00adff"), "warden": ("0f4649", "39d6e0"), "camel": ("fcc369", "cb9337"),
    "sniffer": ("871e09", "1fa67d"), "armadillo": ("ad716d", "824848"), "breeze": ("af94df", "9166df"),
    "iron_golem": ("dbcdc2", "74a332"), "trader_llama": ("eaa430", "456296"), "snow_golem": ("eef6f6", "f39a2e"),
    "strider_jockey": ("9c3436", "4d494d"), "mooshroom_brown": ("8a5a36", "d0d0d0"),
}


def hexc(h):
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def egg(name, shape_alpha):
    mob = name.split("spawn_egg_")[-1]
    cols = (hexc(EGG[mob][0]), hexc(EGG[mob][1])) if mob in EGG else two_colours(name)
    if cols is None:
        return None
    base, spot = cols
    ramp = make_ramp(base, 5, 0.36, sat=1.0, warm=0.0)
    sp = make_ramp(spot, 3, 0.3, sat=1.0, warm=0.0)
    a = shape_alpha > 0
    inner = a & np.roll(a, 1, 0) & np.roll(a, -1, 0) & np.roll(a, 1, 1) & np.roll(a, -1, 1)
    rgb = np.zeros((N, N, 3), float)
    ys, xs = np.nonzero(a)
    cy, cx = ys.mean(), xs.mean()
    shade = ((yy - cy) + (xx - cx)) / 10.0                    # light from the upper left
    k = np.clip((2.4 - shade * 2).astype(int), 0, 4)
    rgb[:] = np.array(ramp, float)[k]
    rgb[a & ~inner] = np.array(ramp[0], float) * 0.7           # outline
    for (x, y) in SPOTS[sum(map(ord, name)) % 3]:
        if inner[y, x]:
            rgb[y, x] = sp[1]
            for (ox, oy, c) in ((1, 0, sp[1]), (0, 1, sp[0])):    # spots two pixels wide
                if inner[min(15, y + oy), min(15, x + ox)]:
                    rgb[y + oy, x + ox] = c
    hy, hx = int(cy - 3), int(cx - 2)
    if inner[hy, hx]:
        rgb[hy, hx] = np.minimum(np.array(ramp[4], float) + 25, 255)   # a glint
    return item(rgb, np.where(a, 255, 0))


def enchanted_book():
    leather = [(70, 38, 20), (104, 60, 32), (140, 86, 48), (170, 112, 66)]
    page = [(200, 190, 160), (232, 224, 196)]
    ribbon = [(150, 24, 30), (204, 40, 44)]
    gold = (240, 200, 80)
    rgb, a = np.zeros((N, N, 3)), np.zeros((N, N))
    for y in range(3, 14):                                    # cover, leaning a little
        x0 = 3 + (13 - y) // 5
        for x in range(x0, x0 + 9):
            rgb[y, x] = leather[2] if x > x0 else leather[1]
            a[y, x] = 255
        rgb[y, x0 + 9] = page[1] if y % 2 else page[0]        # page edges
        a[y, x0 + 9] = 255
    for x in range(4, 14):
        rgb[14, x] = page[0]
        a[14, x] = 255
    for y in range(3, 14):
        rgb[y, 3 + (13 - y) // 5] = leather[0]                # spine
    rgb[3, 4:13] = leather[3]
    for (x, y) in ((8, 6), (7, 7), (8, 7), (9, 7), (8, 8)):      # a small gold sign on the cover
        rgb[y, x] = gold
    for y in range(1, 6):                                     # the red ribbon hanging from the top
        rgb[y, 11] = ribbon[1] if y < 5 else ribbon[0]
        a[y, 11] = 255
    rgb[5, 12] = ribbon[0]
    a[5, 12] = 255
    return item(rgb, a)


def filled_map():
    paper = [(170, 150, 110), (206, 188, 146), (232, 218, 180)]
    sea, sea2, land, land2 = (60, 110, 200), (80, 136, 214), (70, 150, 60), (100, 176, 80)
    rgb, a = np.zeros((N, N, 3)), np.zeros((N, N))
    for y in range(1, 15):
        for x in range(1, 15):
            if (x, y) in ((1, 1), (14, 14)):
                continue                                      # dog-eared corners
            edge = x in (1, 14) or y in (1, 14)
            rgb[y, x] = paper[0] if edge else paper[2]
            a[y, x] = 255
    for y in range(3, 13):
        for x in range(3, 13):
            d1 = np.hypot(x - 6, y - 6.5)
            d2 = np.hypot(x - 10.5, y - 10)
            if d1 < 3.0 or d2 < 2.0:
                rgb[y, x] = land2 if (d1 < 1.6 or d2 < 0.9) else land
            else:
                rgb[y, x] = sea if (x + y) % 3 else sea2
    rgb[6, 6] = (240, 240, 250)                               # you are here
    return item(rgb, a)


def nether_sprouts():
    teal = [(14, 100, 90), (20, 150, 133), (60, 200, 176)]
    rgb, a = np.zeros((N, N, 3)), np.zeros((N, N))
    for x0, h in ((3, 6), (5, 9), (8, 11), (10, 8), (12, 6)):
        for k in range(h):
            y = 15 - k
            x = x0 + (1 if k > h - 3 and x0 > 7 else 0) - (1 if k > h - 3 and x0 < 7 else 0)
            rgb[y, x] = teal[2] if k > h - 3 else (teal[1] if k > 1 else teal[0])
            a[y, x] = 255
    return item(rgb, a)


def outline(shape):
    """1-px solid outline of a filled mask, in the slot's dark grey."""
    m = shape.astype(bool)
    inner = m & np.roll(m, 1, 0) & np.roll(m, -1, 0) & np.roll(m, 1, 1) & np.roll(m, -1, 1)
    edge = m & ~inner
    rgb = np.zeros((N, N, 3))
    rgb[edge] = (36, 44, 48)
    return item(rgb, np.where(edge, 255, 0))


def slot_shapes():
    s = {}
    m = np.zeros((N, N), int)
    m[3:12, 3:13] = 1                                         # helmet: dome and cheek guards
    m[3, 3] = m[3, 12] = 0
    m[9:12, 5:11] = 0
    s["empty_armor_slot_helmet"] = m
    m = np.zeros((N, N), int)
    m[2:14, 4:12] = 1                                         # chestplate: body and shoulders
    m[2:6, 1:15] = 1
    m[2:4, 6:10] = 0
    s["empty_armor_slot_chestplate"] = m
    m = np.zeros((N, N), int)
    m[2:14, 3:13] = 1                                         # leggings
    m[6:14, 7:9] = 0
    s["empty_armor_slot_leggings"] = m
    m = np.zeros((N, N), int)
    m[6:13, 2:7] = 1                                          # boots
    m[6:13, 9:14] = 1
    m[10:13, 0:7] = 1
    m[10:13, 9:16] = 1
    s["empty_armor_slot_boots"] = m
    m = np.zeros((N, N), int)
    for y in range(1, 15):                                    # shield
        half = 6 if y < 9 else max(1, 6 - (y - 8))
        m[y, 8 - half:8 + half] = 1
    s["empty_armor_slot_shield"] = m
    return s


def build(out):
    if "leather_chestplate" in out:
        t = out["leather_chestplate"]
        lum = t.rgb.astype(float) @ [0.3, 0.59, 0.11]
        m = t.alpha > 0
        lum = lum / max(1, lum[m].mean()) * 140                  # grey around the game's level
        t.rgb = np.repeat(np.clip(lum, 0, 255)[..., None], 3, -1).astype(np.uint8)
    for part in ("helmet", "chestplate", "leggings", "boots"):
        nm = "iron_" + part
        v = vimg(nm)
        if nm in out and v is not None:
            t = out[nm]
            m = t.alpha > 0
            o = t.rgb.astype(float)
            target = v[..., :3][v[..., 3] > 0].mean(0)
            o[m] = o[m] * (target.mean() * 1.12 / max(1, o[m].mean()))
            t.rgb = np.clip(o, 0, 255).astype(np.uint8)
    for nm in list(out):
        if nm.startswith("spawn_eggs/"):
            e = egg(nm, out[nm].alpha)
            if e is not None:
                out[nm] = e
    if "book_enchanted" in out:
        out["book_enchanted"] = enchanted_book()
    if "map_filled" in out:
        out["map_filled"] = filled_map()
    if "nether_sprouts" in out:
        out["nether_sprouts"] = nether_sprouts()
    for nm, m in slot_shapes().items():
        if nm in out:
            out[nm] = outline(m)
