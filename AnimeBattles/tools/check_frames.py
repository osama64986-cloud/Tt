#!/usr/bin/env python3
"""Frozen-frame check for the Ten Shadows and the domain entities (tools/domains.py, shrine_domain.py: every state of their controllers): samples every animation a shikigami plays (idle, walk, appear, vanish and
each pose) at several times and reports any whose bone transforms come out identical in every sample (= frozen).

Molang is evaluated with a small translator (anim_time / life_time = t, distance moved = t * 4, properties = 0).
Run:  python3 tools/check_frames.py      (exit 1 if one is frozen)
"""
import glob
import json
import math
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RP = os.path.join(ROOT, "RP")
NAMES = ["divine_dog_white", "divine_dog_black", "divine_dog_totality", "nue", "toad", "great_serpent", "max_elephant",
         "rabbit_escape", "round_deer", "piercing_ox", "tiger_funeral", "rika", "rika_arm"]
DOMAINS = ["domain_void", "domain_shrine", "domain_love"]   # each of their stages must move


def molang(expr, t):
    s = expr.lower()
    s = re.sub(r"(query|q)\.property\([^)]*\)", "0", s)
    s = re.sub(r"(query|q)\.(anim_time|life_time)", f"({t})", s)
    s = re.sub(r"(query|q)\.modified_distance_moved", f"({t * 4})", s)
    s = re.sub(r"(query|q)\.modified_move_speed", "0.6", s)
    s = re.sub(r"(query|q)\.\w+", "0", s)
    s = s.replace("math.sin", "_sin").replace("math.cos", "_cos").replace("math.", "_m_")
    env = {"_sin": lambda d: math.sin(math.radians(d)), "_cos": lambda d: math.cos(math.radians(d)),
           "_m_abs": abs, "_m_min": min, "_m_max": max, "_m_clamp": lambda v, a, b: max(a, min(b, v)),
           "_m_pow": pow, "_m_sqrt": math.sqrt, "_m_floor": math.floor, "_m_mod": math.fmod, "_m_pi": math.pi}
    s = re.sub(r"(\S+)\s*\?\s*(\S+)\s*:\s*(\S+)", r"(\2 if \1 else \3)", s)
    return float(eval(s, {"__builtins__": {}}, env))


def val(v, t):
    if isinstance(v, (int, float)):
        return float(v)
    if isinstance(v, str):
        return molang(v, t)
    return [val(x, t) for x in v]


def channel(ch, t):
    if isinstance(ch, dict):   # keyframes: linear between them
        ks = sorted((float(k), v) for k, v in ch.items())
        ks = [(k, v["post"] if isinstance(v, dict) and "post" in v else v) for k, v in ks]
        if t <= ks[0][0]:
            return val(ks[0][1], t)
        for (k0, v0), (k1, v1) in zip(ks, ks[1:]):
            if t <= k1:
                a, b, f = val(v0, t), val(v1, t), (t - k0) / (k1 - k0)
                a = a if isinstance(a, list) else [a] * 3
                b = b if isinstance(b, list) else [b] * 3
                return [x + (y - x) * f for x, y in zip(a, b)]
        return val(ks[-1][1], t)
    v = val(ch, t)
    return v if isinstance(v, list) else [v] * 3


def sample(anim, t):
    out = []
    for b, chans in sorted(anim.get("bones", {}).items()):
        for c in ("rotation", "position", "scale"):
            if c in chans:
                out += [round(x, 2) for x in channel(chans[c], t)]
    return out


def main():
    anims = {}
    for p in glob.glob(os.path.join(RP, "animations", "*.json")):
        anims.update(json.load(open(p))["animations"])
    ctrls = {}
    for p in glob.glob(os.path.join(RP, "animation_controllers", "*.json")):
        ctrls.update(json.load(open(p))["animation_controllers"])
    frozen = 0
    for n in NAMES:
        d = json.load(open(os.path.join(RP, "entity", f"creature_{n}.entity.json")))["minecraft:client_entity"]["description"]
        am = d["animations"]
        used = [k for k in ("idle", "walk", "appear", "vanish") if k in am]
        for st in ctrls[am["pose"]]["states"].values():
            used += st.get("animations", [])
        row = []
        for k in dict.fromkeys(used):
            a = anims[am[k]]
            L = a.get("animation_length") or 1.2
            frames = [sample(a, L * i / 5) for i in range(6)]
            distinct = len({tuple(f) for f in frames})
            if distinct < 2:
                frozen += 1
            row.append(f"{k}:{distinct}/6{' FROZEN' if distinct < 2 else ''}")
        print(f"{n:20s} " + "  ".join(row))
    for n in DOMAINS:
        d = json.load(open(os.path.join(RP, "entity", f"{n}.entity.json")))["minecraft:client_entity"]["description"]
        am = d["animations"]
        used = []
        for st in ctrls[am["ctrl"]]["states"].values():
            used += st.get("animations", [])
        row = []
        for k in dict.fromkeys(used):
            a = anims[am[k]]
            L = a.get("animation_length") or 1.2
            frames = [sample(a, L * i / 5) for i in range(6)]
            distinct = len({tuple(f) for f in frames})
            if distinct < 2:
                frozen += 1
            row.append(f"{k}:{distinct}/6{' FROZEN' if distinct < 2 else ''}")
        print(f"{n:20s} " + "  ".join(row))
    print(f"check_frames: {frozen} frozen animations")
    return 1 if frozen else 0


if __name__ == "__main__":
    sys.exit(main())
