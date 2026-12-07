# Anime Multiverse Clash — bug audit (branch `audit`, base 81740c8)

Work in progress; sections are added as they are finished. Tools written for this audit (all committed):

- `tools/check_packs.py` — static RP/BP validator (manifests, geometry, UVs, texture sizes, render controllers vs
  `ab:form`/`ab:expr` ranges, animations/controllers, spawn eggs, lang, particles, items). Run from `AnimeBattles/`:
  `python3 -I tools/check_packs.py .`
- `tools/sim/sim2.mjs` — generic headless battle harness (any fighter; HP and melee damage read from the BP JSON;
  prints each fighter's form sequence with timestamps, winner, length, every script warning).
  `bash tools/sim/prep.sh $PWD <sim> && cd <sim> && AB=<AnimeBattles> PAIRS=goku:vegeta N=2 node sim2.mjs`
  (`USED_OUT=used.json` also dumps which abilities each fighter actually used).
- `tools/sim/pot.mjs` — prints every fighter's forms/powers/potential, and ready-made NEAR/FAR pair lists.
- `tools/sim/mock.mjs` — now validates `setProperty` against the real BP property ranges/types (it used a stale table:
  pose 0-24, colour 0-14, so it raised false errors and hid real ones), and can spawn `ab:summon` and fighters
  (shadow clones, modes) instead of throwing.
- `tools/preview/render.cjs` — now draws per-face-UV cubes (it ignored them, so every flat sprite part — Beerus' ears,
  wisps, sashes, decals — was missing from previews).

