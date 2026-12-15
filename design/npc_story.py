"""Design sketches for the Osama story cast (original characters). Preview only, not part of any pack."""
import math
import models as M
import sculpt as SC
from models import SIDES, _put, dark, light, mix, head_paint, layered, lines, shell
from models import region, skin_swap
from models import mark, eye_iris

FORMS, BUILDERS = {}, {}


def char(name, forms):
    def deco(fn):
        FORMS[name] = list(forms)
        BUILDERS[name] = fn
        return fn
    return deco


def build(ch, form):
    m = M.Model()
    m.bones = [dict(b) for b in M.BONES[:8]]
    BUILDERS[ch](m, form)
    return m


def fill(col, faces=SIDES):
    return region((0, 0, 1, 1), col, faces)


def legs(m, paint, x=(-0.1, -3.9)):
    m.box("rightLeg", [x[0], 0, -2], [4, 12, 4], paint)
    m.box("leftLeg", [x[1], 0, -2], [4, 12, 4], paint)


def arms(m, paint):
    m.box("rightArm", [4, 12, -2], [4, 12, 4], paint)
    m.box("leftArm", [-8, 12, -2], [4, 12, 4], paint)


def shard(m, bone, c, d, L, W, col, edge):
    """A floating crystal shard: two tapered blades back to back, a thin bright core."""
    SC.blade(m, bone, c, d, L, W, W * 0.6, SC.swatch(col))
    SC.blade(m, bone, c, [-d[0], -d[1], -d[2]], L * 0.45, W, W * 0.6, SC.swatch(col))
    SC.blade(m, bone, [c[0], c[1], c[2] - W * 0.32], d, L * 0.8, W * 0.3, 0.2, SC.swatch(edge))


# =====================================================================================================
# 1. KASIR — the shard collector. Inspired by the "collector who steals powers" villain and the masked
#    strategist; his own idea: kintsugi in reverse — every stolen shard is sealed into him with a gold seam.
# =====================================================================================================
K_BLACK, K_COAT, K_GOLD, K_GOLD2 = (14, 13, 16), (24, 22, 26), (217, 165, 32), (150, 104, 20)
K_SKIN, K_MASK, K_HAIR = (232, 214, 198), (236, 232, 222), (52, 50, 56)


