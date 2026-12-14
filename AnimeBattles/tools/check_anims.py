#!/usr/bin/env python3
"""Strict check of every client entity's animations (run after each change to RP/ or BP/entities).

- every RP/BP json parses strictly: no duplicate keys, no NaN/Infinity, no exponent numbers
- animation ids are unique across RP/animations/*.json, controller ids across RP/animation_controllers/*.json
- each short name in scripts.animate / controller states exists in the entity's "animations" map
- each animation / controller id in the map exists; each bone an animation moves exists in one of the entity's geometries
- each query.property('x') used by the entity (scripts, its animations, its controllers) is declared in its BP entity
- only known queries are used
"""
import json, re, glob, os, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
errs, warns = [], []

def strict(path):
    def hook(pairs):
        seen = {}
        for k, v in pairs:
            if k in seen: errs.append(f"{path}: duplicate key {k!r}")
            seen[k] = v
        return seen
    def bad(c): errs.append(f"{path}: non-finite number {c}")
    txt = open(path, encoding="utf-8").read()
    try:
        d = json.loads(txt, object_pairs_hook=hook, parse_constant=bad)
    except Exception as ex:
        errs.append(f"{path}: {ex}"); return None
    if re.search(r'(?<![\w."])-?\d+(\.\d+)?[eE][-+]?\d+', re.sub(r'"(?:\\.|[^"\\])*"', '""', txt)):
        # exponents in geometry (old generated models) load fine; in animations/controllers/entities they are errors
        (warns if "/models/" in path else errs).append(f"{os.path.relpath(path, ROOT)}: exponent number")
    return d

def P(*a): return os.path.join(ROOT, *a)

_seen = {}
_strict = strict
def strict(path):  # each file parsed (and reported) once
    path = os.path.normpath(path)
    if path not in _seen: _seen[path] = _strict(path)
    return _seen[path]
for f in sorted(glob.glob(P("RP", "**", "*.json"), recursive=True) + glob.glob(P("BP", "entities", "*.json"))):
    strict(f)

anims, ctrls, geos = {}, {}, {}
for f in sorted(glob.glob(P("RP", "animations", "*.json"))):
    d = strict(f) or {}
    for k, v in d.get("animations", {}).items():
        if k in anims: errs.append(f"animation {k} declared twice ({os.path.basename(anims[k][0])}, {os.path.basename(f)})")
        anims[k] = (f, v)
for f in sorted(glob.glob(P("RP", "animation_controllers", "*.json"))):
    d = strict(f) or {}
    for k, v in d.get("animation_controllers", {}).items():
        if k in ctrls: errs.append(f"controller {k} declared twice")
        ctrls[k] = (f, v)
for f in sorted(glob.glob(P("RP", "models", "**", "*.json"), recursive=True)):
    d = strict(f) or {}
    for g in d.get("minecraft:geometry", []):
        geos[g["description"]["identifier"]] = {b["name"] for b in g.get("bones", [])}

props = {}
for f in glob.glob(P("BP", "entities", "*.json")):
    d = strict(f) or {}
    desc = d.get("minecraft:entity", {}).get("description", {})
    props[desc.get("identifier")] = set(desc.get("properties", {}).keys())

KNOWN_Q = {"property", "anim_time", "life_time", "modified_distance_moved", "modified_move_speed", "is_on_ground",
           "target_x_rotation", "target_y_rotation", "delta_time", "is_moving", "ground_speed", "is_alive",
           "is_in_water", "is_sneaking", "is_sprinting", "time_stamp", "frame_alpha", "head_x_rotation",
           "head_y_rotation", "body_y_rotation", "is_baby", "time_of_day", "is_jumping", "vertical_speed",
           "walk_distance", "all_animations_finished", "any_animation_finished", "variant", "mark_variant",
           "health", "max_health", "is_riding", "is_using_item", "yaw_speed", "is_first_person", "is_invisible",
           "has_target", "is_on_fire", "is_swimming", "skin_id", "is_gliding", "camera_rotation", "eye_target_x_rotation",
           "eye_target_y_rotation", "is_ghost", "is_delayed_attacking", "is_charging", "is_casting"}

