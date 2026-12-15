"""Giant constructs and creatures, built only from the parts of the pack that are proven to draw in game.

A) Constructs that belong to a fighter's body are built INTO that fighter's own model, like Luffy's Tankman belly
   or the Sage toads on Naruto's shoulders: the Susanoo (Sasuke, Itachi, Madara, Kakashi), the Kurama avatar
   (Naruto, Kurama Link) and Gamabunta (young Naruto rides on its head). Their cubes are scaled and placed in the
   fighter's model space, their bones renamed with a prefix (sus*, kur*, toad*) and animated by the fighter's own
   client animations, driven by the fighter's synced properties: ab:form (a Susanoo is part of its form) and the int
   property ab:summon (0 nothing, 8 present and idle, 1..6 an action of the construct). Their pictures are added
   to the fighter's own textures (all four faces), on free rows or on a second half the texture grows by.
B) Creatures that move and attack on their own (Mahoraga, the hounds and Divine Dogs, the crows, the flame tiger,
   the fists of fire / wind / nen, Killua's yo-yo, Kaido's dragon, the Guanyin Bodhisattva, the Fox Devil, Muzan's
   infant form) each become an entity type of their own, built like a fighter: one geometry at its full size and one
   texture, its own render controller, a collision box the size of the creature. Nothing about how they look
   depends on a property the client may not have yet when the creature appears: they draw at their defaults.
"""
import json
import math
import os

from PIL import Image

import models as M
import summons as SM
import susanoo
import maho_anims

GHOST = 0.75   # Susanoo opacity: clearly there (alpha ~0.6 on the shell, brighter edges) while the fighter still shows


def ghost(fn, k=GHOST):
    return SM._ghost(fn, k)


MODELS = {"kurama": SM.kurama, "gamabunta": SM.gamabunta}
for _line in susanoo.LINES:   # the staged Susanoo of each owner, up to its 4th, 5th or 6th stage
    for _top in (4, 5, 6):
        MODELS[f"susanoo_{_line}_{_top}"] = (lambda line=_line, top=_top: susanoo.model(line, top))
_cache = {}


def export_model(name, fn=None):
    """The construct / creature model exported on its own (2 texture pixels per model unit), cached."""
    if name not in _cache:
        old = M.S
        M.S = 2
        try:
            geo, img, _ = M.export((fn or MODELS[name])(), f"geometry.ab.{name}")
        finally:
            M.S = old
        for b in geo["minecraft:geometry"][0]["bones"]:
            for c in b.get("cubes", []):
                assert isinstance(c["uv"], dict), f"{name}: box UV cannot be rescaled"
        _cache[name] = (geo, img)
    return _cache[name]


# ------------------------------------------------------------------ A) constructs in the fighters' models
# The Susanoo is built in stages (tools/susanoo.py): ab:sus = 0 none, 1 ribcage, 2 skeleton with one arm, 3 full
# skeleton, 4 armoured upper body, 5 complete armoured body, 6 Perfect Susanoo. Every form of an owner that can have
# one carries the whole staged model; how far it may grow in that form is its cap (main.js SUS_CAP).
SUSANOO_FORMS = {  # fighter -> {form name: highest stage in that form}
    "sasuke": {"susanoo": 4}, "sasuke_war": {"ems": 5, "perfect": 6, "rinnegan": 6}, "sasuke_adult": {"adult_sus": 6},
    "madara": {"susanoo": 6}, "itachi": {"susanoo": 5}, "kakashi": {"dms": 5},
}
SUS_LINE = {"sasuke": "sasuke", "sasuke_war": "sasuke", "sasuke_adult": "sasuke", "madara": "madara", "itachi": "itachi", "kakashi": "kakashi"}
SUS_FULL = {"sasuke": 2.75, "madara": 2.8, "itachi": 2.6, "kakashi": 2.65}   # world size of the complete body (blocks per 16 units): smaller, its owner floats ~6 blocks up (approved docs/redo/sus_small.png)
SUS_SKELETON = 1.65      # world size of the skeleton (stages 1-3): its waist on the ground, the ribs round the owner
SUS_HALF = 2.4           # world size of the half Susanoo (stage 4), its waist plates just over the ground
SUS_GROUND = {1: 24.0, 2: 24.0, 3: 24.0, 4: 22.0, 5: 0.0, 6: 0.0}   # model y that stands on the ground in each stage
SUS_HOVER = {1: 0.0, 2: 0.0, 3: 0.0, 4: 0.3, 5: 0.6, 6: 0.6}        # ...and how far over it (blocks)
OWNER_CHEST = 1.15       # blocks from the owner's feet to his chest
SUS_PERFECT = 6          # the stage that hides its owner inside it
SUS_ARM = {1: -50, 2: -50, 3: -50, 4: -34, 5: -8, 6: -8}  # arms held forward at rest, so the hands stay over the ground


def sus_top(fighter):
    return max(SUSANOO_FORMS[fighter].values())


def stage_frame(fighter, n, scale=1.0):
    """(world size, owner lift, Susanoo origin) of stage n: the owner is held `lift` blocks over the ground (main.js
    SUS_LIFT), his chest in the Susanoo's chest from stage 4 on; the Susanoo's origin (the feet of the model) is
    `origin` blocks from his feet."""
    full = SUS_FULL[SUS_LINE[fighter]]
    size = SUS_SKELETON if n <= 3 else SUS_HALF if n == 4 else full
    ground, hover = SUS_GROUND[n], SUS_HOVER[n]
    lift = 0.0 if n <= 3 else (susanoo.CHEST - ground) * size / 16 - OWNER_CHEST * scale + hover
    lift = round(lift, 2)
    origin = -lift + hover - ground * size / 16
    return size, lift, origin


KURAMA_SIZE, KURAMA_BEHIND = 3.0, 5.5          # the fox stands 5.5 blocks behind Naruto, looming over him
KURAMA_FORMS = {"naruto_war": ["kurama", "sagekurama", "spsm"], "naruto_adult": ["link"]}
TOAD_SIZE = 3.0                                 # Gamabunta; Naruto stands on the top of its head
TOAD_FORMS = {"naruto_kid": ["base", "cloak"], "naruto_teen": ["base", "sage"]}
TOAD_HEAD = (0.0, -14.0)                        # model x, z of the spot on its head he stands on
TOAD_HEAD_TOP = 33.0                            # model y of the top of its head there


def toad_ride():
    """Height (blocks) of the top of Gamabunta's head under Naruto's feet: summons.gamabunta() builds the head as a
    flattened ellipsoid round (0, 25, -14) with a vertical radius of 8 model units."""
    return round(TOAD_HEAD_TOP * TOAD_SIZE / 16, 2)


FAMILY = {"sus": "Susanoo", "kur": "Kurama", "toad": "Gamabunta"}


def attachment(fighter, form):
    """(prefix, model, size in blocks, offset in blocks) of the construct inside this form's model, or None."""
    if form in SUSANOO_FORMS.get(fighter, {}):  # the whole staged model at its full size, its feet at the owner's
        return "sus", f"susanoo_{SUS_LINE[fighter]}_{sus_top(fighter)}", SUS_FULL[SUS_LINE[fighter]], (0.0, 0.0, 0.0)
    if form in KURAMA_FORMS.get(fighter, []):
        return "kur", "kurama", KURAMA_SIZE, (0.0, 0.0, KURAMA_BEHIND)
    if form in TOAD_FORMS.get(fighter, []):
        return "toad", "gamabunta", TOAD_SIZE, (0.0, -toad_ride(), -TOAD_HEAD[1] * TOAD_SIZE / 16)
    return None


