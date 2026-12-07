# Anime Multiverse Clash — bug audit (branch `audit`, base 81740c8)

Scope: RP/BP validity, `BP/scripts/main.js` runtime logic, per-form renders of every fighter (185 forms), and headless
battle simulation (476 fights + all game modes). Line numbers refer to `BP/scripts/main.js` at 81740c8.
Areas owned by other agents are only noted briefly (section 6).

## Tools written for this audit (all committed under `AnimeBattles/tools/`)

| Tool | What it does | Run (from `AnimeBattles/`) |
|---|---|---|
| `check_packs.py` | static RP/BP validator: manifests, geometry, box + per-face UVs vs texture size, render controllers vs `ab:form`/`ab:expr` ranges, animations/controllers, spawn eggs, lang, particles, items | `python3 -I tools/check_packs.py .` |
| `check_uv_overlap.py` | overlapping UV islands inside each texture (threshold > 1 px) | `python3 -I tools/check_uv_overlap.py .` |
| `check_script.py` | script-side static checks: every `POSE.*`/pose number used vs the pose animation controller, `SUMMON_COLOR` vs `KIND_*`, impossible form conditions | `python3 -I tools/check_script.py .` |
| `sim/sim2.mjs` | generic headless battle harness (HP/melee from BP JSON), form sequence with timestamps, winner, length, warnings; `USED_OUT=used.json` dumps abilities used | `bash tools/sim/prep.sh $PWD <dir> && cd <dir> && AB=<AnimeBattles> PAIRS=goku:frieza N=3 node sim2.mjs` |
| `sim/pot.mjs` | every fighter's forms / power / potential, NEAR and FAR pair lists | `node pot.mjs` (in the prepared dir) |
| `sim/modes.mjs` | drives `/scriptevent` ab:vs, random, war, arena builder, boss, crown, tournament, trophy, kill stick | `node modes.mjs` |
| `sim/mock.mjs` | mock of `@minecraft/server`; now validates `setProperty` against the real BP property ranges/types, logs swallowed errors (`stats.propErrors`), can spawn `ab:vfx`, `ab:summon`, fighters (clones/modes), handles `scriptEventReceive`, `world.getPlayers` | — |
| `sim/prep.sh` | copies the script into a sim dir and points it at the mock; `ALLWARN=1` disables the per-tag dedupe of `warn()` and appends a stack line | — |
| `preview/render.cjs` | now draws per-face-UV cubes (before, every flat part — Beerus' ears, sashes, decals — was missing) | — |

Clean results (no action needed): no JSON errors, every geometry/texture/render-controller reference resolves, all
`ab:form_N` events exist and match the form count of each fighter, `ab:form`/`ab:expr` indices never exceed the
geometry/skin arrays, no UV overlaps, every pose used by the script (max 77) has a controller state (0-77, property
range 0-80), no impossible form conditions, 476 simulated fights + all modes with **zero** script exceptions and zero
invalid `setProperty` calls, every fight ended with a winner.

---

## 1. Transformations / AI (highest impact)

### 1.1 CRITICAL — Goku and Vegeta skip Super Saiyan God (the red form) in almost every fight
- **What**: Goku goes Base → SS → SSB → UI (or Base → SSB → UI), Vegeta SS → SS2 → SSB → Ultra Ego; the red SSG form is
  never reached except against near-equal opponents, and there it lasts only ~3-5 s.
- **Evidence** (sim2, form@seconds): `goku vs frieza 0@0 1@… 5@… 6@…`; `goku vs beerus 0>5>6`; `goku vs whis 0>5>6`;
  `goku vs piccolo 0>5>6`; `vegeta vs frieza 1>4>5`. Assets are NOT the cause: render of `ab:goku` form 4 / `ab:vegeta`
  form 3 is correctly red (`/tmp/claude-0/s/664465282235/scratchpad/ssg.png`, `ssg2.png`), the render controller,
  BP `ab:form_4`/`ab:form_3` events and property ranges are all right.
- **Root cause**: `tryTransform` outmatched branch, main.js 6219-6229:
  ```js
  const match = def.forms.findIndex((f, i) => i > form && f.power * (...) >= tPower * 1.05);
  next = Math.min(match >= 0 ? match : last, Math.max(form + 1, last - 1));
  ```
  It jumps straight to the first form whose power beats the opponent's *current* power ×1.05. Any opponent above
  ~457 power (SSG 480/1.05; Vegeta 460/1.05 ≈ 438) makes `match` = SSB, so SSG (index 4 / 3) is skipped. Only when
  `nearEqual` (6228) does it step one form at a time — and then the hold between steps is `60` ticks (6207), but
  `s.formSince = tick` (6232) is set when the transform **starts**, while the form event fires 24 ticks later
  (`transform` → `every(4, 7)` → `i === 6`, 1215-1217). So the red form is visible for only ~36 ticks before the
  next answer.
- **Fix**:
  1. Mark mandatory forms: GOKU `forms[4]` (main.js 1417) and VEGETA `forms[3]` (1601): add `gate: true`.
  2. In the outmatched branch after computing `next` (after 6222):
     ```js
     const gate = def.forms.findIndex((f, i) => i > form && f.gate);
     if (gate >= 0) next = Math.min(next, gate);
     ```
  3. Count form time from when it appears: in `transform` at `i === 6` (after `triggerEvent`) add `s.formSince = now();`.
  4. Give gate forms a minimum hold: in 6207 use `const hold = (def.forms[form]?.gate ? 140 : outmatched ? (nearEqual && tPower < power * 1.6 ? 100 : 20) : 100);`
     (near-equal hold 60 → ~100 also spreads climbs over the fight, see 1.3).
- **Verify**: `PAIRS=goku:frieza,goku:beerus,goku:whis,vegeta:frieza,vegeta:beerus N=3 node sim2.mjs` → every seqA
  contains `4@` (Goku) / `3@` (Vegeta) and the next form comes ≥ 7 s later. In game: `/scriptevent ab:vs goku beerus`.

### 1.2 HIGH — Luffy downgrades between Gear 4 variants (and can "re-transform" into a weaker Gear 4)
- **Evidence**: `goku vs luffy`: Luffy `… 4@ 3@ 4@ …` (Boundman → Tankman → Boundman).
- **Root cause**: main.js 6224: `if (def.variants?.includes(next)) next = def.variants[random]` runs also when Luffy is
  already in a variant (form 3-5); `match` returns the next variant index, the random pick may then choose a lower or
  equal one. `nextForm` (2444) is correct; only the outmatched path is wrong.
- **Fix**: `if (def.variants?.includes(next) && !def.variants.includes(form)) next = def.variants[...]; else if (def.variants?.includes(form) && def.variants.includes(next)) next = def.nextForm(form);`
  (i.e. from any Gear 4 the next step is always Gear 5 = 6). Also guard: `if (next <= form) return false;`.
- **Verify**: `PAIRS=goku:luffy,luffy:kaido N=5` → Luffy's sequence is strictly increasing.

### 1.3 MEDIUM — Forms climbed too fast; many signature abilities are never used
- **Evidence** (`USED_OUT`, 476 fights): never used — Luffy 13/28 (`bellybounce, bound, cannon, cobra, elephant,
  giantpistol, jetgatling, kong, kongorgan, leo, python, redhawk, rhino`: all Gear 4 moves, because Gear 4 lasts
  only a few seconds), Whis `restore, rewind`, Naruto teen `kumite, rengan, shroudrush`, Naruto adult `arms, kumite`,
  Tanjiro `calm, flowing`, Gojo `purple200`, Frieza `saucer`, Sasuke `kagutsuchi`, Ichigo `regen`, Megumi `mahoraga`.
- **Root cause**: hold between near-equal answers 60 ticks (6207) counted from transform start (see 1.1); form-gated
  abilities (`cond: formOf(e) === N`) get 1-2 AI ticks. Some conds also require hp windows that never coincide
  (`mahoraga`: last-resort at low hp but fights end before; `regen`/`restore`/`rewind` are defensive heals whose hp
  window rarely opens before the KO).
- **Fix**: apply 1.1 steps 3-4; for the listed abilities relax `cond`/`weight` (e.g. Megumi `mahoraga` min hp 0.25 →
  0.4, Whis `rewind` once per fight at hp < 0.5). Re-run `USED_OUT` and aim for 0 unused.

### 1.4 LOW — `SUMMON_COLOR` lacks kinds 19-21 (Kaido dragon, Guanyin, Fox devil)
- **Evidence**: `check_script.py`: "SUMMON_COLOR has 19 entries; kinds 19, 20, 21 have no colour". main.js 303,
  kinds at 5179.
- **Effect**: `fx(..., SUMMON_COLOR[19] /* undefined */)` → `setColorRGB(undefined)` throws inside fx's try → the
  spawn aura/burst of those three summons silently never appears.
- **Fix**: append `C.blue /*19 Kaido dragon*/, C.gold /*20 Guanyin*/, C.blood /*21 Fox devil*/` to the array (303).

---

## 2. Script runtime / state

### 2.1 HIGH — Shadow clones become permanent after a world reload (or `/reload`)
- **Root cause**: clone lifetime is only in memory (`cs.cloneUntil`, 2843); `states` is a `Map` (601) lost on reload.
  The entity keeps the `ab_clone` tag, so after reload `state()` creates a fresh state without `cloneUntil`: the clone
  fights forever as a full fighter, yet is excluded from team counts (7200) — a team can't "lose" it and the fight
  end/arena heal logic waits on enemies it never counts.
- **Fix**: in `state()` (603) after creating `s`: `if (e.hasTag?.("ab_clone")) s.cloneUntil = now();` → the loop at
  6336 poofs it on the next tick. Also check that `ab:vfx`/`ab:summon` entities whose lifetime lives only in
  `vfxAlive` (memory) are removed by the cleanup loop after a reload.
- **Verify**: spawn Naruto vs anyone, wait for clones, `/reload` → clones vanish within a tick.

### 2.2 MEDIUM — Pose / expression / stance stuck after reload
- **Root cause**: `ab:pose`, `ab:expr`, `ab:stance` are persisted entity properties, but the timers that reset them
  (`later(...)`, `setExpr(e, 1, 34)` 1200, `setPose(e,0)` 1218) are lost on reload. A fighter saved mid-move keeps
  that pose (e.g. Kamehameha cup) until it next acts; an idle one never resets.
- **Fix**: in `state()` (when the state is newly created for a fighter): `try { e.setProperty("ab:pose", 0); e.setProperty("ab:expr", 0); } catch {}`.

### 2.3 MEDIUM — Blocks destroyed permanently when the scar list is full or the world closes
- **Root cause**: `carve` (714) always sets air; `scar` (749) silently refuses when `SCARS.length >= 30000`, and
  `SCARS` is memory-only, so a world closed before the 30 s regen loses every remembered block. Outside the arena
  real terrain is removed (`griefing()` defaults to **on**).
- **Fix**: in `carve` skip breaking (`continue`) when `SCARS.length >= 30000`; optionally persist a compact scar list
  to a dynamic property every few seconds and restore on load; consider default `ab:griefing` off outside arenas.

### 2.4 LOW — `scriptEventReceive` handler (7451) is not wrapped in try/catch
- One bad call (e.g. `p.getViewDirection()` on a player in a loading state) throws out of the handler with no warning.
  Wrap the body: `try { … } catch (err) { warn("scriptevent", err); }` (also the second handler at 8324).

### 2.5 LOW — Cinematic camera can stay on a player
- `cinematicAt` (920-935) clears the camera only `if (p.isValid)` at `ticks`; a player who relogs mid-shot or whose
  later() is lost by `/reload` keeps a free camera until they relog. Fix: on `world.afterEvents.playerSpawn` and on
  script start, run `camera @s clear` for all players (cheap and harmless).

### 2.6 LOW — form time measured from the transform start (see 1.1 step 3)
Same root cause as 1.1; listed separately because it also affects every fighter's "hold" and `inForm > 400` logic (6210).

---

## 3. Pack validity

| Sev | Item | Evidence | Fix |
|---|---|---|---|
| MEDIUM | Naruto animations reference bones that do not exist: `cape`, `leftShin`, `rightShin` (all 4 Narutos) and `orbs` (naruto_war) | `check_packs.py` INFO anim-bones | rename the animated bones in `RP/animations/naruto*.json` to the real bone names of `geometry.ab.naruto_*` (check the leg and orb bone names in the geometry files), or add the bones. Kicks/cape flutter/orb orbit are currently dead. |
| LOW | `geometry.ab.akaza_compass` bone `root` down-face uv `[192,0]` size 96 overflows the 256×256 texture | `check_packs.py` WARN geo-uv | change the down-face uv to fit (e.g. `[160,0]`) or shrink the face. |
| LOW | Shared animations animate `tail` on every fighter; only tailed fighters have it | INFO anim-bones ×61 | harmless (Bedrock ignores missing bones); no action, or split the tail channel into its own animation. |
| LOW | `min_engine_version` 1.21.60 in both manifests, README says Bedrock 1.26.50+, script API `@minecraft/server` 2.9.0 needs a newer client | `BP/manifest.json:12`, `README.md:30` | set `min_engine_version` to `[1, 26, 50]` (or the real minimum for 2.9.0) in BP and RP. |
| info | `rubble.json`/`rubble_dirt.json` use `textures/blocks/stone`/`dirt` | checker ERROR (false positive: vanilla textures) | none. |

---

## 4. Gameplay simulation (balance / durations)

Runs: 136 + 272 near-equal fights (NEAR list, each pair both sides), 68 far-apart fights. 0 errors, 0 draws.

| Set | Fights | Median | Min | Max | < 40 s | > 90 s |
|---|---|---|---|---|---|---|
| near-equal | 408 | 59-60 s | 7 s | 150 s | 54 | 30 |
| far apart | 68 | 9 s | 3 s | 65 s | 63 | 0 |

Targets: near-equal 40-90 s, mismatches short. Mismatches are good. Outliers:

- **MEDIUM — top DBZ tier ends far too fast** (7-18 s): frieza/beerus, beerus/whis, goku/frieza, cell/piccolo. Their
  potentials are 600-1000 and damage scales with `powerOf` while HP does not. Fix: scale melee/ability damage by
  `power / max(power, tPower)`-ish or give top-tier fighters more HP (BP `minecraft:health`), and apply 1.1 (forms
  now take longer). Verify: `PAIRS=frieza:beerus,beerus:whis,goku:frieza,cell:piccolo N=3` → ≥ 40 s.
- **LOW — Naruto/Sasuke war, Ichigo, Sukuna/Kakashi, Aizen too long** (120-150 s): heavy defence/regen (Six Paths
  regen, Susanoo absorb, Kamui intangibility). Reduce regen in their last forms or cap fight length with a sudden-death
  damage ramp after 90 s.
- **LOW — consistent "upsets"** (the lower-potential side wins every time, both sides): rengoku > tanjiro, tengen >
  power, akaza > todoroki, killua > tanjiro_demon, endeavor > gon, sukuna > kakashi, meruem > aizen,
  **sasuke_adult (190) > kenpachi (210)** in 4/4, sasuke_war > naruto_war 3/4. Either the potentials (form `power`)
  or the kits are off; for clear cases raise the listed potential of the loser, or lower the winner's.
- **LOW — toji vs gon 60-65 s** although listed FAR (potentials 108 vs 110: pot.mjs puts them in FAR by base form);
  fine as a near-equal fight.

Game modes (`modes.mjs`): vs, random, war 2-6, arena builder, boss, crown, tournament, trophy, kill stick all ran with
no errors and no invalid properties.

---

## 5. Visuals (per-form renders, `/tmp/claude-0/s/664465282235/scratchpad/r/b00..b23.png`)

| Sev | Fighter / form | Problem | Fix |
|---|---|---|---|
| MEDIUM | Ichigo Vasto Lorde | legs render black (texture region of the leg cubes is empty/dark) | paint the leg UV region white with red markings |
| MEDIUM | Kaido hybrid form | face shows the blue dragon colour | the hybrid skin's head region copies the dragon palette; use the human face |
| LOW | Gohan Beast | lilac spikes at the nape look detached | move/trim the back spike cubes |
| LOW | Naruto war (SPSM) | Truth-Seeking orbs not visible / never orbit | see §3 (`orbs` bone) |
| LOW | Luffy Gear 5 | straw hat still shown (anime: hat off / on back) | hide the hat bone in the G5 geometry |
| LOW | Meruem reborn, and some forms of other fighters | identical to the previous form (only label/aura change) | add a visible difference (skin tint/geometry) or merge the forms |

## 6. Areas owned by other agents (brief)
- **Invisible summons / body constructs** (Susanoo, Kurama, toads, Rika, Mahoraga…): agent (a).
- **Weapon placement + round pixel particle aura**: agent (b) — includes Denji's arm chainsaws pointing backwards.

---

## Summary

| # | Sev | Area | Item | Where |
|---|---|---|---|---|
| 1.1 | CRITICAL | AI | Goku/Vegeta skip Super Saiyan God; when shown it lasts 3-5 s | main.js 6207, 6219-6232, 1215; forms 1417, 1601 |
| 1.2 | HIGH | AI | Luffy downgrades between Gear 4 variants | main.js 6224 |
| 2.1 | HIGH | Runtime | Shadow clones permanent after reload | main.js 603, 2843, 6336 |
| 1.3 | MEDIUM | AI | forms climbed too fast, 27 abilities never used | main.js 6207 + ability conds |
| 2.2 | MEDIUM | Runtime | pose/expr stuck after reload | main.js 603 |
| 2.3 | MEDIUM | Runtime | permanent block loss (SCARS full / world closed) | main.js 714, 749 |
| 3 | MEDIUM | Pack | Naruto animation bones missing (cape, shins, orbs) | RP/animations naruto* |
| 4 | MEDIUM | Balance | top DBZ tier fights 7-18 s | damage/HP scaling |
| 5 | MEDIUM | Visual | Vasto Lorde black legs, Kaido hybrid blue face | textures |
| 1.4 | LOW | Runtime | SUMMON_COLOR missing kinds 19-21 | main.js 303 |
| 2.4 | LOW | Runtime | scriptevent handlers not try-wrapped | main.js 7451, 8324 |
| 2.5 | LOW | Runtime | cinematic camera may stay | main.js 920-935 |
| 3 | LOW | Pack | akaza_compass UV overflow; min_engine_version 1.21.60 | geo, manifests |
| 4 | LOW | Balance | war-tier fights 120-150 s; consistent upsets (sasuke_adult > kenpachi…) | potentials/kits |
| 5 | LOW | Visual | Gohan Beast spikes, SPSM orbs, G5 hat, identical forms | geo/textures |
