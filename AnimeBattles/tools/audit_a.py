"""Audit A (general audit, 2.7.x): new forms and look fixes for the Dragon Ball, One Piece, Naruto, Saitama and Eren
fighters. Everything lives here so the other audit can merge cleanly; tools/build.py only calls patch() and build().

patch(FIGHTERS, CHAR_ANIMS)  - adds the new forms to the fighter table, chains a model builder in front of models.build
                                and wires the new forms' own animations into their client entities
build(RP, BP)                 - writes those animations to RP/animations/audit_a.animation.json (a file of their own)

New forms
  eren    "warhammer" the Attack Titan with the War Hammer's crystal: gauntlets, forearm blades, the nape casing
                    (index 2; the Founding Titan becomes form 3)
  kaido   "seiryu"  Kaido turns into the azure Eastern dragon himself (form 1; Hybrid moves to 2) (Uo Uo no Mi, Model: Seiryu): a long serpentine
                    body in eight segment bones (drg0 tail .. drg7 neck) that slither, the head with its jaw, four clawed
                    limbs wrapped in flame clouds. Bones are named drg_* so none of the humanoid poses move them; the
                    dragon plays its own idle / move / roar / flinch animations below.
"""
import math

import models as M
import sculpt as S
from sculpt import blob, box_at, curve_tube, tube, blade

FORMAT = "1.10.0"
ANIMS = {}          # animation id -> animation (written by build())
NEW_FORMS = {}      # (char, form) -> builder() -> Model


def _num(x):
    return round(float(x), 4)


# ===================================================================== Kaido: the Azure Dragon (Seiryu)
DRG_N = 8
# the spine, from the tip of the tail (on the ground, behind him) up to the neck: an S-coil rising over the arena
DRG_PATH = [[1.0, 2.0, 30.0], [-8.0, 4.0, 22.0], [-10.0, 8.0, 11.0], [-4.0, 12.0, 3.0], [6.0, 16.0, 4.0],
            [9.0, 21.0, 13.0], [3.0, 28.0, 10.0], [-2.0, 34.0, 1.0], [0.0, 39.0, -7.0]]
DRG_R = [1.2, 2.2, 3.2, 3.9, 4.2, 4.2, 4.0, 3.6, 3.2]