def family_of(fighter):
    if fighter in SUSANOO_FORMS:
        return "sus"
    if fighter in KURAMA_FORMS:
        return "kur"
    if fighter in TOAD_FORMS:
        return "toad"
    return None


def bone_name(prefix, name):
    return prefix + name[0].upper() + name[1:]


def _used_v(g):
    vmax = 0.0
    for b in g["bones"]:
        for c in b.get("cubes", []):
            uv = c["uv"]
            faces = uv.values() if isinstance(uv, dict) else []
            for f in faces:
                vmax = max(vmax, f["uv"][1], f["uv"][1] + f["uv_size"][1])
            if isinstance(uv, list):
                vmax = max(vmax, uv[1] + c["size"][2] + c["size"][1])
    return vmax


def visible_bounds(g, margin=8.0):
    """Bounds (blocks) holding every cube however its bones turn: a sphere round the middle of the model."""
    pts = []
    for b in g["bones"]:
        for c in b.get("cubes", []):
            o, s, inf = c["origin"], c["size"], c.get("inflate", 0) or 0
            for dx in (0, 1):
                for dy in (0, 1):
                    for dz in (0, 1):
                        pts.append([o[0] - inf + dx * (s[0] + 2 * inf), o[1] - inf + dy * (s[1] + 2 * inf), o[2] - inf + dz * (s[2] + 2 * inf)])
    lo = [min(p[i] for p in pts) for i in range(3)]
    hi = [max(p[i] for p in pts) for i in range(3)]
    cy = (lo[1] + hi[1]) / 2
    r = max(math.sqrt(p[0] ** 2 + (p[1] - cy) ** 2 + p[2] ** 2) for p in pts) + margin
    return {"visible_bounds_width": math.ceil(2 * r / 16 * 10) / 10, "visible_bounds_height": math.ceil(2 * r / 16 * 10) / 10,
            "visible_bounds_offset": [0, round(cy / 16, 2), 0]}


def transformed_bones(cgeo, k, t, prefix=None, uv_k=1.0, v_off=0.0):
    """The construct's bones scaled by k and moved by t (model units), optionally renamed with a prefix and with
    their per-face UVs mapped into another texture (scaled by uv_k, moved down by v_off)."""
    out = []
    for b in cgeo["bones"]:
        nb = {"name": bone_name(prefix, b["name"]) if prefix else b["name"],
              "pivot": [round(b["pivot"][i] * k + t[i], 4) for i in range(3)]}
        if b.get("parent"):
            nb["parent"] = bone_name(prefix, b["parent"]) if prefix else b["parent"]
        if b.get("rotation"):
            nb["rotation"] = b["rotation"]
        cubes = []
        for c in b.get("cubes", []):
            nc = {"origin": [round(c["origin"][i] * k + t[i], 4) for i in range(3)], "size": [round(v * k, 4) for v in c["size"]]}
            nc["uv"] = {f: {"uv": [round(d["uv"][0] * uv_k, 4), round(d["uv"][1] * uv_k + v_off, 4)],
                            "uv_size": [round(d["uv_size"][0] * uv_k, 4), round(d["uv_size"][1] * uv_k, 4)]} for f, d in c["uv"].items()}
            if c.get("inflate"):
                nc["inflate"] = round(c["inflate"] * k, 4)
            if c.get("rotation"):
                nc["rotation"] = c["rotation"]
                nc["pivot"] = [round(c["pivot"][i] * k + t[i], 4) for i in range(3)]
            cubes.append(nc)
        if cubes:
            nb["cubes"] = cubes
        out.append(nb)
    return out


def texture_slot(img, g, cimg):
    """Where the construct's picture goes on the fighter's texture: the free rows under the fighter's own pictures
    if it fits there, else a new lower half (the texture doubles in height, staying a power of two)."""
    d = g["description"]
    r_f = img.width / d["texture_width"]
    y0 = int(math.ceil(_used_v(g) * r_f / 8.0) * 8)
    if y0 + cimg.height <= img.height and cimg.width <= img.width:
        return img.size, y0
    assert cimg.width <= img.width, "construct texture wider than the fighter's"
    return (img.width, img.height * 2), img.height


def attach(fighter, form, geo, img, entity_scale):
    """The fighter's geometry and texture with this form's construct built in (unchanged when it has none)."""
    spec = attachment(fighter, form)
    if not spec:
        return geo, img
    prefix, model, size, off = spec
    cgeo, cimg = export_model(model)
    cg = cgeo["minecraft:geometry"][0]
    g = geo["minecraft:geometry"][0]
    d = g["description"]
    r_f = img.width / d["texture_width"]
    r_c = cimg.width / cg["description"]["texture_width"]
    (w, h), y0 = texture_slot(img, g, cimg)
    k = size / entity_scale
    t = [off[i] * 16 / entity_scale for i in range(3)]
    t[0] = -t[0]  # geometry x is mirrored
    names = {b["name"] for b in g["bones"]}
    bones = transformed_bones(cg, k, t, prefix, uv_k=r_c / r_f, v_off=y0 / r_f)
    assert not names & {b["name"] for b in bones}, "construct bone names clash with the fighter's"
    out_img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    out_img.paste(img, (0, 0))
    out_img.paste(cimg, (0, y0))
    g = dict(g, bones=g["bones"] + bones)
    g["description"] = dict(d, texture_height=h / r_f)
    if g["description"]["texture_height"] == int(g["description"]["texture_height"]):
        g["description"]["texture_height"] = int(g["description"]["texture_height"])
    g["description"].update(visible_bounds(g))
    return dict(geo, **{"minecraft:geometry": [g]}), out_img


def construct_bones(fighter):
    """Every construct bone name of this fighter's models (for part visibility)."""
    fam = family_of(fighter)
    model = {"sus": None, "kur": "kurama", "toad": "gamabunta"}[fam]
    if model is None:
        return []
    return [bone_name(fam, b["name"]) for b in export_model(model)[0]["minecraft:geometry"][0]["bones"]]


# ---------------------------------------------------------------- construct animations
LT = "query.life_time"
ACT = {1: "swing", 2: "aim", 3: "leap", 4: "bite", 5: "swipe", 6: "spin"}   # ab:summon values; 8 = present, idle
IDLE_PRESENT = 8
SUMMON_MAX = 9      # top of the ab:summon range
SUS_RISE = {  # stage -> (leaf bones that grow in, from scale): each new part of the Susanoo materialises from its joint
    1: (["susGrow"], 0.25), 2: (["susG23skull", "susG23bones"], 0.15), 3: (["susG33bones"], 0.15),
    4: (["susGrow"], 0.72), 5: (["susGrow"], 0.8), 6: (["susG66wing", "susG66crown"], 0.1)}


def _sin(speed, amp, phase=0.0):
    p = f" + {phase}" if phase else ""
    return f"math.sin({LT} * {speed}{p}) * {amp}"


