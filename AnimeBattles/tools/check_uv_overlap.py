#!/usr/bin/env python3
"""Finds texture regions shared by different cubes of one geometry (a face of one cube painted by another's pixels:
stray glyphs/marks on hair, a sleeve colour on the face...). usage: python3 -I tools/check_uv_overlap.py RP [filter]"""
import json, glob, os, sys

RP = sys.argv[1] if len(sys.argv) > 1 else "RP"
flt = sys.argv[2] if len(sys.argv) > 2 else ""

def rects(c):
    uv, s = c.get("uv"), c.get("size", [0, 0, 0])
    if isinstance(uv, list):
        w, h, d = (abs(x) for x in s)
        u, v = uv
        out = {"east": (u, v + d, d, h), "north": (u + d, v + d, w, h), "west": (u + d + w, v + d, d, h),
               "south": (u + 2 * d + w, v + d, w, h), "up": (u + d, v, w, d), "down": (u + d + w, v, w, d)}
    elif isinstance(uv, dict):
        out = {f: (q["uv"][0], q["uv"][1], q["uv_size"][0], q["uv_size"][1]) for f, q in uv.items()}
    else:
        return {}
    res = {}
    for f, (x, y, w, h) in out.items():
        x0, x1 = sorted((x, x + w)); y0, y1 = sorted((y, y + h))
        if x1 - x0 > 0.01 and y1 - y0 > 0.01:
            res[f] = (x0, y0, x1, y1)
    return res

total = 0
for p in sorted(glob.glob(f"{RP}/models/entity/*.geo.json")):
    if flt and flt not in p:
        continue
    g = json.load(open(p))["minecraft:geometry"][0]
    items = []
    for b in g["bones"]:
        for i, c in enumerate(b.get("cubes", [])):
            key = (b["name"], i, json.dumps(c.get("uv")))
            for f, r in rects(c).items():
                items.append((key, f, r, b["name"]))
    hits = []
    for a in range(len(items)):
        ka, fa, ra, ba = items[a]
        for bidx in range(a + 1, len(items)):
            kb, fb, rb, bb = items[bidx]
            if ka[:2] == kb[:2] or ka[2] == kb[2]:
                continue  # same cube, or an identical uv on purpose (repeated parts)
            ox = min(ra[2], rb[2]) - max(ra[0], rb[0]); oy = min(ra[3], rb[3]) - max(ra[1], rb[1])
            if ox > 1.0 and oy > 1.0:
                hits.append(f"{ba}[{ka[1]}].{fa} x {bb}[{kb[1]}].{fb} overlap {ox:.2f}x{oy:.2f} at {ra[0]:.1f},{ra[1]:.1f}")
    if hits:
        total += len(hits)
        print(f"{os.path.basename(p)}: {len(hits)} overlaps; e.g. " + " | ".join(hits[:3]))
print("TOTAL", total)
