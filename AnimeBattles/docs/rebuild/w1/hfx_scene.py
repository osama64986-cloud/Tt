import json, math, random, sys
random.seed(int(sys.argv[2]) if len(sys.argv) > 2 else 3)
MODE = sys.argv[1] if len(sys.argv) > 1 else "test"
def norm(v):
    l = math.sqrt(sum(c*c for c in v)) or 1; return [c/l for c in v]
def rend_yaw(mcyaw, sign): return (180 + sign*mcyaw) % 360
FR = {"p1":6,"p2":6,"p3":6,"p4":6,"p5":7,"pl":5,"ph":7,"k1f":6,"k1s":6,"k2f":7,"k2s":7,"k3f":6,"k3s":6,"k4f":6,"k4s":6,"bf":8}
AIMED = {"p4","k1f","k1s","k2f","k2s","k3f","k3s","k4f","k4s"}; RISE = {"k1s","k2s","k3s","k4s"}
TINT = ["white","gold","red","purple","blue"]
def spark(kind, at, hit, eye, t=0.1, tint=0, sign=1, size=10):
    d = norm([eye[i]-at[i] for i in range(3)])
    pos = [at[i] + d[i]*0.55 for i in range(3)]
    yaw = math.degrees(math.atan2(-d[0], d[2])); pitch = max(-85, min(85, -math.degrees(math.asin(d[1]))))
    roll = 0
    if kind in AIMED:
        hz = math.hypot(d[0], d[2]); r = [d[2]/hz, 0, -d[0]/hz]
        u = norm([-d[1]*d[0], 1-d[1]*d[1], -d[1]*d[2]])
        sx = hit[0]*r[0]+hit[2]*r[2]; sy = sum(hit[i]*u[i] for i in range(3))
        th = math.degrees(math.atan2(sy, sx))
        roll = -(th - 60 if kind in RISE and abs(th) > 90 else th)
    else: roll = random.uniform(0, 360)
    roll = round(((roll % 360) + 540) % 360 - 180)
    tex = f"hitfx/{kind}/{'white' if kind=='bf' else TINT[tint]}"
    return {"geo": f"hitfx_{kind}", "tex": tex, "anims": [[f"ab.hitfx_{kind}.play", t]], "props": {"ab:sz": size, "ab:pt": round(pitch), "ab:rl": roll}, "pos": pos, "yaw": rend_yaw(yaw, sign), "unlit": True}
def contact(att, tgt, y, side, lift, top=1.95):
    f = norm([att[0]-tgt[0], 0, att[2]-tgt[2]]); right = [f[2], 0, -f[0]]
    at = [tgt[0] + f[0]*0.32 + right[0]*side*0.16, tgt[1] + top*y, tgt[2] + f[2]*0.32 + right[2]*side*0.16]
    return at, norm([-f[0], lift*0.9, -f[2]])
def fighter(geo, tex, pos, face_to, sign=1):
    d = norm([face_to[0]-pos[0], 0, face_to[2]-pos[2]])
    return {"geo": geo, "tex": tex, "anims": [], "pos": pos, "yaw": rend_yaw(math.degrees(math.atan2(-d[0], d[2])), sign)}
scenes = []
if MODE == "test":
    for sign in (1, -1):
        for cam in ([0, 1.5, 4], [4, 1.5, 0]):
            tgt = [0, 0, 0]; att = [0, 0, -1.6]
            at, hit = contact(att, tgt, 0.5, 1, 0)
            objs = [fighter("yuji_base", "yuji/base", tgt, att, sign), fighter("goku_base", "goku/base", att, tgt, sign), spark("k4f", at, hit, cam, 0.12, 0, sign)]
            scenes.append({"label": f"sign{sign} cam{cam}", "cam": cam, "look": [0, 1.1, -0.6], "objs": objs})
json.dump(scenes, open(f"hfx_{MODE}.json", "w"))
if MODE == "show":
    cam = [3.4, 2.3, 1.2]; look = [0, 1.15, -0.8]
    tgt = [0, 0, 0]; att = [0, 0, -1.55]
    rows = [("jab: P1 (rotates P1/P2/P3)", "p1", 0.78, 1, 0, "ab.jab_r", 0.18, 4, 0.1),
            ("jab: P2", "p2", 0.78, -1, 0, "ab.jab_r", 0.1, 0, 0.1),
            ("cross: P3", "p3", 0.8, 1, 0, "ab.jab_r", 0.1, 3, 0.15),
            ("uppercut: P4 rising", "p4", 0.82, 1, 1, "ab.upper", 0.2, 1, 0.1),
            ("rush: P5", "p5", 0.7, 0, 0, "ab.jab_r", 0.1, 2, 0.2),
            ("heavy: P-heavy", "ph", 0.72, 1, 0, "ab.mc_heavy_punch", 0.98, 1, 0.12),
            ("front kick: K4 front", "k4f", 0.5, 1, 0, "ab.knee", 0.25, 0, 0.12),
            ("roundhouse: K4 side", "k4s", 0.76, 1, 0, "ab.round", 0.25, 2, 0.12),
            ("axe kick: K2 front (down)", "k2f", 0.86, 0, -1, "ab.knee", 0.3, 0, 0.12),
            ("launcher: K2 side", "k2s", 0.6, 1, 1, "ab.round", 0.25, 4, 0.12),
            ("air kick: K3", "k3f", 0.6, 1, 0, "ab.round", 0.25, 4, 0.1),
            ("light kick: K1 side", "k1s", 0.5, 1, 1, "ab.round", 0.25, 0, 0.1),
            ("Black Flash f1", "bf", 0.72, 1, 0, "ab.jab_r", 0.1, 0, 0.06),
            ("Black Flash f3", "bf", 0.72, 1, 0, "ab.jab_r", 0.1, 0, 0.16),
            ("Black Flash f5", "bf", 0.72, 1, 0, "ab.jab_r", 0.1, 0, 0.26),
            ("pain light P-light", "pl", 0.75, 1, 0, "ab.jab_r", 0.1, 0, 0.08)]
    for lab, k, y, s, l, an, at_t, tint, st in rows:
        at, hit = contact(att, tgt, y, s, l)
        A = fighter("goku_base", "goku/base", att, tgt); A["anims"] = [["ab.stance", 0], [an, at_t]]
        T = fighter("yuji_base", "yuji/base", tgt, att); T["anims"] = [["ab.stance", 0]]
        scenes.append({"label": lab, "cam": cam, "look": look, "objs": [T, A, spark(k, at, hit, cam, st, tint)]})
    json.dump(scenes, open("hfx_show.json", "w"))
