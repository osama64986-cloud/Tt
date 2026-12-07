#!/usr/bin/env python3
"""Static validity checker for the generated RP/BP (run from AnimeBattles/: python3 -I tools/check_packs.py).
Prints one line per problem: LEVEL area: message. Exit code 1 if any ERROR."""
import json, os, re, struct, sys, glob, collections

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
RP, BP = os.path.join(ROOT, "RP"), os.path.join(ROOT, "BP")
problems = []
def P(level, area, msg): problems.append((level, area, msg))
def load(p):
    with open(p, encoding="utf-8") as f: return json.load(f)
def png_size(p):
    with open(p, "rb") as f: h = f.read(24)
    if h[:8] != b"\x89PNG\r\n\x1a\n": return None
    return struct.unpack(">II", h[16:24])
def pow2(n): return n > 0 and (n & (n - 1)) == 0
def tex_exists(rel):
    return any(os.path.exists(os.path.join(RP, rel + ext)) for ext in (".png", ".tga"))

# ---------------------------------------------------------------- manifests
mb, mr = load(f"{BP}/manifest.json"), load(f"{RP}/manifest.json")
uu = [mb["header"]["uuid"], mr["header"]["uuid"]] + [m["uuid"] for m in mb["modules"] + mr["modules"]]
if len(set(uu)) != len(uu): P("ERROR", "manifest", "duplicate uuids")
dep = {d.get("uuid"): d for d in mb["dependencies"]}
if mr["header"]["uuid"] not in dep: P("ERROR", "manifest", "BP does not depend on RP")
elif dep[mr["header"]["uuid"]]["version"] != mr["header"]["version"]: P("ERROR", "manifest", "BP->RP dependency version mismatch")
for d in mb["dependencies"]:
    if d.get("module_name") == "@minecraft/server": print("INFO script API", d["version"], "min_engine", mb["header"]["min_engine_version"])

# ---------------------------------------------------------------- geometry
geos = {}  # id -> (file, geo)
for p in sorted(glob.glob(f"{RP}/models/**/*.json", recursive=True)):
    d = load(p)
    fv = d.get("format_version")
    if fv not in ("1.12.0", "1.16.0", "1.19.30", "1.21.0", "1.8.0"): P("WARN", "geo", f"{p}: format_version {fv}")
    for g in d.get("minecraft:geometry", []):
        gid = g["description"]["identifier"]
        if gid in geos: P("ERROR", "geo", f"duplicate geometry id {gid} ({p}, {geos[gid][0]})")
        geos[gid] = (p, g)
        W, H = g["description"].get("texture_width", 64), g["description"].get("texture_height", 64)
        names = [b["name"] for b in g.get("bones", [])]
        dup = [n for n, c in collections.Counter(n.lower() for n in names).items() if c > 1]
        if dup: P("ERROR", "geo", f"{gid}: duplicate bone names {dup[:8]}")
        low = {n.lower() for n in names}
        ncubes = 0
        for b in g.get("bones", []):
            if b.get("parent") and b["parent"].lower() not in low: P("ERROR", "geo", f"{gid}: bone {b['name']} parent {b['parent']} missing")
            for c in b.get("cubes", []):
                ncubes += 1
                uv, s = c.get("uv"), c.get("size", [0, 0, 0])
                if isinstance(uv, list):
                    w, h, dd = (abs(x) for x in s)
                    # box uv: u..u+2d+2w, v..v+d+h
                    if uv[0] < 0 or uv[1] < 0 or uv[0] + 2 * dd + 2 * w > W + 0.01 or uv[1] + dd + h > H + 0.01:
                        P("WARN", "geo-uv", f"{gid}: bone {b['name']} cube size {s} uv {uv} exceeds {W}x{H}")
                elif isinstance(uv, dict):
                    for face, fu in uv.items():
                        u0, v0 = fu["uv"]; us, vs = fu.get("uv_size", [0, 0])
                        if min(u0, v0, u0 + us, v0 + vs) < 0 or max(u0, u0 + us) > W + 0.01 or max(v0, v0 + vs) > H + 0.01:
                            P("WARN", "geo-uv", f"{gid}: bone {b['name']} face {face} uv out of {W}x{H}")
        if ncubes > 4000: P("WARN", "geo-perf", f"{gid}: {ncubes} cubes")
        vb = (g["description"].get("visible_bounds_width", 0), g["description"].get("visible_bounds_height", 0))
        # rough extent check
        ys, xs = [], []
        for b in g.get("bones", []):
            for c in b.get("cubes", []):
                o, s = c.get("origin", [0, 0, 0]), c.get("size", [0, 0, 0])
                ys += [o[1], o[1] + s[1]]; xs += [abs(o[0]), abs(o[0] + s[0]), abs(o[2]), abs(o[2] + s[2])]
        if ys:
            hgt = max(ys) / 16.0; wid = 2 * max(xs) / 16.0
            if vb[1] and hgt > vb[1] * 1.0 + 0.5: P("WARN", "geo-bounds", f"{gid}: model ~{hgt:.1f} blocks tall, visible_bounds_height {vb[1]}")
            if vb[0] and wid > vb[0] * 1.0 + 0.5: P("WARN", "geo-bounds", f"{gid}: model ~{wid:.1f} blocks wide, visible_bounds_width {vb[0]}")

