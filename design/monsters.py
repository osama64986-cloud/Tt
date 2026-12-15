"""Monster designs for the Osama story (original creatures of Nahran). Look only: preview sketches, not in any pack.

Each one mixes two or more general creature ideas and then takes its own turn, so it does not look like any
existing anime creature. Front is -Z. Bones are rough groups for later animation.
"""
import math
import models as M
import sculpt as SC
from models import _put, dark, light, layered, region

FORMS, BUILDERS = {}, {}


def monster(name, forms, bones):
    def deco(fn):
        FORMS[name] = list(forms)
        BUILDERS[name] = (fn, bones)
        return fn
    return deco


def build(ch, form):
    fn, bones = BUILDERS[ch]
    m = M.Model()
    m.bones = [dict(b) for b in bones]
    fn(m, form)
    return m


def B(name, parent, pivot):
    return {"name": name, "parent": parent, "pivot": pivot} if parent else {"name": name, "pivot": pivot}


sw = SC.swatch


def glow_eye(m, bone, c, s, col):
    SC.box_at(m, bone, c, [s, s, 0.3], sw(col))


# =====================================================================================================
# 1. SHARDFANG — a wolf-sized hunter of the dust. Ideas: hellhound + crystal beast + insect mandibles.
#    Its own turn: its jaw splits in FOUR, and the shards on its spine light up white just before it pounces.
# =====================================================================================================
ASH, ASH2, BONE, MAW = (40, 38, 44), (60, 58, 66), (226, 222, 210), (120, 24, 28)
FANG_BONES = [B("root", None, [0, 0, 0]), B("body", "root", [0, 12, 0]), B("head", "body", [0, 14, -8]),
              B("jaw", "head", [0, 13, -11]), B("tail", "body", [0, 13, 9]),
              B("legFR", "body", [3, 10, -5]), B("legFL", "body", [-3, 10, -5]), B("legBR", "body", [3, 10, 6]), B("legBL", "body", [-3, 10, 6])]