def kaido_dragon_form():
    m = M.Model()
    piv = {"root": [0, 0, 0]}
    par = {}
    for i in range(DRG_N):
        piv[f"drg{i}"] = DRG_PATH[i]
        par[f"drg{i}"] = f"drg{i - 1}" if i else None
    head_at = DRG_PATH[DRG_N]
    piv["drg_head"] = head_at
    par["drg_head"] = f"drg{DRG_N - 1}"
    piv["drg_jaw"] = [0, head_at[1] - 1.4, head_at[2] - 3.0]
    par["drg_jaw"] = "drg_head"
    limbs = {"drg_armR": (6, 1), "drg_armL": (6, -1), "drg_legR": (3, 1), "drg_legL": (3, -1)}
    for name, (k, sx) in limbs.items():
        p = DRG_PATH[k]
        piv[name] = [p[0] + sx * 3.4, p[1] - 1.5, p[2]]
        par[name] = f"drg{k}"
    m.bones = S.bones_from(piv, par)

    BLUE, BLUE_D, BLUE_L = S.swatch((104, 176, 234)), S.swatch((62, 122, 196)), S.swatch((150, 206, 246))
    BELLY, ORANGE, MANE = S.swatch((238, 206, 140)), S.swatch((226, 130, 54)), S.swatch((24, 22, 30))
    HORN, HORN_D, WHITE = S.swatch((200, 140, 82)), S.swatch((150, 96, 56)), S.swatch((246, 244, 236))
    YEL, RED, PINK = S.swatch((255, 214, 60)), S.swatch((196, 40, 40)), S.swatch((214, 92, 100))
    FIRE, FIRE_L = S.swatch((255, 120, 30), 215), S.swatch((255, 200, 70), 205)

    for i in range(DRG_N):  # each segment: scaled body, cream belly with its orange edge, black flame mane on the back
        a, b = DRG_PATH[i], DRG_PATH[i + 1]
        mid = [(a[j] + b[j]) / 2 for j in range(3)]
        bone = f"drg{i}"
        tube(m, bone, [a, mid, b], [DRG_R[i], (DRG_R[i] + DRG_R[i + 1]) / 2, DRG_R[i + 1]], [BLUE, BLUE_D] if i % 2 else [BLUE_D, BLUE])
        r = (DRG_R[i] + DRG_R[i + 1]) / 2
        tube(m, bone, [[a[0], a[1] - r * 0.62, a[2]], [b[0], b[1] - r * 0.62, b[2]]], [r * 0.62, r * 0.6], BELLY, knuckles=False)
        tube(m, bone, [[a[0], a[1] - r * 0.3, a[2]], [b[0], b[1] - r * 0.3, b[2]]], [r * 0.7, r * 0.66], ORANGE, knuckles=False, flat=0.25,
             width=[1, 0, 0])
        for k in range(2):  # scale rows: lighter rims across the back
            t = 0.25 + 0.5 * k
            c = [a[j] + (b[j] - a[j]) * t for j in range(3)]
            box_at(m, bone, [c[0], c[1] + r * 0.8, c[2]], [r * 1.3, 0.6, r * 0.9], BLUE_L)
        if i >= 1:  # the mane of black flame along the spine (licks leaning back toward the tail)
            d = S.norm([a[j] - b[j] for j in range(3)])
            for k in range(3):
                t = 0.1 + 0.33 * k
                c = [a[j] + (b[j] - a[j]) * t for j in range(3)]
                blade(m, bone, [c[0], c[1] + r * 0.8, c[2]], [d[0] * 0.6, 1.0, d[2] * 0.6], 3.0 + r * 0.9, 1.6 + r * 0.35, 0.5, MANE)
                if k == 1:  # a smaller tongue of flame to each side
                    for sg in (1, -1):
                        blade(m, bone, [c[0] + sg * r * 0.4, c[1] + r * 0.7, c[2]], [sg * 0.7 + d[0] * 0.4, 0.8, d[2] * 0.4], 2.0 + r * 0.4, 1.2, 0.4, MANE)
    tube(m, "drg0", [DRG_PATH[0], [DRG_PATH[0][0] + 2.5, 1.0, DRG_PATH[0][2] + 4.5]], [1.2, 0.4], BLUE_D)  # the tail tip
    blade(m, "drg0", [DRG_PATH[0][0] + 2.5, 1.6, DRG_PATH[0][2] + 4.0], [0.4, 0.6, 1], 3.6, 2.0, 0.4, MANE)  # its black tuft

    # the head: skull, long snout and nose, heavy brow, yellow eyes, fangs, a red tongue, whiskers, the mane and antlers
    hx, hy, hz = head_at
    H = "drg_head"
    blob(m, H, [hx, hy + 1.5, hz - 2.5], [3.8, 3.2, 4.2], BLUE, slices=4)
    blob(m, H, [hx, hy + 0.4, hz - 8.0], [2.8, 1.9, 4.4], BLUE, slices=3, axis="z")
    blob(m, H, [hx, hy + 1.0, hz - 12.0], [1.9, 1.5, 1.1], BLUE_D, slices=2)
    for sx in (1, -1):
        box_at(m, H, [hx + sx * 2.1, hy + 1.8, hz - 12.3], [0.7, 0.5, 0.5], MANE)                          # nostrils
        box_at(m, H, [hx + sx * 2.5, hy + 2.6, hz - 5.6], [1.0, 0.7, 0.6], YEL)                             # eyes
        box_at(m, H, [hx + sx * 2.6, hy + 2.7, hz - 5.95], [0.35, 0.55, 0.2], MANE)                         # slit pupils
        box_at(m, H, [hx + sx * 2.4, hy + 3.4, hz - 5.4], [1.6, 0.5, 1.2], BLUE_D)                          # the heavy brow
        for k in range(4):                                                                                    # upper fangs
            blade(m, H, [hx + sx * (0.7 + k * 0.45), hy - 1.0, hz - 11.4 + k * 1.5], [0, -1, -0.15], 1.3 - k * 0.15, 0.45, 0.3, WHITE)
        # the great branching antlers (tan, darker toward the base), swept back and up
        main = curve_tube(m, H, [[hx + sx * 1.8, hy + 3.6, hz - 2.0], [hx + sx * 4.0, hy + 8.0, hz + 1.5],
                                 [hx + sx * 6.0, hy + 12.5, hz + 5.0], [hx + sx * 7.0, hy + 15.5, hz + 9.5]], 1.0, 0.35, [HORN_D, HORN], n=2)
        for k, (tip, ln) in enumerate(((0.3, 3.6), (0.55, 4.4), (0.8, 3.4))):
            p = main[int(tip * (len(main) - 1))]
            blade(m, H, p, [sx * 0.15, 1.0, -0.6 + k * 0.3], ln, 0.8, 0.55, HORN)
            blade(m, H, p, [sx * 1.0, 0.5, 0.4], ln * 0.6, 0.6, 0.5, HORN_D)
        # long black whiskers from the snout, drooping back
        curve_tube(m, H, [[hx + sx * 2.0, hy + 0.6, hz - 11.0], [hx + sx * 5.0, hy + 0.2, hz - 10.0],
                          [hx + sx * 9.0, hy - 3.0, hz - 6.0], [hx + sx * 11.0, hy - 7.0, hz - 1.0]], 0.24, 0.12, [MANE, MANE], n=3)
        # the black flame mane round the back of the head and cheeks
        for k in range(3):
            blade(m, H, [hx + sx * (2.6 + k * 0.3), hy + 0.6 - k * 1.2, hz - 1.2 + k * 0.8], [sx * 0.8, 0.2 - k * 0.3, 1.0], 3.2, 1.4, 0.4, MANE)
    for k in range(5):
        blade(m, H, [hx + (k - 2) * 1.3, hy + 3.4, hz + 0.6], [(k - 2) * 0.2, 0.7, 1.0], 4.0, 1.4, 0.5, MANE)
    J = "drg_jaw"
    blob(m, J, [hx, hy - 1.6, hz - 7.6], [2.3, 0.8, 4.0], BELLY, slices=2, axis="z")
    blob(m, J, [hx, hy - 1.0, hz - 7.6], [1.8, 0.3, 3.4], PINK, slices=1, axis="z")
    tube(m, J, [[hx, hy - 0.9, hz - 5.0], [hx, hy - 0.8, hz - 9.0], [hx + 0.3, hy - 1.4, hz - 12.0]], [0.6, 0.55, 0.3], RED, knuckles=False)
    for sx in (1, -1):
        for k in range(3):
            blade(m, J, [hx + sx * (0.9 + k * 0.4), hy - 1.2, hz - 10.4 + k * 1.6], [0, 1, -0.1], 1.0, 0.4, 0.3, WHITE)

    # four limbs: short scaled legs with white claws, each wrapped in a ring of flame cloud
    for name, (k, sx) in limbs.items():
        p = piv[name]
        L = name
        tube(m, L, [p, [p[0] + sx * 2.4, p[1] - 2.8, p[2] - 1.0], [p[0] + sx * 3.0, p[1] - 5.4, p[2] - 2.6]], [1.3, 1.0, 0.8], BLUE)
        for c in (-1, 0, 1):
            blade(m, L, [p[0] + sx * 3.0 + c * 0.6, p[1] - 5.6, p[2] - 2.8], [c * 0.3, -0.5, -1], 1.6, 0.45, 0.35, WHITE)
        for q in range(6):  # the flame cloud ring round the forearm
            a = q * math.pi / 3
            cx, cy = p[0] + sx * 2.4 + math.cos(a) * 2.2, p[1] - 3.0 + math.sin(a) * 2.2
            blade(m, L, [cx, cy, p[2] - 1.0], [math.cos(a), math.sin(a), 0.3], 1.4, 0.9, 0.4, FIRE if q % 2 else FIRE_L)
    return m