# ---------------------------------------------------------------- animations / controllers
anims = {}
for p in glob.glob(f"{RP}/animations/*.json"):
    for k, v in load(p).get("animations", {}).items():
        if k in anims: P("ERROR", "anim", f"duplicate animation {k}")
        anims[k] = v
acs = {}
for p in glob.glob(f"{RP}/animation_controllers/*.json"):
    for k, v in load(p).get("animation_controllers", {}).items(): acs[k] = v
rcs = {}
for p in glob.glob(f"{RP}/render_controllers/*.json"):
    for k, v in load(p).get("render_controllers", {}).items(): rcs[k] = v

# ---------------------------------------------------------------- BP entities
bpents = {}
for p in glob.glob(f"{BP}/entities/*.json"):
    d = load(p)["minecraft:entity"]
    bpents[d["description"]["identifier"]] = (p, d)
    props = d["description"].get("properties", {})
    for ev, body in d.get("events", {}).items():
        def walk(x):
            if isinstance(x, dict):
                for k, v in x.items():
                    if k in ("add", "remove"):
                        for cg in v.get("component_groups", []):
                            if cg not in d.get("component_groups", {}): P("ERROR", "bp-event", f"{d['description']['identifier']} {ev}: unknown group {cg}")
                    if k == "set_property":
                        for pk, pv in v.items():
                            if pk not in props: P("ERROR", "bp-event", f"{d['description']['identifier']} {ev}: unknown property {pk}")
                            elif isinstance(pv, (int, float)) and "range" in props[pk] and not props[pk]["range"][0] <= pv <= props[pk]["range"][1]:
                                P("ERROR", "bp-event", f"{d['description']['identifier']} {ev}: {pk}={pv} out of range")
                    walk(v)
            elif isinstance(x, list):
                for y in x: walk(y)
        walk(body)
    if "minecraft:entity_spawned" not in d.get("events", {}) and d["description"]["identifier"] not in ("ab:vfx", "ab:summon"):
        P("WARN", "bp", f"{d['description']['identifier']}: no entity_spawned event")

# ---------------------------------------------------------------- client entities
lang = {}
for line in open(f"{RP}/texts/en_US.lang", encoding="utf-8"):
    line = line.rstrip("\n")
    if "=" in line and not line.startswith("##"):
        k, v = line.split("=", 1); lang[k.strip()] = v
itex = load(f"{RP}/textures/item_texture.json")["texture_data"]
for k, v in itex.items():
    t = v["textures"]
    for tt in (t if isinstance(t, list) else [t]):
        tt = tt if isinstance(tt, str) else tt.get("path")
        if not tex_exists(tt): P("ERROR", "item_texture", f"{k}: missing {tt}")