@monster("shardfang", ["base"], FANG_BONES)
def shardfang(m, form):
    body, body2 = sw(ASH), sw(ASH2)
    SC.blob(m, "body", [0, 13, -3], [4.6, 4.4, 6.0], body)      # deep chest
    SC.blob(m, "body", [0, 12.5, 4.5], [3.6, 3.4, 5.0], body)   # lean waist and hips
    # a mane of dust spikes swept back over the shoulders
    for k in range(9):
        a = math.radians(-80 + k * 20)
        SC.blade(m, "body", [math.sin(a) * 3.8, 14.5 + math.cos(a) * 2.6, -5.5], [math.sin(a) * 0.5, math.cos(a) * 0.6, 1], 5.5, 1.6, 0.5, body2)
    # the spine of bone-white shards, tallest over the shoulders
    for k in range(7):
        h = 4.6 - abs(k - 1.5) * 0.6
        SC.blade(m, "body", [0, 17.0 - k * 0.35, -5.0 + k * 1.9], [0, 1, 0.35], h, 1.8, 1.2, sw(BONE))
    # head: long narrow skull, four white eyes, the four-way split jaw
    SC.blob(m, "head", [0, 15.0, -10.0], [2.6, 2.4, 3.4], body)
    SC.box_at(m, "head", [0, 15.6, -12.6], [3.4, 2.0, 3.0], body2)
    for s_ in (1, -1):
        glow_eye(m, "head", [s_ * 1.5, 16.2, -11.6], 0.7, (250, 250, 255))
        glow_eye(m, "head", [s_ * 2.0, 15.4, -11.0], 0.5, (230, 232, 240))
        SC.blade(m, "head", [s_ * 1.6, 17.0, -9.0], [s_ * 0.35, 0.7, 1], 3.0, 1.0, 0.6, sw(BONE))   # swept horns
    SC.box_at(m, "jaw", [0, 13.6, -13.0], [2.6, 1.6, 2.6], sw(MAW))                      # the throat glow
    for sx, sy in ((1, 1), (-1, 1), (1, -1), (-1, -1)):                                     # four mandibles
        base = [sx * 1.1, 13.6 + sy * 0.9, -13.4]
        SC.blade(m, "jaw", base, [sx * 0.55, sy * 0.35, -1], 4.2, 1.4, 0.7, sw(ASH2))
        for t in range(3):
            SC.box_at(m, "jaw", [base[0] + sx * (0.3 + t * 0.55), base[1] - sy * 0.25, base[2] - 0.8 - t * 1.0], [0.35, 0.6, 0.35], sw(BONE))
    # legs: digitigrade, a backward hock, bone claws
    for name, x, z, back in (("legFR", 3, -5, False), ("legFL", -3, -5, False), ("legBR", 3, 6, True), ("legBL", -3, 6, True)):
        if back:
            pts = [[x, 12, z], [x * 1.1, 8, z + 2.5], [x * 1.05, 4, z + 0.5], [x, 0.8, z - 0.5]]
        else:
            pts = [[x, 11, z], [x * 1.1, 6.5, z - 0.6], [x, 0.8, z - 0.8]]
        SC.tube(m, name, pts, [1.5, 1.1, 0.9, 0.9][:len(pts)], body)
        for k in (-1, 0, 1):
            SC.blade(m, name, [x + k * 0.6, 0.9, pts[-1][2] - 0.8], [k * 0.2, -0.3, -1], 1.6, 0.5, 0.4, sw(BONE))
    # tail: segmented, ending in a cluster of shards
    pts = SC.curve_tube(m, "tail", [[0, 13.5, 9], [0, 15.5, 13], [0, 13, 17]], 1.2, 0.6, [body, body2], n=3)
    for d in ([0, 0.6, 1], [0.6, 0.2, 1], [-0.6, 0.2, 1], [0, -0.4, 1]):
        SC.blade(m, "tail", pts[-1], d, 3.0, 1.0, 0.7, sw(BONE))
    for k in range(5):   # faint static cracks on the flank
        SC.box_at(m, "body", [4.3, 11.5 + (k % 2) * 1.2, -4 + k * 1.6], [0.2, 0.9, 0.3], sw((220, 224, 236)), rot=[0, 0, 25 if k % 2 else -25])
        SC.box_at(m, "body", [-4.3, 11.5 + (k % 2) * 1.2, -4 + k * 1.6], [0.2, 0.9, 0.3], sw((220, 224, 236)), rot=[0, 0, -25 if k % 2 else 25])


# =====================================================================================================
# 2. STORM RAY — a manta that swims through storm clouds. Ideas: sky leviathan + thunderbird + deep-sea ray.
#    Its own turn: a living thundercloud sits on its back; it rains on you, and the rain is what carries the shock.
# =====================================================================================================
SLATE, SLATE2, CLOUD, BOLT = (66, 72, 84), (44, 48, 58), (186, 190, 200), (255, 214, 60)
RAY_BONES = [B("root", None, [0, 0, 0]), B("body", "root", [0, 16, 0]), B("wingR", "body", [4, 16, 0]),
             B("wingL", "body", [-4, 16, 0]), B("tail", "body", [0, 16, 8]), B("cloud", "body", [0, 19, 0])]


def bolt_line(m, bone, a, b, n, jitter, col=BOLT):
    pts = []
    for i in range(n + 1):
        t = i / n
        p = [a[k] + (b[k] - a[k]) * t for k in range(3)]
        if 0 < i < n:
            p[2] += jitter if i % 2 else -jitter
        pts.append(p)
    SC.tube(m, bone, pts, [0.22] * len(pts), sw(col), knuckles=False, spins=(0,))