NEW_FORMS[("kaido", "seiryu")] = lambda prev: kaido_dragon_form()


# ===================================================================== Eren: the Attack Titan with the War Hammer's power
def eren_warhammer(prev):
    """After he eats Lara Tybur (Liberio, ch. 101) Eren's Attack Titan carries the War Hammer Titan's power: hardened
    crystal (pale blue-white, faceted) grows where he wills it. Here: crystal gauntlets over both forearms with a
    hardened blade along the outside of each, crystal studs over the knuckles, and the nape sealed in a crystal
    casing that runs up the back of the neck (as he hid it in the war for Paradis)."""
    m = prev("eren", "attack")
    CRY, CRY_D, CRY_L = S.swatch((196, 228, 248)), S.swatch((140, 186, 226)), S.swatch((236, 248, 255))
    for bone, sx in (("rightArm", 1), ("leftArm", -1)):
        x0 = 4.0 if sx > 0 else -8.0
        m.box(bone, [x0 - 0.5, 11.6, -2.5], [5.0, 5.4, 5.0], CRY)                         # the gauntlet over the forearm
        m.box(bone, [x0 - 0.3, 16.8, -2.3], [4.6, 1.0, 4.6], CRY_D)                       # its rim
        for k in range(3):                                                                # faceted plates on it
            box_at(m, bone, [x0 + 2.0, 12.6 + k * 1.6, -2.9], [3.2, 1.0, 0.6], CRY_L if k % 2 else CRY_D)
        for k in range(4):                                                                # studs over the knuckles
            box_at(m, bone, [x0 + 0.6 + k * 0.95, 11.4, -2.8], [0.7, 0.7, 0.9], CRY_L)
        # the hardened blade along the outside of the forearm, its point past the elbow
        blade(m, bone, [x0 + (4.6 if sx > 0 else -0.6), 11.6, 0.0], [sx * 0.25, 1.0, 0.0], 9.0, 1.6, 0.6, CRY_L, width_dir=[0, 0, 1])
    box_at(m, "body", [0, 22.6, 2.6], [5.6, 3.2, 1.6], CRY)                                # the nape casing
    box_at(m, "body", [0, 20.8, 2.4], [4.0, 1.6, 1.2], CRY_D)
    for sx in (1, -1):                                                                     # crystal shards over the shoulders
        blade(m, "body", [sx * 2.6, 23.6, 2.2], [sx * 0.4, 1.0, 0.5], 2.6, 1.0, 0.6, CRY_L)
    m.box("head", [-3.0, 24.2, 3.9], [6.0, 2.6, 0.8], CRY)                                # up the back of the skull
    return m