def construct_animations():
    """animation.ab.<fam>_<anim> for the three construct families (bones named <fam>Body, ...). variable.ck is the
    construct's scale in the model (set by the fighter's pre_animation script), so moves keep their size."""
    A = {}
    S = lambda n: "sus" + n  # noqa: E731
    mv = "math.min(query.modified_move_speed, 0.6)"
    A["sus_idle"] = {"loop": True, "bones": {
        S("Body"): {"rotation": [f"{_sin(70, 1.2)} + {mv} * 14.0", _sin(35, 2.0), 0], "position": [0, f"{_sin(120, 0.6)} * variable.ck", 0]},
        S("Head"): {"rotation": [_sin(70, 2.0), _sin(45, 5.0), 0]},
        S("RightArm"): {"rotation": [f"{_sin(90, 3.0)} + variable.sus_arm", 0, f"{_sin(60, 2.0)} + variable.sus_arm * 0.16"]},
        S("LeftArm"): {"rotation": [f"variable.sus_arm - {_sin(90, 3.0)}", 0, f"-{_sin(60, 2.0)} - variable.sus_arm * 0.16"]},
        S("RightWing"): {"rotation": [0, f"-10 + {_sin(160, 12.0)}", _sin(160, 6.0)]},
        S("LeftWing"): {"rotation": [0, f"10 - {_sin(160, 12.0)}", f"-{_sin(160, 6.0)}"]}}}
    # the stage: the same model scaled and moved so the stage stands where it should (variables from pre_animation)
    A["sus_stage"] = {"loop": True, "bones": {S("Root"): {"scale": ["variable.sus_s", "variable.sus_s", "variable.sus_s"],
                                                           "position": [0, "variable.sus_y", 0]}}}
    for n, (bones, k) in SUS_RISE.items():   # a stage appears: its new parts grow out of their joints
        A[f"sus_rise{n}"] = {"loop": "hold_on_last_frame", "animation_length": 0.6, "bones": {
            b: {"scale": {"0.0": [k, k, k], "0.4": [1.04, 1.04, 1.04], "0.6": [1, 1, 1]}} for b in bones}}
    A["sus_swing"] = {"loop": "hold_on_last_frame", "animation_length": 0.75, "bones": {   # the great sword: up, and down
        S("RightArm"): {"rotation": {"0.0": [0, 0, 0], "0.22": [-150, 12, -12], "0.3": [-162, 12, -12], "0.42": [28, -6, 6], "0.75": [12, 0, 0]}},
        S("LeftArm"): {"rotation": {"0.0": [0, 0, 0], "0.22": [-30, 0, 10], "0.42": [10, 0, 0]}},
        S("Body"): {"rotation": {"0.0": [0, 0, 0], "0.25": [-9, -12, 0], "0.42": [14, 10, 0], "0.75": [6, 4, 0]}},
        S("Head"): {"rotation": {"0.0": [0, 0, 0], "0.25": [-10, 0, 0], "0.42": [8, 0, 0]}}}}
    A["sus_aim"] = {"loop": "hold_on_last_frame", "animation_length": 0.45, "bones": {    # both arms driven forward
        S("RightArm"): {"rotation": {"0.0": [0, 0, 0], "0.3": [-80, 14, 0], "0.45": [-74, 12, 0]}},
        S("LeftArm"): {"rotation": {"0.0": [0, 0, 0], "0.3": [-80, -14, 0], "0.45": [-74, -12, 0]}},
        S("Body"): {"rotation": {"0.0": [0, 0, 0], "0.3": [-7, 0, 0]}},
        S("Head"): {"rotation": {"0.0": [0, 0, 0], "0.3": [-6, 0, 0]}}}}
    A["sus_swipe"] = {"loop": "hold_on_last_frame", "animation_length": 0.7, "bones": {   # a backhand sweep of the left arm
        S("LeftArm"): {"rotation": {"0.0": [0, 0, 0], "0.2": [-95, -30, -45], "0.4": [-60, 40, 40], "0.7": [-25, 15, 15]}},
        S("Body"): {"rotation": {"0.0": [0, 0, 0], "0.2": [0, -18, 0], "0.4": [4, 24, 0], "0.7": [0, 8, 0]}},
        S("Head"): {"rotation": {"0.2": [0, 10, 0], "0.4": [0, -14, 0]}}}}

    K = lambda n: "kur" + n  # noqa: E731
    A["kur_idle"] = {"loop": True, "bones": {
        K("Body"): {"rotation": [_sin(110, 1.2), 0, 0], "position": [0, f"{_sin(110, 0.5)} * variable.ck", 0]},
        K("Head"): {"rotation": [_sin(70, 3.0), _sin(40, 6.0), 0]},
        K("Jaw"): {"rotation": [f"6 + {_sin(60, 4.0)}", 0, 0]},
        K("RightArm"): {"rotation": [_sin(55, 2.0), 0, 0]}, K("LeftArm"): {"rotation": [f"-{_sin(55, 2.0)}", 0, 0]},
        K("Tails"): {"rotation": [_sin(140, 6.0), _sin(90, 12.0), _sin(70, 4.0)]}}}
    A["kur_rise"] = {"loop": "hold_on_last_frame", "animation_length": 0.5, "bones": {
        K("Root"): {"scale": {"0.0": [0.15, 0.15, 0.15], "0.35": [1.05, 1.05, 1.05], "0.5": [1, 1, 1]}}}}
    A["kur_aim"] = {"loop": "hold_on_last_frame", "animation_length": 0.5, "bones": {     # the Tailed Beast Bomb: jaws wide
        K("Head"): {"rotation": {"0.0": [0, 0, 0], "0.4": [-22, 0, 0]}},
        K("Jaw"): {"rotation": {"0.0": [6, 0, 0], "0.4": [42, 0, 0]}},
        K("Body"): {"rotation": {"0.0": [0, 0, 0], "0.4": [-7, 0, 0]}},
        K("RightArm"): {"rotation": {"0.0": [0, 0, 0], "0.4": [-16, 0, 0]}}, K("LeftArm"): {"rotation": {"0.0": [0, 0, 0], "0.4": [-16, 0, 0]}}}}
    A["kur_swipe"] = {"loop": "hold_on_last_frame", "animation_length": 0.6, "bones": {   # a sweep of the claw
        K("RightArm"): {"rotation": {"0.0": [0, 0, 0], "0.2": [-75, 0, 22], "0.35": [-48, 0, -32], "0.6": [-14, 0, -8]}},
        K("Body"): {"rotation": {"0.0": [0, 0, 0], "0.2": [-4, -10, 4], "0.35": [6, 14, -4], "0.6": [2, 5, 0]}},
        K("Jaw"): {"rotation": {"0.0": [6, 0, 0], "0.2": [26, 0, 0], "0.6": [12, 0, 0]}}}}
    A["kur_spin"] = {"loop": "hold_on_last_frame", "animation_length": 0.8, "bones": {    # it whirls, the nine tails lashing
        K("Root"): {"rotation": {"0.0": [0, 0, 0], "0.8": [0, 360, 0]}},
        K("Tails"): {"rotation": {"0.0": [0, 0, 0], "0.4": [24, 0, 0], "0.8": [0, 0, 0]}}}}
    A["kur_bite"] = {"loop": "hold_on_last_frame", "animation_length": 0.7, "bones": {    # the jaws snap shut on the target
        K("Head"): {"rotation": {"0.0": [0, 0, 0], "0.25": [-25, 0, 0], "0.42": [16, 0, 0], "0.7": [4, 0, 0]}},
        K("Jaw"): {"rotation": {"0.0": [8, 0, 0], "0.25": [46, 0, 0], "0.42": [0, 0, 0], "0.7": [8, 0, 0]}},
        K("Body"): {"rotation": {"0.0": [0, 0, 0], "0.25": [-6, 0, 0], "0.42": [9, 0, 0], "0.7": [3, 0, 0]}}}}

    T = lambda n: "toad" + n  # noqa: E731
    A["toad_idle"] = {"loop": True, "bones": {
        T("Body"): {"position": [0, f"{_sin(90, 0.3)} * variable.ck", 0]},
        T("Head"): {"rotation": [_sin(50, 1.2), _sin(30, 2.5), 0]},
        T("Jaw"): {"rotation": [f"2 + {_sin(60, 1.5)}", 0, 0]},
        T("RightArm"): {"rotation": [_sin(40, 2.0), 0, 0]}, T("LeftArm"): {"rotation": [f"-{_sin(40, 2.0)}", 0, 0]}}}
    A["toad_rise"] = {"loop": "hold_on_last_frame", "animation_length": 0.4, "bones": {
        T("Root"): {"scale": {"0.0": [0.3, 0.3, 0.3], "0.25": [1.05, 0.92, 1.05], "0.4": [1, 1, 1]}}}}
    drop = {"0.0": [0, "14 * variable.ck", 0], "0.3": [0, 0, 0], "0.42": [0, "1.5 * variable.ck", 0], "0.55": [0, 0, 0]}
    A["toad_leap"] = {"loop": "hold_on_last_frame", "animation_length": 0.9, "bones": {   # it lands with Naruto on its head
        T("Root"): {"position": drop},
        "root": {"position": drop},   # Naruto rides it down
        T("Body"): {"scale": {"0.0": [1, 1, 1], "0.3": [1.1, 0.84, 1.1], "0.45": [0.97, 1.05, 0.97], "0.6": [1, 1, 1]}},
        T("RightArm"): {"rotation": {"0.0": [-30, 0, 0], "0.3": [12, 0, 0], "0.6": [0, 0, 0]}},
        T("LeftArm"): {"rotation": {"0.0": [-30, 0, 0], "0.3": [12, 0, 0], "0.6": [0, 0, 0]}}}}
    A["toad_swing"] = {"loop": "hold_on_last_frame", "animation_length": 0.8, "bones": {  # the dosu comes down
        T("RightArm"): {"rotation": {"0.0": [0, 0, 0], "0.25": [-82, 0, -15], "0.35": [-92, 0, -15], "0.5": [16, 0, 5], "0.8": [5, 0, 0]}},
        T("Body"): {"rotation": {"0.0": [0, 0, 0], "0.25": [-5, -8, 0], "0.5": [7, 6, 0], "0.8": [2, 2, 0]}}}}
    A["toad_bite"] = {"loop": "hold_on_last_frame", "animation_length": 0.6, "bones": {   # Water Gun: the cheeks swell, the mouth opens
        T("Jaw"): {"rotation": {"0.0": [2, 0, 0], "0.25": [34, 0, 0], "0.6": [28, 0, 0]}},
        T("Head"): {"rotation": {"0.0": [0, 0, 0], "0.25": [-8, 0, 0]}},
        T("Body"): {"scale": {"0.0": [1, 1, 1], "0.18": [1.07, 1.07, 1.07], "0.35": [0.98, 0.98, 0.98], "0.6": [1, 1, 1]}}}}
    return {f"animation.ab.{k}": v for k, v in A.items()}