@mark("kasir_face")
def _kasir_face(F):
    gold = (240, 190, 50)
    # the porcelain half mask over his left side (viewer's right), a jagged broken edge down the middle
    for y in range(6, 30):
        edge = 16 + (1 if (y // 3) % 2 else -1) + (1 if y > 20 else 0)
        for x in range(edge, 32):
            F.put(x, y, K_MASK if (x + y) % 9 else (214, 208, 196))
        F.put(edge, y, (150, 140, 128))
    for y in range(16, 20):      # the mask's empty eye slit, gold light inside
        for x in range(20, 27):
            F.put(x, y, (20, 16, 12))
    for x in range(21, 26):
        F.put(x, 17, gold); F.put(x, 18, (180, 120, 20))
    for (x, y) in ((26, 9), (25, 10), (25, 11), (24, 12), (24, 13), (27, 21), (28, 22), (28, 23), (29, 24), (22, 24), (21, 25), (21, 26)):
        F.put(x, y, gold)        # gold-filled cracks
    if F.open:  # his bare eye: narrow, gold
        eye_iris(F, 8, [17, 18], [(250, 200, 60), (190, 130, 20)], side=-1, glint=False)


M.FACE32.update({"kasir": dict(eye="narrow", brow="sharp", mouth="smirk", brow_col=(40, 38, 44), marks=["kasir_face"])})


def kasir_coat_front(gold_seams):
    def f(face, px, w, h, base):
        if face == "north":
            for y in range(h):     # closed high coat, a gold placket down the middle, gold bars across
                _put(px, w, h, w // 2, y, K_GOLD)
                _put(px, w, h, w // 2 - 1, y, K_BLACK)
            for yy in (0.25, 0.45, 0.65):
                y = int(h * yy)
                for x in range(int(w * 0.3), int(w * 0.7)):
                    _put(px, w, h, x, y, K_GOLD2)
            for y in range(int(h * 0.82), int(h * 0.9)):   # belt
                for x in range(w):
                    _put(px, w, h, x, y, K_BLACK)
            for x in range(w // 2 - 1, w // 2 + 2):
                for y in range(int(h * 0.8), int(h * 0.92)):
                    _put(px, w, h, x, y, K_GOLD)
        if gold_seams and face in ("north", "east", "west", "south"):   # glowing kintsugi seams
            for k, (sx, sy) in enumerate(((0.2, 0.1), (0.75, 0.3), (0.35, 0.55))):
                x, y = int(w * sx), int(h * sy)
                for i in range(int(h * 0.35)):
                    _put(px, w, h, x, y + i, (255, 206, 70))
                    x += 1 if (i + k) % 3 == 0 else (-1 if (i + k) % 5 == 0 else 0)
                    x = max(0, min(w - 1, x))
    return f


def kasir_hair(m, star):
    hp = M.hair_paint(K_HAIR if not star else (236, 214, 150))
    shell(m, K_HAIR if not star else (236, 214, 150), hairline=31.0, sideburn=False, teeth=0.4)
    for x in (-3.0, -1.5, 0.0, 1.5, 3.0):   # swept straight back, long at the nape
        d = [x * 0.04, 0.55 if star else -0.15, 1]
        m.strand([x, 31.6, -3.6], d, 9.0 if not star else 8.0, 2.4, hp, bone="hair", thick=0.6, bend=(0, -0.12 if not star else 0.1, 0))
    for x in (-2.2, 2.2):
        m.strand([x, 28.0, 3.8], [x * 0.1, -1, 0.35], 6.0, 2.2, hp, bone="hair", thick=0.6)
    stripe = M.hair_paint(K_GOLD)
    m.strand([1.0, 31.8, -3.4], [0.05, -0.15 if not star else 0.55, 1], 8.6, 1.2, stripe, bone="hair", thick=0.7)


@char("kasir", ["coat", "black_star"])
def kasir(m, form):
    star = form == "black_star"
    head = skin_swap(head_paint(K_HAIR, (230, 180, 40), True, "kasir"), K_SKIN)
    coat = K_COAT
    torso = layered(coat, [kasir_coat_front(star)])
    m.box("head", [-4, 24, -4], [8, 8, 8], head)
    m.box("body", [-4, 12, -2], [8, 12, 4], torso)
    arm = layered(coat, [region((0, 0.7, 1, 0.76), K_GOLD), region((0, 0.82, 1, 1), K_BLACK)] + ([kasir_coat_front(True)] if star else []))
    arms(m, arm)
    legs(m, layered((20, 19, 22), [region((0, 0.75, 1, 1), K_BLACK), region((0, 0.75, 1, 0.79), K_GOLD2)]))
    # high stiff collar, gold lined inside
    for s_ in (1, -1):
        m.box("body", [s_ * 3.0 - 0.7, 22.5, -2.8], [1.4, 4.4, 5.4], layered(coat, [fill(K_GOLD, ("west" if s_ > 0 else "east",))]))
    m.box("body", [-3.6, 22.5, 1.8], [7.2, 4.4, 1.2], layered(coat, [fill(K_GOLD, ("north",))]))
    # long coat skirt down to the ankles, split at the back and sides, gold hem
    hem = region((0, 0.93, 1, 1), K_GOLD)
    skirt = layered(coat, [hem, kasir_coat_front(star)])
    if not star:
        m.box("body", [-4.5, 1.5, -2.5], [9.0, 10.6, 0.5], layered(coat, [hem, region((0.47, 0, 0.53, 1), K_GOLD, ("north",))]))
        for x0 in (-4.5, 0.15):
            m.box("body", [x0, 1.5, 2.0], [4.35, 10.6, 0.5], skirt)
        for s_ in (1, -1):
            m.box("body", [s_ * 4.25 - 0.25, 1.5, -2.5], [0.5, 10.6, 5.0], skirt)
    else:  # the coat torn into long strips that lift
        for i, x0 in enumerate((-4.5, -2.3, 0.0, 2.2)):
            for z, dz in ((-2.5, -0.3), (2.0, 0.3)):
                L = 9.0 - (i % 2) * 2.5
                SC.blade(m, "body", [x0 + 1.1, 12.0, z], [0, -1, dz], L, 2.2, 0.4, SC.smooth(coat, [region((0, 0.85, 1, 1), K_GOLD)]))
    # shoulder pauldrons made of fused shards
    for s_ in (1, -1):
        m.box("rightArm" if s_ > 0 else "leftArm", [4.2 if s_ > 0 else -8.6, 21.0, -2.5], [4.4, 3.2, 5.0],
              layered(K_BLACK, [region((0, 0.75, 1, 1), K_GOLD)]))
        for k in range(3):
            shard(m, "rightArm" if s_ > 0 else "leftArm", [s_ * (6.0 + k * 0.9), 24.0 + k * 0.4, -1.4 + k * 1.3],
                  [s_ * 0.35, 1, 0.1 * k], 3.2 - k * 0.5, 1.2, K_BLACK, K_GOLD)
    # the big stolen shard sealed in his chest
    shard(m, "body", [0, 19.0, -2.5], [0, 1, -0.05], 3.6, 1.8, (30, 22, 10), (255, 214, 80))
    kasir_hair(m, star)
    if star:   # a halo of stolen shards behind him, gold cracks spread over the face side
        for k in range(11):
            a = math.radians(k * 18)
            c = [math.cos(a) * 9.5, 22.0 + math.sin(a) * 9.5, 5.5]
            shard(m, "body", c, [math.cos(a), math.sin(a), 0.1], 3.0 + (k % 3), 1.3, K_BLACK, K_GOLD)
        for k, (x, y, z) in enumerate(((-9, 14, -3), (9.5, 12, -2), (-7, 6, -4), (8, 4, -3))):
            shard(m, "body", [x, y, z], [0.3 * (1 if x > 0 else -1), 1, -0.2], 2.6, 1.1, (255, 200, 60), (255, 240, 160))
    else:  # a few orbiting shards
        for (x, y, z) in ((-8.5, 19, -2.5), (8.8, 16, 1.5), (-7.8, 9, 2.5)):
            shard(m, "body", [x, y, z], [0.2, 1, 0.3], 2.4, 1.0, K_BLACK, K_GOLD)


# =====================================================================================================
# 2. GHURAB — the thief of sound. Inspired by the plague-era beak masks and the silent masked assassin;
#    his own idea: a mask with no mouth, a mantle of black feathers that drink noise.
# =====================================================================================================
G_WHITE, G_GREY, G_DARK, G_FEATH = (228, 228, 232), (150, 152, 160), (60, 62, 70), (18, 18, 22)


@mark("ghurab_mask")
def _ghurab_mask(F):
    for y in range(0, 32):
        for x in range(0, 32):
            F.put(x, y, G_WHITE if (x + 2 * y) % 13 else (214, 214, 220))
    for s_ in (0, 1):   # two long vertical slits instead of eyes
        x = 10 if s_ == 0 else 21
        for y in range(12, 23):
            F.put(x, y, (16, 16, 20)); F.put(x + 1, y, (16, 16, 20))
        F.put(x, 17, (230, 236, 255)); F.put(x + 1, 17, (180, 190, 220))
    for x in range(8, 24):   # a grey seam across the brow
        F.put(x, 10, G_GREY)


M.FACE32.update({"ghurab": dict(eye="narrow", brow="none", mouth="neutral", marks=["ghurab_mask"])})


@char("ghurab", ["base"])
def ghurab(m, form):
    head = skin_swap(head_paint(G_DARK, (200, 200, 210), False, "ghurab"), G_DARK)
    m.box("head", [-4, 24, -4], [8, 8, 8], head)
    # the beak: long, slightly hooked down, white with a grey ridge
    SC.blade(m, "head", [0, 27.0, -4.2], [0, -0.35, -1], 7.0, 3.4, 2.4, SC.swatch(G_WHITE))
    SC.blade(m, "head", [0, 28.1, -4.3], [0, -0.4, -1], 6.0, 0.8, 0.8, SC.swatch(G_GREY))
    # a deep grey hood
    m.box("head", [-4.6, 24.6, -4.4], [9.2, 8.2, 9.0], layered(G_GREY, [region((0, 0, 1, 1), G_GREY, ("north",))]), inflate=0.0)
    hood_front = lambda face, img: None
    m.cubes[-1]["paint"] = layered(G_GREY, [lambda face, px, w, h, base: _hollow(face, px, w, h)])
    SC.blade(m, "head", [0, 31.8, 3.0], [0, 0.2, 1], 4.0, 4.0, 1.0, SC.swatch(G_GREY))   # the hood's tail
    torso = layered(G_DARK, [lines((("north",), [[(0.5, 0), (0.5, 1)]]), G_GREY), region((0, 0.85, 1, 0.92), G_GREY)])
    m.box("body", [-4, 12, -2], [8, 12, 4], torso)
    arms(m, layered(G_DARK, [region((0, 0.55, 1, 1), G_GREY), lines((SIDES, [[(0, 0.6), (1, 0.7)], [(0, 0.75), (1, 0.85)]]), G_DARK)]))
    legs(m, layered(G_GREY, [lines((SIDES, [[(0, 0.2), (1, 0.3)], [(0, 0.45), (1, 0.55)], [(0, 0.7), (1, 0.8)]]), G_DARK),
                             region((0, 0.85, 1, 1), G_FEATH)]))
    # claws: thin grey talons on each hand
    for s_, bone in ((1, "rightArm"), (-1, "leftArm")):
        for k in range(3):
            SC.blade(m, bone, [s_ * 6.0 + (k - 1) * 1.1, 12.2, -1.6], [0, -1, -0.25], 2.6, 0.6, 0.5, SC.swatch((40, 40, 46)))
    # the mantle of feathers: rows of black feathers fanning down over shoulders and back, grey tips
    for row, (y, L) in enumerate(((24.0, 9.0), (21.5, 10.5), (19.0, 11.5))):
        n = 9
        for k in range(n):
            a = math.radians(-110 + k * (220 / (n - 1)))
            r = 4.6 + row * 0.35
            base = [math.sin(a) * r, y, math.cos(a) * 2.8 + 0.4]
            d = [math.sin(a) * 0.35, -1, math.cos(a) * 0.25 + 0.05]
            if base[2] < -1.6 and abs(base[0]) < 2.5:
                continue   # leave the chest open
            SC.blade(m, "body", base, d, L - abs(k - 4) * 0.4, 2.0, 0.4, SC.swatch(G_FEATH if (k + row) % 3 else (34, 34, 40)),
                     width_dir=[math.cos(a), 0, -math.sin(a)])
    # feathered pauldrons: layered black feathers over each shoulder, falling down the upper arm
    for s_, bone in ((1, "rightArm"), (-1, "leftArm")):
        for row in range(2):
            for k in range(4):
                base = [s_ * (6.0 + row * 1.6), 24.6 - row * 1.6, -2.2 + k * 1.45]
                SC.blade(m, bone, base, [s_ * 0.8, -1, 0], 7.0 - row * 1.5, 1.6, 0.35, SC.swatch(G_FEATH if (k + row) % 2 else (40, 40, 48)),
                         width_dir=[0, 0, 1])
    # a feather collar standing up behind the head
    for k in range(7):
        a = math.radians(-60 + k * 20)
        SC.blade(m, "body", [math.sin(a) * 4.0, 24.0, math.cos(a) * 2.6 + 0.4], [math.sin(a) * 0.4, 1, 0.35], 4.0, 1.6, 0.4,
                 SC.swatch(G_FEATH), width_dir=[math.cos(a), 0, -math.sin(a)])


def _hollow(face, px, w, h):
    if face == "north":     # the hood's opening: clear in the middle so the mask shows
        for y in range(int(h * 0.12), h):
            for x in range(int(w * 0.1), int(w * 0.9)):
                px[min(x, w - 1), min(y, h - 1)] = (0, 0, 0, 0)
    if face == "down":
        for y in range(h):
            for x in range(w):
                px[x, y] = (0, 0, 0, 0)


# =====================================================================================================
# 3. HADI — the magnet rival. Inspired by the street-brawler rival and the one-big-arm mech fighter;
#    his own idea: a gauntlet he built himself from scrap, held together by his own magnetic field.
# =====================================================================================================
H_JACKET, H_IRON, H_IRON2, H_ORANGE, H_HAIR = (78, 62, 52), (110, 114, 122), (70, 72, 80), (255, 128, 30), (46, 34, 28)


@mark("hadi_face")
def _hadi_face(F):
    if F.open:
        eye_iris(F, 9, [18, 19, 20], [(120, 60, 10), (230, 110, 20), (255, 170, 70)])
    for y in range(9, 14):   # a small scar through the left brow
        F.put(22 + (y - 9) // 2, y, (190, 140, 120))
    F.both(14, 25, (200, 150, 120))   # plaster on the nose bridge
    F.put(15, 13, (240, 230, 210)); F.put(16, 13, (240, 230, 210)); F.put(15, 14, (240, 230, 210)); F.put(16, 14, (240, 230, 210))


M.FACE32.update({"hadi": dict(eye="anime", brow="angled", mouth="corner", marks=["hadi_face"])})


@char("hadi", ["base"])
def hadi(m, form):
    head = head_paint(H_HAIR, (230, 110, 20), True, "hadi")
    m.box("head", [-4, 24, -4], [8, 8, 8], head)
    M.ears(m)
    # undercut: short dark sides, a thick swept top with burnt-orange tips
    shell(m, H_HAIR, hairline=30.8, sideburn=False, teeth=0.5)
    hp, tip = M.hair_paint(H_HAIR), M.hair_paint(H_ORANGE)
    for x in (-2.6, -0.9, 0.9, 2.6):
        d = M.norm([-0.55 - x * 0.05, 0.55, 0.45])
        m.strand([x, 32.0, -3.0], d, 5.0, 2.6, hp, bone="hair", thick=0.8)
        end = [x + d[0] * 3.3, 32.0 + d[1] * 3.3, -3.0 + d[2] * 3.3]
        m.strand(end, [d[0] * 1.2, d[1] * 0.6, d[2]], 2.2, 1.3, tip, bone="hair", thick=0.8)
    # white tee, open leather jacket with an orange-lined collar, rolled left sleeve
    def front(face, px, w, h, base):
        if face != "north":
            return
        for y in range(h):
            for x in range(int(w * 0.3), int(w * 0.7)):
                _put(px, w, h, x, y, (232, 230, 226))
        for x in range(int(w * 0.38), int(w * 0.62)):   # a bolt printed on the tee
            _put(px, w, h, x, int(h * 0.35 + (x - w * 0.38) * 0.5), H_ORANGE)
        for x in range(w):
            for y in range(int(h * 0.84), int(h * 0.9)):
                _put(px, w, h, x, y, (40, 32, 28))
    m.box("body", [-4, 12, -2], [8, 12, 4], layered(H_JACKET, [front, lines((("south",), [[(0.2, 0.1), (0.8, 0.1)]]), H_ORANGE)]))
    for s_ in (1, -1):
        m.box("body", [s_ * 3.1 - 0.8, 22.0, -2.6], [1.6, 2.8, 5.2], layered(H_JACKET, [fill(H_ORANGE, ("west" if s_ > 0 else "east", "up"))]))
    m.box("leftArm", [-8, 12, -2], [4, 12, 4], layered(H_JACKET, [region((0, 0.45, 1, 0.55), dark(H_JACKET, 0.7)), region((0, 0.55, 1, 0.88), M.SKIN),
                                                             region((0, 0.88, 1, 1), (40, 34, 30))]))
    m.box("rightArm", [4, 12, -2], [4, 12, 4], layered(H_JACKET, []))
    # the scrap gauntlet: a huge iron forearm and fist, bolted plates, orange magnetic coils glowing
    iron = SC.smooth(H_IRON, [lines((SIDES, [[(0, 0.3), (1, 0.3)], [(0, 0.7), (1, 0.7)]]), H_IRON2)])
    m.box("rightArm", [3.4, 9.6, -2.8], [5.4, 8.0, 5.6], iron)
    m.box("rightArm", [3.6, 6.8, -3.0], [5.6, 3.6, 6.0], SC.smooth(H_IRON2, [region((0, 0.4, 1, 0.6), (50, 52, 58))]))   # fist
    for y in (11.0, 14.0):
        m.box("rightArm", [3.2, y, -3.0], [5.8, 0.8, 6.0], SC.swatch(H_ORANGE))
    for k in range(4):   # knuckle studs
        m.box("rightArm", [3.8 + k * 1.3, 8.0, -3.5], [0.9, 1.4, 0.6], SC.swatch((150, 154, 160)))
    m.box("rightArm", [4.2, 17.6, -2.6], [4.4, 3.4, 5.2], SC.smooth(H_IRON2))   # elbow plate
    SC.blade(m, "rightArm", [8.8, 13.0, 0.0], [1, 0.4, 0.2], 2.6, 2.0, 0.6, SC.swatch(H_IRON))   # scrap fins
    SC.blade(m, "rightArm", [8.8, 15.5, 0.5], [1, 0.7, 0.2], 2.0, 1.6, 0.6, SC.swatch(H_IRON2))
    # loose bolts and nuts hovering around the fist
    for (x, y, z) in ((10.5, 9.0, -3.5), (11.2, 12.5, -1.0), (9.8, 6.0, 1.8), (2.4, 6.2, -4.6)):
        SC.box_at(m, "rightArm", [x, y, z], [0.9, 0.9, 0.9], SC.swatch((150, 154, 160)), rot=[30, 45, 15])
    # scrap pauldron on the left shoulder, held by a strap across the chest
    m.box("leftArm", [-8.8, 20.8, -2.8], [5.0, 3.0, 5.6], SC.smooth(H_IRON, [region((0, 0, 1, 0.25), H_ORANGE)]))
    m.box("body", [-4.1, 16.0, -2.2], [8.2, 1.0, 4.4], layered((40, 32, 28), []), rot=[0, 0, -35], pivot=[0, 18.0, 0])
    legs(m, layered((54, 58, 66), [region((0, 0.78, 1, 1), (32, 30, 30)), region((0, 0.78, 1, 0.83), (110, 114, 122)),
                                   lines((SIDES, [[(0.3, 0.2), (0.45, 0.6)]]), (44, 48, 56))]))
    for x0 in (-0.3, -4.1):   # steel-capped boots
        m.box("rightLeg" if x0 > -1 else "leftLeg", [x0, 0, -2.9], [4.4, 2.4, 5.0], layered((32, 30, 30), [region((0, 0, 1, 1), H_IRON, ("north", "up"))]))


# =====================================================================================================
# 4. THE SHADE TWINS — a new race, the Shadeborn: people who stepped into their own shadow and came back
#    without faces. Inspired by the mirrored-twin duo and the faceless masked hunter.
# =====================================================================================================
S_CLOAK, S_SILVER, S_TEAL, S_INK = (32, 36, 40), (196, 202, 210), (40, 220, 200), (8, 10, 12)


def _shade_mask(left_white):
    def f(F):
        for y in range(32):
            for x in range(32):
                white = (x < 16) == left_white
                F.put(x, y, S_SILVER if white else S_INK)
        cx = 9 if left_white else 20   # one eye only, on the dark half's opposite side
        for y in range(15, 20):
            for x in range(cx, cx + 4):
                F.put(x, y, (6, 30, 28))
        for x in range(cx, cx + 4):
            F.put(x, 17, S_TEAL)
        F.put(cx + 1, 16, (200, 255, 250))
        for y in range(23, 27):   # a thin stitched seam where a mouth would be
            F.put(15 + (y % 2), y, (90, 96, 104))
    return f


mark("shade_a")(_shade_mask(True))
mark("shade_b")(_shade_mask(False))
M.FACE32.update({"shade_a": dict(eye="narrow", brow="none", mouth="neutral", marks=["shade_a"]),
                 "shade_b": dict(eye="narrow", brow="none", mouth="neutral", marks=["shade_b"])})


@char("shade", ["light", "dark"])
def shade(m, form):
    a = form == "light"
    trim = S_SILVER if a else S_INK
    head = skin_swap(head_paint(S_CLOAK, S_TEAL, False, "shade_a" if a else "shade_b"), S_INK)
    m.box("head", [-4, 24, -4], [8, 8, 8], head)
    # tight hood, pointed at the back
    m.box("head", [-4.5, 24.2, -4.3], [9.0, 8.4, 8.8], layered(S_CLOAK, [lambda face, px, w, h, base: _hollow(face, px, w, h)]))
    SC.blade(m, "head", [0, 30.5, 4.0], [0, -0.6, 1], 5.0, 3.6, 1.0, SC.swatch(S_CLOAK))
    # slim wrapped body, a silver/black diagonal sash, a teal core glowing in the chest
    def front(face, px, w, h, base):
        if face in ("north", "south"):
            for i in range(h):
                x = int(w * 0.1 + i * 0.6) if a else int(w * 0.9 - i * 0.6)
                for dx in range(-1, 2):
                    _put(px, w, h, x + dx, i, trim)
        if face == "north":
            for y in range(int(h * 0.3), int(h * 0.4)):
                for x in range(int(w * 0.44), int(w * 0.56)):
                    _put(px, w, h, x, y, S_TEAL)
    m.box("body", [-3.6, 12, -1.8], [7.2, 12, 3.6], layered(S_CLOAK, [front, region((0, 0.82, 1, 0.88), trim)]))
    wraps = lines((SIDES, [[(0, 0.2), (1, 0.3)], [(0, 0.4), (1, 0.5)], [(0, 0.6), (1, 0.7)], [(0, 0.8), (1, 0.9)]]), (60, 66, 72))
    m.box("rightArm", [3.6, 12, -1.6], [3.2, 12, 3.2], layered(S_CLOAK, [wraps, region((0, 0.9, 1, 1), trim)]))
    m.box("leftArm", [-6.8, 12, -1.6], [3.2, 12, 3.2], layered(S_CLOAK, [wraps, region((0, 0.9, 1, 1), trim)]))
    legs(m, layered((24, 26, 30), [wraps, region((0, 0.88, 1, 1), trim)]), x=(0.1, -3.7))
    # a long torn scarf trailing behind from the neck, in the twin's colour
    for k, (x, L, dz) in enumerate(((-1.6, 14.0, 0.9), (0.6, 11.0, 0.7), (2.2, 8.0, 1.1))):
        SC.blade(m, "body", [x, 23.5, 2.2], [0.12 * (k - 1), -1, dz * 0.45], L, 2.2, 0.3, SC.swatch(trim if k != 1 else S_CLOAK), width_dir=[1, 0, 0])
    m.box("body", [-4.0, 22.6, -2.4], [8.0, 2.0, 4.8], SC.smooth(trim))
    # reverse-grip shadow daggers: black blades with a teal edge
    bone = "rightArm" if a else "leftArm"
    x = 5.2 if a else -5.2
    m.box(bone, [x - 0.6, 11.0, -1.0], [1.2, 2.0, 1.2], SC.swatch((50, 54, 60)))
    SC.blade(m, bone, [x, 11.0, -1.2], [0, 1, -0.35], 8.0, 2.2, 0.4, SC.swatch(S_INK), width_dir=[0, 0, 1])
    SC.blade(m, bone, [x, 11.2, -2.2], [0, 1, -0.35], 7.4, 0.5, 0.5, SC.swatch(S_TEAL))
    # teal shadow-veins down the limbs
    for bone, x in (("rightArm", 6.8), ("leftArm", -6.8), ("rightLeg", 4.1), ("leftLeg", -3.7)):
        m.box(bone, [x - (0.05 if x > 0 else -0.05) - 0.15, 2 if "Leg" in bone else 13, -0.2], [0.3, 8, 0.4], SC.swatch(S_TEAL))


# =====================================================================================================
# 5. STATIC HUSKS — a new race: bodies of black star-dust held together by static. Inspired by the
#    hollow ash-golem and the glitching shadow-soldier; three types from one body plan.
# =====================================================================================================
D_BODY, D_BODY2, D_STATIC = (26, 26, 30), (44, 44, 50), (236, 240, 255)


@mark("husk_face")
def _husk_face(F):
    for y in range(32):
        for x in range(32):
            F.put(x, y, D_BODY if (x * 7 + y * 3) % 11 else D_BODY2)
    for s_ in (0, 1):   # two white, pupil-less eyes, tilted
        for i in range(5):
            x = 7 + i if s_ == 0 else 24 - i
            F.put(x, 17 + i // 3, D_STATIC); F.put(x, 18 + i // 3, (170, 180, 210))
    for x in range(11, 21):   # a cracked, glowing seam for a mouth
        F.put(x, 25 + (x % 3 == 0), (150, 160, 190))
    for (x, y) in ((5, 6), (6, 7), (6, 8), (7, 9), (26, 4), (25, 5), (25, 6)):
        F.put(x, y, (120, 130, 160))


M.FACE32.update({"husk": dict(eye="narrow", brow="none", mouth="neutral", marks=["husk_face"])})


def static_cracks(seed):
    def f(face, px, w, h, base):
        if face in ("up", "down") or (seed + len(face)) % 3 == 0:
            return
        x, y = (seed * 7 + len(face) * 5) % max(1, w), int(h * 0.1)
        for i in range(int(h * 0.7)):
            _put(px, w, h, x, y + i, D_STATIC if i % 5 else (150, 160, 200))
            step = ((i * 7 + seed * 3) % 5) - 2
            x = max(0, min(w - 1, x + (1 if step > 0 else -1 if step < -1 else 0)))
            if i % 6 == 3:   # a short branch
                bx = x
                for j in range(3):
                    bx = max(0, min(w - 1, bx + (1 if seed % 2 else -1)))
                    _put(px, w, h, bx, y + i + j, (190, 200, 235))
    return f


@char("husk", ["husk", "brute", "caster"])
def husk(m, form):
    head = skin_swap(head_paint(D_BODY, D_STATIC, False, "husk"), D_BODY)
    body = layered(D_BODY, [static_cracks(1)])
    limb = layered(D_BODY, [static_cracks(2), region((0, 0.85, 1, 1), D_BODY2)])
    if form == "brute":
        # the head sunk between massive shoulders, huge forearms and fists, a hunched mass of dust
        m.box("head", [-3.5, 22.0, -5.0], [7, 7, 7], head)
        m.box("body", [-6, 11, -3.5], [12, 13, 7], body)
        m.box("body", [-7, 19, -3.0], [14, 6, 7], layered(D_BODY2, [static_cracks(5)]))   # hump over the shoulders
        m.box("rightArm", [6, 4, -3], [6, 15, 6], limb)
        m.box("leftArm", [-12, 4, -3], [6, 15, 6], limb)
        m.box("rightArm", [5.5, 0.5, -3.5], [7, 5, 7], layered(D_BODY2, [static_cracks(4)]))
        m.box("leftArm", [-12.5, 0.5, -3.5], [7, 5, 7], layered(D_BODY2, [static_cracks(4)]))
        m.box("rightLeg", [0.2, 0, -2.5], [5, 11, 5], limb)
        m.box("leftLeg", [-5.2, 0, -2.5], [5, 11, 5], limb)
        for (x, y, z, s) in ((-4, 26, 1, 1.6), (3, 27, 2, 1.2), (6, 25, -1, 1.0), (-1, 29, 3, 0.8)):
            SC.box_at(m, "body", [x, y, z], [s, s, s], SC.swatch(D_BODY2), rot=[20, 35, 10])
        for k in range(5):   # crystal spikes of dust along the back
            SC.blade(m, "body", [-4 + k * 2, 22, 3.0], [0, 0.6, 1], 3.5, 1.8, 1.0, SC.swatch((60, 60, 70)))
        return
    m.box("head", [-4, 23, -4.6], [8, 8, 8], head)   # hung forward a little
    m.box("body", [-4, 12, -2], [8, 12, 4], body)
    legs(m, limb)
    # thin long arms; the husk's right arm ends in a jagged claw of hardened dust
    m.box("rightArm", [4, 9, -2], [4, 15, 4], limb)
    m.box("leftArm", [-8, 9, -2], [4, 15, 4], limb)
    if form == "husk":
        for k in range(3):
            SC.blade(m, "rightArm", [5.2 + k * 1.0, 9.0, -1.2], [0.1 * (k - 1), -1, -0.3], 4.0, 1.0, 0.8, SC.swatch((54, 54, 62)))
    # dust rising off the shoulders and head
    for (x, y, z, s) in ((-3.5, 33.5, 0.5, 1.0), (2.8, 34.5, -1.0, 0.8), (0.0, 36.0, 1.5, 0.6), (5.5, 26, 1, 0.9), (-6.0, 27, -0.5, 0.7)):
        SC.box_at(m, "body", [x, y, z], [s, s, s], SC.swatch(D_BODY2), rot=[30, 20, 45])
    if form == "caster":
        # a ragged hood of dust, and a crackling orb of black dust with white static held up in the left hand
        m.box("head", [-4.6, 22.6, -5.2], [9.2, 9.0, 9.0], layered(D_BODY2, [lambda face, px, w, h, base: _hollow(face, px, w, h)]))
        for k in range(5):
            SC.blade(m, "body", [-4 + k * 2, 12.0, -2.2], [0, -1, -0.1], 6.0 - (k % 2) * 2, 2.0, 0.3, SC.swatch(D_BODY2))
            SC.blade(m, "body", [-4 + k * 2, 12.0, 2.2], [0, -1, 0.1], 7.0 - (k % 2) * 2, 2.0, 0.3, SC.swatch(D_BODY2))
        SC.blob(m, "leftArm", [-6, 5.0, -2.0], [2.2, 2.2, 2.2], SC.swatch((10, 10, 14)))
        for d in ([1, 0.4, 0], [-1, 0.6, 0.2], [0.2, 1, -0.5], [0.4, -0.8, 0.6]):
            SC.blade(m, "leftArm", [-6, 5.0, -2.0], d, 3.4, 0.4, 0.4, SC.swatch(D_STATIC))
