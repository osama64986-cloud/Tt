# Scene specs for the domain previews (docs/rebuild/domains): python3 tools/preview/domain_frames.py void|shrine <spec.json> [cut scale 1.3]
# then: node tools/preview/fx2d_scene.cjs RP <spec.json> <out.png>  (W=480 H=270 COLS=3)
import json, sys
VB = ["stars*", "ring*", "core", "beams", "pulse", "cracks"]
SB = ["halo", "eyes", "pool"]
gojo = {"geo": "gojo_eyes", "tex": "gojo/eyes", "pos": [0, 0, 0], "yaw": 0}
suk_far = {"geo": "sukuna_heian", "tex": "sukuna/heian", "pos": [3, 0, -5], "yaw": 180}
def void(t=None, tc=None, life=None):
    if tc is None:
        return {"geo": "domain_void", "tex": "vfx/domain_void", "pos": [0, 0, 0], "blendBones": VB, "unlit": True,
                "anims": [["ab.domain_void.open", t], ["ab.domain_void.hold", t]], "life": t}
    return {"geo": "domain_void", "tex": "vfx/domain_void", "pos": [0, 0, 0], "blendBones": VB, "unlit": True,
            "anims": [["ab.domain_void.hold", 22 + tc], ["ab.domain_void.collapse", tc]], "life": 22 + tc, "props": {"ab:dphase": 1}}
def shrine(t=None, tc=None):
    if tc is None:
        return {"geo": "domain_shrine", "tex": "vfx/domain_shrine", "pos": [0, 0, 0], "blendBones": SB, "unlit": True,
                "anims": [["ab.domain_shrine.open", t], ["ab.domain_shrine.hold", t]], "life": t}
    return {"geo": "domain_shrine", "tex": "vfx/domain_shrine", "pos": [0, 0, 0], "blendBones": SB, "unlit": True,
            "anims": [["ab.domain_shrine.hold", 22 + tc], ["ab.domain_shrine.collapse", tc]], "life": 22 + tc, "props": {"ab:dphase": 1}}
import random
def cuts(n, seed, scale):
    rng = random.Random(seed)
    o = []
    for _ in range(n):
        o.append({"geo": "fx2d_slash", "tex": "fx2d/fx2d_slash/sukuna", "blend": True, "anims": [["ab.fx2d_slash.cut", 0.1]], "life": 0.1,
                  "pos": [rng.uniform(-9, 9), 1 + rng.uniform(-0.5, 2.5), rng.uniform(-9, 5)], "yaw": rng.uniform(0, 360),
                  "props": {"ab:size": (1.2 + rng.random() * 0.6) * scale, "ab:roll": rng.uniform(0, 360), "ab:pitch": rng.uniform(-10, 10)}})
    return o
SC = float(sys.argv[3]) if len(sys.argv) > 3 else 1.0
out = []
far = dict(cam=[22, 9, -30], look=[0, 4, 0])
if sys.argv[1] == "void":
    out += [dict(label="open 0.3s", objs=[gojo, suk_far, void(0.3)], **far),
            dict(label="open 0.8s", objs=[gojo, suk_far, void(0.8)], **far),
            dict(label="open 1.2s", objs=[gojo, suk_far, void(1.2)], **far),
            dict(label="inside 2.5s", cam=[5, 2.2, -9], look=[-1, 6, 4], objs=[gojo, suk_far, void(2.5)]),
            dict(label="inside 10s", cam=[-4, 1.8, -10], look=[1, 7, 5], objs=[gojo, suk_far, void(10)]),
            dict(label="inside up 15s", cam=[2, 1.6, -6], look=[0, 12, 2], objs=[gojo, suk_far, void(15)]),
            dict(label="shatter 0.2s", objs=[gojo, suk_far, void(tc=0.2)], **far),
            dict(label="shatter 0.6s", objs=[gojo, suk_far, void(tc=0.6)], **far),
            dict(label="shatter 1.0s", objs=[gojo, suk_far, void(tc=1.0)], **far)]
else:
    suk = {"geo": "sukuna_heian", "tex": "sukuna/heian", "pos": [0, 0, 0], "yaw": 0}
    gj = {"geo": "gojo_eyes", "tex": "gojo/eyes", "pos": [-3, 0, -6], "yaw": 180}
    front = dict(cam=[6, 4, -20], look=[0, 6, 5])
    out += [dict(label="open 0.5s", objs=[suk, gj, shrine(0.5)], **front),
            dict(label="open 1.0s", objs=[suk, gj, shrine(1.0)], **front),
            dict(label="open 1.6s", objs=[suk, gj, shrine(1.6)] + cuts(3, 4, SC), **front),
            dict(label="hold 5s", objs=[suk, gj, shrine(5)] + cuts(4, 1, SC), **front),
            dict(label="hold close 12s", cam=[2, 2.5, -7], look=[0, 7, 6], objs=[suk, gj, shrine(12)] + cuts(4, 2, SC)),
            dict(label="hold wide 18s", cam=[26, 12, -26], look=[0, 4, 4], objs=[suk, gj, shrine(18)] + cuts(5, 3, SC)),
            dict(label="end 0.3s", objs=[suk, gj, shrine(tc=0.3)], **front),
            dict(label="end 0.8s", objs=[suk, gj, shrine(tc=0.8)], **front),
            dict(label="end 1.3s", objs=[suk, gj, shrine(tc=1.3)], **front)]
json.dump(out, open(sys.argv[2], "w"))