FAMILY_ACTS = {"sus": {1: "swing", 2: "aim", 5: "swipe"}, "kur": {2: "aim", 4: "bite", 5: "swipe", 6: "spin"},
               "toad": {1: "swing", 3: "leap", 4: "bite"}}


def construct_controllers():
    P = "query.property('ab:summon')"
    out = {}
    for fam, acts in FAMILY_ACTS.items():
        if fam == "sus":  # one state per stage: entering it plays that stage's materialisation
            states = {"s0": {"transitions": [{f"s{n}": f"variable.cs == {n}"} for n in SUS_RISE]}}
            for n in SUS_RISE:
                states[f"s{n}"] = {"animations": [f"sus_rise{n}"],
                                   "transitions": [{f"s{m}": f"variable.cs == {m}"} for m in [0, *SUS_RISE] if m != n]}
            out["controller.animation.ab.sus_show"] = {"initial_state": "s0", "states": states}
        else:
            out[f"controller.animation.ab.{fam}_show"] = {"initial_state": "off", "states": {
                "off": {"transitions": [{"on": "variable.cv"}]},
                "on": {"animations": [f"{fam}_rise"], "transitions": [{"off": "!variable.cv"}]}}}
        states = {"rest": {"transitions": [{f"a{v}": f"{P} == {v}"} for v in acts], "blend_transition": 0.2}}
        for v, a in acts.items():
            states[f"a{v}"] = {"animations": [f"{fam}_{a}"], "transitions": [{"rest": f"{P} != {v}"}], "blend_transition": 0.2}
        out[f"controller.animation.ab.{fam}_act"] = {"initial_state": "rest", "states": states}
    return out


def _num(v):
    v = round(v, 4)
    return int(v) if v == int(v) else v


def fighter_client(name, cfg, client, rc):
    """Adds the construct of this fighter (if any) to its client entity and render controller."""
    fam = family_of(name)
    if not fam:
        return
    d = client["minecraft:client_entity"]["description"]
    forms = cfg["geo"]
    scales = cfg.get("form_scale") or [cfg.get("scale", 1.0)] * len(forms)
    F = "query.property('ab:form')"
    shown = [(i, attachment(name, f)) for i, f in enumerate(forms) if attachment(name, f)]
    # variable.ck: the construct's scale in this form's model; variable.cv: the construct is there to be seen
    ck = " : ".join(f"{F} == {i} ? {_num(spec[2] / scales[i])}" for i, spec in shown[:-1])
    last = _num(shown[-1][1][2] / scales[shown[-1][0]])
    ck = f"({ck} : {last})" if ck else str(last)
    inform = " || ".join(f"{F} == {i}" for i, _ in shown)
    anims = d["animations"]
    if fam == "sus":  # variable.cs: the stage the Susanoo has reached (ab:sus), in a form that carries it
        pre = [f"variable.cs = ({inform}) ? query.property('ab:sus') : 0;", "variable.cv = variable.cs > 0 ? 1.0 : 0.0;",
               f"variable.ck = {ck};"] + sus_frame_script(name, cfg)
        for n in SUS_RISE:  # (an owner whose Susanoo stops short of a stage never enters its state)
            anims[f"sus_rise{n}"] = f"animation.ab.sus_rise{min(n, sus_top(name))}"
        anims["sus_stage"] = "animation.ab.sus_stage"
        d.setdefault("scripts", {})["pre_animation"] = pre
    else:
        cv = f"query.property('ab:summon') > 0 && ({inform})"
        d.setdefault("scripts", {})["pre_animation"] = [f"variable.cv = ({cv}) ? 1.0 : 0.0;", f"variable.ck = {ck};"]
        anims[f"{fam}_rise"] = f"animation.ab.{fam}_rise"
    anims[f"{fam}_idle"] = f"animation.ab.{fam}_idle"
    for a in FAMILY_ACTS[fam].values():
        anims[f"{fam}_{a}"] = f"animation.ab.{fam}_{a}"
    anims[f"{fam}_show"] = f"controller.animation.ab.{fam}_show"
    anims[f"{fam}_act"] = f"controller.animation.ab.{fam}_act"
    d["scripts"]["animate"] += [{f"{fam}_idle": "variable.cv"}, f"{fam}_show", f"{fam}_act"]
    if fam == "sus":
        d["scripts"]["animate"].append({"sus_stage": "variable.cv"})
    if fam == "toad":  # standing on the toad's head is not a jump: no tucked legs while riding
        for item in d["scripts"]["animate"]:
            if isinstance(item, dict) and "airborne" in item:
                item["airborne"] += " && query.property('ab:summon') == 0"
    r = rc["render_controllers"][f"controller.render.ab.{name}"]
    if fam == "sus":  # the Susanoo is see-through chakra
        d["materials"]["glow"] = "entity_alphablend"
        r["materials"].append({"sus*": "Material.glow"})
        # inside a Perfect Susanoo its owner is not seen; in the earlier stages he shows through its chest
        vis = [{"*": f"variable.cs != {SUS_PERFECT}"}] if sus_top(name) >= SUS_PERFECT else [{"*": True}]
        vis.append({"sus*": "variable.cv"})
        for g in sus_groups(name):  # each part only in its own stages (leaf bones g<first><last>...)
            lo, hi = int(g[4]), int(g[5])
            vis.append({f"{g}*": f"variable.cs >= {lo} && variable.cs <= {hi}" if lo != hi else f"variable.cs == {lo}"})
        r["part_visibility"] = vis
    else:  # Kurama and Gamabunta are only there while summoned: every one of their bones is named
        r["part_visibility"] = [{"*": True}] + [{b: "query.property('ab:summon') > 0"} for b in construct_bones(name)]


