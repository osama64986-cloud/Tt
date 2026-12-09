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
    if "minecraft:entity_spawned" not in d.get("events", {}) and d["description"]["identifier"] not in ("ab:vfx", "ab:domain_void", "ab:domain_shrine", "ab:fx_purple"):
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
    if eid != "ab:vfx":
        for lk in [f"entity.{eid}.name"] + ([f"item.spawn_egg.entity.{eid}.name"] if egg else []):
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
                if tk not in (gk, f"{gk}_shout", f"{gk}_hurt", f"{gk}_blink"): continue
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

# ---------------------------------------------------------------- constructs and creatures (tools/constructs.py)
# Everything a fighter's built-in construct or a creature entity relies on, checked against the Bedrock rules:
# Molang properties exist on the entity, variables are set before use, material / visibility patterns resolve,
# animated bones exist, creatures draw at their defaults, the script spawns only real entity types.
VALID_LOOP = (True, False, "hold_on_last_frame")
QPROP = re.compile(r"query\.property\('([^']+)'\)")
QVAR = re.compile(r"variable\.(\w+)")


def molang_strings(x):
    if isinstance(x, str):
        yield x
    elif isinstance(x, dict):
        for k, v in x.items():
            yield from molang_strings(k)
            yield from molang_strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from molang_strings(v)


ENGINE_VARS = {"attack_time"}  # set by the game itself
for k, a in anims.items():
    if a.get("loop", False) not in VALID_LOOP: P("ERROR", "anim", f"{k}: loop {a.get('loop')}")
    for bn, ch in a.get("bones", {}).items():
        for chan, val in ch.items():
            if chan not in ("rotation", "position", "scale"): P("ERROR", "anim", f"{k}: bone {bn} channel {chan}")
            if isinstance(val, dict):
                ts = list(val.keys())
                try:
                    fs = [float(t) for t in ts]
                except ValueError:
                    P("ERROR", "anim", f"{k}: {bn}.{chan} keyframe times {ts}"); continue
                if fs != sorted(fs): P("ERROR", "anim", f"{k}: {bn}.{chan} keyframes out of order")
                if a.get("animation_length") is not None and max(fs) > a["animation_length"] + 1e-6:
                    P("ERROR", "anim", f"{k}: {bn}.{chan} keyframe after animation_length")
                for v in val.values():
                    if not (isinstance(v, list) and len(v) == 3) and not isinstance(v, (int, float, str)):
                        P("ERROR", "anim", f"{k}: {bn}.{chan} bad keyframe {v}")
            elif not (isinstance(val, list) and len(val) == 3) and not isinstance(val, (int, float, str)):
                P("ERROR", "anim", f"{k}: {bn}.{chan} bad value {val}")

