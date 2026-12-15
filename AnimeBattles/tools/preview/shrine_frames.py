# Scene spec for the Malevolent Shrine preview (docs/rebuild/domains/shrine3_frames.png):
#   python3 tools/preview/shrine_frames.py <spec.json> [front.json]; node tools/preview/fx2d_scene.cjs RP <spec.json> <out.png>  (W=480 H=270 COLS=3)
# Each frame poses ab:domain_shrine as its animation controller would (closed / opened / end) at a time.
import json
import random
import sys

BL = ["pool", "glow", "cracks"]
D = "ab.domain_shrine."
suk = {"geo": "sukuna_heian", "tex": "sukuna/heian", "pos": [0, 0, 0], "yaw": 0}
gojo = {"geo": "gojo_eyes", "tex": "gojo/eyes", "pos": [-3, 0, -6], "yaw": 180}


def shrine(state, t, life):
    anims = {"closed": [["closed", t], ["hold", life]], "opened": [["shatter", t], ["hold", life]],
             "end": [["hold", life], ["fade", t], ["sink", t]]}[state]
    props = {"closed": 0, "opened": 2, "end": 1}[state]
    return {"geo": "domain_shrine", "tex": "vfx/domain_shrine", "pos": [0, 0, 0], "blendBones": BL, "unlit": True,
            "anims": [[D + a, tt] for a, tt in anims], "life": life, "props": {"ab:dphase": props}}


def cuts(n, seed, R, scale=1.3):
    rng = random.Random(seed)
    return [{"geo": "fx2d_slash", "tex": "fx2d/fx2d_slash/sukuna", "blend": True, "anims": [["ab.fx2d_slash.cut", 0.1]], "life": 0.1,
             "pos": [rng.uniform(-R, R) * 0.8, 1 + rng.uniform(-0.5, 2.5), rng.uniform(-R, R * 0.3) * 0.8], "yaw": rng.uniform(0, 360),
             "props": {"ab:size": (1.6 + rng.random() * 0.8) * scale, "ab:roll": rng.uniform(0, 360), "ab:pitch": rng.uniform(-10, 10)}}
            for _ in range(n)]


wide = dict(cam=[24, 10, -30], look=[0, 4, 2])
front = dict(cam=[0, 2.6, -11], look=[0, 5.2, 6])
out = [dict(label="closed: dome forming 0.8s", objs=[suk, gojo, shrine("closed", 0.8, 0.8)], **wide),
       dict(label="inside the dome 4s", cam=[6, 2.5, -9], look=[0, 6, 6], objs=[suk, gojo, shrine("closed", 2.8, 4)] + cuts(4, 1, 12)),
       dict(label="barrier cracking", objs=[suk, gojo, shrine("opened", 0.25, 6.25)], **wide),
       dict(label="open domain (barrier gone) 9s", cam=[30, 14, -34], look=[0, 3, 2], objs=[suk, gojo, shrine("opened", 1.4, 9)]),
       dict(label="front (as zoom_a.jpg)", objs=[suk, gojo, shrine("opened", 1.4, 11)], **front),
       dict(label="shrine 3/4", cam=[12, 5, -6], look=[0, 4.5, 6], objs=[suk, gojo, shrine("opened", 1.4, 13)]),
       dict(label="top-down (as the manga)", cam=[6, 24, -6], look=[0, 2, 6], objs=[suk, gojo, shrine("opened", 1.4, 14)]),
       dict(label="cuts in the open zone 15s", cam=[16, 7, -22], look=[0, 3, 0], objs=[suk, gojo, shrine("opened", 1.4, 15)] + cuts(7, 2, 20)),
       dict(label="end: sinking", objs=[suk, gojo, shrine("end", 0.75, 22.75)], **wide)]
json.dump(out, open(sys.argv[1], "w"))
if len(sys.argv) > 2:   # one big front view for the side-by-side with the anime
    json.dump([out[4]], open(sys.argv[2], "w"))