def fighter_property(name):
    return {"type": "int", "range": [0, SUMMON_MAX], "default": 0, "client_sync": True} if family_of(name) else None


def fighter_properties(name):
    """The synced properties a construct needs: ab:summon (its moves, Kurama / Gamabunta shown) and, for a Susanoo
    owner, ab:sus (the stage it has reached; 0 = none, the default: nobody starts with one)."""
    out = {}
    if family_of(name):
        out["ab:summon"] = fighter_property(name)
    if family_of(name) == "sus":
        out["ab:sus"] = {"type": "int", "range": [0, sus_top(name)], "default": 0, "client_sync": True}
    return out


def sus_groups(name):
    """The g<first><last> prefixes of this owner's Susanoo leaf bones (sorted)."""
    bones = export_model(attachment(name, next(iter(SUSANOO_FORMS[name])))[1])[0]["minecraft:geometry"][0]["bones"]
    return sorted({bone_name("sus", b["name"])[:6] for b in bones if b["name"][0] == "g" and b["name"][1].isdigit()})


def sus_frame_script(name, cfg):
    """pre_animation lines that place each stage: variable.sus_s (scale of the model), variable.sus_y (its height,
    model units) and variable.sus_arm (the arms' rest angle)."""
    forms = cfg["geo"]
    scales = cfg.get("form_scale") or [cfg.get("scale", 1.0)] * len(forms)
    sc = {scales[i] for i, f in enumerate(forms) if f in SUSANOO_FORMS[name]}
    assert len(sc) == 1, f"{name}: Susanoo forms of different scales"
    scale = sc.pop()
    full = SUS_FULL[SUS_LINE[name]]

    def pick(vals):
        expr = _num(vals[sus_top(name)])
        for n in range(sus_top(name) - 1, 0, -1):
            if vals[n] != vals[n + 1]:
                expr = f"(variable.cs <= {n} ? {_num(vals[n])} : {expr})"
        return expr
    s_, y_, arm = {}, {}, {}
    for n in range(1, sus_top(name) + 1):
        size, lift, origin = stage_frame(name, n, scale)
        s_[n] = round(size / full, 4)
        y_[n] = round(origin * 16 / scale, 3)
        arm[n] = SUS_ARM[n]
    return [f"variable.sus_s = {pick(s_)};", f"variable.sus_y = {pick(y_)};", f"variable.sus_arm = {pick(arm)};"]


# ------------------------------------------------------------------ B) creatures: an entity type each
CREATURES = {  # name -> spec. size: blocks per model unit x16 (the old summon size); glow: see-through chakra / fire
    "crow": dict(fn=SM.crow, size=1.0, loops=["flap"], appear=0.15, label="Crow"),
    "ninja_hound": dict(fn=SM.hound, size=1.05, loops=["trot"], poses={4: "bite"}, appear=0.2, label="Ninja Hound"),
    "divine_dog_black": dict(fn=SM.divine_dog_black, size=1.4, loops=["trot"], poses={4: "bite"}, appear=0.2, label="Divine Dog: Black"),
    "divine_dog_white": dict(fn=SM.divine_dog_white, size=1.4, loops=["trot"], poses={4: "bite"}, appear=0.2, label="Divine Dog: White"),
    "flame_tiger": dict(fn=SM.flame_tiger, size=1.6, glow=True, loops=["trot"], poses={4: "bite"}, appear=0.25, label="Flame Tiger"),
    "fire_fist": dict(fn=SM.fire_fist, size=1.8, glow=True, loops=["flicker"], appear=0.2, label="Fire Fist"),
    "ofa_fist": dict(fn=SM.ofa_fist, size=1.4, glow=True, loops=["flicker"], appear=0.5, start=0.36, label="Smash"),
    "nen_fist": dict(fn=SM.nen_fist, size=1.4, glow=True, loops=["flicker"], appear=0.5, start=0.36, label="Rock"),
    "yoyo": dict(fn=SM.yoyo, size=0.9, loops=["roll"], appear=0.1, label="Yo-yo"),
    # Mahoraga: its own walk, idle, punches and sword (tools/maho_anims.py): ab:pose 1 jab-cross-hook, 2 hammer and
    # uppercut, 3 the sword drawn and brought down, 7 a storm of blows
    "mahoraga": dict(fn=SM.mahoraga, size=2.1, blade=True, label="Mahoraga", **maho_anims.creature_spec()),
    "muzan_infant": dict(fn=SM.muzan_infant, size=2.4, poses={3: "leap", 4: "bite"}, label="Muzan (Infant Form)"),
    "kaido_dragon": dict(fn=SM.kaido_dragon, size=2.4, loops=["coil"], label="Azure Dragon"),
    "guanyin": dict(fn=ghost(SM.guanyin, 0.85), size=2.25, glow=True, loops=["palms"], label="Guanyin Bodhisattva"),
    "fox_devil": dict(fn=SM.fox_devil, size=1.8, poses={4: "bite"}, appear=0.3, label="Fox Devil"),
    # Megumi's Ten Shadows (with the Divine Dogs and Mahoraga above)
    "nue": dict(fn=SM.nue, size=1.8, loops=["flap"], appear=0.2, label="Nue"),
    "great_serpent": dict(fn=SM.great_serpent, size=2.0, loops=["coil"], poses={4: "bite"}, appear=0.3, label="Great Serpent"),
    "toad": dict(fn=SM.toad, size=1.5, poses={3: "leap", 4: "bite"}, appear=0.2, label="Toad"),
    "max_elephant": dict(fn=SM.max_elephant, size=2.2, poses={3: "leap"}, appear=0.3, label="Max Elephant"),
    "rabbit_escape": dict(fn=SM.rabbit, size=0.9, loops=["trot"], appear=0.15, label="Rabbit Escape"),
    "round_deer": dict(fn=SM.round_deer, size=1.6, appear=0.3, label="Round Deer"),
    "piercing_ox": dict(fn=SM.piercing_ox, size=1.7, loops=["trot"], appear=0.2, label="Piercing Ox"),
    "tiger_funeral": dict(fn=SM.tiger_funeral, size=1.6, loops=["trot"], poses={3: "leap", 4: "bite"}, appear=0.2, label="Tiger Funeral"),
}
# ===== v2.1 batch B =====  Sung Jinwoo's shadow soldiers (summons_v21b.py)
import summons_v21b  # noqa: E402
CREATURES.update(summons_v21b.CREATURES)
OWN_FILE = {n: "jinwoo_shadows" for n in summons_v21b.OWN_FILE}  # creature -> its own animation / controller files
# ===== end v2.1 batch B =====
# Megumi's Ten Shadows, redesigned (ten_shadows.py): own models, idle / walk / attack animations, the shadow pool
import ten_shadows  # noqa: E402
CREATURES.update(ten_shadows.CREATURES)
import rika  # noqa: E402  (Yuta Okkotsu's Rika: her full and partial manifestation, files of their own)
CREATURES.update(rika.CREATURES)
OWN_FILE.update({n: "yuta_rika" for n in rika.OWN_FILE})
VANISH = 8   # ab:pose of a creature shrinking away before it is removed
# Companions: creatures that stay and fight beside their summoner (main.js PET). name -> health. They can be hurt
# (by the other team only: main.js cancels friendly fire) and die; the rest of the creatures are effects that take no
# damage. All creatures are flown by the script; ab:move (synced) is true while a companion walks, so the walk cycle
# (spec["walk"]) plays from it by default, and ab:pose plays its moves: 1 atk1, 2 atk2, 3 special.
COMPANIONS = {
    "divine_dog_black": 110, "divine_dog_white": 110, "divine_dog_totality": 260, "nue": 90, "toad": 110,
    "round_deer": 150, "piercing_ox": 170, "tiger_funeral": 150, "mahoraga": 1000,
    "great_serpent": 160, "max_elephant": 240, "rabbit_escape": 12,  # the technique-like ones: a few seconds each
    "igris": 300, "beru": 280, "tank": 340, "shadow_soldier": 80,
    "rika": 900,
}
PET_IMMUNE = ("fall", "suffocation", "drowning", "fire", "fire_tick", "lava", "magma", "freezing", "fly_into_wall", "contact")


