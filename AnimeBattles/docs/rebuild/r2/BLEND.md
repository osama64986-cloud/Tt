# R2: abilities as 2D + 3D at once

Previews: `blend_beams.png` (left: 2D only as before, right: with the 3D core), `blend_orbs.png` (pairs: before / with
core: Spirit Bomb, Rasengan / Blue, Hollow Purple, Red, a big fire ball, a Kamehameha charge ball), `beam_growth.png`.

## How
- `tools/fx2d.py`: the beam and orb types got a solid core under the painted planes, shown only when the script sets
  the new int property `ab:c3` = 1 (default 0, so every other technique looks exactly as before).
  - beam: an octagonal rod (two 5.6 px boxes, one turned 45 degrees) along the shaft, growing and leaving with it, and
    a round voxel head at the tip. The ribbon's outline and glow stay visible round the rod: the 2D edge on a 3D body.
  - orb: a rounded voxel heart (seven octagon layers) inside the painted ball; the painted rim, swirl and glow round it.
  - shading is painted (entities draw unlit): top = the technique's white-hot core colour, sides core -> body, bottom
    body colour, from the technique's own palette (SKINS), so the colours are the existing anime colours.
  - one shared uv map for every core cube (no pixels borrowed from another part); `tools/check_uv_overlap.py` count for
    fx2d unchanged (108, all the crossed planes that existed before).
- `main.js` (R2 block): `R2_CORE` lists the techniques; `beam`, `projectile`, `chargeOrb` and those abilities' `run`
  are wrapped so the energy they spawn gets `ab:c3` a tick later, unless the caster is in a clash; a 2-tick loop turns
  the core off the moment its caster is locked in a clash. Rasengan vs Chidori gets no core.

## Techniques with a core (their own canon techniques only, nothing added to anyone's kit)
Goku: Kamehameha (all: normal, God, 10x Kaioken, Ultra Instinct, Instant), Spirit Bomb. Gohan: Kamehameha, Masenko,
Father-Son Kamehameha. Vegeta: Galick Gun, Final Flash (and full power), Big Bang Attack. Cell: Kamehameha, Solar
Kamehameha. Goku Black: Black Kamehameha. Gogeta: Big Bang Kamehameha. Frieza: Death Ball. Naruto (kid, Shippuden,
Hokage) and Minato: Rasengan, Big Ball Rasengan. Gojo: Red, Blue, Maximum Red / Blue, Hollow Purple (and 200%).

## Not touched (on purpose)
No star, no ground ring (NO_STAR_RING stays; the fx2d_burst / fx2d_wave types are not used), nothing in clashes,
nothing bigger than before (the core sits inside the existing painting), no new drawings. Slashes (Getsuga etc.) were
left 2D: a solid core on a crescent read badly in tests, so it was not added.

## Also in this round (job 2)
- Beams grow along their length: the tip travels out from the hands over about a second for a big beam (2.4 blocks a
  tick; thin finger beams 5), the width is fixed from the first frame (the old 8% width pulse and the swelling flare are
  gone), and at the end the tail leaves the hands and runs out after the tip instead of the beam narrowing. Damage
  follows the tip tick by tick (as before). The flare at the hands is a round glow, no longer a spiky star.
- `GROW` in fx2d.py is written without `math.lerp` (plain arithmetic), as the iPhone-safety rule asks.
