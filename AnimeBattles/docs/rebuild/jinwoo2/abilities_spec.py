# Preview spec for the rb-jinwoo2 techniques (python3 abilities_spec.py > spec.json;
# render: node tools/preview/fx2d_scene.cjs RP spec.json out.png)
import json, math
S = 1.3
SK = {"blood": 12, "dark": 13, "gold": 9, "white": 10, "rasen": 8, "love": 25, "pink": 25}
def fighter(geo, tex, pose, t=0.4, pos=(0, 0, 0), yaw=0):
    return {"geo": geo, "tex": tex, "anims": [["ab.idle", 0.3], [f"ab.{pose}", t]], "pos": list(pos), "yaw": yaw}
def target(pos=(0, 0, -4)):
    return {"geo": "goku_base", "tex": "goku/base", "anims": [["ab.idle", 0.3]], "pos": list(pos), "yaw": 180}
def fx(kind, tex, pos, props, t=0.1, yaw=0):
    an = {"beam": "fx2d_beam.flow", "orb": "fx2d_orb.spin", "slash": "fx2d_slash.cut", "burst": "fx2d_burst.pop", "wave": "fx2d_wave.spread", "mark": "fx2d_mark.stay"}[kind]
    p = dict(props)
    return {"geo": f"fx2d_{kind}", "tex": f"fx2d/fx2d_{kind}/{tex}", "anims": [[f"ab.{an}", t]], "props": p, "pos": list(pos), "yaw": yaw, "blend": True, "life": t}
cam = {"cam": [8.5, 2.6, -2.0], "look": [0, 1.2, -2.0]}
T = [0, 1.2, -4]
sc = []
toji = lambda p, **k: fighter("toji_sorcerer", "toji/sorcerer", p, **k)
sc.append({"label": "Toji - Chain of a Thousand Miles (spear on its chain)", "cam": [12, 3, -5], "look": [0, 1.2, -5], "objs": [toji("cleave"), target((0, 0, -10)),
    fx("beam", "white", [0, 1.3, -0.4], {"ab:size": 0.18 * S, "ab:len": 9.4}, 0.15), fx("burst", "white", [0, 1.2, -10], {"ab:size": 1.6 * S}, 0.06)]})
sc.append({"label": "Toji - Heavenly Restriction: Blindside (cut from behind)", **cam, "objs": [toji("big_slash", pos=(0, 0, -5.6), yaw=180), target(),
    fx("slash", "white", T, {"ab:size": 2.2 * S, "ab:roll": 150}, 0.1), fx("wave", "white", [0, 0.05, 0], {"ab:size": 2.5}, 0.15), fx("mark", "crack", [0, 0.03, 0], {"ab:size": 1.4}, 0.3)]})
ken = lambda p: fighter("kenpachi_patch", "kenpachi/patch", p)
sc.append({"label": "Kenpachi - Eyepatch Off (reiatsu pillar)", "cam": [11, 4, -1], "look": [0, 1.2, -1], "objs": [ken("powerup"), target((0, 0, -5)),
    fx("burst", "gold", [0, 1.2, 0], {"ab:size": 3.4 * S}, 0.06), fx("wave", "gold", [0, 0.05, 0], {"ab:size": 7}, 0.2), fx("mark", "crack", [0, 0.03, 0], {"ab:size": 3}, 0.3)]})
sc.append({"label": "Kenpachi - Ryote: two-handed cleave", **cam, "objs": [ken("cleave"), target((0, 0, -2.4)),
    fx("slash", "gold", [0, 1.2, -2.4], {"ab:size": 3.0 * S, "ab:roll": 90}, 0.1)] + [fx("mark", "gash", [0, 0.03, -1.6 * k], {"ab:size": 1.6, "ab:roll": 0}, 0.3) for k in (1, 2, 3)]})
sc.append({"label": "Kaido - Ragnaraku", "cam": [12, 5, -2], "look": [0, 1.2, -2.5], "objs": [fighter("kaido_human", "kaido/human", "leap_cleave", 0.5), target((0, 0, -3)),
    fx("burst", "purple", [0, 0.6, -3], {"ab:size": 3.2 * S}, 0.06), fx("wave", "purple", [0, 0.05, -3], {"ab:size": 7}, 0.2), fx("mark", "crater", [0, 0.03, -3], {"ab:size": 3.6}, 0.3)]})
sc.append({"label": "Minato - Flying Thunder God: Level Two (finisher)", **cam, "objs": [fighter("minato_hokage", "minato/hokage", "palm"), target((0, 0, -2.2)),
    fx("burst", "rasen", [0, 1.2, -2.2], {"ab:size": 2.4 * S}, 0.06), fx("slash", "white", [0, 1.2, -2.2], {"ab:size": 1.3 * S, "ab:roll": 40}, 0.05)]})
sc.append({"label": "Shigaraki - Rivet Stab (All For One)", **cam, "objs": [fighter("shigaraki_awakened", "shigaraki/awakened", "palm"), target()]
    + [fx("beam", "dark", [0, 1.3, -0.4], {"ab:size": 0.3 * S, "ab:len": 3.6, "ab:pitch": p}, 0.15, yaw=y) for p, y in ((0, 0), (4, 6), (-4, -6))] + [fx("burst", "dark", T, {"ab:size": 1.8 * S}, 0.06)]})
sc.append({"label": "Makima - Crushing by Name", "cam": [12, 4, -4], "look": [0, 1.2, -5], "objs": [fighter("makima_devil", "makima/devil", "prayer"), target((0, 0, -8)), target((3, 0, -9))]
    + [fx("burst", "blood", [x, 1.2, z], {"ab:size": 2 * S}, 0.06) for x, z in ((0, -8), (3, -9))] + [fx("mark", "splat", [x, 0.03, z], {"ab:size": 1.4}, 0.3) for x, z in ((0, -8), (3, -9))]})
sc.append({"label": "Gyomei - Third Form: Stone Skin (flail whirl)", "cam": [9, 4, -1], "look": [0, 1, 0], "objs": [fighter("gyomei_stone", "gyomei/stone", "cleave"), target((0, 0, -3.6)),
    fx("wave", "white", [0, 0.05, 0], {"ab:size": 4.4}, 0.15)]})
sc.append({"label": "Mitsuri - Fourth Form: Heat Pangs", **cam, "objs": [fighter("mitsuri_love", "mitsuri/love", "big_slash"), target((0, 0, -2.4)),
    fx("slash", "pink", [0, 1.2, -2.4], {"ab:size": 1.6 * S, "ab:roll": 10}, 0.1), fx("slash", "pink", [0, 1.4, -2.4], {"ab:size": 1.6 * S, "ab:roll": 170}, 0.05)]})
print(json.dumps(sc))