@monster("stormray", ["base"], RAY_BONES)
def stormray(m, form):
    body, under = sw(SLATE), sw(SLATE2)
    SC.blob(m, "body", [0, 16, 0], [4.2, 2.0, 8.0], body)
    for s_, bone in ((1, "wingR"), (-1, "wingL")):
        # the wing: a stack of thinning plates sweeping back to a point
        for k in range(6):
            x = s_ * (3.5 + k * 2.2)
            span = 12.0 - k * 1.7
            SC.box_at(m, bone, [x, 16 - k * 0.18, -1.0 + k * 0.9], [2.4, 1.2 - k * 0.12, span], body, rot=[0, s_ * -12, s_ * -4])
        SC.blade(m, bone, [s_ * 15.5, 15.2, 4.0], [s_ * 1, -0.1, 0.7], 4.0, 2.0, 0.5, body)
        # lightning veins along the wing
        bolt_line(m, bone, [s_ * 4.5, 16.8, -2.0], [s_ * 15.0, 15.9, 3.0], 6, 0.9)
        bolt_line(m, bone, [s_ * 6.0, 16.7, 1.5], [s_ * 11.0, 16.2, 5.5], 3, 0.6)
        # cephalic fins curling forward at the front
        SC.curve_tube(m, "body", [[s_ * 2.6, 16, -7.0], [s_ * 3.4, 16.5, -10.5], [s_ * 2.2, 15.0, -12.0]], 0.9, 0.4, under, n=3)
        glow_eye(m, "body", [s_ * 2.4, 16.4, -7.8], 0.8, BOLT)
    SC.box_at(m, "body", [0, 15.0, -6.8], [3.2, 0.8, 0.6], sw((20, 20, 26)))   # the wide mouth slit
    # a long whip tail with a lightning stinger
    pts = SC.curve_tube(m, "tail", [[0, 16, 7], [0, 16.5, 14], [0, 15.0, 21], [0, 13.5, 27]], 0.9, 0.3, [body, under], n=4)
    SC.blade(m, "tail", pts[-1], [0, -0.2, 1], 3.5, 1.4, 0.4, sw(BOLT))
    # the thundercloud riding on its back
    for (x, y, z, r) in ((0, 19.5, 0, 3.2), (-2.6, 19.0, 1.6, 2.4), (2.4, 19.2, -1.2, 2.5), (0.6, 21.0, 0.8, 2.0), (-1.5, 18.6, -2.2, 2.0)):
        SC.blob(m, "cloud", [x, y, z], [r, r * 0.75, r], sw(CLOUD), slices=4)
    SC.blob(m, "cloud", [0.4, 18.6, 0.2], [3.4, 1.2, 3.0], sw((140, 146, 158)), slices=3)
    for (x, z) in ((-1.5, 1.0), (1.2, -0.6), (0.2, 2.0)):  # rain streaks falling from the cloud's edge, glowing
        SC.box_at(m, "cloud", [x * 2.2, 13.5, z * 2.0], [0.2, 2.5, 0.2], sw((230, 232, 160), 200))


# =====================================================================================================
# 3. THE KNELL — a spider whose body is a cracked old bell. Ideas: object-spirit (a thing that came alive) +
#    giant spider + a sound monster. Its own turn: every leg ends in a tuning fork; it hunts by ringing.
# =====================================================================================================
BRONZE, BRONZE2, PATINA, EYE = (176, 120, 54), (120, 78, 34), (96, 150, 120), (250, 246, 230)
KNELL_BONES = [B("root", None, [0, 0, 0]), B("body", "root", [0, 14, 0]), B("clapper", "body", [0, 12, 0])] + \
              [B(f"leg{i}", "body", [0, 12, 0]) for i in range(8)]


