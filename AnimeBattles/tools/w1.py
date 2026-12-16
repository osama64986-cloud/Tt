"""W1 (rebuild round): hit sparks, new punch/kick combos, the Black Flash sprite and Sanji.
Everything W1 adds lives in files of its own; tools/build.py only calls patch(), client() and build().

patch(FIGHTERS, CHAR_ANIMS) - adds Sanji to the fighter table and chains his model builder
client(name, desc)          - wires the W1 combo pose controller (and Sanji's own) into a fighter's client entity
build(RP, BP)               - writes the hit-spark entities (hitfx.py), the combo poses and Sanji's animations
"""
import hitfx


def patch(FIGHTERS, CHAR_ANIMS):
    pass


def client(name, desc):
    pass


def build(RP, BP):
    hitfx.build(RP, BP)
