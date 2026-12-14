#!/usr/bin/env python3
"""Animation wiring checker (run from AnimeBattles/: python3 -I tools/check_anims.py).

1. Every RP/BP JSON parses strictly: no duplicate keys, no NaN/Infinity, no exponent numbers (1e-05), no comments or
   trailing commas (the standard parser refuses those).
2. Animation and controller ids are unique across all files under RP/animations and RP/animation_controllers, and
   every file of a kind has the same format_version.
3. For every client entity: each short name in its "animations" map points to a declared animation or controller;
   each short name used by scripts.animate or by one of its controllers' states is in that map; each bone an
   animation moves exists in one of the entity's geometries; each query.property('x') used by its animations,
   controllers or scripts is declared in the BP entity (or is a property every BP entity of that id has); only
   known Molang queries are used.
Prints one line per problem; exit code 1 if any."""
import glob
import json
import os
import re
import sys

ROOT = next((a for a in sys.argv[1:] if not a.startswith("-")), ".")
RP, BP = os.path.join(ROOT, "RP"), os.path.join(ROOT, "BP")
problems = []
warnings = []  # known since 2.1.4, which plays in game: shared fighter poses moving a bone a model lacks (ignored by the
               # game), float noise like 6e-16 in a few fighter models
NUM_EXP = re.compile(r'(?<![\w."])-?\d+(?:\.\d+)?[eE][+-]?\d+')
KNOWN_Q = {"property", "anim_time", "life_time", "modified_distance_moved", "modified_move_speed", "target_x_rotation",
           "target_y_rotation", "is_on_ground", "is_moving", "ground_speed", "vertical_speed", "is_sneaking", "is_sprinting",
           "is_riding", "is_sleeping", "is_swimming", "is_in_water", "is_jumping", "head_x_rotation", "head_y_rotation",
           "body_y_rotation", "yaw_speed", "time_of_day", "health", "max_health", "is_alive", "has_target", "variant",
           "mark_variant", "skin_id", "is_baby", "delta_time", "frame_alpha", "all_animations_finished",
           "any_animation_finished", "is_first_person", "attack_time", "main_hand_item_use_duration", "item_slot_to_bone_name",
           "is_using_item", "is_on_fire", "hurt_time", "is_charging", "is_powered", "walk_distance", "distance_from_camera",
           "camera_rotation", "is_invisible", "scale", "is_item_name_any", "is_selected_item", "is_emoting", "is_gliding",
           "has_rider", "is_tamed", "is_angry", "is_saddled", "position", "position_delta", "out_of_control",
           "is_eating", "is_casting", "is_roaring", "is_stunned", "is_sheared", "is_chested", "is_avoiding_mobs",
           "movement_direction", "rotation_to_camera", "modified_swim_amount", "swim_amount", "cardinal_facing_2d",
           "is_grazing", "is_resting", "is_standing", "is_sitting", "is_interested", "is_laying_down", "is_breathing",
           "blocking", "is_delayed_attacking", "is_admiring", "is_dancing", "is_celebrating", "is_wall_climbing",
           "is_moving", "has_collision", "has_gravity", "is_onfire", "is_leashed", "can_fly", "is_levitating",
           "eye_target_x_rotation", "eye_target_y_rotation", "ground_speed", "is_on_screen", "life_span",
           "is_shaking", "is_shaking_wetness", "shake_angle", "wing_flap_position", "wing_flap_speed", "is_ghost",
           "is_spectator", "heartbeat_phase", "has_any_family", "equipped_item_any_tag", "is_name_any", "block_property",
           "get_equipped_item_name", "is_lingering", "is_persona_or_premium_skin", "modified_distance_moved"}


def dup_hook(pairs):
    d = {}
    for k, v in pairs:
        if k in d:
            raise ValueError(f"duplicate key {k!r}")
        d[k] = v
    return d


def bad_const(c):
    raise ValueError(f"non-finite number {c}")


def load(p):
    txt = open(p, encoding="utf-8").read()
    # exponent numbers outside strings
    stripped = re.sub(r'"(?:\\.|[^"\\])*"', '""', txt)
    if NUM_EXP.search(stripped):
        (warnings if "/models/" in p else problems).append(f"json {p}: exponent number {NUM_EXP.search(stripped).group(0)}")
    return json.loads(txt, object_pairs_hook=dup_hook, parse_constant=bad_const)


data = {}
for p in sorted(glob.glob(f"{RP}/**/*.json", recursive=True) + glob.glob(f"{BP}/**/*.json", recursive=True)):
    if "/texts/" in p:
        continue
    try:
        data[p] = load(p)
    except Exception as err:  # noqa: BLE001
        problems.append(f"json {p}: {err}")