NEW_FORMS[("eren", "warhammer")] = eren_warhammer

# its own animations (the bones drg_* exist only in this form's geometry)
_T = "query.life_time"
_SPD = "math.clamp(query.modified_move_speed * 3.0, 0.0, 1.0)"


def _drg_anims():
    a = {}
    bones = {}
    for i in range(DRG_N):  # a travelling wave down the coil: small per segment, so the neck sways and the tail lashes
        amp_y = 4.0 if i < DRG_N - 2 else 3.0
        bones[f"drg{i}"] = {"rotation": [f"math.sin({_T} * 70.0 - {i * 42}) * (2.0 + 3.0 * {_SPD})",
                                         f"math.sin({_T} * 90.0 - {i * 50}) * ({amp_y} + 4.0 * {_SPD})",
                                         f"math.cos({_T} * 80.0 - {i * 47}) * 1.5"]}
    bones["drg0"]["position"] = [0, f"math.sin({_T} * 60.0) * 0.8", 0]
    bones["drg_head"] = {"rotation": [f"math.sin({_T} * 75.0 + 40) * 4.0", f"math.sin({_T} * 55.0) * 6.0", 0]}
    for n, ph in (("drg_armR", 0), ("drg_armL", 180), ("drg_legR", 90), ("drg_legL", 270)):
        bones[n] = {"rotation": [f"math.sin({_T} * 120.0 + {ph}) * (8.0 + 18.0 * {_SPD})", 0, 0]}
    a["animation.ab.kaido_seiryu.coil"] = {"loop": True, "bones": bones}
    # the jaw: barely parted at rest, wide open while he breathes fire / roars (any technique pose, or the shout face)
    a["animation.ab.kaido_seiryu.jaw"] = {"loop": True, "bones": {"drg_jaw": {"rotation": [
        "(query.property('ab:pose') > 0 || query.property('ab:expr') == 1) ? 32.0 + math.sin(query.life_time * 900.0) * 3.0 : 5.0 + math.sin(query.life_time * 60.0) * 2.0", 0, 0]}}}
    # a roar / breath: the neck rears back and lunges forward (played while a technique pose is held)
    a["animation.ab.kaido_seiryu.rear"] = {"loop": True, "bones": {
        "drg6": {"rotation": ["math.sin(query.life_time * 240.0) * 6.0 - 8.0", 0, 0]},
        "drg7": {"rotation": ["math.sin(query.life_time * 240.0 + 60) * 6.0 + 10.0", 0, 0]},
        "drg_head": {"rotation": [-10.0, 0, 0]}}}
    # struck: the whole coil jolts
    a["animation.ab.kaido_seiryu.flinch"] = {"loop": True, "bones": {
        "drg3": {"rotation": [-6.0, 0, 4.0]}, "drg6": {"rotation": [8.0, 0, -6.0]}, "drg_head": {"rotation": [14.0, 0, 0]}}}
    return a