def exprs(o):
    if isinstance(o, str): yield o
    elif isinstance(o, dict):
        for k, v in o.items(): yield k; yield from exprs(v)
    elif isinstance(o, list):
        for v in o: yield from exprs(v)

def check_expr(where, s, eprops):
    for q in re.findall(r'\b(?:query|q)\.(\w+)', s):
        if q not in KNOWN_Q: errs.append(f"{where}: unknown query.{q}")
    for pn in re.findall(r"(?:query|q)\.property\(\s*'([^']+)'", s):
        if eprops is not None and pn not in eprops: errs.append(f"{where}: query.property('{pn}') not declared in BP entity")

def anim_bones(v):
    return set(v.get("bones", {}).keys())

users = {}
for f in glob.glob(P("RP", "entity", "*.json")):
    for aid in json.load(open(f))["minecraft:client_entity"]["description"].get("animations", {}).values():
        users[aid] = users.get(aid, 0) + 1
n_ent = 0
for f in sorted(glob.glob(P("RP", "entity", "*.json"))):
    d = strict(f)
    if not d: continue
    desc = d["minecraft:client_entity"]["description"]
    ident = desc["identifier"]; name = os.path.basename(f); n_ent += 1
    eprops = props.get(ident)
    if eprops is None: warns.append(f"{name}: no BP entity for {ident}")
    amap = desc.get("animations", {})
    gbones = set()
    for gid in desc.get("geometry", {}).values():
        if gid not in geos: errs.append(f"{name}: geometry {gid} missing")
        else: gbones |= geos[gid]
    sc = desc.get("scripts", {})
    for key in ("pre_animation", "initialize"):
        for s in sc.get(key, []): check_expr(name, s, eprops)
    for it in sc.get("animate", []):
        if isinstance(it, str): short, cond = it, None
        else: (short, cond), = it.items()
        if short not in amap: errs.append(f"{name}: animate '{short}' not in animations map")
        if cond: check_expr(name, cond, eprops)
    for short, aid in amap.items():
        if aid.startswith("controller."):
            if aid not in ctrls: errs.append(f"{name}: controller {aid} missing"); continue
            c = ctrls[aid][1]; states = c.get("states", {})
            if c.get("initial_state", "default") not in states: errs.append(f"{name}: {aid} initial state missing")
            for sn, st in states.items():
                for a in st.get("animations", []):
                    s2 = a if isinstance(a, str) else next(iter(a))
                    if s2 not in amap: errs.append(f"{name}: {aid}/{sn} plays '{s2}' not in animations map")
                for t in st.get("transitions", []):
                    (to, cond), = t.items()
                    if to not in states: errs.append(f"{name}: {aid}/{sn} -> missing state {to}")
                    check_expr(f"{name}:{aid}", cond, eprops)
        else:
            if aid not in anims: errs.append(f"{name}: animation {aid} missing"); continue
            v = anims[aid][1]
            for s in exprs(v): check_expr(f"{name}:{aid}", s, eprops)
            if gbones:
                miss = anim_bones(v) - gbones
                # a SHARED animation may move a bone some rigs lack (ignored by the game); one of the entity's own may not
                if miss: (warns if users.get(aid, 0) > 1 else errs).append(f"{name}: {aid} moves bones not in geometry: {sorted(miss)}")

for e in errs: print("ERROR", e)
if "-v" in sys.argv:
    for w in warns: print("warn ", w)
print(f"check_anims: {n_ent} client entities, {len(anims)} animations, {len(ctrls)} controllers, {len(errs)} errors, {len(warns)} warnings (-v)")
sys.exit(1 if errs else 0)
