import glob, json, os, sys
ab, sim = sys.argv[1], sys.argv[2]
props = {}
for f in glob.glob(os.path.join(ab, "BP/entities/*.json")):
    d = json.load(open(f))["minecraft:entity"]["description"]
    props[d["identifier"]] = {k: v["range"] for k, v in d.get("properties", {}).items() if "range" in v}
parts = [json.load(open(f))["particle_effect"]["description"]["identifier"] for f in glob.glob(os.path.join(ab, "RP/particles/*.json"))]
json.dump({"props": props, "particles": parts}, open(os.path.join(sim, "pack.json"), "w"))