def creature_geometry(name):
    spec = CREATURES[name]
    geo, img = export_model(f"creature_{name}", spec["fn"])
    cg = geo["minecraft:geometry"][0]
    k = spec["size"]
    g = {"description": dict(cg["description"], identifier=f"geometry.ab.{name}"), "bones": transformed_bones(cg, k, [0, 0, 0])}
    g["description"].update(visible_bounds(g, margin=4.0))
    return {"format_version": "1.12.0", "minecraft:geometry": [g]}, img


def creature_glow(name):
    """The parts of a creature that glow (spec["glow_fn"]: eyes, runes, trims), or None: a second geometry with the
    same bones, so the same animations move it, drawn by a second render controller that ignores the light."""
    spec = CREATURES[name]
    if not spec.get("glow_fn"):
        return None
    geo, img = export_model(f"creature_{name}_glow", spec["glow_fn"])
    cg = geo["minecraft:geometry"][0]
    g = {"description": dict(cg["description"], identifier=f"geometry.ab.{name}_glow"), "bones": transformed_bones(cg, spec["size"], [0, 0, 0])}
    g["description"].update(creature_geometry(name)[0]["minecraft:geometry"][0]["description"])
    g["description"].update(identifier=f"geometry.ab.{name}_glow", texture_width=cg["description"]["texture_width"],
                            texture_height=cg["description"]["texture_height"])
    return {"format_version": "1.12.0", "minecraft:geometry": [g]}, img


def creature_box(g):
    xs, ys, zs = [], [], []
    for b in g["bones"]:
        for c in b.get("cubes", []):
            o, s = c["origin"], c["size"]
            xs += [o[0], o[0] + s[0]]; ys += [o[1], o[1] + s[1]]; zs += [o[2], o[2] + s[2]]
    w = min(max(max(xs) - min(xs), max(zs) - min(zs)) / 16, 4.0)
    h = min((max(ys) - max(0.0, min(ys))) / 16, 8.0)
    return {"width": round(max(0.4, w * 0.8), 2), "height": round(max(0.4, h), 2)}


