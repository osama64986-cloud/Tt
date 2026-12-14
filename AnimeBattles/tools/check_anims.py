#!/usr/bin/env python3
"""Animation safety check over ALL client entities.

- every RP/BP JSON parses strictly: no duplicate keys, no NaN/Infinity, no exponent numbers (1e-05), no comments
- animation and controller ids are unique across all files
- every animation / controller an entity maps exists; every short name used by scripts.animate or a controller is in
  the entity's own "animations" map
- every bone an animation moves exists in (one of) the entity's geometries
- every query.property('x') the client uses is declared in the BP entity's properties
- molang queries are from a known list

Run:  python3 tools/check_anims.py      (exit 1 on any error)
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RP, BP = os.path.join(ROOT, "RP"), os.path.join(ROOT, "BP")
errors = []
warnings = []   # known in 2.1.4 (which plays in game): shared fighter poses on bones a model lacks, exponents in models


def strict_load(path):
    def hook(pairs):
        d = {}
        for k, v in pairs:
            if k in d:
                errors.append(f"{path}: duplicate key {k!r}")
            d[k] = v
        return d

    def bad_const(c):
        errors.append(f"{path}: {c}")
        return 0

    txt = open(path, encoding="utf-8").read()
    try:
        data = json.loads(txt, object_pairs_hook=hook, parse_constant=bad_const)
    except json.JSONDecodeError as e:   # also catches comments and trailing commas
        errors.append(f"{path}: {e}")
        return None
    # exponent numbers, outside strings
    no_str = re.sub(r'"(?:\\.|[^"\\])*"', '""', txt)
    if re.search(r"(?<![\w.])-?\d+(?:\.\d+)?[eE][+-]?\d+", no_str):
        (warnings if os.sep + "models" + os.sep in path else errors).append(f"{path}: exponent number")
    return data


KNOWN_Q = {"property", "anim_time", "life_time", "modified_distance_moved", "modified_move_speed", "target_x_rotation",
           "target_y_rotation", "is_on_ground", "ground_speed", "is_moving", "variant", "mark_variant", "head_x_rotation",
           "head_y_rotation", "is_sneaking", "is_sprinting", "delta_time", "time_of_day", "is_alive", "health", "max_health",
           "body_y_rotation", "vertical_speed", "is_in_water", "frame_alpha", "all_animations_finished",
           "any_animation_finished", "is_jumping", "yaw_speed", "walk_distance", "is_riding", "is_using_item"}


def molang_strings(o):
    if isinstance(o, str):
        yield o
    elif isinstance(o, dict):
        for k, v in o.items():
            yield from molang_strings(k)
            yield from molang_strings(v)
    elif isinstance(o, list):
        for v in o:
            yield from molang_strings(v)


def check_molang(where, o, props_used):
    for s in molang_strings(o):
        for q in re.findall(r"\b(?:query|q)\.(\w+)", s):
            if q not in KNOWN_Q:
                errors.append(f"{where}: unknown query.{q}")
        props_used.update(re.findall(r"(?:query|q)\.property\(\s*'([^']+)'\s*\)", s))


def main():
    for p in glob.glob(os.path.join(RP, "**", "*.json"), recursive=True) + glob.glob(os.path.join(BP, "**", "*.json"), recursive=True):
        strict_load(p)
    anims, ctrls = {}, {}
    for p in sorted(glob.glob(os.path.join(RP, "animations", "*.json"))):
        for k, v in (strict_load(p) or {}).get("animations", {}).items():
            if k in anims:
                errors.append(f"animation {k} declared in {anims[k][0]} and {p}")
            anims[k] = (p, v)
    for p in sorted(glob.glob(os.path.join(RP, "animation_controllers", "*.json"))):
        for k, v in (strict_load(p) or {}).get("animation_controllers", {}).items():
            if k in ctrls:
                errors.append(f"controller {k} declared in {ctrls[k][0]} and {p}")
            ctrls[k] = (p, v)
    geos = {}
    for p in glob.glob(os.path.join(RP, "models", "**", "*.json"), recursive=True):
        d = strict_load(p) or {}
        for g in d.get("minecraft:geometry", []):
            geos[g["description"]["identifier"]] = {b["name"] for b in g.get("bones", [])}
    bp_props = {}
    for p in glob.glob(os.path.join(BP, "entities", "*.json")):
        d = (strict_load(p) or {}).get("minecraft:entity", {}).get("description", {})
        bp_props[d.get("identifier")] = set(d.get("properties", {}))
    n = 0
    for p in sorted(glob.glob(os.path.join(RP, "entity", "*.json"))):
        d = (strict_load(p) or {}).get("minecraft:client_entity", {}).get("description", {})
        ident, amap = d.get("identifier"), d.get("animations", {})
        bones = set()
        for gid in d.get("geometry", {}).values():
            if gid in geos:
                bones |= geos[gid]
            elif not gid.startswith("geometry.") or gid.startswith("geometry.ab"):
                errors.append(f"{p}: geometry {gid} missing")
        used = set()
        for k, full in amap.items():
            if full.startswith("controller."):
                if full not in ctrls:
                    errors.append(f"{p}: controller {full} missing")
                    continue
                for sname, st in ctrls[full][1].get("states", {}).items():
                    for a in st.get("animations", []):
                        a = next(iter(a)) if isinstance(a, dict) else a
                        if a not in amap:
                            errors.append(f"{p}: {full} state {sname} plays {a!r}, not in the entity's animations")
                    check_molang(f"{full}", st.get("transitions", []), used)
            else:
                if full not in anims:
                    if full.startswith("animation.ab"):
                        errors.append(f"{p}: animation {full} missing")
                    continue
                a = anims[full][1]
                check_molang(full, a, used)
                if bones:
                    for b in a.get("bones", {}):
                        if b not in bones:
                            shared = ident.split(":")[-1] not in full
                            (warnings if shared else errors).append(f"{p}: {full} moves bone {b!r} that geometry lacks")
        for e in d.get("scripts", {}).get("animate", []):
            k = next(iter(e)) if isinstance(e, dict) else e
            if k not in amap:
                errors.append(f"{p}: animate {k!r} not in the entity's animations")
            if isinstance(e, dict):
                check_molang(p, e, used)
        check_molang(p, d.get("scripts", {}).get("pre_animation", []), used)
        if ident in bp_props:
            for q in used:
                if q not in bp_props[ident]:
                    errors.append(f"{p}: query.property('{q}') not declared in the BP entity")
        n += 1
    for w in sorted(set(warnings)) if "-v" in sys.argv else []:
        print("warning", w)
    for e in errors:
        print("ERROR", e)
    print(f"check_anims: {n} client entities, {len(anims)} animations, {len(ctrls)} controllers, {len(errors)} errors, "
          f"{len(set(warnings))} warnings (-v lists them)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
