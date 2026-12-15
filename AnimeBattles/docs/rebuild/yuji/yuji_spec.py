import json, sys
S = 1.3
def fighter(pose, t=0.4):
    return {"geo": "yuji_final_base", "tex": "yuji_final/base", "anims": [["ab.idle", 0.3], [f"ab.{pose}", t]], "pos": [0, 0, 0], "yaw": 0}
def target():
    return {"geo": "sukuna_heian", "tex": "sukuna/heian", "anims": [["ab.idle", 0.3]], "pos": [0, 0, -9], "yaw": 180}
def fx(kind, tex, pos, props, t=0.1, yaw=0, anim=None):
    an = {"beam": "fx2d_beam.flow", "orb": "fx2d_orb.spin", "slash": "fx2d_slash.cut", "burst": "fx2d_burst.pop", "wave": "fx2d_wave.spread", "mark": "fx2d_mark.stay"}[kind]
    return {"geo": f"fx2d_{kind}", "tex": f"fx2d/fx2d_{kind}/{tex}", "anims": [[f"ab.{an}", t]], "props": props, "pos": pos, "yaw": yaw, "blend": True, "life": t}
cam = {"cam": [11.5, 3.0, -4.5], "look": [0, 1.2, -4.5]}
H = [0, 1.4, -0.5]
sc = []
# Piercing Blood
bs = 0.35 * 0.85 * S
sc.append({"label": "Piercing Blood: launch (charge)", **cam, "objs": [fighter("pose_cup"), target(), fx("orb", "blood", H, {"ab:size": 0.5 * 0.55 * S}, 0.3)]})
sc.append({"label": "Piercing Blood: travel", **cam, "objs": [fighter("pose_beam"), target(), fx("beam", "piercing", H, {"ab:skin": 27, "ab:size": bs, "ab:len": 4.5}, 0.1)]})
sc.append({"label": "Piercing Blood: impact", **cam, "objs": [fighter("pose_beam"), target(), fx("beam", "piercing", H, {"ab:skin": 27, "ab:size": bs, "ab:len": 8.3}, 0.15),
    fx("burst", "piercing", [0, 1.4, -8.8], {"ab:skin": 27, "ab:size": 1.46 * S}, 0.08), fx("wave", "piercing", [0, 0.05, -8.8], {"ab:skin": 27, "ab:size": 1.08}, 0.15)]})
# Supernova
import math, random
random.seed(3)
def pellets(r):
    out = []
    for k in range(14):
        a = k / 14 * 6.283
        out.append(fx("orb", "blood", [math.cos(a) * r, 1.3 + random.uniform(-0.3, 0.3) * r / 3, -math.sin(a) * r], {"ab:skin": 12, "ab:size": 0.32 * 0.8 * S}, 0.2 + k * 0.03))
    for k in range(6):
        out.append(fx("orb", "blood", [random.uniform(-0.25, 0.25) * r / 3, 1.3 + random.uniform(-0.1, 0.1), -r * 1.0 - random.uniform(0, 0.4)], {"ab:skin": 12, "ab:size": 0.32 * 0.8 * S}, 0.3))
    return out
orbit = [fx("orb", "blood", [math.cos(k * 1.256) * 1.2, 1.6 + math.sin(k * 2.5) * 0.3, math.sin(k * 1.256) * 1.2], {"ab:skin": 12, "ab:size": 0.35 * S}, 0.2) for k in range(5)]
sc.append({"label": "Supernova: launch (blood orbs compress)", **cam, "objs": [fighter("pose_raise"), target()] + orbit})
sc.append({"label": "Supernova: travel (buckshot, all ways)", **cam, "objs": [fighter("pose_cup"), target()] + pellets(3.5)})
sc.append({"label": "Supernova: impact (pellets reach him)", **cam, "objs": [fighter("pose_cup"), target()] + pellets(8.2)})
# Blood Meteorite
mt = 0.62 * S
sc.append({"label": "Blood Meteorite: launch (hardened ball)", **cam, "objs": [fighter("pose_cup"), target(), fx("orb", "blood", H, {"ab:skin": 12, "ab:size": 0.9 * 0.55 * S}, 0.3)]})
sc.append({"label": "Blood Meteorite: travel", **cam, "objs": [fighter("pose_point"), target(), fx("orb", "blood", [0, 1.4, -4.5], {"ab:skin": 12, "ab:size": mt}, 0.4)]})
sc.append({"label": "Blood Meteorite: impact", **cam, "objs": [fighter("pose_point"), target(), fx("burst", "blood", [0, 1.3, -8.6], {"ab:skin": 12, "ab:size": (0.8 + 1.6 * 0.55) * S}, 0.08),
    fx("wave", "blood", [0, 0.05, -8.6], {"ab:skin": 12, "ab:size": 1.44}, 0.15), fx("mark", "splat", [0, 0.03, -8.0], {"ab:size": 1.4}, 0.3)]})
# Dismantle (his cut)
sc.append({"label": "Dismantle: launch", **cam, "objs": [fighter("pose_point"), target(), fx("slash", "yuji", [0, 1.4, -1.0], {"ab:skin": 23, "ab:size": 1.0 * S, "ab:roll": 20}, 0.05)]})
sc.append({"label": "Dismantle: travel", **cam, "objs": [fighter("pose_point"), target(), fx("slash", "yuji", [0, 1.4, -4.5], {"ab:skin": 23, "ab:size": 1.0 * S, "ab:roll": 90}, 0.2)]})
sc.append({"label": "Dismantle: impact (white burst, no red)", **cam, "objs": [fighter("pose_point"), target(), fx("slash", "yuji", [0, 1.4, -8.6], {"ab:skin": 23, "ab:size": 1.0 * S, "ab:roll": 160}, 0.3),
    fx("burst", "white", [0, 1.4, -8.6], {"ab:skin": 10, "ab:size": 1.2 * S}, 0.08)]})
close = {"cam": [2.6, 2.0, -6.0], "look": [0, 1.4, -6.8]}
sc.append({"label": "Piercing Blood: spear tip (close)", **close, "objs": [fighter("pose_beam"), target(), fx("beam", "piercing", H, {"ab:skin": 27, "ab:size": bs, "ab:len": 6.0}, 0.1)]})
sc.append({"label": "Dismantle vs Sukuna's cut (close)", **close, "objs": [fx("slash", "yuji", [0, 1.6, -6.2], {"ab:skin": 23, "ab:size": 1.0 * S, "ab:roll": 0}, 0.2), fx("slash", "sukuna", [0, 1.0, -7.6], {"ab:skin": 22, "ab:size": 1.2 * S, "ab:roll": 0}, 0.2)]})
sc.append({"label": "Supernova: from above (all ways)", "cam": [0.5, 12, -0.5], "look": [0, 1, -0.6], "objs": [fighter("pose_cup")] + pellets(3.0)})
json.dump(sc, open(sys.argv[1], "w"))
