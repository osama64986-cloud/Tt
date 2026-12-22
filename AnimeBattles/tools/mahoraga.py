"""Mahoraga (Eight-Handled Sword Divergent Sila Divine General), rebuilt on the fighters' rig (R1, after 2.9.9).

The old rig (maho_anims.py: its own bones, animations, pose controller and pre_animation variables) never moved in
game, so it is gone. The model (summons.mahoraga) now carries the shared player bones (root / body / head / rightArm /
leftArm / rightLeg / leftLeg, plus wheel and sword), so:

FIGHTER ab:mahoraga_general  exactly the pipeline of every fighter that moves in game: look / move / idle / stance /
    attack / flinch / airborne / pose_ctrl / mc_ctrl / w1_ctrl, the shared pose numbers and combos. Its model is the
    shikigami's, scaled down to a man's proportions (legs 12 units, like every fighter) and scaled back up by the
    entity (FIGHTER_SCALE), so in game it is exactly as tall as before. Extras, added like any fighter's CHAR_ANIMS:
    the wheel turning slowly on its head, and one more eighth of a turn while it adapts (ab:pose 22). The Sword of
    Extermination on its right forearm is only shown in the sword poses (render controller part visibility on
    ab:pose, SWORD_POSES); its fists use the boxing poses.

CREATURE ab:mahoraga  (Megumi's last shikigami, Sukuna's) built like the Ten Shadows (ten_shadows.spec_for): it rises
    out of a pool of shadow, idle / walk on the animation clock, and its moves as eased keyframe clips (ab:pose 1 jab -
    cross - hook, 2 hammer fist + uppercut, 3 the sword brought down, 4 hit, 7 a storm of blows). The blade stays on
    its forearm the whole time, as in the anime (a creature hides no part: check_packs). Its
    animations and controllers are in files of their own (RP/animations/mahoraga_shiki.animation.json).
"""
import json
import os

import summons as SM
import ten_shadows as TS
from ten_shadows import clip, K, wave

LEG = 17.0                       # the model's hip height (model units)
K_FIGHTER = round(12.0 / LEG, 4)  # the fighter's model: legs as long as every fighter's (12 units)
FIGHTER_SCALE = round(LEG / 12.0, 4)
# the poses in which the fighter's blade is out: the shared sword strikes (cut, backhand, cleave, thrust, rising,
# flurry, sweep), the big slash and its sword techniques
SWORD_POSES = [19, 28, 37, 38, 43, 44, 45, 60, 61, 70, 201]
Q = "query.property('ab:pose')"
CREATURE_K = 2.1                 # the shikigami's size (main.js MAHORAGA_SIZE)


# ------------------------------------------------------------------ fighter
def fighter_model():
    """The fighter's model: the shikigami's (no shadow pool) scaled to a fighter's proportions after export."""
    import constructs
    m = SM.mahoraga()

    def post(geo):
        g = geo["minecraft:geometry"][0]
        g["bones"] = constructs.transformed_bones(g, K_FIGHTER, [0, 0, 0])
        return geo
    m.post_geo = post
    return m


def fighter_animations():
    lt = "query.life_time"
    return {
        # the golden wheel turning slowly on its post
        "animation.ab.mg_wheel": {"loop": True, "override_previous_animation": False, "bones": {
            "wheel": {"rotation": [0, f"{lt} * 18.0", 0]}}},
        # adapting (ab:pose 22): one more eighth of a turn (45 degrees: the wheel looks the same when it lets go)
        "animation.ab.mg_wheel_turn": {"loop": "hold_on_last_frame", "animation_length": 0.5, "override_previous_animation": False,
                                       "bones": {"wheel": {"rotation": {"0.0": [0, 0, 0], "0.15": [0, 8, 0], "0.4": [0, 47, 0], "0.5": [0, 45, 0]}}}},
    }


CHAR_ANIMS = [("mg_wheel", "animation.ab.mg_wheel", "1.0"),
              ("mg_wheel_turn", "animation.ab.mg_wheel_turn", f"{Q} == 22")]


def sword_visibility():
    return " || ".join(f"{Q} == {p}" for p in SWORD_POSES)


def patch_render_controller(rc):
    r = rc["render_controllers"]["controller.render.ab.mahoraga_general"]
    # the user (2.9.14): the Sword of Extermination is part of Mahoraga's right forearm, as in the anime - it is always
    # there; its hands stay free, so it punches with its fists and cuts with the blade on its arm
    r["part_visibility"] = [{"*": True}]


def write_files(RP):
    with open(os.path.join(RP, "animations", "mahoraga_general.animation.json"), "w") as f:
        json.dump({"format_version": "1.10.0", "animations": fighter_animations()}, f, indent=1)


# ------------------------------------------------------------------ creature
def _creature_model():
    return SM.mahoraga(creature=True)