@monster("knell", ["base"], KNELL_BONES)
def knell(m, form):
    def bell_paint(k):
        def f(face, px, w, h, base):
            for y in range(h):
                for x in range(w):
                    if ((x // 3) * 5 + (y // 2) * 3 + k * 7) % 13 < 2:
                        _put(px, w, h, x, y, PATINA)
            if face == "north":   # a lit crack down the front
                x = w // 2 + 1
                for y in range(h):
                    _put(px, w, h, x, y, (255, 236, 180))
                    x += 1 if (y + k) % 3 == 0 else (-1 if (y + k) % 4 == 0 else 0)
        return SC.smooth(BRONZE, [f])
    # the bell: a crown loop on top, a waist, a flared lip
    rows = [(20.5, 4.2), (19.0, 5.0), (17.5, 5.6), (16.0, 6.4), (14.5, 7.4), (13.2, 8.8)]
    for i, (y, w) in enumerate(rows):
        m.box("body", [-w / 2, y, -w / 2], [w, 1.6, w], bell_paint(i))
    m.box("body", [-5.2, 12.4, -5.2], [10.4, 1.0, 10.4], SC.smooth(BRONZE2, [region((0, 0, 1, 1), BRONZE2)]))   # the lip ring
    for k in range(2):  # the crown loop
        SC.box_at(m, "body", [0, 23.2, 0], [0.8 if k else 3.4, 2.6, 3.4 if k else 0.8], sw(BRONZE2))
    # the single great eye in the bell's mouth, looking forward, and the clapper hanging inside
    SC.box_at(m, "clapper", [0, 11.2, -3.0], [5.0, 3.4, 0.4], sw((20, 16, 14)))
    SC.box_at(m, "clapper", [0, 11.2, -3.3], [3.8, 2.6, 0.3], sw(EYE))
    SC.box_at(m, "clapper", [0, 11.2, -3.5], [1.0, 2.4, 0.3], sw((150, 30, 20)))   # slit pupil
    SC.blob(m, "clapper", [0, 10.0, 0.6], [1.2, 1.4, 1.2], sw(BRONZE2), slices=3)
    # eight thin legs, high knees, tuning-fork feet
    for i in range(8):
        a = math.radians(22.5 + i * 45)
        dx, dz = math.sin(a), math.cos(a)
        root = [dx * 4.2, 14.0, dz * 4.2]
        knee = [dx * 10.5, 20.0 - (i % 2) * 1.0, dz * 10.5]
        foot = [dx * 14.0, 2.0, dz * 14.0]
        SC.tube(m, f"leg{i}", [root, knee], [0.7, 0.55], sw(BRONZE2))
        SC.tube(m, f"leg{i}", [knee, foot], [0.55, 0.35], [sw(BRONZE), sw(PATINA)])
        side = [dz, 0, -dx]
        for s_ in (1, -1):   # the two prongs of the fork
            p = [foot[0] + side[0] * 0.5 * s_, foot[1], foot[2] + side[2] * 0.5 * s_]
            SC.box_at(m, f"leg{i}", [p[0], 1.0, p[2]], [0.35, 2.0, 0.35], sw((210, 200, 180)))


# =====================================================================================================
# 4. RIVERBACK — an old giant from between the two rivers, calm until the dust gets into it. Ideas: island
#    turtle + giant crab + shrine-carrier. Its own turn: the ruined river shrine on its back still rings its
#    lantern; when the lantern turns black, the shard dust has taken it.
# =====================================================================================================
SHELL, MOSS, STONE, CLAW, SKIN_R = (92, 98, 70), (70, 118, 52), (146, 140, 128), (168, 96, 58), (120, 112, 92)
RB_BONES = [B("root", None, [0, 0, 0]), B("body", "root", [0, 10, 0]), B("head", "body", [0, 9, -12]),
            B("clawR", "body", [8, 9, -8]), B("clawL", "body", [-8, 9, -8]), B("shrine", "body", [0, 20, 2])] + \
           [B(f"leg{i}", "body", [0, 8, 0]) for i in range(6)]


@monster("riverback", ["calm", "taken"], RB_BONES)
def riverback(m, form):
    taken = form == "taken"
    SC.blob(m, "body", [0, 12, 2], [10.5, 6.0, 12.5], sw(SHELL), slices=5, spins=(0, 45))
    for (x, z, w, d) in ((-5, -3, 5, 6), (4, 5, 6, 5), (-3, 8, 4, 4), (6, -5, 3, 4), (0, 1, 4, 5)):
        h = 17.0 - (abs(x) + abs(z - 2)) * 0.18
        SC.box_at(m, "body", [x, h - 0.3, z], [w, 0.9, d], sw(MOSS), rot=[-z * 1.5, 0, x * 2.5])
    SC.blob(m, "body", [0, 8.0, 2], [9.5, 2.2, 11.0], sw(SKIN_R), slices=3)   # the soft underside
    # carapace ridge plates
    for k in range(5):
        SC.box_at(m, "body", [0, 17.6 - abs(k - 2) * 0.6, -6 + k * 4.0], [3.4, 1.4, 3.2], sw(dark(SHELL, 0.8)), rot=[k * 4 - 8, 0, 0])
    # head: low, broad, beaked, with two eye stalks like a crab
    SC.blob(m, "head", [0, 10.0, -13.0], [4.6, 3.4, 4.0], sw(SKIN_R), slices=4)
    SC.blade(m, "head", [0, 9.8, -16.4], [0, -0.6, -1], 3.0, 3.6, 2.0, sw((70, 64, 52)))
    for s_ in (1, -1):
        SC.tube(m, "head", [[s_ * 1.6, 11.5, -12.5], [s_ * 2.2, 14.5, -13.0]], [0.4, 0.35], sw(SKIN_R))
        SC.box_at(m, "head", [s_ * 2.2, 15.0, -13.0], [1.1, 1.1, 1.1], sw((20, 20, 24) if taken else (240, 220, 120)))
    # two huge claws in front
    for s_, bone in ((1, "clawR"), (-1, "clawL")):
        SC.tube(m, bone, [[s_ * 8, 9, -8], [s_ * 11, 8, -13]], [1.6, 1.4], sw(CLAW), spins=(0, 45))
        SC.box_at(m, bone, [s_ * 11, 7.5, -17.0], [4.2, 3.6, 6.0], sw(CLAW))                       # the claw's palm
        SC.blade(m, bone, [s_ * 11, 8.6, -19.6], [0, 0.15, -1], 5.0, 3.6, 1.6, sw(light(CLAW, 0.15)))   # upper pincer
        SC.blade(m, bone, [s_ * 11, 6.2, -19.6], [0, -0.2, -1], 4.0, 3.0, 1.4, sw(dark(CLAW, 0.8)))     # lower pincer
    # six walking legs
    for i in range(6):
        s_ = 1 if i < 3 else -1
        z = -2 + (i % 3) * 6
        root, knee, foot = [s_ * 9, 9, z], [s_ * 14, 11, z + 0.5], [s_ * 15.5, 0.5, z + 1]
        SC.tube(m, f"leg{i}", [root, knee, foot], [1.2, 1.0, 0.6], sw(CLAW))
    # the ruined shrine on its back: a stone platform, two broken pillars, a roof slab, a hanging lantern, reeds
    m.box("shrine", [-4.5, 17.5, -1.5], [9, 1.2, 8], layered(STONE, [region((0, 0, 1, 0.3), dark(STONE, 0.8))]))
    for x, h in ((-3.4, 7.0), (3.0, 4.5)):
        m.box("shrine", [x - 0.7, 18.7, 0.0], [1.4, h, 1.4], layered(STONE, []))
    SC.box_at(m, "shrine", [-0.4, 25.8, 0.8], [8.0, 0.9, 5.0], layered((110, 70, 52), [region((0, 0, 1, 0.4), (90, 56, 40))]), rot=[0, 0, -9])
    SC.box_at(m, "shrine", [-1.6, 23.0, 0.8], [0.15, 2.4, 0.15], sw((40, 36, 30)))
    SC.box_at(m, "shrine", [-1.6, 21.4, 0.8], [1.4, 1.6, 1.4], sw((24, 22, 26) if taken else (255, 196, 90)))
    for (x, z) in ((3.6, 5.0), (4.2, 4.0), (-4.0, 5.2), (-3.0, 6.0), (0.5, 6.4)):
        SC.blade(m, "shrine", [x, 18.4, z], [x * 0.03, 1, 0.1], 4.0, 0.5, 0.3, sw((150, 170, 90)))
    if taken:   # black shard dust crusting out of the shell's seams
        for k in range(9):
            a = math.radians(k * 40)
            SC.blade(m, "body", [math.cos(a) * 9.0, 14.5, 2 + math.sin(a) * 10.0], [math.cos(a) * 0.6, 1, math.sin(a) * 0.6], 3.2, 1.4, 1.0, sw((26, 26, 30)))


# =====================================================================================================
# 5. WARDEN-ENGINE — the chapter-5 boss. Ideas: ancient stone golem + steam war-machine + furnace.
#    Its own turn: an old flood-gate machine of the city, woken by a heart of stolen shards behind a grate.
# =====================================================================================================
IRON, IRON2, RUST, GLOW, GOLD = (92, 84, 78), (52, 50, 52), (146, 78, 40), (255, 168, 40), (217, 165, 32)
WE_BONES = [B("root", None, [0, 0, 0]), B("body", "root", [0, 22, 0]), B("head", "body", [0, 36, -2]),
            B("rightArm", "body", [11, 33, 0]), B("leftArm", "body", [-11, 33, 0]),
            B("rightLeg", "root", [5, 16, 0]), B("leftLeg", "root", [-5, 16, 0])]


@monster("warden_engine", ["base"], WE_BONES)
def warden_engine(m, form):
    def plate(face, px, w, h, base):
        for y in range(1, h, 6):   # rivet rows
            for x in range(2, w - 1, 5):
                _put(px, w, h, x, y, light(IRON, 0.3))
        for y in range(h):          # rust streaks
            for x in range(w):
                if x % 9 == 4 and (y // 4) % 3 == 0:
                    _put(px, w, h, x, y, RUST)
    iron = layered(IRON, [plate])
    # stout legs, wide feet
    for bone, x in (("rightLeg", 5), ("leftLeg", -5)):
        m.box(bone, [x - 3, 4, -3], [6, 12, 6], iron)
        m.box(bone, [x - 3.5, 9, -3.5], [7, 3, 7], layered(IRON2, []))   # knee band
        m.box(bone, [x - 4, 0, -5], [8, 4, 9], layered(IRON2, [region((0, 0.7, 1, 1), RUST)]))
    # the torso: a furnace-front barrel chest
    def chest(face, px, w, h, base):
        plate(face, px, w, h, base)
        if face == "north":   # the grate over the shard heart
            x0, x1, y0, y1 = int(w * 0.3), int(w * 0.7), int(h * 0.25), int(h * 0.6)
            for y in range(y0, y1):
                for x in range(x0, x1):
                    _put(px, w, h, x, y, (30, 20, 12) if (x - x0) % 4 == 0 else (255, 150, 30) if (y + x) % 3 else (255, 210, 90))
    m.box("body", [-9, 16, -6], [18, 16, 12], layered(IRON, [chest]))
    m.box("body", [-10, 30, -6.5], [20, 3, 13], layered(IRON2, []))   # shoulder yoke
    SC.box_at(m, "body", [0, 23.0, -6.3], [3.0, 4.0, 1.2], sw(GOLD))  # the stolen shards glowing behind the grate
    SC.box_at(m, "body", [0, 23.0, -6.5], [1.2, 5.0, 1.2], sw((30, 22, 10)), rot=[0, 0, 45])
    # two smokestacks on the back, smoke puffs
    for x in (-5, 5):
        m.box("body", [x - 1.5, 28, 5], [3, 11, 3], layered(IRON2, [region((0, 0, 1, 0.15), RUST)]))
        SC.blob(m, "body", [x, 41, 6.5], [2.4, 1.8, 2.4], sw((120, 118, 120), 220), slices=3)
    # a small sunken head with one big amber lens
    m.box("head", [-3.5, 33, -6.5], [7, 6, 7], layered(IRON2, []))
    SC.box_at(m, "head", [0, 36, -6.8], [4.2, 4.2, 0.6], sw((30, 26, 22)))
    SC.box_at(m, "head", [0, 36, -7.1], [3.0, 3.0, 0.4], sw(GLOW))
    SC.box_at(m, "head", [0, 36, -7.3], [1.0, 1.0, 0.3], sw((255, 240, 200)))
    # right arm: a flood-gate piston ending in a huge hammer block
    m.box("rightArm", [9, 22, -3], [6, 11, 6], iron)
    SC.tube(m, "rightArm", [[12, 22, 0], [12, 15, -1]], [1.4, 1.4], sw((170, 168, 160)))   # bare piston rod
    m.box("rightArm", [8, 6, -6], [8, 9, 10], layered(IRON2, [region((0, 0, 1, 0.12), RUST), region((0, 0.88, 1, 1), RUST)]))
    # left arm: a cage of gate bars that closes like a hand
    m.box("leftArm", [-15, 22, -3], [6, 11, 6], iron)
    for k in range(4):
        a = math.radians(-60 + k * 40)
        SC.curve_tube(m, "leftArm", [[-12 + math.sin(a) * 2.5, 22, math.cos(a) * 2.5 - 1],
                                     [-12 + math.sin(a) * 4.0, 16, math.cos(a) * 4.0 - 3],
                                     [-12 + math.sin(a) * 2.0, 11, math.cos(a) * 2.0 - 5]], 0.8, 0.5, sw(IRON2), n=3)