script = open(f"{BP}/scripts/main.js", encoding="utf-8").read()
fighters = {eid for eid, (_, d) in bpents.items() if "ab:form" in d["description"].get("properties", {})}
creatures = {eid for eid, (_, d) in bpents.items() if "ab_creature" in d["components"].get("minecraft:type_family", {}).get("family", [])}
for p in sorted(glob.glob(f"{RP}/entity/*.json")):
    d = load(p)["minecraft:client_entity"]["description"]
    eid = d["identifier"]
    bp = bpents.get(eid, (None, None))[1]
    if not bp: continue
    props = bp["description"].get("properties", {})
    anl = d.get("animations", {})
    used = []  # every piece of Molang this entity runs
    used += list(molang_strings(d.get("scripts", {})))
    for a in anl.values():
        used += list(molang_strings(anims.get(a) or acs.get(a) or {}))
    for rc in d.get("render_controllers", []):
        used += list(molang_strings(rcs.get(rc if isinstance(rc, str) else list(rc)[0], {})))
    for m in used:
        for pn in QPROP.findall(m):
            if pn not in props: P("ERROR", "molang", f"{eid}: query.property('{pn}') is not a property of the entity")
    pre = " ".join(d.get("scripts", {}).get("pre_animation", []))
    set_vars = set(re.findall(r"variable\.(\w+)\s*=", pre))
    for m in used:
        for vn in QVAR.findall(m):
            if vn not in set_vars and vn not in ENGINE_VARS and m not in d.get("scripts", {}).get("pre_animation", []):
                P("ERROR", "molang", f"{eid}: variable.{vn} read but never set in pre_animation")
    bones = {}
    for g in d.get("geometry", {}).values():
        if g in geos:
            for b in geos[g][1].get("bones", []):
                bones[b["name"]] = b
    for rc in d.get("render_controllers", []):
        r = rcs.get(rc if isinstance(rc, str) else list(rc)[0], {})
        for entry in r.get("materials", []):
            for pat, mat in entry.items():
                if mat.startswith("Material.") and mat[9:] not in d.get("materials", {}):
                    P("ERROR", "rc", f"{eid}: {mat} not among the entity's materials")
                rx = re.compile("^" + re.escape(pat).replace(r"\*", ".*") + "$")
                if not any(rx.match(b) for b in bones): P("ERROR", "rc", f"{eid}: material pattern {pat} matches no bone")
        for entry in r.get("part_visibility", []):
            for bn in entry:
                rx = re.compile("^" + re.escape(bn).replace(r"\*", ".*") + "$")  # Bedrock takes wildcards here too
                if bn != "*" and not any(rx.match(b) for b in bones): P("ERROR", "rc", f"{eid}: part_visibility names a missing bone {bn}")
    # the built-in constructs and the creatures: every bone they animate must be there
    for key, a in anl.items():
        strict = eid in creatures or key.split("_")[0] in ("sus", "kur", "toad")
        if not strict or a not in anims: continue
        for bn in anims[a].get("bones", {}):
            if bn not in bones: P("ERROR", "anim-bones", f"{eid}: {a} animates bone {bn}, absent from its geometry")
    if eid in fighters:
        cb = bp["components"].get("minecraft:collision_box")
        if cb != {"width": 0.6, "height": 1.9}: P("ERROR", "fighter", f"{eid}: collision box changed: {cb}")
    if eid in creatures:  # what draws must not wait on a property: one geometry, one texture, nothing hidden
        r = rcs.get(d["render_controllers"][0], {})
        if r.get("geometry") != "Geometry.default" or r.get("textures") != ["Texture.default"] or r.get("part_visibility"):
            P("ERROR", "creature", f"{eid}: geometry/texture must be fixed and nothing hidden")
        for a in anl.values():
            for bn, ch in anims.get(a, {}).get("bones", {}).items():
                if "scale" in ch and QPROP.search(json.dumps(ch["scale"])): P("ERROR", "creature", f"{eid}: {a} scales {bn} by a property")
        cb = bp["components"].get("minecraft:collision_box", {})
        if not (0.3 <= cb.get("width", 0) <= 5 and 0.3 <= cb.get("height", 0) <= 9): P("ERROR", "creature", f"{eid}: collision box {cb}")
        fams = bp["components"]["minecraft:type_family"]["family"]
        if "anime_fighter" in fams: P("ERROR", "creature", f"{eid}: must not be a fighter")
    for pn, pd in props.items():  # every property's default draws: client_sync ints/floats inside their range
        if "range" in pd and not pd["range"][0] <= pd.get("default", pd["range"][0]) <= pd["range"][1]:
            P("ERROR", "bp", f"{eid}: {pn} default out of range")

# the script spawns only real entity types, and uses ab:summon only on fighters that have it
for m in re.finditer(r'spawnEntity\("([^"]+)"', script):
    if m.group(1) not in bpents: P("ERROR", "script", f'spawnEntity("{m.group(1)}"): no such entity')
crm = re.search(r"const CR = \{([^}]*)\}", script)
if crm:
    for cid in re.findall(r'"(ab:[a-z_]+)"', crm.group(1)):
        if cid not in creatures: P("ERROR", "script", f"CR {cid} is not a creature entity")
    if set(re.findall(r'"(ab:[a-z_]+)"', crm.group(1))) != creatures: P("ERROR", "script", "CR and the creature entities differ")
con = re.search(r"const CON = \{([^}]*)\}", script)
if con:
    top = max(int(v) for v in re.findall(r":\s*(\d+)", con.group(1)))
    for eid in fighters:
        pd = bpents[eid][1]["description"]["properties"].get("ab:summon")
        if pd and pd["range"][1] < top: P("ERROR", "script", f"{eid}: ab:summon range {pd['range']} below CON values up to {top}")
if "ab:summon\"" in script and not any("ab:summon" in bpents[e][1]["description"]["properties"] for e in fighters):
    P("ERROR", "script", "the script sets ab:summon but no fighter has it")

for lv, ar, m in sorted(problems, key=lambda x: ({"ERROR": 0, "WARN": 1, "INFO": 2}[x[0]], x[1])):
    print(f"{lv} {ar}: {m}")
print("TOTAL", collections.Counter(x[0] for x in problems))
sys.exit(1 if any(x[0] == "ERROR" for x in problems) else 0)