ANIMS.update(_drg_anims())
_FORM = "query.property('ab:form') == 1"
CLIENT_ANIMS = {
    "kaido": [("drg_coil", "animation.ab.kaido_seiryu.coil", _FORM),
              ("drg_jaw", "animation.ab.kaido_seiryu.jaw", _FORM),
              ("drg_rear", "animation.ab.kaido_seiryu.rear", f"{_FORM} && query.property('ab:pose') > 0"),
              ("drg_flinch", "animation.ab.kaido_seiryu.flinch", f"{_FORM} && query.property('ab:expr') == 2")],
}


# ===================================================================== hooks
def _bounds(geo, scale_note=None):
    """visible_bounds that hold the whole model (the default fighter bounds are for a man-sized body)."""
    g = geo["minecraft:geometry"][0]
    ys, rs = [], []
    for b in g["bones"]:
        for c in b.get("cubes", []):
            o, s = c["origin"], c["size"]
            ys += [o[1], o[1] + s[1]]
            for x in (o[0], o[0] + s[0]):
                for z in (o[2], o[2] + s[2]):
                    rs.append(math.hypot(x, z))
    h = (max(ys) - min(ys)) / 16 + 1
    w = 2 * max(rs) / 16 + 1
    g["description"].update(visible_bounds_width=math.ceil(max(w, h)), visible_bounds_height=math.ceil(max(w, h)),
                            visible_bounds_offset=[0, round((max(ys) + min(ys)) / 32, 2), 0])
    return geo


def patch(FIGHTERS, CHAR_ANIMS):
    # Kaido: the dragon form (index 2), a little bigger than his giant human body
    # (index 1: in Wano he fights as the dragon first and turns to the Human-Beast form, his strongest, last)
    k = FIGHTERS["kaido"]
    if "seiryu" not in k["geo"]:
        k["forms"].insert(1, (32, 0.4))
        k["tex"].insert(1, "seiryu")
        k["geo"].insert(1, "seiryu")
        k["form_scale"] = [k.get("scale", 1.0), 3.0, k.get("scale", 1.0)]
    # Eren: the War Hammer form between the Attack Titan and the Founding Titan (index 2; Founding moves to 3)
    e = FIGHTERS["eren"]
    if "warhammer" not in e["geo"]:
        e["forms"].insert(2, (30, 0.39))
        e["tex"].insert(2, "warhammer")
        e["geo"].insert(2, "warhammer")
        e["form_scale"].insert(2, e["form_scale"][1])
    for name, lst in CLIENT_ANIMS.items():
        CHAR_ANIMS.setdefault(name, []).extend(lst)
    # models: the new forms come first, the rest falls through to the chain in models.py
    for (ch, form) in NEW_FORMS:
        if form not in M.FORMS[ch]:
            M.FORMS[ch] = list(M.FORMS[ch]) + [form]
    prev_build, prev_export = M.build, M.export

    def build(char, form):
        fn = NEW_FORMS.get((char, form))
        if fn:
            m = fn(prev_build)
            m.audit_big = True
            return m
        return prev_build(char, form)

    def export(m, identifier):
        geo, img, head = prev_export(m, identifier)
        if getattr(m, "audit_big", False):
            _bounds(geo)
        return geo, img, head
    M.build, M.export = build, export


def build(RP, BP):
    import json
    import os
    with open(os.path.join(RP, "animations", "audit_a.animation.json"), "w") as f:
        json.dump({"format_version": FORMAT, "animations": ANIMS}, f, indent=1)