def creature_anims(k):
    p = lambda v: round(v * k, 3)  # noqa: E731
    Z = (0, 0, 0, 0)
    A = {}
    W = 1.1   # one stride (both feet) in 1.1 s: heavy and unhurried
    sw = f"math.sin({TS.LT} * {round(360 / W, 3)})"
    A["idle"] = clip(None, {   # it breathes, the shoulders roll, the head turns slowly to look round, the wheel turns
        "body": {"rotation": [wave(3.2, 1.5), wave(5.0, 3), 0]},
        "head": {"rotation": [wave(3.2, -1.5), wave(7.0, 16), 0]},
        "rightArm": {"rotation": [wave(3.2, -3, 0, -4), 0, wave(4.0, 2, 0, 5)]},
        "leftArm": {"rotation": [wave(3.2, -3, 0, -4), 0, wave(4.0, -2, 0, -5)]},
        "root": {"position": [0, wave(3.2, p(0.2)), 0]},
        "wheel": {"rotation": [0, f"{TS.LT} * 14.0", 0]}}, loop=True)
    A["walk"] = clip(W, {   # a heavy, straight-backed walk: long strides, the arms swinging against the legs
        "rightLeg": {"rotation": [f"{sw} * 26.0", 0, 0]}, "leftLeg": {"rotation": [f"-{sw} * 26.0", 0, 0]},
        "rightArm": {"rotation": [f"-{sw} * 18.0 - 4.0", 0, 5]}, "leftArm": {"rotation": [f"{sw} * 18.0 - 4.0", 0, -5]},
        "root": {"position": [0, f"-{p(LEG)} * (1.0 - math.cos({sw} * 26.0))", 0], "rotation": [0, f"{sw} * 4.0", 0]},
        "body": {"rotation": [4, f"-{sw} * 5.0", 0]},
        "head": {"rotation": [0, f"{sw} * 4.0", 0]},
        "wheel": {"rotation": [0, f"{TS.LT} * 14.0", 0]}}, loop=True)
    # ab:pose 1: left jab (0.5 s), right cross (0.95 s), left hook (1.45 s) - main.js petCombo hits [10, 19, 29] ticks
    A["atk1"] = clip(1.95, {
        "leftArm": {"rotation": K(Z, (0.3, -50, 0, -6), (0.5, -92, 0, 0), (0.65, -55, 0, -6), (1.15, -60, 0, -8),
                                  (1.3, -70, -50, -30), (1.45, -88, 35, -6), (1.6, -75, 30, -6), (1.95, 0, 0, 0))},
        "rightArm": {"rotation": K(Z, (0.3, -60, 0, 8), (0.65, -55, 0, 8), (0.8, -35, 0, 12), (0.95, -94, 0, 0),
                                   (1.1, -60, 0, 8), (1.6, -60, 0, 8), (1.95, 0, 0, 0))},
        "root": {"rotation": K(Z, (0.3, 0, -8, 0), (0.5, 0, -18, 0), (0.8, 0, 10, 0), (0.95, 0, 24, 0), (1.3, 0, 12, 0),
                               (1.45, 0, -30, 0), (1.6, 0, -26, 0), (1.95, 0, 0, 0)),
                 "position": K(Z, (0.5, 0, 0, p(-1.5)), (0.95, 0, 0, p(-3)), (1.45, 0, 0, p(-3.5)), (1.95, 0, 0, 0))},
        "body": {"rotation": K(Z, (0.3, 6, 0, 0), (0.5, 10, 0, 0), (0.95, 12, 0, 0), (1.45, 10, 0, 0), (1.95, 0, 0, 0))},
        "rightLeg": {"rotation": K(Z, (0.3, 12, 0, 2), (1.6, 12, 0, 2), (1.95, 0, 0, 0))},
        "leftLeg": {"rotation": K(Z, (0.3, -14, 0, -2), (1.6, -14, 0, -2), (1.95, 0, 0, 0))}})
    # ab:pose 2: both fists clasped overhead and hammered down (0.7 s), then a rising right uppercut (1.45 s)
    A["atk2"] = clip(2.0, {
        "rightArm": {"rotation": K(Z, (0.45, -175, 0, -20), (0.6, -170, 0, -20), (0.7, -60, 0, -18), (0.9, -50, 0, -14),
                                   (1.25, 20, 0, 10), (1.45, -150, 0, 4), (1.6, -140, 0, 4), (2.0, 0, 0, 0))},
        "leftArm": {"rotation": K(Z, (0.45, -175, 0, 20), (0.6, -170, 0, 20), (0.7, -60, 0, 18), (0.9, -50, 0, 14),
                                  (1.25, -70, 0, -8), (1.6, -60, 0, -8), (2.0, 0, 0, 0))},
        "body": {"rotation": K(Z, (0.45, -8, 0, 0), (0.6, -10, 0, 0), (0.7, 22, 0, 0), (0.9, 20, 0, 0), (1.25, 14, 0, 0),
                               (1.45, -8, 0, 0), (1.6, -6, 0, 0), (2.0, 0, 0, 0)),
                 "position": K(Z, (0.7, 0, p(-1.5), 0), (0.9, 0, p(-1.5), 0), (1.25, 0, p(-2), 0), (1.45, 0, 0, 0))},
        "root": {"rotation": K(Z, (0.9, 0, 0, 0), (1.25, 0, 14, 0), (1.45, 0, -16, 0), (1.6, 0, -14, 0), (2.0, 0, 0, 0)),
                 "position": K(Z, (0.7, 0, p(-1.5), p(-2.5)), (0.9, 0, p(-1.5), p(-2.5)), (1.25, 0, p(-2.5), p(-2.5)),
                               (1.45, 0, p(0.5), p(-3.5)), (2.0, 0, 0, 0))},
        "rightLeg": {"rotation": K(Z, (0.7, 18, 0, 3), (1.6, 14, 0, 3), (2.0, 0, 0, 0))},
        "leftLeg": {"rotation": K(Z, (0.7, -20, 0, -3), (1.6, -16, 0, -3), (2.0, 0, 0, 0))}})
    # ab:pose 3: the Sword of Extermination on its right forearm raised over the shoulder and brought down (contact
    # 1.3 s: main.js petSword hit 26 ticks), held in the ground, then back to its stance
    A["special"] = clip(2.8, {
        "rightArm": {"rotation": K(Z, (0.3, -40, 0, 10), (0.55, -40, 0, 10), (1.0, -172, 0, -12), (1.12, -178, 0, -14),
                                   (1.3, -38, 0, -4), (1.8, -34, 0, -4), (2.4, 0, 0, 0))},
        "leftArm": {"rotation": K(Z, (0.55, -50, 0, -10), (1.0, -60, 0, -20), (1.3, -30, 0, -30), (1.8, -30, 0, -30), (2.4, 0, 0, 0))},
        "body": {"rotation": K(Z, (1.0, -10, -10, 0), (1.12, -12, -12, 0), (1.3, 24, 6, 0), (1.8, 22, 6, 0), (2.4, 0, 0, 0)),
                 "position": K(Z, (1.12, 0, 0, 0), (1.3, 0, p(-2), 0), (1.8, 0, p(-2), 0), (2.4, 0, 0, 0))},
        "root": {"rotation": K(Z, (1.0, 0, 16, 0), (1.3, 0, -10, 0), (1.8, 0, -10, 0), (2.4, 0, 0, 0)),
                 "position": K(Z, (1.0, 0, 0, p(1)), (1.3, 0, p(-2.5), p(-4)), (1.8, 0, p(-2.5), p(-4)), (2.4, 0, 0, 0))},
        "rightLeg": {"rotation": K(Z, (1.0, 6, 0, 2), (1.3, 24, 0, 4), (1.8, 24, 0, 4), (2.4, 0, 0, 0))},
        "leftLeg": {"rotation": K(Z, (1.0, -4, 0, -2), (1.3, -30, 0, -4), (1.8, -30, 0, -4), (2.4, 0, 0, 0))},
        "head": {"rotation": K(Z, (1.0, 8, 0, 0), (1.3, -14, 0, 0), (2.4, 0, 0, 0))}})
    # ab:pose 4: a hard blow rocks it - the head and chest snap back, a half step back, then it leans straight back in
    A["hurt"] = clip(0.6, {
        "body": {"rotation": K(Z, (0.08, -14, 4, 0), (0.25, -10, 2, 0), (0.6, 0, 0, 0))},
        "head": {"rotation": K(Z, (0.08, -18, 6, 0), (0.25, -10, 0, 0), (0.6, 0, 0, 0))},
        "root": {"position": K(Z, (0.08, 0, 0, p(1.5)), (0.3, 0, 0, p(2)), (0.6, 0, 0, 0))},
        "rightArm": {"rotation": K(Z, (0.08, -20, 0, 14), (0.6, 0, 0, 0))}, "leftArm": {"rotation": K(Z, (0.08, -20, 0, -14), (0.6, 0, 0, 0))}})
    # ab:pose 7: a storm of blows, fist after fist (main.js petBarrage: a hit every 3 ticks)
    b = f"math.sin({TS.LT} * 1200.0)"
    A["barrage"] = clip(0.3, {
        "rightArm": {"rotation": [f"-88 + {b} * 26.0", f"{b} * 6.0", 0]},
        "leftArm": {"rotation": [f"-88 - {b} * 26.0", f"-{b} * 6.0", 0]},
        "root": {"rotation": [0, f"{b} * 10.0", 0], "position": [0, 0, p(-2)]},
        "body": {"rotation": [10, 0, 0]},
        "rightLeg": {"rotation": [14, 0, 3]}, "leftLeg": {"rotation": [-16, 0, -3]}}, loop=True)
    return A


def creature_spec():
    """constructs.CREATURES["mahoraga"], built like the Ten Shadows (rises out of its shadow)."""
    k = CREATURE_K
    spec = TS.spec_for(_creature_model, k, "Mahoraga", creature_anims(k), height=58 * k, pool=34,
                       poses={1: "atk1", 2: "atk2", 3: "special", 4: "hurt", 7: "barrage"})
    return spec   # (the blade stays on its forearm, as in the anime: a creature hides nothing - check_packs)


if __name__ == "__main__":
    print(sword_visibility())