def creature_animations(name):
    spec = CREATURES[name]
    k = spec["size"]
    A = {}
    base = {"body": {"position": [0, f"{_sin(120, round(0.6 * k, 3))}", 0]},
            "head": {"rotation": [_sin(70, 2), _sin(45, 4), 0]},
            "rightArm": {"rotation": [_sin(90, 3), 0, 0]}, "leftArm": {"rotation": [f"-{_sin(90, 3)}", 0, 0]},
            "jaw": {"rotation": [f"6 + {_sin(60, 3)}", 0, 0]}, "wheel": {"rotation": [0, f"{LT} * 30.0", 0]}}
    bones = {b["name"] for b in creature_geometry(name)[0]["minecraft:geometry"][0]["bones"]}
    loops = spec.get("loops", [])
    if not set(loops) & {"flap", "trot", "palms", "idle"} and "idle" not in spec.get("anims", {}):  # (a creature with its own idle loop has no base)
        A["base"] = {"loop": True, "bones": {b: v for b, v in base.items() if b in bones}}
    s0, t1 = spec.get("start", 0.1), spec.get("appear", 0.45)
    A["appear"] = {"loop": "hold_on_last_frame", "animation_length": t1, "bones": {"root": {"scale": {"0.0": [s0] * 3, str(t1): [1, 1, 1]}}}}
    if spec.get("blade"):  # Mahoraga: the Sword of Extermination slides out of its forearm as it appears (then back in)
        A["appear"]["bones"]["sword"], A["appear"]["animation_length"] = maho_anims.creature_appear(t1)
    A["vanish"] = {"loop": "hold_on_last_frame", "animation_length": 0.4, "bones": {"root": {"scale": {"0.0": [1, 1, 1], "0.4": [0.05, 0.05, 0.05]}}}}
    f = round(0.5 * k, 3)
    if "flap" in loops:  # crow: full wingbeats - the tip lags and folds
        A["flap"] = {"loop": True, "bones": {
            "rightWing": {"rotation": [0, _sin(1000, 6), f"8 + {_sin(1000, 42)}"]},
            "leftWing": {"rotation": [0, f"-{_sin(1000, 6)}", f"-8 - {_sin(1000, 42)}"]},
            "rightWingTip": {"rotation": [0, 0, _sin(1000, 30, -70.0)]},
            "leftWingTip": {"rotation": [0, 0, f"-{_sin(1000, 30, -70.0)}"]},
            "body": {"position": [0, f"-{_sin(1000, f)}", 0], "rotation": [_sin(1000, 3), 0, 0]},
            "head": {"rotation": [f"-{_sin(1000, 3)}", _sin(90, 12), 0]},
            "tails": {"rotation": [_sin(300, 8), _sin(170, 6), 0]}}}
    if "trot" in loops:  # four legs in a trot, the body bouncing, the tail wagging
        A["trot"] = {"loop": True, "bones": {
            "rightArm": {"rotation": [_sin(600, 32), 0, 0]}, "leftArm": {"rotation": [f"-{_sin(600, 32)}", 0, 0]},
            "rightLeg": {"rotation": [f"-{_sin(600, 28)}", 0, 0]}, "leftLeg": {"rotation": [_sin(600, 28), 0, 0]},
            "body": {"position": [0, f"math.abs(math.sin({LT} * 600.0)) * {round(0.6 * k, 3)}", 0]},
            "head": {"rotation": [_sin(1200, 4), 0, 0]},
            "tails": {"rotation": [0, _sin(900, 28), 0]},
            "jaw": {"rotation": [f"10 + {_sin(500, 10)}", 0, 0]}}}
    if "roll" in loops:  # the yo-yo spinning on its axle
        A["roll"] = {"loop": True, "bones": {"body": {"rotation": [f"{LT} * 1440.0", 0, 0]}}}
    if "flicker" in loops:  # flames streaming off the fist
        A["flicker"] = {"loop": True, "bones": {
            "tails": {"rotation": [0, 0, f"{LT} * 220.0"], "scale": [f"1.0 + {_sin(1700, 0.12)}", f"1.0 + {_sin(1700, 0.12)}", f"1.0 + {_sin(1300, 0.2)}"]},
            "body": {"scale": [f"1.0 + {_sin(1100, 0.03)}"] * 3}}}
    if "coil" in loops:  # the dragon's body undulating, its jaws working
        A["coil"] = {"loop": True, "bones": {
            "body": {"rotation": [_sin(80, 3), _sin(60, 8), _sin(70, 3)], "position": [0, _sin(80, round(0.8 * k, 3)), 0]},
            "head": {"rotation": [_sin(90, 5), _sin(55, 10), 0]},
            "jaw": {"rotation": [f"10 + {_sin(120, 8)}", 0, 0]},
            "rightArm": {"rotation": [_sin(100, 12), 0, 0]}, "leftArm": {"rotation": [f"-{_sin(100, 12)}", 0, 0]}}}
    if "palms" in loops:  # the Bodhisattva's palms raining down, one after the other
        A["palms"] = {"loop": True, "bones": {
            "rightArm": {"rotation": [f"-55 + {_sin(1400, 38)}", 0, 0]},
            "leftArm": {"rotation": [f"-55 - {_sin(1400, 38)}", 0, 0]},
            "body": {"rotation": [4, _sin(700, 3), 0], "position": [0, _sin(120, round(0.4 * k, 3)), 0]},
            "head": {"rotation": [_sin(60, 1.5), 0, 0]}}}
    P = {
        "swing": {"loop": "hold_on_last_frame", "animation_length": 0.6, "bones": {
            "rightArm": {"rotation": {"0.0": [0, 0, 0], "0.25": [-150, 0, 0], "0.3": [-170, 0, 0], "0.45": [20, 0, 0], "0.6": [10, 0, 0]}},
            "body": {"rotation": {"0.0": [0, 0, 0], "0.25": [-8, 0, 0], "0.45": [12, 0, 0]}}}},
        "bite": {"loop": "hold_on_last_frame", "animation_length": 0.7, "bones": {
            "head": {"rotation": {"0.0": [0, 0, 0], "0.25": [-22, 0, 0], "0.45": [14, 0, 0], "0.7": [4, 0, 0]}},
            "jaw": {"rotation": {"0.0": [8, 0, 0], "0.25": [42, 0, 0], "0.45": [2, 0, 0], "0.7": [10, 0, 0]}},
            "body": {"rotation": {"0.0": [0, 0, 0], "0.25": [-4, 0, 0], "0.45": [10, 0, 0], "0.7": [4, 0, 0]}}}},
        "leap": {"loop": "hold_on_last_frame", "animation_length": 0.8, "bones": {
            "body": {"position": {"0.0": [0, 0, 0], "0.35": [0, round(14 * k, 2), 0], "0.7": [0, 0, 0]}},
            "head": {"rotation": {"0.0": [0, 0, 0], "0.35": [-15, 0, 0], "0.7": [5, 0, 0]}}}},
        "barrage": {"loop": True, "bones": {  # a storm of punches, fists driving in one after the other
            "rightArm": {"rotation": [f"-85 + {_sin(1800, 30)}", _sin(1800, 8), 0]},
            "leftArm": {"rotation": [f"-85 - {_sin(1800, 30)}", f"-{_sin(1800, 8)}", 0]},
            "body": {"rotation": [6, _sin(1800, 10), 0]}}},
    }
    A.update(spec.get("anims", {}))  # a creature's own animations (its module's spec["anims"]: name -> animation JSON)
    for v, p in spec.get("poses", {}).items():
        A[p] = A.get(p) or P[p]
    return {f"animation.ab.{name}.{k_}": v for k_, v in A.items()}


V2_ANIMS = {}   # Ten Shadows abilities: animations -> RP/animations/ten_shadows_v2.animation.json
V2_CTRLS = {}   # and their pose controllers -> RP/animation_controllers/ten_shadows_v2.animation_controllers.json


def creature_files(name):
    """(BP entity, client entity, render controller, animations, controllers) of one creature."""
    spec = CREATURES[name]
    geo, _ = creature_geometry(name)
    anims = creature_animations(name)
    ident = f"ab:{name}"
    bp = {"format_version": "1.21.60", "minecraft:entity": {
        "description": {"identifier": ident, "is_spawnable": False, "is_summonable": True,
                        "properties": {"ab:pose": {"type": "int", "range": [0, VANISH], "default": 0, "client_sync": True},
                                       "ab:move": {"type": "bool", "default": False, "client_sync": True}}},
        "components": {
            "minecraft:type_family": {"family": ["ab_creature", "inanimate"]},
            "minecraft:collision_box": creature_box(geo["minecraft:geometry"][0]),
            "minecraft:physics": {"has_gravity": False, "has_collision": False},   # flown by the script, like the effects
            "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
            "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
            "minecraft:health": {"value": 20, "max": 20},
            "minecraft:knockback_resistance": {"value": 1.0},
            "minecraft:fire_immune": True,
            "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0, "breathes_water": True},
        },
        "events": {"minecraft:entity_spawned": {"set_property": {"ab:pose": 0}}},
    }}
    if name in COMPANIONS:  # it can be hurt and killed (the script turns the killing blow into its vanish)
        hp = COMPANIONS[name]
        c = bp["minecraft:entity"]["components"]
        c["minecraft:health"] = {"value": hp, "max": hp}
        c["minecraft:damage_sensor"] = {"triggers": [{"cause": k, "deals_damage": "no"} for k in PET_IMMUNE]}
        c["minecraft:type_family"]["family"] = ["ab_creature", "ab_companion", "inanimate"]
    keys = {k.split(".")[-1]: k for k in anims}
    life = f"controller.animation.ab.{name}.life"
    ctrls = {life: {"initial_state": "here", "states": {
        "here": {"animations": ["appear"], "transitions": [{"gone": f"query.property('ab:pose') == {VANISH}"}]},
        "gone": {"animations": ["vanish"], "transitions": [{"here": f"query.property('ab:pose') != {VANISH}"}]}}}}
    lc = spec.get("loop_cond", {})   # a loop that only plays while its condition holds (e.g. the idle: not while walking)
    animate = [({k: lc[k]} if k in lc else k) for k in ("base", *spec.get("loops", [])) if k in keys] + ["life"]
    if "idle" in animate and spec.get("walk") in keys:  # a creature's own idle loop rests while it walks
        animate[animate.index("idle")] = {"idle": "!query.property('ab:move')"}
    if spec.get("walk") in keys:  # its own walk cycle, played while it moves (spec["walk_cond"] overrides the test)
        animate.append({spec["walk"]: spec.get("walk_cond", "query.property('ab:move')")})
    amap = dict(keys)
    amap["life"] = life
    poses = spec.get("poses", {})
    if poses:
        P = "query.property('ab:pose')"
        pc = f"controller.animation.ab.{name}.pose"
        states = {"rest": {"transitions": [{f"p{v}": f"{P} == {v}"} for v in poses], "blend_transition": 0.2}}
        for v, p in poses.items():
            states[f"p{v}"] = {"animations": [p], "transitions": [{"rest": f"{P} != {v}"}], "blend_transition": 0.2}
        ctrls[pc] = {"initial_state": "rest", "states": states}
        amap["pose"] = pc
        animate.append("pose")
    if spec.get("anims_v2"):   # Ten Shadows abilities: animations and a pose controller in files of their own
        for k_, a_ in spec["anims_v2"].items():
            V2_ANIMS[f"animation.ab.{name}.{k_}"] = a_
            amap[k_] = f"animation.ab.{name}.{k_}"
        for k_, to in spec.get("remap", {}).items():
            amap[k_] = amap[to]
        P = "query.property('ab:pose')"
        pc = f"controller.animation.ab.{name}.pose_v2"
        pv = spec["poses_v2"]
        assert all(a_ in amap for a_ in pv.values()), f"{name}: a v2 pose without its animation"
        states = {"rest": {"transitions": [{f"p{v}": f"{P} == {v}"} for v in pv], "blend_transition": 0.2}}
        for v, a_ in pv.items():
            states[f"p{v}"] = {"animations": [a_], "transitions": [{"rest": f"{P} != {v}"}], "blend_transition": 0.2}
        V2_CTRLS[pc] = {"initial_state": "rest", "states": states}
        amap["pose"] = pc
    mat = "entity_alphablend" if spec.get("glow") else "entity_alphatest"
    client = {"format_version": "1.10.0", "minecraft:client_entity": {"description": {
        "identifier": ident,
        "materials": {"default": mat},
        "textures": {"default": f"textures/entity/creature/{name}"},
        "geometry": {"default": f"geometry.ab.{name}"},
        "animations": amap,
        "scripts": {"animate": animate},
        "render_controllers": [f"controller.render.ab.{name}"],
    }}}
    if spec.get("pre"):  # client-side variables (e.g. which weapon a shadow soldier carries)
        client["minecraft:client_entity"]["description"]["scripts"]["pre_animation"] = list(spec["pre"])
    if creature_glow(name):  # its glowing parts: same bones, unlit
        d = client["minecraft:client_entity"]["description"]
        d["textures"]["glow"] = f"textures/entity/creature/{name}_glow"
        d["geometry"]["glow"] = f"geometry.ab.{name}_glow"
        d["render_controllers"].append(f"controller.render.ab.{name}_glow")
    rc = {"geometry": "Geometry.default", "materials": [{"*": "Material.default"}], "textures": ["Texture.default"]}
    if spec.get("glow"):
        rc["ignore_lighting"] = True
    return bp, client, rc, anims, ctrls