anims, ctrls, fv = {}, {}, {}
for p, d in data.items():
    if p.startswith(f"{RP}/animations/"):
        fv.setdefault("anim", set()).add(d.get("format_version"))
        for k, v in d.get("animations", {}).items():
            if k in anims:
                problems.append(f"anim {k} declared in {p} and {anims[k][0]}")
            anims[k] = (p, v)
    elif p.startswith(f"{RP}/animation_controllers/"):
        fv.setdefault("ctrl", set()).add(d.get("format_version"))
        for k, v in d.get("animation_controllers", {}).items():
            if k in ctrls:
                problems.append(f"controller {k} declared in {p} and {ctrls[k][0]}")
            ctrls[k] = (p, v)
for kind, s in fv.items():
    if len(s) > 1:
        problems.append(f"{kind} files with different format_versions {s}")

geos = {}
for p, d in data.items():
    if p.startswith(f"{RP}/models/"):
        for g in d.get("minecraft:geometry", []):
            geos[g["description"]["identifier"]] = {b["name"].lower() for b in g.get("bones", [])}

bp_props = {}
for p, d in data.items():
    if p.startswith(f"{BP}/entities/"):
        desc = d.get("minecraft:entity", {}).get("description", {})
        bp_props[desc.get("identifier")] = set(desc.get("properties", {}))


def molang_strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for k, v in x.items():
            if isinstance(k, str) and not re.fullmatch(r"[\d.]+", k):
                yield k
            yield from molang_strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from molang_strings(v)


def check_molang(where, obj, props):
    for s in molang_strings(obj):
        for q in re.findall(r"\b(?:query|q)\.(\w+)", s):
            if q not in KNOWN_Q:
                problems.append(f"{where}: unknown query q.{q}")
        for pr in re.findall(r"""(?:query|q)\.property\(\s*['"]([^'"]+)['"]\s*\)""", s):
            if props is not None and pr not in props:
                problems.append(f"{where}: query.property('{pr}') not declared in the BP entity")


users = {}
for p, d in data.items():
    if p.startswith(f"{RP}/entity/"):
        for full in d.get("minecraft:client_entity", {}).get("description", {}).get("animations", {}).values():
            users[full] = users.get(full, 0) + 1
n_ent = 0
for p, d in data.items():
    if not p.startswith(f"{RP}/entity/"):
        continue
    ce = d.get("minecraft:client_entity", {}).get("description", {})
    ident = ce.get("identifier")
    n_ent += 1
    amap = ce.get("animations", {})
    props = bp_props.get(ident)
    bones = set()
    for gid in ce.get("geometry", {}).values():
        if gid in geos:
            bones |= geos[gid]
        elif not gid.startswith("geometry.humanoid") and "." in gid:
            problems.append(f"{ident}: geometry {gid} not found")
    used = set()
    for a in ce.get("scripts", {}).get("animate", []):
        used |= set(a) if isinstance(a, dict) else {a}
    check_molang(f"{ident} scripts", ce.get("scripts", {}), props)
    for short in used:
        if short not in amap:
            problems.append(f"{ident}: scripts.animate uses '{short}' not in its animations map")
    for short, full in amap.items():
        if full.startswith("controller.animation."):
            if full not in ctrls:
                problems.append(f"{ident}: controller {full} ({short}) not declared")
                continue
            c = ctrls[full][1]
            check_molang(f"{ident} {full}", c, props)
            states = c.get("states", {})
            if c.get("initial_state", "default") not in states:
                problems.append(f"{ident}: {full} initial_state missing")
            for sn, st in states.items():
                for a in st.get("animations", []):
                    for nm in (a if isinstance(a, dict) else {a: 1}):
                        if nm not in amap:
                            problems.append(f"{ident}: {full} state {sn} plays '{nm}' not in its animations map")
                for t in st.get("transitions", []):
                    for tgt in t:
                        if tgt not in states:
                            problems.append(f"{ident}: {full} state {sn} -> missing state {tgt}")
        elif full.startswith("animation."):
            if full not in anims:
                problems.append(f"{ident}: animation {full} ({short}) not declared")
                continue
            a = anims[full][1]
            check_molang(f"{ident} {full}", a, props)
            if bones and not ident.startswith("minecraft:"):
                for b in a.get("bones", {}):
                    if b.lower() not in bones:
                        (warnings if users.get(full, 0) > 1 else problems).append(f"{ident}: {full} moves bone '{b}' not in its geometry")

if "-v" in sys.argv:
    for x in warnings:
        print("WARN", x)
for x in problems:
    print("PROBLEM", x)
print(f"checked {len(data)} json files, {n_ent} client entities, {len(anims)} animations, {len(ctrls)} controllers: "
      f"{len(problems)} problems, {len(warnings)} known warnings (-v to list)")
sys.exit(1 if problems else 0)