used_tex = set()
for p in sorted(glob.glob(f"{RP}/entity/*.json")):
    d = load(p)["minecraft:client_entity"]["description"]
    eid = d["identifier"]
    if eid not in bpents: P("ERROR", "client", f"{eid}: no BP entity")
    texs, geol, anl = d.get("textures", {}), d.get("geometry", {}), d.get("animations", {})
    for k, t in texs.items():
        used_tex.add(t)
        if not tex_exists(t): P("ERROR", "client-tex", f"{eid}: texture {k} -> {t} missing")
    for k, g in geol.items():
        if g not in geos: P("ERROR", "client-geo", f"{eid}: geometry {k} -> {g} undefined")
    for k, a in anl.items():
        if a not in anims and a not in acs: P("ERROR", "client-anim", f"{eid}: animation {k} -> {a} undefined")
    for item in d.get("scripts", {}).get("animate", []):
        key = item if isinstance(item, str) else list(item.keys())[0]
        if key not in anl: P("ERROR", "client-animate", f"{eid}: animate '{key}' not in animations map")
    # controllers: every state animation must be a key in this entity's animations
    for k, a in anl.items():
        if a in acs:
            for sn, st in acs[a].get("states", {}).items():
                for an in st.get("animations", []):
                    an = an if isinstance(an, str) else list(an.keys())[0]
                    if an not in anl: P("ERROR", "client-ac", f"{eid}: controller {a} state {sn} plays '{an}' (not in entity animations)")
                for tr in st.get("transitions", []):
                    for tgt in tr:
                        if tgt not in acs[a]["states"]: P("ERROR", "client-ac", f"{a}: transition to missing state {tgt}")
    # spawn egg + lang
    egg = d.get("spawn_egg", {}).get("texture")
    if egg and egg not in itex: P("ERROR", "egg", f"{eid}: spawn egg texture {egg} not in item_texture.json")
    if eid not in ("ab:vfx", "ab:summon"):
        for lk in (f"entity.{eid}.name", f"item.spawn_egg.entity.{eid}.name"):
            if lk not in lang: P("WARN", "lang", f"missing {lk}")
    # render controllers
    bp = bpents.get(eid, (None, {}))[1]
    props = bp.get("description", {}).get("properties", {}) if bp else {}
    fr = props.get("ab:form", {}).get("range", [0, 0])
    er = props.get("ab:expr", {}).get("range", [0, 0])
    for rc in d.get("render_controllers", []):
        rcn = rc if isinstance(rc, str) else list(rc.keys())[0]
        if rcn not in rcs: P("ERROR", "rc", f"{eid}: render controller {rcn} missing"); continue
        r = rcs[rcn]
        arrs = {}
        for kind in ("textures", "geometries", "materials"):
            for an, lst in r.get("arrays", {}).get(kind, {}).items():
                arrs[an.lower()] = lst
                for ent in lst:
                    short = ent.split(".", 1)[1]
                    src = {"textures": texs, "geometries": geol, "materials": d.get("materials", {})}[kind]
                    if short not in src: P("ERROR", "rc", f"{rcn}: {ent} not defined on {eid}")
        # geometry index
        gexpr = r.get("geometry", "")
        m = re.match(r"Array\.(\w+)\[query\.property\('ab:form'\)\]", gexpr)
        if m:
            n = len(arrs.get(("array." + m.group(1)).lower(), []))
            if n != fr[1] + 1: P("ERROR" if n < fr[1] + 1 else "WARN", "rc", f"{rcn}: {n} geometries for ab:form range {fr}")
        for tx in r.get("textures", []):
            m = re.match(r"Array\.(\w+)\[query\.property\('ab:form'\) \* (\d+)", tx)
            if m:
                n = len(arrs.get(("array." + m.group(1)).lower(), []))
                per = int(m.group(2))
                if n != (fr[1] + 1) * per: P("ERROR" if n < (fr[1] + 1) * per else "WARN", "rc", f"{rcn}: {n} textures for {fr[1]+1} forms x {per}")
                if er[1] + 1 > per: P("ERROR", "rc", f"{rcn}: ab:expr up to {er[1]} but {per} textures per form")
        # geometry texture sizes
        for gk, gid in geol.items():
            if gid not in geos: continue
            gd = geos[gid][1]["description"]
            for tk, t in texs.items():
                if not (tk == gk or tk.startswith(gk + "_")): continue
                f = os.path.join(RP, t + ".png")
                if not os.path.exists(f): continue
                sz = png_size(f)
                if sz and (sz[0] * gd.get("texture_height", 64) != sz[1] * gd.get("texture_width", 64)):
                    P("ERROR", "tex-size", f"{eid}: {t}.png {sz} vs geometry {gid} uv {gd.get('texture_width')}x{gd.get('texture_height')} (aspect)")
                if sz and (not pow2(sz[0]) or not pow2(sz[1]) or max(sz) > 1024):
                    P("WARN", "tex-size", f"{eid}: {t}.png size {sz}")
    # animations: bones exist in at least one of this entity's geometries
    bones = set()
    for g in geol.values():
        if g in geos: bones |= {b["name"].lower() for b in geos[g][1].get("bones", [])}
    miss = collections.Counter()
    for a in anl.values():
        for bn in anims.get(a, {}).get("bones", {}):
            if bn.lower() not in bones: miss[bn] += 1
    if miss: P("INFO", "anim-bones", f"{eid}: animated bones absent from all its geometries: {sorted(miss)[:12]}")

# ---------------------------------------------------------------- particles
for p in glob.glob(f"{RP}/particles/*.json"):
    d = load(p)["particle_effect"]
    t = d["description"].get("basic_render_parameters", {}).get("texture")
    VANILLA = ("textures/blocks/", "textures/items/", "textures/particle/particles")  # shipped with the game
    if t and not tex_exists(t) and not t.startswith(VANILLA): P("ERROR", "particle", f"{p}: texture {t} missing")
# ---------------------------------------------------------------- items
for p in glob.glob(f"{BP}/items/*.json"):
    d = load(p)["minecraft:item"]
    ic = d.get("components", {}).get("minecraft:icon", {})
    ic = ic.get("textures", {}).get("default") if isinstance(ic, dict) else ic
    if ic and ic not in itex: P("ERROR", "item", f"{p}: icon {ic} not in item_texture")
# ---------------------------------------------------------------- unused textures
alltex = {os.path.relpath(f, RP)[:-4] for f in glob.glob(f"{RP}/textures/entity/**/*.png", recursive=True)}
unused = sorted(alltex - used_tex)
if unused: P("INFO", "unused-tex", f"{len(unused)} entity textures unused, e.g. {unused[:6]}")

for lv, ar, m in sorted(problems, key=lambda x: ({"ERROR": 0, "WARN": 1, "INFO": 2}[x[0]], x[1])):
    print(f"{lv} {ar}: {m}")
print("TOTAL", collections.Counter(x[0] for x in problems))
sys.exit(1 if any(x[0] == "ERROR" for x in problems) else 0)