def build_creatures(RP, BP, rc_all, an_all, ac_all):
    tdir = os.path.join(RP, "textures", "entity", "creature")
    os.makedirs(tdir, exist_ok=True)
    os.makedirs(os.path.join(RP, "animation_controllers"), exist_ok=True)
    own = {}
    for name in CREATURES:
        geo, img = creature_geometry(name)
        bp, client, rc, anims, ctrls = creature_files(name)
        with open(os.path.join(RP, "models", "entity", f"creature_{name}.geo.json"), "w") as f:
            json.dump(geo, f, indent=1)
        img.save(os.path.join(tdir, f"{name}.png"))
        with open(os.path.join(BP, "entities", f"creature_{name}.json"), "w") as f:
            json.dump(bp, f, indent=1)
        with open(os.path.join(RP, "entity", f"creature_{name}.entity.json"), "w") as f:
            json.dump(client, f, indent=1)
        rc_all[f"controller.render.ab.{name}"] = rc
        glow = creature_glow(name)
        if glow:
            with open(os.path.join(RP, "models", "entity", f"creature_{name}_glow.geo.json"), "w") as f:
                json.dump(glow[0], f, indent=1)
            glow[1].save(os.path.join(tdir, f"{name}_glow.png"))
            rc_all[f"controller.render.ab.{name}_glow"] = {"geometry": "Geometry.glow", "materials": [{"*": "Material.default"}],
                                                           "textures": ["Texture.glow"], "ignore_lighting": True}
        topic = OWN_FILE.get(name)
        if topic:  # a group with animation files of its own, so one bad file cannot stop the others (nor grow ab.animation.json)
            for k_ in [k_ for k_ in an_all if k_.startswith(f"animation.ab.{name}.")]:
                del an_all[k_]
            own.setdefault(topic, ({}, {}))
            own[topic][0].update(anims)
            own[topic][1].update(ctrls)
        else:
            an_all.update(anims)
            ac_all.update(ctrls)
    for topic, (anims, ctrls) in own.items():
        with open(os.path.join(RP, "animations", f"{topic}.animation.json"), "w") as f:
            json.dump({"format_version": "1.10.0", "animations": anims}, f, indent=1)
        with open(os.path.join(RP, "animation_controllers", f"{topic}.animation_controllers.json"), "w") as f:
            json.dump({"format_version": "1.10.0", "animation_controllers": ctrls}, f, indent=1)
    _write_v2(RP, BP)


def _write_v2(RP, BP):
    """The Ten Shadows' ability animations, pose controllers and flat effects, each in files of their own (a bad file
    cannot stop the 2.1.4 animations)."""
    import shiki_fx  # the Ten Shadows' flat 2D effects (water, pink lightning, the healing glow): entities of their own
    fx_rc, fx_an = {}, {}
    shiki_fx.build(RP, BP, fx_rc, fx_an)
    for path, key, data in ((os.path.join(RP, "animations", "ten_shadows_v2.animation.json"), "animations", V2_ANIMS),
                            (os.path.join(RP, "animations", "shiki_fx.animation.json"), "animations", fx_an),
                            (os.path.join(RP, "animation_controllers", "ten_shadows_v2.animation_controllers.json"),
                             "animation_controllers", V2_CTRLS),
                            (os.path.join(RP, "render_controllers", "shiki_fx.render_controllers.json"), "render_controllers", fx_rc)):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            json.dump({"format_version": "1.10.0", key: data}, f, indent=1)


def _scale(cfg):
    assert not cfg.get("form_scale"), "a Susanoo owner with a scale per form"
    return cfg.get("scale", 1.0)


def script_constants(main_js, fighters):
    """The numbers main.js must agree with (asserted by the build)."""
    src = open(main_js, encoding="utf-8").read()
    want = {
        "TOAD_RIDE": str(toad_ride()),
        # per Susanoo owner: the highest stage in each form, and how high each stage holds him (blocks)
        "SUS_CAP": "{ " + ", ".join(f'"ab:{f}": [' + ", ".join(str(SUSANOO_FORMS[f].get(g, 0)) for g in fighters[f]["geo"]) + "]"
                                    for f in sorted(SUSANOO_FORMS)) + " }",
        "SUS_LIFT": "{ " + ", ".join(f'"ab:{f}": [0, ' + ", ".join(str(_num(stage_frame(f, n, _scale(fighters[f]))[1])) for n in range(1, sus_top(f) + 1)) + "]"
                                     for f in sorted(SUSANOO_FORMS)) + " }",
        "SUS_PERFECT": str(SUS_PERFECT),
        "TOAD_SIZE": str(_num(TOAD_SIZE)),
        # the fighters that have the ab:summon property
        "CONSTRUCT_FIGHTERS": "new Set([" + ", ".join(f'"ab:{f}"' for f in sorted({*SUSANOO_FORMS, *KURAMA_FORMS, *TOAD_FORMS})) + "])",
    }
    bad = [f"const {k} = {v};" for k, v in want.items() if f"const {k} = {v};" not in src]
    assert not bad, f"main.js must declare: {bad}"
