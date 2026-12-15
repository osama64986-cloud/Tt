# Preview spec for the rb-abilities techniques (render: node tools/preview/fx2d_scene.cjs RP spec.json out.png)
import json, sys, math, random
random.seed(5)
S = 1.3
SK = {"kame": 0, "galick": 1, "bigbang": 3, "gold": 9, "white": 10, "water": 18, "ofa": 24}
def fighter(geo, tex, pose, t=0.4, pos=(0, 0, 0), yaw=0):
    return {"geo": geo, "tex": tex, "anims": [["ab.idle", 0.3], [f"ab.{pose}", t]], "pos": list(pos), "yaw": yaw}
def target(pos=(0, 0, -9)):
    return {"geo": "goku_base", "tex": "goku/base", "anims": [["ab.idle", 0.3]], "pos": list(pos), "yaw": 180}
def fx(kind, tex, pos, props, t=0.1, yaw=0):
    an = {"beam": "fx2d_beam.flow", "orb": "fx2d_orb.spin", "slash": "fx2d_slash.cut", "burst": "fx2d_burst.pop", "wave": "fx2d_wave.spread", "mark": "fx2d_mark.stay"}[kind]
    p = dict(props)
    if tex in SK and kind != "mark": p.setdefault("ab:skin", SK[tex])
    return {"geo": f"fx2d_{kind}", "tex": f"fx2d/fx2d_{kind}/{tex}", "anims": [[f"ab.{an}", t]], "props": p, "pos": list(pos), "yaw": yaw, "blend": True, "life": t}
cam = {"cam": [11.5, 3.0, -4.5], "look": [0, 1.2, -4.5]}
H = [0, 1.4, -0.5]
sc = []
veg = lambda pose: fighter("vegeta_ssj2", "vegeta/ssj2", pose)
# Final Explosion
sc.append({"label": "Vegeta - Final Explosion: charging", **cam, "objs": [veg("powerup"), target(), fx("burst", "gold", [0, 1, 0], {"ab:size": 2.0 * S}, 0.06)]})
sc.append({"label": "Final Explosion: the blast", **cam, "objs": [veg("pose_raise"), target(), fx("burst", "white", [0, 1, 0], {"ab:size": 4.5 * S}, 0.05), fx("burst", "gold", [0, 1, 0], {"ab:size": 5 * S}, 0.1),
    fx("wave", "gold", [0, 0.05, 0], {"ab:size": 11}, 0.2), fx("wave", "white", [0, 0.05, 0], {"ab:size": 8}, 0.12)]})
sc.append({"label": "Vegeta - Final Shine Attack (green)", **cam, "objs": [fighter("vegeta_ssb", "vegeta/ssb", "pose_beam"), target(), fx("beam", "ofa", H, {"ab:size": 2.2 * 0.85 * S, "ab:len": 8.2}, 0.15)]})
sc.append({"label": "Gohan - Father-Son Kamehameha", **cam, "objs": [fighter("gohan_ssj2", "gohan/ssj2", "pose_beam"), target(), fx("beam", "kame", H, {"ab:size": 2.6 * 0.85 * S, "ab:len": 8.2}, 0.15),
    fx("burst", "kame", [0, 1.3, -8.6], {"ab:size": 3 * S}, 0.08)]})
# Megiddo
rim = fighter("rimuru_demon_lord_demon_lord", "rimuru_demon_lord/demon_lord", "pose_raise", pos=(0, 0, 0))
tg = [0, 0, -9]
lenses = [[tg[0] + math.cos(k * 1.2566) * 4, 15, tg[2] + math.sin(k * 1.2566) * 4] for k in range(5)]
def ray(lp, n):
    to = [tg[0] + random.uniform(-0.4, 0.4), 0.8, tg[2] + random.uniform(-0.4, 0.4)]
    d = [to[i] - lp[i] for i in range(3)]; L = math.sqrt(sum(x * x for x in d))
    yaw = math.degrees(math.atan2(-d[0], d[2])); pitch = -math.degrees(math.asin(d[1] / L))
    return fx("beam", "white", lp, {"ab:size": 0.35 * 0.85 * S, "ab:len": L, "ab:pitch": pitch}, 0.1, yaw=yaw + 180)
wide = {"cam": [22, 12, -6], "look": [0, 7, -8]}
sc.append({"label": "Rimuru - Megiddo: water lenses in the sky", **wide, "objs": [rim, target(tg)] + [fx("orb", "water", l, {"ab:size": 0.9 * S * 0.62}, 0.3) for l in lenses]})
sc.append({"label": "Megiddo: focused rays pierce the target", **wide, "objs": [rim, target(tg)] + [fx("orb", "water", l, {"ab:size": 0.9 * S * 0.62}, 0.3) for l in lenses] + [ray(lenses[k], k) for k in range(3)]
    + [fx("burst", "white", [0, 0.9, -9], {"ab:size": 1.1 * S}, 0.06), fx("mark", "scorch", [0, 0.03, -9], {"ab:size": 0.8}, 0.3)]})
# War Hammer spikes
def spikes():
    out = []
    for k in range(9):
        a = random.uniform(0, 6.283); r = 0 if k == 0 else random.uniform(0.6, 2.6)
        base = [tg[0] + math.cos(a) * r, -0.3, tg[2] + math.sin(a) * r]
        tip = [base[0] + math.cos(a) * 0.6, base[1] + random.uniform(2.6, 4.2), base[2] + math.sin(a) * 0.6]
        d = [tip[i] - base[i] for i in range(3)]; L = math.sqrt(sum(x * x for x in d))
        out.append(fx("beam", "white", base, {"ab:size": 0.4 * 0.85 * S, "ab:len": L, "ab:pitch": -math.degrees(math.asin(d[1] / L))}, 0.1, yaw=math.degrees(math.atan2(-d[0], d[2])) + 180))
    return out + [fx("mark", "crack", [0, 0.03, -9], {"ab:size": 2.4}, 0.3)]
sc.append({"label": "Eren - War Hammer: hardened spikes", **cam, "objs": [fighter("eren_human", "eren/human", "powerup"), target(tg)] + spikes()})
json.dump(sc, open(sys.argv[1], "w"))
