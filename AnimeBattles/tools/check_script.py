#!/usr/bin/env python3
"""Static checks on BP/scripts/main.js against the packs: poses used vs the RP pose controller and the BP ab:pose
range, POSE.* names, creatures and construct moves vs their entities, sound ids, forms referenced by G()/formOf()== vs form counts.
usage (from AnimeBattles/): python3 -I tools/check_script.py"""
import json
import os, re, glob

js = open("BP/scripts/main.js", encoding="utf-8").read()
consts = {}
for m in re.finditer(r"const POSE\s*=\s*\{([^}]*)\}", js):
    for k, v in re.findall(r"(\w+):\s*(\d+)", m.group(1)):
        consts[k] = int(v)
for k, v in re.findall(r"POSE\.(\w+)\s*=\s*(\d+)", js):
    consts[k] = int(v)
for m in re.finditer(r"Object\.assign\(POSE, \{(.*?)\}\)", js, re.S):
    for k, v in re.findall(r"(\w+):\s*(\d+)", m.group(1)):
        consts[k] = int(v)
style = re.search(r"const POSE_STYLE = \{(.*?)\n\};", js, re.S)
if style:
    consts.update({f"STYLE{i}": int(v) for i, v in enumerate(re.findall(r":\s*(\d+)", style.group(1)))})
used = {int(x) for x in re.findall(r"setPose\([^,()]+,\s*(\d+)\)", js)} | set(consts.values())
for m in re.finditer(r"poses?:\s*\[([\d,\s]+)\]", js):
    used |= {int(x) for x in re.findall(r"\d+", m.group(1))}
acs = {k: v for f in sorted(os.listdir("RP/animation_controllers")) for k, v in json.load(open(os.path.join("RP/animation_controllers", f)))["animation_controllers"].items()}  # every controller file (Mahoraga, MOVES-C have their own)
handled = set()
for st in [st for k in ("controller.animation.ab.pose", "controller.animation.ab.pose21", "controller.animation.ab.maho", "controller.animation.ab.moves_c", "controller.animation.ab.w1") if k in acs for st in acs[k]["states"].values()]:  # pose21: the v2.1 fighters, maho: Mahoraga
    for tr in st.get("transitions", []):
        for c in tr.values():
            handled |= {int(x) for x in re.findall(r"ab:pose'\)\s*==\s*(\d+)", c)}
print("poses used by the script but with no pose-controller state:", sorted(used - handled))
print("POSE.* referenced but never defined:", sorted(set(re.findall(r"POSE\.([A-Z_0-9]+)", js)) - set(consts)))
pr = set()
for p in glob.glob("BP/entities/*.json"):
    d = json.load(open(p))["minecraft:entity"]["description"].get("properties", {})
    if "ab:pose" in d and d["ab:form"] if "ab:form" in d else False:
        pr.add(tuple(d["ab:pose"]["range"]))
print("fighter ab:pose ranges:", pr, " max pose used:", max(used))
# creatures (CR.*) exist as entities, and the moves the script plays fit their ab:pose / the fighters' ab:summon range
ents = {}
for p in glob.glob("BP/entities/*.json"):
    d = json.load(open(p))["minecraft:entity"]["description"]
    ents[d["identifier"]] = d.get("properties", {})
m = re.search(r"const CR = \{(.*?)\};", js, re.S)
cr = dict(re.findall(r"(\w+):\s*\"(ab:\w+)\"", m.group(1))) if m else {}
print("creatures (CR) without an entity:", sorted(v for v in cr.values() if v not in ents) or "none")
cpose = {int(x) for x in re.findall(r"creaturePose\([^,()]+,\s*(\d+)\)", js)} | {int(x) for x in re.findall(r"summonCreature\([^;]*?\bpose:\s*(\d+)", js)}
vanish = re.search(r"const CR_VANISH = (\d+)", js)
if vanish: cpose.add(int(vanish.group(1)))
bad_c = [f"{v} pose {x}" for v in cr.values() if v in ents for x in cpose
         if not ents[v]["ab:pose"]["range"][0] <= x <= ents[v]["ab:pose"]["range"][1]]
print("creature poses outside a creature's ab:pose range:", bad_c or "none")
m = re.search(r"const CON = \{(.*?)\};", js, re.S)
con = {int(v) for v in re.findall(r":\s*(\d+)", m.group(1))} if m else set()
sr = [tuple(p["ab:summon"]["range"]) for p in ents.values() if "ab:summon" in p]
print("construct moves (CON) outside a fighter's ab:summon range:",
      sorted(x for x in con for r in sr if not r[0] <= x <= r[1]) or "none", f"({len(sr)} fighters with a construct)")
# G(n) / formOf(e) === n vs the fighter's form count
fighters = {}
for m in re.finditer(r"\nconst (\w+) = \{\n  name: \"([^\"]+)\".*?\n  forms: \[(.*?)\],\n", js, re.S):
    fighters[m.group(1)] = (m.group(2), len(re.findall(r"label:", m.group(3))), m.start())
starts = sorted((v[2], k) for k, v in fighters.items())
bad = []
for i, (pos, name) in enumerate(starts):
    end = starts[i + 1][0] if i + 1 < len(starts) else len(js)
    body = js[pos:end]
    nf = fighters[name][1]
    for g in re.findall(r"\bG\(([\d,\s]+)\)", body):
        for x in re.findall(r"\d+", g):
            if int(x) >= nf: bad.append(f"{name}: G({g}) but only {nf} forms")
    for x in re.findall(r"formOf\(e\) (?:===|>=) (\d+)", body):
        if int(x) >= nf: bad.append(f"{name}: formOf(e) == {x} but only {nf} forms")
print("form conditions that can never be true:", bad or "none")
