"""W1 (rebuild round): hit sparks, new punch/kick combos and the Black Flash sprite.
Everything W1 adds lives in files of its own; tools/build.py only calls client() and build().

client(name, desc)  - wires the W1 combo pose controller into a fighter's client entity
build(RP, BP)       - writes the hit-spark entities (hitfx.py) and the combo poses (w1_moves.py)
"""
import hitfx
import w1_moves


def client(name, desc):
    w1_moves.client(name, desc)


def build(RP, BP):
    hitfx.build(RP, BP)
    w1_moves.build(RP)
