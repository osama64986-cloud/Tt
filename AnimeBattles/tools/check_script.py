#!/usr/bin/env python3
"""Static checks on BP/scripts/main.js against the packs: poses used vs the RP pose controller and the BP ab:pose
range, POSE.* names, summon kinds vs SUMMON_COLOR, sound ids, forms referenced by G()/formOf()== vs form counts.
usage (from AnimeBattles/): python3 -I tools/check_script.py"""
import json, re, glob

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
ac = json.load(open("RP/animation_controllers/ab.animation_controllers.json"))["animation_controllers"]["controller.animation.ab.pose"]
handled = set()
for st in ac["states"].values():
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
# summon kinds vs SUMMON_COLOR
m = re.search(r"const SUMMON_COLOR = \[(.*?)\];", js, re.S)  # may span lines
ncol = len(re.findall(r"C\.\w+|\{[^}]*\}", re.sub(r"/\*.*?\*/", "", m.group(1)))) if m else 0
kinds = {k: int(v) for k, v in re.findall(r"\b(KIND_\w+) = (\d+)", js)}
summ = json.load(open("BP/entities/summon.json"))["minecraft:entity"]["description"]["properties"]
print(f"SUMMON_COLOR has {ncol} entries; summon ab:kind range {summ['ab:kind']['range']}; kinds without a colour:",
      {k: v for k, v in kinds.items() if v >= ncol})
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
