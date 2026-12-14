# 2D painted ability effects — reference sheet (Anime Multiverse Clash, branch rebuild-214)

Source of the ability list: `BP/scripts/main.js` loaded under a mock of `@minecraft/server` and dumped from
`FIGHTERS` + `V21B_FIGHTERS`: **82 fighters, 663 abilities** (raw dump: `/tmp/claude-0/s/664465282235/scratchpad/ext/list.txt`,
JSON: `/tmp/claude-0/s/664465282235/scratchpad/ext/fighters.json`). Helper column = which `SIG.*` builder made it
(`beam`, `ball`, `drop`, `wave`, `slash`, `rush`, `strike`, `strike-blade` = `SIG.strike` with `blade:true`) or `custom` (own `run()`).

Descriptions are my own summaries of how each technique looks in the anime/manga (checked against the fandom wikis / general knowledge).

## 0. Colour constants in main.js (hex)

| const | hex | const | hex | const | hex |
|---|---|---|---|---|---|
| white | #ffffff | kiYellow | #ffed8c | kameBlue | #59bfff |
| gold | #ffd933 | ssbBlue | #33b3ff | silver | #d9e0ff |
| kaioken | #ff261a | galick | #bf4dff | bigBang | #99d9ff |
| flash | #fff266 | ego | #bf33f2 | hakai | #730d99 |
| blue | #2673ff | red | #ff1f1f | purple | #b333ff |
| void | #0a0a1a | black | #050505 | heal | #99ffcc |
| fire | #ff7314 | blood | #bf0514 | haki | #8c0d1a |
| nika | #fff7d9 | steam | #ffc7cc | ce | #598cff |
| death | #e64dd9 | zoro | #8cf28c | nue | #ff52d9 |
| water | #59b8ff | ofa | #73ff8c | whip | #141f17 |
| smoke | #8c8c94 | volt | #a6e0ff | saw | #d9dbe6 |
| ember | #ff8c1f | petal | #ff9ed1 | (local) sun | #ffb840 |

Inline colours seen: Ulquiorra green `#4df28c`; Shinobu lilac `#cc99ff`; Mitsuri pink `#ff8cbf`; Muichiro mist `#d9ebf2`;
Gyomei stone `#b89e7a`; Obanai violet `#a673d9`; Sanemi wind `#99ffb3`; Tengen gold `#ffcc4d`; bombs `#ff8026`;
Yoriichi sun `#ff801f` (13th `#ff4714`); Hisoka gum `#ff78c7`; Shanks `#d91a26`; Whitebeard quake `#dbf2ff`;
Madara wood `#73522e`; Jinwoo `#9452ff`; Rimuru slime `#73c7ff`, black flame `#521f6b`, disintegration `#fff5d1`;
Shigaraki dust `#8c8073`; Eren titan `#ffd966`, harden `#b3e0ff`.

## 1. Effect families (build these; everything below maps onto them)

General rules for ALL families
- Flat painted sprites (camera-facing billboard OR a fixed plane oriented along travel), soft additive glow layer + opaque
  painted core. Anime look = **bright near-white core, saturated colour body, darker/outlined edge**.
- Projectiles fly their set range then **vanish** (fade/shrink 4–6 ticks). On contact with a block or entity they **break**:
  spawn the family's IMPACT decal(s) (see I1–I4) and a short burst.
- `arena` column = whether the impact also carves blocks. Only the huge techniques do; everything else leaves cosmetic
  decals only (crack/crater sprites on the ground that fade after ~3–5 s).
- Style: `clean` (smooth painted gradient), `glow` (clean + wide additive halo), `pixel` (hard-edged low-res pixel art,
  nearest filtering, no smoothing), `rough` (painted with jagged/torn edge, splinter flecks).
- One texture per family can be **greyscale + tinted** by colour (core stays white): this covers most rows. Only the
  APPROVED / special looks need their own fixed-colour textures.

| # | family | shape (2D) | travel | impact | params | texture strategy |
|---|---|---|---|---|---|---|
| F1 | **BEAM** | long flat ribbon (2 crossed planes) with a round **head bulb** at the front and a flared muzzle ring at the hands; layers: white core 35% width, colour body, soft edge glow | extends from hands to `length` over 3–5 ticks, holds `ticks`, then thins out from the back | head explodes: E1 burst + I2 crater decal; big ones carve a trench along the line | core, edge, width (0.2 finger beam … 6 blocks), length, style clean/glow, `spiral` flag (SBC), `jagged` flag (lightning beams) | 1 greyscale strip texture (tinted) + 1 head-bulb sprite; special: black-core beams (Mugetsu, Cero Oscuras, Black Kamehameha rose) use an **inverted** strip (dark core, coloured rim) |
| F2 | **ORB** | round ball sprite: white hot centre, colour body, rim glow; optional swirl lines (Rasengan), crackle (lightning) or rings (Truth-Seeking) | straight or homing, speed ~1.3 blocks/tick, range ~36–40 | pops into E1 burst + small I1 scorch; volley = many small ones | core, edge, size 0.3–3, style (clean/glow/swirl/pixel), homing | 1 greyscale orb + 1 swirl-orb overlay (rotating) + 1 crackle overlay |
| F3 | **GIANT ORB (DROP)** | huge sphere 3–8 blocks, raised overhead first (grows), then thrown/falls | slow (0.9), falls from above toward target | big dome flash E2 + shockwave ring R1 + **crater I3**; arena damage on the big ones | same as F2 + size 3–8 | reuse F2 textures scaled; Spirit Bomb / Supernova / Death Ball get extra surface detail (bubbling, sun spots) |
| F4 | **CRESCENT SLASH** | flying crescent/arc blade (flat plane, oriented to the swing roll) | straight, fast (1.6–2), range ~28 | cut decal I4 on blocks + spark burst; large ones cleave a line | colour core/edge, size 1–6, roll angle, style clean/rough/pixel | **(a) Sukuna rough PIXEL cut (APPROVED, keep)**; **(b) Final Yuji THIN cut (APPROVED, keep)**; (c) generic clean crescent, tinted (Getsuga, Zoro, Death Wave…) ; (d) inverted dark crescent (Kuroi/True Getsuga: black body, red rim) |
| F5 | **THIN CUT (instant)** | straight hairline slice that appears ON the target (no flight), 1–3 frames, then a delayed "split" flash | instant at target | white flash line + hairline crack I4 | colour, length 1.5–4, count, angle | shares the cut textures of F4 (a)/(b)/(c) drawn straight |
| F6 | **X-SLASH / MULTI-CUT** | 2+ crossed cuts or a fan of arcs (sword combos, Getsuga Jujisho, Web net, barrage of cuts in a sphere) | instant/close or flies as one cross | cross-shaped crack decal | count, colour, spread | built from F4/F5 sprites (no new texture) |
| F7 | **RING WAVE (SHOCKWAVE)** | flat expanding ring on the ground (+ optional vertical dome flash) — painted ring with bright inner edge, fading outer | expands from caster to radius 3–16 over 6–10 ticks | knockback only; big ones (Shinra Tensei, Conqueror's Haki, Gura quake) add radial **cracks I2** | colour, radius, thickness, style (clean / distortion-white / dark haki with red lightning) | 1 greyscale ring texture + 1 "haki" ring (black with red bolts) |
| F8 | **GROUND CRACK / CRATER** (impact decal) | flat ground decal: radial crack lines (I2), crater bowl with rim debris (I3), straight fissure (I4) | none (spawned at impact) | fades after 3–5 s; only `arena=yes` rows actually remove blocks | size, crack count | 3 decal textures, dark grey lines, no tint |
| F9 | **PILLAR** | vertical column of energy/flame/ice/light rising out of the ground (billboard cylinder) | rises at target (or under caster), holds, collapses upward | upward burst; small crater | colour, height 4–30, width | 1 vertical gradient texture (tinted) + flame-edge variant |
| F10 | **FLAME** | painted flame sheet: tongues of fire, yellow-white base → orange → red tips; dragon/tiger heads are flame sprites with eyes | jets/cones straight, or a flame creature that flies | scorch decal + ember particles | colour set (orange fire / black Amaterasu / blue-white / sun), size | 1 flame-sheet texture, 1 flame-creature head (dragon), recolour for black flames (black body, dark red rim) |
| F11 | **LIGHTNING** | jagged bolt strips (pre-drawn 3–4 variants, swapped every 2 ticks) + crackle orb on the hand | instant zap to target, or falls from sky, or a lightning-beast shape that runs | flash + small scorch; Kirin = huge bolt from sky + crater | colour (blue-white chidori, pink Nue, purple, black, green OFA), thickness | 3 greyscale bolt strips (tinted) + Kirin dragon-head bolt |
| F12 | **WATER** | painted water: flowing ribbon with white foam crests (Breathing water forms = calligraphic ukiyo-e waves), jet, splash wave | follows the sword arc or flies straight | splash ring + droplets | colour #59b8ff body, #ffffff foam, #1f5fa8 dark line | existing `fx_water_jet` / `fx_water_wave` (Max Elephant) + 1 "breathing wave arc" sprite |
| F13 | **PETALS / PARTICLES / SWARM** | many small sprites: cherry-blossom blades, playing cards, butterflies, kunai, shuriken, crows, bats, chains links | swarm flows/homes, or a volley | each piece cuts (tiny I4) | sprite id, count, colour | small atlas: petal, card, kunai, shuriken, senbon, butterfly, chain link, crow, feather, rock chunk |
| F14 | **FIST IMPACT** | punch "star burst": white flash star + colour speed-lines + expanding ring; Black Flash = black/red lightning splitting the air | close range (dash in) | I2 small cracks; huge punches (Serious Punch, Detroit/USS Smash) = cone of wind that clears a path | colour, size, style (clean / black-flash) | 1 impact-star texture (tinted) + 1 Black Flash texture (fixed: black bolts, red rim) |
| F15 | **AURA / BUFF / SELF** | painted flame aura around the body, or a dome/barrier hemisphere | stays on caster | — (no projectile) | colour, size | 1 aura flame ring, 1 barrier dome |
| F16 | **DOMAIN / FIELD** | big scene-level effect (Unlimited Void, Malevolent Shrine, Chimera Garden, Limbo, Infinite Tsukuyomi) | around caster | — | — | **keep existing domain implementations**; only their slashes/projectiles use F4/F5 |
| F17 | **BLOOD (pixel)** | **APPROVED pixel-art blood** from `docs/redo/blood_tex.png`: dark-red ball with highlight + dripping base, teardrop, beam with layered reds and a spear tip | ball/drop thrown, beam straight (Piercing Blood) | red splat decal (pixel) | dark #5a0008, mid #bf0514, bright #e8202a, highlight #ff9a9a | keep as-is; reuse for other blood users (Power, Muzan, Tanjiro-demon, Nezuko, Makima's Bang) |
| F18 | **PAINTED CURSED ORB (Gojo)** | **APPROVED painted look** from `docs/redo/sheet_purple.png`: glossy sphere with swirling inner lines, thin white lightning crackles, bright rim, soft halo; Purple tears a dark trench | Blue = pulls (stays at point, implodes), Red = repels (straight, explodes outward), Purple = slow huge sphere straight to target | Blue: inward-spiral ring; Red: outward blast ring; Purple: erases a trench (arena YES) | Blue #2673ff core #bfe0ff; Red #ff1f1f core #ffd0d0; Purple #b333ff core #f0d8ff, rim #ffffff | keep; Blue/Red must use SAME painted style as Purple (request 8) |

Impact sub-decals used by the tables: **E1** small burst (flash star + sparks), **E2** big dome explosion (white-hot
hemisphere then coloured smoke ring), **I1** scorch mark, **I2** radial cracks, **I3** crater (bowl + rim debris; carves
when arena=yes), **I4** straight cut fissure (carves a 1-wide line when arena=yes), **R1** ground ring.

### APPROVED looks — do NOT redesign
1. **Sukuna's slashes** (Dismantle, Dismantle: Web, Dismantle Barrage, Cleave, World-Cutting Slash, shrine slashes):
   rough PIXEL-ART crescent (bottom variant in `docs/redo/variants.png`): white body, jagged black top edge with
   splinters, thin red outline glow, red after-image trailing. Family F4(a)/F5.
2. **Final Yuji's Dismantle / Cleave**: thinner, black edge, white middle, **no red glow** (bottom rows of
   `docs/redo/cmp.png`). Family F4(b)/F5.
3. **Hollow Purple** painted 2D (Blue in one hand, Red in the other, they meet, sphere tears forward leaving a
   trench, flies TOWARD the target) — `docs/redo/sheet_purple.png`. Family F18.
4. **Gojo's Blue and Red** on their own: same painted style as the Purple. Family F18.
5. **Yuji's blood** pixel art (ball, drop, beam with spear tip) — `docs/redo/blood_tex.png`. Family F17.

### Arena damage policy (only these carve blocks)
Kamehameha at high forms (God/UI/10x Kaioken/Big Bang/Beast), Final Flash, Final Galick Cannon / Final Explosion-class,
Galaxy Breaker, Spirit Bomb, Hollow Purple (both), Maximum Red/Blue, World-Cutting Slash, Fuga, Malevolent Shrine (inside),
Supernova (Frieza) / Death Ball, Rasenshuriken (all large variants), Tailed Beast Bomb (+ Rasenshuriken),
Truth-Seeking ball Planetary/Ultra, Tengai Shinsei, Chibaku Tensei, Shinra Tensei (Pain), Kirin, Indra's Arrow,
Susanoo Sword (Madara/Sasuke War/Adult), Mugetsu, Getsuga Tensho True Bankai, Bajrang Gun, Kong Gun,
Omega Blaster, Gigantic Impact, Eraser Blow, United States of Smash (Deku, All Might), Serious Punch, Serious Table Flip,
Sea-Quake / Gura quake punch, Divine Departure, Azure Dragon (Kaido Blast Breath), Entei, Sphere of Destruction,
Hell Flare, Zero Hand, Black Lightning Storm, The Rumbling, Lanza del Relampago, Divine Departure, Moonbow (Kokushibo),
Ninth Form: Rengoku, Adult Gon's Rock, Beerus' Sphere of Destruction / DBC, Jiren Full Power Blast, Gogeta Big Bang Kamehameha,
Solar Kamehameha (Cell), Beast Kamehameha (Gohan), Omega Blaster / Eraser Blow (Broly), Meteor (Madara), Chibaku Tensei (Madara, Pain).
The `arena` column in the tables is authoritative.

NOTE on Final Yuji's **Supernova**: in the manga (Choso's technique, per jujutsu-kaisen.fandom) it is several small
compressed-blood orbs that burst outward like buckshot in all directions — not a big explosion. So it is F17 pixel blood
orbs, arena = no.
Everything else: cosmetic cracks/craters that fade.

---

## 2. Per-fighter tables

Columns: **id | label | helper | family | colours (core → edge) | travel | impact | arena**.
Rows added fighter by fighter below.

### Goku (`ab:goku`) — 17 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `kiai` | Kiai | wave | F7 RING WAVE (distortion) | clear white #ffffff, faint heat-shimmer | expands from body, invisible-ish air blast | knockback, dust R1 | no |
| `kivolley` | Ki Barrage | ball | F2 ORB volley | white core → kiYellow #ffed8c | rapid straight volley of small yellow-white ki balls | many small E1 pops, smoke | no |
| `godkame` | God Kamehameha | beam | F1 BEAM (glow) | white core → kaioken-red/crimson #ff1f1f edge, pink-white halo | thick straight wave, ~44 | huge E2 + trench crater I3 along end | yes |
| `uikame` | Ultra Instinct Kamehameha | beam | F1 BEAM (glow) | white core → silver #d9e0ff edge, pale-blue halo | straight, very thick | E2 + I3 crater | yes |
| `dragonthrow` | Dragon Throw | custom | F14 + R1 | gold #ffd933 swirl lines | grab, spin, throw | landing I2 cracks | no |
| `afterimage` | Afterimage Technique | custom | F15 afterimage | translucent copy of fighter, cyan outline | stays/fades | — | no |
| `solarflare` | Solar Flare | custom | F15 flash | pure white #ffffff full-screen sun burst, yellow rays | instant flash at face | blind | no |
| `superkame` | 10x Kaioken Kamehameha | beam | F1 BEAM (glow) | white core → ssbBlue #33b3ff, red Kaioken aura rim #ff261a | straight, widest | E2 + long trench I3 | yes |
| `meteor` | Meteor Smash | rush | F14 FIST IMPACT ×N | white → gold #ffd933 | teleport combo | last hit slams down: I3 small crater | no |
| `silverdragon` | Silver Dragon Flash | rush | F14 FIST IMPACT ×N | white → silver #d9e0ff, blue speed lines | silver-flash dash punches | star bursts | no |
| `ki` | Ki Blast | custom | F2 ORB | white → kiYellow #ffed8c | single quick ball straight | E1 | no |
| `kame` | Kamehameha | custom | F1 BEAM | white core → kameBlue #59bfff edge, cyan halo; cupped-hands charge orb | straight from hip-cupped palms | E1 + I2; at form ≥3 carves I3 | form≥3 only |
| `it` | Instant Transmission | custom | F15 teleport | yellow #ffed8c flicker lines | vanish/appear | — | no |
| `itkame` | Instant Kamehameha | custom | F1 BEAM short | white → kameBlue #59bfff | point-blank, 30 long | E2 at target | no |
| `kaioken` | Kaioken | custom | F15 AURA | red #ff261a flame aura, white inner | on self | — | no |
| `dragonfist` | Dragon Fist | custom | F10-style golden DRAGON + F14 | gold #ffd933 dragon silhouette (long serpentine body, head with whiskers) | fist flies forward with dragon coiling out of it | dragon wraps target, big E2 | yes |
| `spiritbomb` | Spirit Bomb | custom | F3 GIANT ORB | white-cyan core → kameBlue #59bfff, translucent with bright rim and swirl | gathered overhead (grows), slowly thrown down | E2 dome engulfs, I3 large crater | yes |

### Vegeta (`ab:vegeta`) — 13 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `finalgalick` | Final Galick Cannon | beam | F1 BEAM (glow) | white core → galick violet #bf4dff edge, magenta halo | straight, very thick | E2 + I3 trench | yes |
| `atomic` | Atomic Blast | beam | F1 BEAM | white → kiYellow #ffed8c | straight | E1 + I2 | no |
| `galaxy` | Galaxy Breaker | drop | F3 GIANT ORB | white → ssbBlue #33b3ff, crackle overlay | charged overhead, thrown | E2 + I3 big crater | yes |
| `barrier` | Energy Barrier | wave | F15 dome / F7 | kiYellow #ffed8c dome | expands round body | knockback | no |
| `finalimpact` | Final Impact | custom | F2 ORB → BEAM (blue) | white → ssbBlue #33b3ff | one-hand palm wave, straight | E2 | no |
| `gammaburst` | Gamma Burst Flash | beam | F1 BEAM (glow) | white → flash #fff266 | two-hand straight | E2 + I3 | no |
| `egorush` | Ultra Ego: Destruction Barrage | rush | F14 FIST IMPACT ×N | white → ego magenta #bf33f2, violet lightning | teleport flurry | star bursts | no |
| `barrage` | Ki Barrage | custom | F2 ORB volley | white → kiYellow #ffed8c | rapid barrage (dozens), "Galick barrage" | smoke cloud of small E1 | no |
| `galick` | Galick Gun | custom | F1 BEAM | white → galick #bf4dff | straight, from both palms | E1 + I2 | no |
| `bigbang` | Big Bang Attack | custom | F2 ORB (glow) | white core → bigBang #99d9ff, big outer halo | single one-palm ball, straight | large E2 dome | yes |
| `finalflash` | Final Flash | custom | F1 BEAM (glow) | white core → flash yellow #fff266 edge, gold halo; electric yellow sparks at hands | straight, widest DB beam, 48 long | E2 + long trench I3 | yes |
| `hakai` | Hakai | custom | F2 ORB small + F15 | ego #bf33f2 / hakai #730d99 sparkle | thrown or palm, small purple orb | target dissolves into purple motes (no blast) | no |
| `dash` | Dash | custom | F15 trail | ssbBlue #33b3ff streak | dash | — | no |

### Gojo (`ab:gojo`) — 12 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `maxred` | Reversal Red: Maximum | beam | F18 PAINTED ORB (Red) → beam | white core → red #ff1f1f, crimson halo, painted style as Purple | fingertip red ball blasts forward as a wide repel wave | huge outward E2, I3 crater | yes |
| `blueorbs` | Lapse Blue: Orbs | ball | F18 PAINTED ORB (Blue) small | bright core #bfe0ff → blue #2673ff, swirl lines | several small Blue orbs, straight | each implodes (inward ring) | no |
| `infinityrush` | Infinity Barrage | rush | F14 ×N + blue tint | white → blue #2673ff | teleport flurry | star bursts | no |
| `maxblue` | Lapse Blue: Maximum Output | custom | F18 PAINTED ORB (Blue) huge | #bfe0ff → #2673ff, dark-blue gravity rings | appears above target; pulls everything inward | inward spiral, rubble pulled in, I3 crater | yes |
| `gojobf` | Black Flash | rush | F14 BLACK FLASH | black #050505 bolts, red #8c0d1a rim, white flash | close | spatial-distortion flash, I2 | no |
| `blue` | Blue | custom | F18 PAINTED ORB (Blue) | core #bfe0ff → blue #2673ff, painted swirl + white crackles (APPROVED style) | appears at point, pulls target in | implosion ring, small I2 | no |
| `red` | Red | custom | F18 PAINTED ORB (Red) | core #ffd0d0 → red #ff1f1f, painted swirl + crackles (APPROVED style) | fingertip, fires straight fast | outward blast E2 | no |
| `purple200` | Hollow Purple 200% | custom | F18 HOLLOW PURPLE (APPROVED) | #f0d8ff core → purple #b333ff, white rim, black trench | Blue+Red merge, huge sphere flies to target | erases a trench I3 line, E2 | yes |
| `purple` | Hollow Purple | custom | F18 HOLLOW PURPLE (APPROVED) | Blue #2673ff + Red #ff1f1f meet → purple #b333ff | slow huge sphere toward target, leaves dark trench | erasure trench, E2 | yes |
| `domain` | Domain Expansion | custom | F16 DOMAIN (Unlimited Void) | black starry space, white light rings | around caster | — (keep existing) | no |
| `rct` | Reverse Cursed Technique | custom | F15 heal | heal #99ffcc glow | self | — | no |
| `tp` | Teleport | custom | F15 teleport | white flicker | — | — | no |

### Itadori (`ab:yuji`) — 7 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `lariat` | Lariat | rush | F14 FIST IMPACT ×N | white | arm lariat dash | star bursts | no |
| `bfchain` | Black Flash Chain | rush | F14 BLACK FLASH ×N | black #050505 bolts, red #8c0d1a rim | chain of Black Flashes | distortion flashes, I2 | no |
| `divergentrush` | Divergent Fist Barrage | rush | F14 ×N + delayed echo | white → ce blue #598cff | punches, second delayed impact ring | double star | no |
| `slaughter` | Slaughter Demon | rush | F14 ×N + F17 blood | white → blood #bf0514 | frenzy | blood splats (pixel) | no |
| `divergent` | Divergent Fist | custom | F14 + delayed echo | ce #598cff blue wisp then second impact | close | two-stage burst | no |
| `blackflash` | Black Flash | custom | F14 BLACK FLASH | black bolts #050505 splitting the air, red-crimson #ff1f1f rim, white flash core | close | black lightning burst + I2 | no |
| `manji` | Manji Kick | custom | F14 kick | ce #598cff | leaping kick | star + I2 | no |

### Itadori (`ab:yuji_final`) — 11 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `flowingred` | Flowing Red Scale | rush | F14 ×N + F17 | white → blood #bf0514 red flowing aura | blood-boosted flurry | pixel blood splats | no |
| `bloodmeteor` | Blood Meteorite | ball | F17 BLOOD (pixel ball, APPROVED) | dark #5a0008 / mid #bf0514 / highlight #ff9a9a | thrown pixel blood ball (Blood Meteorite) | pixel splat + E1, I2 | no |
| `divergent` | Divergent Fist | custom | F14 + delayed echo | ce #598cff | close | two-stage burst | no |
| `blackflash` | Black Flash | custom | F14 BLACK FLASH | black #050505 / red #ff1f1f | close | I2 | no |
| `bf7` | Black Flash x7 | custom | F14 BLACK FLASH ×7 | black/red, bigger each hit | 7 chained hits | growing cracks I2 | no |
| `dismantle` | Dismantle | custom | F4(b) THIN CUT (APPROVED Final Yuji) | white middle, black edge, NO red | flies straight, thinner than Sukuna's | I4 hairline | no |
| `cleave` | Cleave | custom | F5 THIN CUT (APPROVED Final Yuji) | white middle, black edge, NO red | on target, grid of 2–3 cuts | I4 fissure | no |
| `piercing` | Piercing Blood | custom | F17 BLOOD BEAM (pixel, APPROVED) | layered reds #5a0008/#bf0514/#e8202a, pale #ff9a9a core, spear tip | compressed blood fires straight, very fast, thin | pierces; small pixel splat | no |
| `supernova` | Supernova | custom | F17 BLOOD ORBS (pixel) | #bf0514 balls with highlight | several small compressed-blood orbs around him burst out like buckshot in all directions (per wiki: Choso's buckshot) | many small splats, I2 | no (it is a buckshot, not a nuke) |
| `rct` | Reverse Cursed Technique | custom | F15 heal | #99ffcc | self | — | no |
| `domain` | Domain Expansion | custom | F16 DOMAIN | white | — keep existing | — | no |

### Sukuna (`ab:sukuna`) — 13 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `web` | Dismantle: Web | slash | F4(a) SUKUNA PIXEL CUTS (APPROVED) ×grid | white body, jagged black edge, red #ff1f1f glow + red after-image | a net/grid of cuts flies forward | I4 grid of fissures | no |
| `maxelephant` | Max Elephant | wave | F12 WATER | water #59b8ff jet, white foam | shikigami drops from sky + sprays | splash ring | no |
| `dismantlebarrage` | Dismantle Barrage | slash | F4(a) SUKUNA PIXEL CUTS ×N | white / black jagged / red glow | many crescents fly in a fan | I4 cuts | no |
| `mahoraga` | Ten Shadows: Mahoraga | custom | summon (existing creature) | — | — | — | no |
| `nue` | Ten Shadows: Nue | custom | F11 LIGHTNING (pink) | nue pink #ff52d9 bolts, white core | bird dives from sky | pink lightning flash, I1 | no |
| `dogs` | Divine Dogs | rush | summon (existing creature) | white / black dogs | — | bites | no |
| `blackflash` | Black Flash | custom | F14 BLACK FLASH | black / red | close | I2 | no |
| `dismantle` | Dismantle | custom | F4(a) SUKUNA PIXEL CUT (APPROVED) | white, jagged black top edge, splinters, red glow | flies straight | I4 cut | no |
| `cleave` | Cleave | custom | F5 SUKUNA PIXEL CUT on target | white / black / red | instant, adjusts to target, 2–3 cuts | I4 + blood | no |
| `fuga` | Fuga | custom | F10 FLAME ARROW (Fuga) | white-hot core → fire #ff7314 → flash #fff266; flame bow and arrow shape | draws flame bow, arrow flies straight | engulfing E2 firestorm dome, I3 + scorch | yes |
| `rct` | Reverse Cursed Technique | custom | F15 heal | #99ffcc | self | — | no |
| `worldslash` | World-Cutting Slash | custom | F4(a) WORLD-CUTTING SLASH (pixel, giant) | white / jagged black / red glow, 3× size, black space-crack line | one enormous slash across the arena | cuts space: long I4 fissure carved | yes |
| `shrine` | Malevolent Shrine | custom | F16 DOMAIN (Malevolent Shrine) | blood #bf0514, white slashes | keep existing; its slashes = F4(a) | cuts everywhere | yes (inside) |

### Luffy (`ab:luffy`) — 28 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `cannonball` | Gomu Gomu no Cannon Ball | custom | F14 + R1 | haki #8c0d1a, steam pink #ffc7cc | rolling body slam | R1 ring | no |
| `bellybounce` | Tankman: Belly Bounce | custom | F7 + bounce | haki / steam | balloon belly bounce back | R1 | no |
| `jetpistol` | Jet Pistol | custom | F14 stretch-fist | white speed lines, steam | fast fist streak | E1 star | no |
| `giantpistol` | Giant Pistol | custom | F14 giant fist | haki #8c0d1a black-red armament fist | huge fist straight | E2 + I2 | no |
| `kongorgan` | Kong Organ | custom | F14 giant fists ×N | haki black/red fists | barrage of giant fists | I2 | no |
| `dawnwhip` | Dawn Whip | slash | F4(c) white crescent | nika cream #fff7d9 / white | swinging leg wave | I4 | no |
| `dawnrocket` | Dawn Rocket | rush | F14 ×N | nika white | rocket charge | star bursts | no |
| `redhawk` | Red Hawk | custom | F10 FLAME fist | fire #ff7314 flames on haki fist | fist flies with flame trail | fiery E2 + scorch | no |
| `jetgatling` | Jet Gatling | rush | F14 ×N | white blurred fists | rapid | stars | no |
| `culverin` | Culverin | custom | F14 haki fist | haki | close | I2 | no |
| `rhino` | Rhino Schneider | rush | F14 dash | haki | charging headbutt | star | no |
| `blackmamba` | Black Mamba | rush | F14 ×N | haki black fists | rapid | stars | no |
| `pistol` | Gum-Gum Pistol | custom | F14 stretch-fist | white, steam | stretch punch straight | E1 | no |
| `gatling` | Gum-Gum Gatling | custom | F14 ×N | white | rapid stretch punches | stars | no |
| `bazooka` | Gum-Gum Bazooka | custom | F14 two-palm | white | two palms push | E1 + knockback | no |
| `whip` | Gum-Gum Whip | custom | F4(c) leg sweep | white arc | swinging leg | knockback | no |
| `elephant` | Elephant Gun | custom | F14 giant fist | haki black-red, huge | giant fist | E2 + I3 | no |
| `kong` | Kong Gun | custom | F14 giant fist | haki, gigantic | gigantic fist | E2 + I3 crater | yes |
| `leo` | Leo Bazooka | custom | F14 two-palm | haki | twisted two-palm | E2 | no |
| `bound` | Bound | custom | F15 Gear 4 | haki black-red body | — | — | no |
| `cobra` | King Cobra | custom | F14 homing fist | haki | curving punch | E1 | no |
| `python` | Python | custom | F14 homing fist | haki | curving punch | E1 | no |
| `cannon` | Tankman: Armament Belly Slam | custom | F14 belly slam | haki | slam | R1 | no |
| `conqueror` | Conqueror's Haki | custom | F7 RING (haki) | black ring with red/black lightning | expands far | knockout, R1 | no |
| `bajrang` | Bajrang Gun | custom | F14 GIANT FIST (Gear 5) | nika cream/white fist, white steam clouds | island-size fist flies straight | huge E2 + long trench I3 | yes |
| `lightning` | Grab Lightning | custom | F11 LIGHTNING grabbed | flash yellow #fff266 | grabs lightning and hurls it | bolt flash, I1 | no |
| `rubber` | Rubber Ground | custom | F15 toon ground | nika white | ground turns rubbery wave | R1 bounce | no |
| `gigant` | Gigant | custom | F15 grow | nika white | self giant | stomp R1 | no |

### Zoro (`ab:zoro`) — 13 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `pound108` | 108 Pound Cannon | slash | F4(c) CRESCENT ×3 (air blades) | white → zoro green #8cf28c | three crescent blades straight | I4 cuts | no |
| `toragari` | Tiger Hunt | rush | F6 X-SLASH | white → green | lunging 3-sword downward cross | I4 cross | no |
| `ushibari` | Bull Needle | rush | F6 dash cut | white → green | dash through | I4 | no |
| `hiryu` | Flying Dragon Blaze | custom | F10 FLAME DRAGON cut | fire #ff7314 tornado/dragon flames | leaps, spiralling flame slash downward | fire scorch + I4 | no |
| `kokujo` | Black Rope Dragon Twister | custom | F7 tornado + F6 | haki black/red + green | spinning tornado dragon | R1 | no |
| `yakkodori` | Yakkodori | custom | F4(c) CRESCENT | white → green | single air blade | I4 | no |
| `onigiri` | Oni Giri | custom | F6 X-SLASH (3 lines) | white → green, haki edge | dash through, triple cut | I4 | no |
| `tatsumaki` | Tatsumaki | custom | F7 TORNADO + cuts | green #8cf28c wind spiral | tornado at target | cuts | no |
| `phoenix` | 36 Pound Phoenix | custom | F4(c) huge CRESCENT | white → green with haki dark edge | one big air blade | I4 fissure | no |
| `shishi` | Shishi Sonson | custom | F5 THIN CUT | white line | iai dash (instant) | I4 | no |
| `asura` | Kyutoryu Asura | custom | F6 (9 swords) | haki dark aura, green blades, ghostly asura | multi-cut | I4 ×9 | no |
| `rengoku` | Purgatory Oni Giri | custom | F6 + flame | haki + fire | flaming Oni Giri | I4 + scorch | no |
| `sanzen` | Three Thousand Worlds | custom | F6 X-SLASH big | white / haki | spinning 9-sword cut | I4 | no |

### Frieza (`ab:frieza`) — 15 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `blackbeam` | Black Death Beam | beam | F1 thin BEAM (inverted) | void black core → magenta #e64dd9 rim | finger beam straight | pierce + I2 | no |
| `blackchop` | Black Frieza: One Blow | strike | F5 one blow | void black / white | instant | R1 | no |
| `blackwave` | Black Frieza: Black Storm | wave | F7 RING (dark) | void black with violet edge | expands | R1 | no |
| `deathwave` | Death Wave | slash | F4(c) CRESCENT | pink #e64dd9 | thin wave of the hand | I4 | no |
| `deathstorm` | Death Storm | wave | F7 RING | pink #e64dd9 | swirling storm | R1 | no |
| `deathchaser` | Death Chaser | ball | F2 ORB homing | pink #e64dd9 | homing | E1 | no |
| `supernova` | Supernova | custom | F3 GIANT ORB (sun) | white-yellow core → fire orange #ff7314, sunspot texture | raised overhead on a finger, hurled | E2 planet-buster, big I3 | yes |
| `psychobomb` | Death Psycho Bomb | custom | F15 telekinetic burst | pink #e64dd9 | target lifted then explodes | E2 | no |
| `deathbeam` | Death Beam | custom | F1 finger BEAM (thin) | white core → pink-violet #e64dd9 | finger, needle-thin, fast | pierce | no |
| `barrage` | Death Beam Barrage | custom | F1 finger BEAMS ×N | white → pink #e64dd9 | rapid needles | pierce | no |
| `deathball` | Death Ball | custom | F3 GIANT ORB | orange-red #ff7314 core, dark red rim | raised overhead on a finger, slowly thrown | E2 + big I3 | yes |
| `saucer` | Death Saucer | custom | F4 SPINNING DISC (Kienzan) | pink #e64dd9 / white edge, spinning saw | homing disc | I4 cut | no |
| `nova` | Nova Strike | custom | F14 body charge | pink aura | ramming dash | E2 | no |
| `telekinesis` | Telekinesis | custom | F15 | pink outline | lift/throw | — | no |
| `goldbeam` | Golden Death Beam | custom | F1 BEAM | gold #ffd933 core, pink edge | finger beam | E1 | no |

### Naruto (`ab:naruto_kid`) — 8 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `kunai` | Kunai & Shuriken Barrage | ball | F13 kunai/shuriken volley | silver #d9e0ff steel sprites, white glint | thrown straight volley | tiny I4 nicks | no |
| `clonebody` | Clone Body Blow | rush | F14 ×N | white smoke puffs per clone | clones dogpile | stars | no |
| `clones` | Shadow Clone Jutsu | custom | summon (clones) + smoke | white #ffffff smoke puffs | — | — | no |
| `rendan` | Uzumaki Barrage | custom | F14 ×N (Uzumaki Barrage) | white | clones kick up then slam down | I2 | no |
| `rasengan` | Rasengan | custom | F2 SWIRL ORB (held) | white-cyan core → kameBlue #59bfff swirl, cyan rings | held in palm, driven into target | grinding spiral blast, I2 spiral crack | no |
| `gamabunta` | Summoning: Gamabunta | custom | summon + F12 water bullet | white / kameBlue | toad blade slash / water gun | splash | no |
| `claw` | Chakra Claw | custom | F15 chakra claw | fire red-orange #ff7314 bubbling chakra arm | reaching claw | I4 claw marks | no |
| `roar` | Nine-Tails Roar | custom | F7 RING roar | red-orange #ff7314 chakra shock | expands | R1 | no |

### Naruto (`ab:naruto_teen`) — 15 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `kunai` | Shadow Clone Kunai Barrage | ball | F13 kunai/shuriken volley | silver #d9e0ff steel sprites, white glint | thrown straight volley | tiny I4 nicks | no |
| `rengan` | Sage Art: Super Big Ball Rasen-Rengan | custom | F3 GIANT SWIRL ORB ×2 | white → blue #2673ff swirl | two giant Rasengan driven down | E2 + I3 | no |
| `shroudrush` | Chakra Shroud Rush | custom | F14 ×N | red-orange shroud | dash | stars | no |
| `clones` | Shadow Clone Jutsu | custom | summon (clones) + smoke | white #ffffff smoke puffs | — | — | no |
| `rasengan` | Rasengan | custom | F2 SWIRL ORB (held) | white-cyan core → kameBlue #59bfff swirl, cyan rings | held in palm, driven into target | grinding spiral blast, I2 spiral crack | no |
| `odama` | Big Ball Rasengan | custom | F2 SWIRL ORB big | white → kameBlue swirl | slammed down | I3 spiral crater | no |
| `wind` | Wind Style: Rasenshuriken | custom | F2 RASENSHURIKEN | white core, pale cyan #bfefff shuriken blades (4 spinning wind blades + ring), high-pitched | thrown straight | expanding dome of microscopic wind blades E2, I3 crater | yes |
| `gamabunta` | Summoning: Gamabunta | custom | summon + F12 water bullet | white / kameBlue | toad blade slash / water gun | splash | no |
| `v2arms` | Chakra Arm Stretch | custom | F17-ish red chakra arm | blood #bf0514 dark red chakra | stretching arm | grab | no |
| `v2roar` | Chakra Roar | custom | F7 RING | dark red #bf0514 chakra | roar blast | R1 | no |
| `minibijuu` | Mini Tailed Beast Bomb | custom | F2 ORB dark | black core, purple-blue rim, white-blue spark | spat from mouth | E2 | no |
| `bijuu` | Tailed Beast Bomb | custom | F3 TAILED BEAST BOMB | black/dark-purple #1a0a2a core, blue-white #99d9ff rim halo | launched from the mouth straight | huge E2 dome + I3 crater | yes |
| `shuriken` | Sage Art: Rasenshuriken | custom | F2 RASENSHURIKEN | white core, cyan-white #bfefff blades; sage version with orange rim | thrown straight | wind-blade dome E2, I3 | yes |
| `rendan2` | Sage Art: Rasengan Barrage | custom | F2 SWIRL ORB ×N | white → blue #2673ff | multiple Rasengan from clones | I2 | no |
| `kumite` | Frog Kumite | custom | F14 + sage aura | kiYellow #ffed8c | sage-mode punches | stars | no |

### Naruto (`ab:naruto_war`) — 18 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `kuramafist` | Kurama Mode Fists | rush | F14 ×N | gold #ffd933 chakra fists | rush | stars | no |
| `tbballs` | Mini Tailed Beast Bomb Barrage | ball | F2 dark ORB volley | black → violet #730d99 | rapid mini bombs | E1 | no |
| `kassault` | Kurama Avatar Assault | custom | summon (Kurama avatar) + F7 | gold #ffd933 chakra fox | avatar strikes | R1 + I2 | no |
| `clones` | Shadow Clone Jutsu | custom | summon (clones) + smoke | white #ffffff smoke puffs | — | — | no |
| `rasengan` | Flash Rasengan | custom | F2 SWIRL ORB (held) | white-cyan core → kameBlue #59bfff swirl, cyan rings | held in palm, driven into target | grinding spiral blast, I2 spiral crack | no |
| `shuriken` | Rasenshuriken | custom | F2 RASENSHURIKEN | white core, cyan-white #bfefff blades; sage version with orange rim | thrown straight | wind-blade dome E2, I3 | yes |
| `rendan2` | Rasengan Barrage | custom | F2 SWIRL ORB ×N | white → blue #2673ff | multiple Rasengan from clones | I2 | no |
| `arms` | Chakra Arms | custom | F15 chakra arms | gold / orange | reaching arms | grab | no |
| `bijuu` | Tailed Beast Bomb | custom | F3 TAILED BEAST BOMB | black/dark-purple #1a0a2a core, blue-white #99d9ff rim halo | launched from the mouth straight | huge E2 dome + I3 crater | yes |
| `bijuushuriken` | Tailed Beast Rasenshuriken | custom | F2 RASENSHURIKEN + bomb | black core, orange/gold blades | thrown | huge E2 + I3 | yes |
| `kclaw` | Kurama's Claws | custom | F4 claw slashes | gold #ffd933 | claw swipes | I4 ×3 | no |
| `sageodama` | Sage Art: Super Big Ball Rasengan | custom | F3 GIANT SWIRL ORB | white → blue | slammed down | I3 | no |
| `gudo` | Truth-Seeking Balls | custom | F2 BLACK ORBS (Truth-Seeking) | black #050505 matte orbs, thin grey rim | orbit him, shot straight | disintegrate (black puff) | no |
| `lava` | Lava Release: Rasenshuriken | custom | F2 RASENSHURIKEN (lava) | white-yellow core → lava orange #ff6a00, black crust | thrown | molten E2 | yes |
| `magnet` | Magnet Release: Rasengan | custom | F2 SWIRL ORB (magnet) | gold / black sand swirl | thrown | E1 | no |
| `planetary` | Planetary Rasengan | custom | F2 SWIRL ORB ×4 orbiting | white → blue, 3 small orbiting | thrown | E2 | no |
| `yang` | Six Paths: Yang Power | custom | F15 heal / F7 | gold #ffd933 light | ring | — | no |
| `ultra` | Six Paths Ultra Big Ball Rasenshuriken | custom | F3 GIANT RASENSHURIKEN | white core, blue-cyan blades, orange sage rim | huge, thrown | giant E2 + I3 | yes |

### Naruto (`ab:naruto_adult`) — 14 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `hokagecombo` | Hokage Clone Combo | rush | F14 ×N | white | clones | stars | no |
| `tbballs` | Mini Tailed Beast Bomb Barrage | ball | F2 dark ORB volley | black → violet #730d99 | rapid mini bombs | E1 | no |
| `kassault` | Kurama Avatar Assault | custom | summon (Kurama avatar) + F7 | gold #ffd933 chakra fox | avatar strikes | R1 + I2 | no |
| `clones` | Shadow Clone Jutsu | custom | summon (clones) + smoke | white #ffffff smoke puffs | — | — | no |
| `rasengan` | Rasengan | custom | F2 SWIRL ORB (held) | white-cyan core → kameBlue #59bfff swirl, cyan rings | held in palm, driven into target | grinding spiral blast, I2 spiral crack | no |
| `odama` | Big Ball Rasengan | custom | F2 SWIRL ORB big | white → kameBlue swirl | slammed down | I3 spiral crater | no |
| `shuriken` | Rasenshuriken | custom | F2 RASENSHURIKEN | white core, cyan-white #bfefff blades; sage version with orange rim | thrown straight | wind-blade dome E2, I3 | yes |
| `rendan2` | Sage Art: Rasengan Barrage | custom | F2 SWIRL ORB ×N | white → blue #2673ff | multiple Rasengan from clones | I2 | no |
| `kumite` | Frog Kumite | custom | F14 + sage aura | kiYellow #ffed8c | sage-mode punches | stars | no |
| `arms` | Chakra Arms | custom | F15 chakra arms | gold / orange | reaching arms | grab | no |
| `bijuu` | Tailed Beast Bomb | custom | F3 TAILED BEAST BOMB | black/dark-purple #1a0a2a core, blue-white #99d9ff rim halo | launched from the mouth straight | huge E2 dome + I3 crater | yes |
| `bijuushuriken` | Tailed Beast Rasenshuriken | custom | F2 RASENSHURIKEN + bomb | black core, orange/gold blades | thrown | huge E2 + I3 | yes |
| `baryon` | Baryon Punch | custom | F14 (Baryon) | blood-red/orange #bf0514 chakra, flame-like | close punch | E2 + I2 | no |
| `baryonrush` | Baryon Rush | custom | F14 ×N | red/orange | rush | stars | no |

### Sasuke (`ab:sasuke_kid`) — 7 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `fireball` | Great Fireball | custom | F10 FLAME BALL (Great Fireball) | white-yellow #fff4c0 centre → fire #ff7314 → red rim | blown from mouth, big ball straight | fiery E2, scorch I1 | no |
| `phoenix` | Phoenix Flower | custom | F10 FLAME ORBS ×N | yellow → fire orange | several small fireballs (hidden shuriken) | small scorches | no |
| `lion` | Lion Combo | custom | F14 ×N | white | kicks up, slam down | I2 | no |
| `chidori` | Chidori | custom | F11 LIGHTNING (Chidori) | white core → kameBlue #59bfff jagged bolts, chirping | in hand, lunging thrust | pierce + electrical burst | no |
| `blackChidori` | Chidori (Cursed Seal) | custom | F11 LIGHTNING (dark) | hakai #730d99 / black bolts | in hand thrust | burst | no |
| `fuma` | Demon Wind Shuriken | custom | F13 big shuriken | silver #d9e0ff | thrown spinning | I4 | no |
| `dragonflame` | Dragon Flame Jutsu | custom | F10 FLAME stream | fire #ff7314 | line of fire along wire | scorch | no |

### Sasuke (`ab:sasuke`) — 14 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `chidorikatana` | Chidori Katana | rush | F11 + F5 | kameBlue blade sheath of lightning | dash cuts | I4 | no |
| `dragonflame` | Dragon Flame Jutsu | custom | F10 FLAME stream | fire #ff7314 | line of fire along wire | scorch | no |
| `onslaught` | Susanoo Onslaught | custom | F4 Susanoo crescent | purple #b333ff ghost slashes | Susanoo slashes | I4 | no |
| `chidori` | Chidori | custom | F11 LIGHTNING (Chidori) | white core → kameBlue #59bfff jagged bolts, chirping | in hand, lunging thrust | pierce + electrical burst | no |
| `fireball` | Great Fireball | custom | F10 FLAME BALL (Great Fireball) | white-yellow #fff4c0 centre → fire #ff7314 → red rim | blown from mouth, big ball straight | fiery E2, scorch I1 | no |
| `nagashi` | Chidori Current | custom | F7 lightning ring | kameBlue / white | around body | stun | no |
| `spear` | Chidori Spear | custom | F11 LIGHTNING SPEAR (beam) | kameBlue / white | extends straight | pierce | no |
| `senbon` | Chidori Senbon | custom | F13 needles | kameBlue | volley of lightning needles | nicks | no |
| `kirin` | Kirin | custom | F11 KIRIN (giant lightning dragon) | white core → kameBlue #59bfff bolt shaped as a dragon/qilin head | falls from storm clouds straight down | giant flash, I3 crater (natural lightning per wiki) | yes |
| `genjutsu` | Sharingan Genjutsu | custom | F15 eye flash | red #ff1f1f sharingan tomoe | gaze | stun | no |
| `blackChidori` | Chidori (Cursed Seal) | custom | F11 LIGHTNING (dark) | hakai #730d99 / black bolts | in hand thrust | burst | no |
| `amaterasu` | Amaterasu | custom | F10 BLACK FLAMES | black #050505 flame body, dark-red #5a0010 rim | ignites at gaze point | lingering black fire, scorch | no |
| `kagutsuchi` | Blaze Release: Kagutsuchi | custom | F10 BLACK FLAME shapes | black flame spikes/blades | shaped black fire flies | scorch | no |
| `arrow` | Susanoo Arrow | custom | F4 Susanoo arrow | purple #b333ff (Sasuke) / red (Itachi) arrow | bow shot straight | E2 | no |

### Sasuke (`ab:sasuke_war`) — 16 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `chidorikatana` | Chidori Katana | rush | F11 + F5 | kameBlue blade sheath of lightning | dash cuts | I4 | no |
| `dragonflame` | Dragon Flame Jutsu | custom | F10 FLAME stream | fire #ff7314 | line of fire along wire | scorch | no |
| `onslaught` | Susanoo Onslaught | custom | F4 Susanoo crescent | purple #b333ff ghost slashes | Susanoo slashes | I4 | no |
| `chidori` | Chidori | custom | F11 LIGHTNING (Chidori) | white core → kameBlue #59bfff jagged bolts, chirping | in hand, lunging thrust | pierce + electrical burst | no |
| `spear` | Chidori Spear | custom | F11 LIGHTNING SPEAR (beam) | kameBlue / white | extends straight | pierce | no |
| `senbon` | Chidori Senbon | custom | F13 needles | kameBlue | volley of lightning needles | nicks | no |
| `nagashi` | Chidori Current | custom | F7 lightning ring | kameBlue / white | around body | stun | no |
| `kirin` | Kirin | custom | F11 KIRIN (giant lightning dragon) | white core → kameBlue #59bfff bolt shaped as a dragon/qilin head | falls from storm clouds straight down | giant flash, I3 crater (natural lightning per wiki) | yes |
| `fireball` | Great Fireball | custom | F10 FLAME BALL (Great Fireball) | white-yellow #fff4c0 centre → fire #ff7314 → red rim | blown from mouth, big ball straight | fiery E2, scorch I1 | no |
| `amaterasu` | Amaterasu | custom | F10 BLACK FLAMES | black #050505 flame body, dark-red #5a0010 rim | ignites at gaze point | lingering black fire, scorch | no |
| `kagutsuchi` | Blaze Release: Kagutsuchi | custom | F10 BLACK FLAME shapes | black flame spikes/blades | shaped black fire flies | scorch | no |
| `arrow` | Susanoo Arrow | custom | F4 Susanoo arrow | purple #b333ff (Sasuke) / red (Itachi) arrow | bow shot straight | E2 | no |
| `susSword` | Susanoo Sword | custom | F4(c) giant CRESCENT | purple #b333ff | Susanoo sword sweep | I4 fissure | yes |
| `indra` | Indra's Arrow | custom | F1 BEAM + F11 | purple #b333ff Susanoo arrow wrapped in kameBlue lightning | bow shot straight | huge E2 + I3 | yes |
| `ameno` | Amenotejikara | custom | F15 swap | purple ripple | teleport swap | — | no |
| `susChidori` | Susanoo Chidori | custom | F11 | kameBlue lightning on Susanoo | thrust | burst | no |

### Sasuke (`ab:sasuke_adult`) — 12 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `chidorikatana` | Chidori Katana | rush | F11 + F5 | kameBlue blade sheath of lightning | dash cuts | I4 | no |
| `onslaught` | Susanoo Onslaught | custom | F4 Susanoo crescent | purple #b333ff ghost slashes | Susanoo slashes | I4 | no |
| `chidori` | Chidori | custom | F11 LIGHTNING (Chidori) | white core → kameBlue #59bfff jagged bolts, chirping | in hand, lunging thrust | pierce + electrical burst | no |
| `spear` | Chidori Spear | custom | F11 LIGHTNING SPEAR (beam) | kameBlue / white | extends straight | pierce | no |
| `kirin` | Kirin | custom | F11 KIRIN (giant lightning dragon) | white core → kameBlue #59bfff bolt shaped as a dragon/qilin head | falls from storm clouds straight down | giant flash, I3 crater (natural lightning per wiki) | yes |
| `amaterasu` | Amaterasu | custom | F10 BLACK FLAMES | black #050505 flame body, dark-red #5a0010 rim | ignites at gaze point | lingering black fire, scorch | no |
| `kagutsuchi` | Blaze Release: Kagutsuchi | custom | F10 BLACK FLAME shapes | black flame spikes/blades | shaped black fire flies | scorch | no |
| `ameno` | Amenotejikara | custom | F15 swap | purple ripple | teleport swap | — | no |
| `raiha` | Yin Release: Lightning | custom | F11 LIGHTNING (Yin) | purple #b333ff bolts | bolt tracks target | burst | no |
| `genjutsu` | Rinnegan Genjutsu | custom | F15 eye flash | red #ff1f1f sharingan tomoe | gaze | stun | no |
| `arrow` | Susanoo Arrow | custom | F4 Susanoo arrow | purple #b333ff (Sasuke) / red (Itachi) arrow | bow shot straight | E2 | no |
| `susSword` | Susanoo Sword | custom | F4(c) giant CRESCENT | purple #b333ff | Susanoo sword sweep | I4 fissure | yes |

### Tanjiro (`ab:tanjiro_demon`) — 7 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `claws` | Feral Claws | custom | F17-ish claw cuts | blood #bf0514 | swipes | I4 ×3 | no |
| `roar` | Demon Roar | custom | F7 RING | blood | roar | R1 | no |
| `bite` | Demon Bite | custom | F14 | blood | bite | blood splat | no |
| `headbutt` | Demon Headbutt | custom | F14 | kiYellow | headbutt | I2 | no |
| `tendrils` | Flesh Tendrils | custom | F17 blood tendrils | blood / dark | spikes from ground | pierce | no |
| `sunrush` | Sun-Proof Rampage | custom | F10 sun flame rush | fire | rush | scorch | no |
| `regen` | Nigh-Absolute Regeneration | custom | F15 REGEN | blood #bf0514 flesh knit + heal #99ffcc glow | self | — | no |

### Muzan (`ab:muzan`) — 9 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `whips` | Arm Whips | custom | F4(c) WHIP CUTS ×N | dark red #5a0008 flesh whips, white cut glints | sweeping arcs | I4 ×N | no |
| `brambles` | Black Blood: Brambles | custom | F17 BLOOD THORNS (black blood) | black #050505 thorn vines, crimson #bf0514 | erupt from ground | pierce | no |
| `predator` | Indiscriminate Predator | custom | F16 / F7 | blood | expanding hunger | R1 | no |
| `blood` | Demon King's Blood | custom | F17 blood | blood | inject | — | no |
| `backwhips` | Nine Back Whips | custom | F4 ×9 whips | dark red flesh | 9 whips arc | I4 ×9 | no |
| `suction` | Mouths: Suction | custom | F15 mouths | blood | pull in | — | no |
| `maw` | Chest Maw Shockwave | custom | F7 RING (shockwave) | dark red | chest maw blast | R1 | no |
| `regen` | Regeneration (five brains, seven hearts) | custom | F15 REGEN | blood #bf0514 flesh knit + heal #99ffcc glow | self | — | no |
| `infant` | Giant Infant Form | custom | summon (existing creature) | blood | — | — | no |

### Broly (`ab:broly`) — 10 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `roar` | Gigantic Roar | wave | F7 RING (green) | zoro green #8cf28c | roar shock | R1 | no |
| `eraser` | Eraser Cannon | ball | F2 ORB (green) | white → green #8cf28c | single ball | E2 | no |
| `blastermeteor` | Blaster Meteor | ball | F2 ORB volley around him | green | burst outwards | E1 ×N | no |
| `giganticrush` | Gigantic Rush | rush | F14 FIST IMPACT ×N | white star → zoro #8cf28c lines | teleport-dash multi-hit | star bursts; last hit I2 cracks | no |
| `hammer` | Gigantic Hammer | rush | F14 FIST IMPACT ×N | white star → zoro #8cf28c lines | teleport-dash multi-hit | star bursts; last hit I2 cracks | no |
| `press` | Gigantic Press | rush | F14 FIST IMPACT ×N | white star → zoro #8cf28c lines | teleport-dash multi-hit | star bursts; last hit I2 cracks | no |
| `wrath` | Wrathful Rampage | rush | F14 FIST IMPACT ×N | white star → red #ff1f1f lines | teleport-dash multi-hit | star bursts; last hit I2 cracks | no |
| `eraserblow` | Eraser Blow | beam | F1 BEAM (green) | white → green #8cf28c | straight | E2 + I3 | yes |
| `omega` | Omega Blaster | drop | F3 GIANT ORB (green) | green #8cf28c, darker rim | raised overhead, hurled | E2 + I3 | yes |
| `impact` | Gigantic Impact | custom | F14 giant impact + F7 | green | body slam | I3 crater | yes |

### Madara (`ab:madara`) — 13 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `annihilation` | Great Fire Annihilation | ball | F10 FLAME WALL | fire #ff7314 | huge flame sheet blown forward | scorch | no |
| `destroyer` | Majestic Destroyer Flame | beam | F10 FLAME WALL (beam) | fire #ff7314, yellow core | wide straight | scorch + I2 | no |
| `deepforest` | Wood Release: Deep Forest Emergence | custom | F9 WOOD PILLARS | brown #73522e wood, green leaves | trees erupt from ground | pierce | no |
| `wooddragon` | Wood Release: Wood Dragon | ball | summon/F2 wood dragon | brown #73522e | dragon charges | E1 | no |
| `meteor` | Tengai Shinsei | custom | F3 METEOR (Tengai Shinsei) | grey rock, orange fire #ff7314 entry glow | falls from sky | E2 + big I3 crater | yes |
| `shinra` | Shinra Tensei | wave | F7 RING (Shinra Tensei) | purple #b333ff faint distortion ring | expands | R1 + I2 cracks | no |
| `uchihareturn` | Uchiha Return | custom | F7 | fire | counter | R1 | no |
| `pssword` | Susanoo Sword | custom | F4(c) giant crescent | blue #2673ff Susanoo | sweep | I4 fissure | yes |
| `limbo` | Limbo: Border Jail | custom | F15 shadow clones | void | — | hits | no |
| `gudo` | Truth-Seeking Balls | ball | F2 BLACK ORBS | black #050505 | shot | disintegrate | no |
| `chibaku` | Six Paths: Chibaku Tensei | custom | F3 GRAVITY CORE | black #0a0a1a core, rocks pulled in | thrown above, sucks in | I3 | yes |
| `tsukuyomi` | Infinite Tsukuyomi | custom | F16 red moon | red #ff1f1f | — | — | no |
| `regen` | Rinnegan: Preta Path | custom | F15 REGEN | blood #bf0514 flesh knit + heal #99ffcc glow | self | — | no |

### Ichigo (`ab:ichigo`) — 16 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `getsugabarrage` | Getsuga Tensho Barrage | slash | F4(d) DARK CRESCENT ×N | black body #050505 → red #8c0d1a rim | several arcs | I4 | no |
| `cerogetsuga` | Cero Getsuga | slash | F4(c) CRESCENT (red cero) | red #ff1f1f / black | arc | I4 | no |
| `getsuga` | Getsuga Tensho | custom | F4(c) CRESCENT (Shikai) | white-blue core #ffffff → light blue #8fd0ff edge | large arc wave from sword | I4 fissure | no |
| `clothswing` | Zangetsu: Cloth Swing | custom | F7 + F4 | white / kameBlue | spin cloth then slash | R1 | no |
| `bringer` | Bringer Light | custom | F4 light slash | white / kameBlue | quick light blade | I4 | no |
| `fbgetsuga` | Fullbring Getsuga Tensho | custom | F4(c) CRESCENT | kameBlue #59bfff / white | arc | I4 | no |
| `jujisho` | Getsuga Jujisho | custom | F6 X-SLASH flying cross | blue-white Getsuga cross | cross flies straight | cross I4 | no |
| `kuroi` | Kuroi Getsuga | custom | F4(d) DARK CRESCENT (Bankai) | black body, crimson #ff1f1f outline | huge dark arc | I4 deep fissure | no |
| `shunpo` | Flash Step | custom | F15 flash step | afterimage | — | — | no |
| `cero` | Cero | custom | F1 BEAM (Cero) | red #ff1f1f core, darker edge | from horns/hand | E2 | no |
| `regen` | Instant Regeneration | custom | F15 | white / red | self | — | no |
| `sonido` | Sonido Claws | custom | F14 claws | haki red/black | dash claws | I4 | no |
| `hornCero` | Cero (Vasto Lorde) | custom | F1 BEAM (Vasto Lorde Cero) | black #050505 core, crimson #8c0d1a rim | from horns | E2 + I3 | no |
| `mugetsu` | Mugetsu | custom | F1 BEAM / BLACK WAVE (Mugetsu) | pure black #050505 sheet, thin dark-red rim | a towering wall of black spreads forward | engulf, I3 trench | yes |
| `barehand` | One Hand | custom | F14 | black/white | stop with one hand | — | no |
| `trueGetsuga` | Getsuga Tensho — True Bankai | custom | F4(c) GIANT CRESCENT (True Bankai) | white-blue #99d9ff core, black #050505 band, white rim | huge arc straight | long I4 carve | yes |

### Tanjiro (`ab:tanjiro`) — 18 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `surface` | Water Surface Slash | custom | F12 WATER ARC | water #59bfff, white foam crests, dark blue line | horizontal water slash at target | I4 + splash | no |
| `wheel` | Water Wheel | custom | F12 WATER WHEEL | water #59bfff ring | vertical flip cut | I4 | no |
| `flux` | Constant Flux | custom | F12 WATER DRAGON flow | water #59bfff, white foam, dragon body | continuous flowing cuts | I4 ×N | no |
| `nezuko` | Nezuko: Exploding Blood | custom | F10 BLOOD FLAME (pink) | pink-magenta #ff52d9 flames | bursts on target | scorch | no |
| `calm` | Dead Calm | custom | F7 calm ripple | kameBlue | self | counter | no |
| `dance` | Hinokami Kagura: Dance | strike-blade | F10 SUN FLAME ARC | fire #ff7314, white-yellow core | blade arc | scorch + I4 | no |
| `bluesky` | Clear Blue Sky | custom | F10 SUN arc | fire orange | spinning overhead arc | I4 | no |
| `sunflower` | Sunflower Thrust | custom | F10 sun thrust | fire | thrust | pierce scorch | no |
| `flowing` | Flowing Dance | custom | F12 WATER ARC ×N | water | flowing cuts | I4 | no |
| `tide` | Striking Tide | custom | F12 WATER ×N | water | multiple strikes | I4 | no |
| `ripple` | Drop Ripple Thrust | custom | F12 thrust | water + white ring | thrust | ripple ring | no |
| `basin` | Waterfall Basin | custom | F12 vertical | water | down slash | I4 | no |
| `headbutt` | Headbutt | custom | F14 | kiYellow / white | headbutt | stars | no |
| `firewheel` | Fire Wheel | custom | F10 FLAME WHEEL | fire orange | flipping vertical arc | I4 + scorch | no |
| `halo` | Dragon Sun Halo Head Dance | custom | F10 FLAME DRAGON | fire orange dragon | dash cuts along dragon | I4 ×N | no |
| `bones` | Burning Bones Summer Sun | custom | F10 FLAME ARC | fire / flash | big overhead | I4 | no |
| `setting` | Setting Sun Transformation | custom | F10 FLAME arc | fire | spinning cut | I4 | no |
| `thirteenth` | Hinokami Kagura: Thirteenth Form | custom | F10 FLAME DRAGON ×13 | fire / flash | chain of all forms | I4 ×N | no |

### Itachi (`ab:itachi`) — 11 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `watershark` | Water Shark Bullet | ball | F12 WATER shark | kameBlue water, white foam, shark head | straight | splash | no |
| `magatama` | Susanoo: Yasaka Magatama | ball | F2 ORB volley (magatama) | red #ff1f1f comma beads | thrown | E1 | no |
| `fireball` | Great Fireball | custom | F10 FLAME BALL | yellow-white → fire #ff7314 | from mouth | E2 scorch | no |
| `phoenix` | Phoenix Flower | custom | F10 FLAME ORBS ×N | fire | small fireballs | scorches | no |
| `shuriken` | Shuriken Jutsu | ball | F13 shuriken volley | silver #d9e0ff | thrown straight | nicks | no |
| `crows` | Crow Clone | custom | summon (crows) | black crows | scatter | — | no |
| `genjutsu` | Sharingan Genjutsu | custom | F15 eye flash | red #ff1f1f sharingan tomoe | gaze | stun | no |
| `tsukuyomi` | Tsukuyomi | custom | F16 red-moon field | red #ff1f1f moon / black | gaze | — | no |
| `amaterasu` | Amaterasu | custom | F10 BLACK FLAMES | black #050505, dark-red rim | at gaze | lingering black fire | no |
| `arrow` | Susanoo Arrow | custom | F4 Susanoo arrow | red #ff261a ethereal | bow shot | E2 | no |
| `totsuka` | Totsuka Blade | custom | F4 Susanoo blade | red / white ethereal sake gourd blade | seal thrust | seal | no |

### Kakashi (`ab:kakashi`) — 10 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `shiden` | Purple Lightning | beam | F11 LIGHTNING BEAM (purple) | purple #b333ff jagged, white core | straight | pierce | no |
| `kamuishuriken` | Susanoo: Kamui Shuriken | ball | F13 Susanoo shuriken + vortex | void black, swirl | thrown spinning; space warps | target swirls away | no |
| `raikiri` | Raikiri | custom | F11 LIGHTNING (Raikiri) | white core → kameBlue #59bfff | hand thrust dash | pierce burst | no |
| `hound` | Lightning Beast Running | ball | F11 lightning hound | kameBlue lightning wolf | runs straight along ground | burst | no |
| `waterdragon` | Water Dragon Bullet | ball | F12 WATER DRAGON | blue #2673ff water body, white foam, dragon head | rises, then crashes onto target | splash ring | no |
| `hounds` | Tracking Fang | custom | summon ninja hounds | — | — | bites | no |
| `copy` | Copy | custom | F15 sharingan | red #ff1f1f | — | — | no |
| `kamui` | Kamui | custom | F15 VORTEX | black core spiral, purple #b333ff edges | space spiral at target | target warps away | no |
| `kamuiraikiri` | Kamui Raikiri | custom | F11 + vortex | kameBlue / purple | thrust | pierce | no |
| `arrow` | Susanoo Arrow | custom | F4 Susanoo arrow | kameBlue | bow shot | E2 | no |

### Deku (`ab:deku`) — 10 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `airforce` | Air Force | ball | F2 AIR BULLET | white #ffffff translucent air ring + green #73ff8c sparks | finger flick, straight | E1 burst of wind | no |
| `fajin` | Fa Jin: Kinetic Smash | rush | F14 ×N | green OFA #73ff8c lightning | stored-kinetic rush | stars | no |
| `delaware` | Delaware Smash | ball | F7 WIND CONE | white air + green sparks | flick, straight cone | knockback | no |
| `detroit` | Detroit Smash | custom | F14 WIND PUNCH | white wind cone, green #73ff8c lightning veins | punch sends a straight wind blast | clears a path, I2 | no |
| `stlouis` | St. Louis Smash | strike | F14 FIST IMPACT | white star → ofa #73ff8c | dash in, close hit | E1 star + I2 small cracks | no |
| `manchester` | Manchester Smash | strike | F14 FIST IMPACT | white star → ofa #73ff8c | dash in, close hit | E1 star + I2 small cracks | no |
| `blackwhip` | Blackwhip | custom | F13 black tendrils | whip #141f17 black-green tendrils | lash/grab | pull | no |
| `smokescreen` | Smokescreen | wave | F7 SMOKE | smoke grey #8c8c94 billows | around | blind | no |
| `unitedstates` | United States of Smash | drop | F14 GIANT WIND (falls) | white wind column, green OFA sparks | punch from above | E2 + I3 crater | yes |
| `ofarush` | One For All Rush | rush | F14 FIST IMPACT ×N | white star → ofa #73ff8c lines | teleport-dash multi-hit | star bursts; last hit I2 cracks | no |

### Killua (`ab:killua`) — 7 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `lightpalm` | Lightning Palm | wave | F11 ring | volt #a6e0ff | palm | stun | no |
| `claws` | Assassin Claws | rush | F14 FIST IMPACT ×N | white star → white #ffffff lines | teleport-dash multi-hit | star bursts; last hit I2 cracks | no |
| `yoyo` | Yo-Yo Strike | custom | F13 yo-yo | silver steel yo-yos | thrown | E1 | no |
| `heart` | Rhythm Echo — Heart Grab | custom | F14 | silver / blood | hand pierce | blood | no |
| `thunderbolt` | Thunderbolt | custom | F11 LIGHTNING from sky | white core → volt #a6e0ff | falls on target | flash, I1 | no |
| `narukami` | Narukami | beam | F11 LIGHTNING BEAM | volt #a6e0ff | straight | stun burst | no |
| `whirlwind` | Godspeed: Speed of Lightning | rush | F11 + F14 ×N | volt blue-white | godspeed flurry | stars | no |

### Denji (`ab:denji`) — 9 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `sawram` | Chainsaw Head Ram | rush | F14 + saw | saw steel #d9dbe6 sparks | ram | sparks | no |
| `sawspin` | Chainsaw Spin | wave | F7 + saw | saw steel, blood | spin | I4 ×N | no |
| `brawl` | Street Brawl | rush | F14 FIST IMPACT ×N | white star → white #ffffff lines | teleport-dash multi-hit | star bursts; last hit I2 cracks | no |
| `sawrush` | Chainsaw Frenzy | rush | F14 + F17 blood | blood | frenzy | blood splats | no |
| `chainwhip` | Chain Whip | custom | F13 chain | ember #ff8c1f sparks, steel chain | lash | I4 | no |
| `sawslash` | Chainsaw Slash | strike-blade | F5 cut + sparks | saw steel | close cut | I4 | no |
| `rev` | Revving Roar | wave | F7 RING | blood | roar | R1 | no |
| `blood` | Drink Blood | custom | F15 | blood | self heal | — | no |
| `truesaw` | Chainsaw Man: True Form | rush | F14 ×N | black #050505, chainsaw blades | rampage | I4 | no |

### Rengoku (`ab:rengoku`) — 6 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `unknowing` | First Form: Unknowing Fire | custom | F10 FLAME DASH CUT | fire #ff7314 flame ribbon, yellow-white core | dash slash | scorch + I4 | no |
| `rising` | Second Form: Rising Scorching Sun | strike-blade | F10 FLAME ARC (up) | fire | rising arc | I4 | no |
| `universe` | Third Form: Blazing Universe | strike-blade | F10 FLAME ARC (down) | fire | overhead downward | I4 | no |
| `bloom` | Fourth Form: Blooming Flame Undulation | wave | F10 FLAME ring | fire | sweeping undulation | scorch | no |
| `tiger` | Fifth Form: Flame Tiger | custom | F10 FLAME TIGER (creature) | fire orange tiger of flame | leaping tiger dashes forward | big scorch + I2 | no |
| `ninth` | Ninth Form: Rengoku | custom | F10 FLAME DRAGON DASH (Rengoku) | fire / ember / white core, spiralling flame dragon | charges straight | E2 + I3 trench | yes |

### Ace (`ab:ace`) — 7 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `jujika` | Cross Fire | ball | F10 FLAME CROSS | fire #ff7314 | cross of fire flies | E2 | no |
| `shiranui` | Shinka: Shiranui | beam | F10 FLAME SPEARS ×2 | ember #ff8c1f | straight | pierce | no |
| `hiken` | Fire Fist | custom | F10 FIRE FIST (giant flame fist) | white-yellow core → fire orange, red tips | huge flame column straight | scorch + E2 | no |
| `higan` | Fire Gun | ball | F10 FLAME BULLETS | ember | volley | scorch | no |
| `hotarubi` | Firefly: Hidaruma | ball | F10 FIREFLIES | green-yellow then orange embers | float, then ignite | E1 ×N | no |
| `pillar` | Flame Pillar | wave | F9 FLAME PILLAR | fire | rises around | scorch | no |
| `entei` | Great Flame Commandment: Entei | drop | F3 GIANT FIRE SUN | white-yellow core → fire orange, red corona | raised overhead, hurled | E2 + I3 | yes |

### Gohan (`ab:gohan`) — 7 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `kiblast` | Ki Barrage | ball | F2 ORB (volley) | white core → kiYellow #ffed8c | straight / slight homing volley, ~36 blocks | E1 pop + I1 scorch | no |
| `masenko` | Masenko | beam | F1 BEAM | white core → kiYellow #ffed8c | straight from cupped hands, extends to full length then thins | head explodes E1 + I2 cracks | no |
| `kame` | Kamehameha | beam | F1 BEAM | white → kameBlue | straight | E2 | no |
| `rage` | Rage Burst | wave | F7 RING WAVE | gold #ffd933 ring, white inner edge | expands from caster (radius 3–6) | knockback, R1 ground ring | no |
| `ultrush` | Ultimate Rush | rush | F14 FIST IMPACT ×N | white star → white #ffffff lines | teleport-dash multi-hit | star bursts; last hit I2 cracks | no |
| `sbc` | Special Beam Cannon | beam | F1 SPIRAL BEAM (SBC) | thin kiYellow #ffed8c core with a corkscrew yellow-white coil around it | two fingers, straight, piercing | drill hole, I2 | no |
| `beastkame` | Beast Kamehameha | beam | F1 BEAM (glow) | white core → pale silver/violet rim | straight huge | E2 + I3 | yes |

### Bakugo (`ab:bakugo`) — 7 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `blast` | Explosion | strike | F14 EXPLOSION | white-yellow flash → fire #ff7314, black smoke | palm blast | E1 + smoke | no |
| `apshot` | AP Shot | beam | F1 thin BEAM | kiYellow | focused shot | pierce | no |
| `stun` | Stun Grenade | wave | F7 white flash | white | flash ring | blind | no |
| `blastrush` | Blast Rush | rush | F14 FIST IMPACT ×N | white star → fire #ff7314 lines | teleport-dash multi-hit | star bursts; last hit I2 cracks | no |
| `howitzer` | Howitzer Impact | wave | F7 spinning explosion | fire / smoke | tornado descends | E2 + I2 | no |
| `cluster` | Cluster | ball | F2 bursts | ember | cluster | E1 ×N | no |
| `maxcannon` | Grenade Bracer: Max Cannon | beam | F1 FIRE BEAM | fire orange, yellow core | huge straight | E2 + I3 | no |

### Gon (`ab:gon`) — 7 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `rod` | Fishing Rod Cast | ball | F13 rod line | white | cast | pull | no |
| `wild` | Wild Rush | rush | F14 FIST IMPACT ×N | white star → white #ffffff lines | teleport-dash multi-hit | star bursts; last hit I2 cracks | no |
| `rock` | Jajanken: Rock | rush | F14 FIST IMPACT ×N | white star → kiYellow #ffed8c lines | teleport-dash multi-hit | star bursts; last hit I2 cracks | no |
| `paper` | Jajanken: Paper | ball | F2 ORB (Paper) | kiYellow aura blob | released from palm | E1 | no |
| `scissors` | Jajanken: Scissors | strike-blade | F5 aura blade | kiYellow | close cut | I4 | no |
| `nenburst` | Nen Burst | wave | F7 dark ring | void black #0a0a1a aura | around | R1 | no |
| `adultrock` | Adult Gon: Jajanken Rock | custom | F14 GIANT FIST (Adult Gon) | kiYellow #ffed8c / white | huge punch | E2 + I3 | yes |

### Akaza (`ab:akaza`) — 7 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `airtype` | Destructive Death: Air Type | ball | F7 AIR FIST (cone) | white compressed-air rings | punch wave straight | knockback | no |
| `lightbulbs` | Disordered Light Bulbs | rush | F14 ×N | kameBlue snowflake sigils | rush | stars | no |
| `flowingflash` | Leg Type: Flowing Flash | strike | F14 kick | kameBlue | kick | star | no |
| `chaotic` | Destructive Death: Chaotic Type | wave | F7 RING | kameBlue snowflake shock | around | R1 | no |
| `annihilation` | Destructive Death: Annihilation Type | rush | F14 ×N | blood | rush | I2 | no |
| `afterglow` | Final Form: Blue Silver Chaotic Afterglow | custom | F7 + F14 (snowflake compass) | silver / kameBlue snowflake rune ring | barrage from all sides | I2 | no |
| `regen` | Upper Moon Regeneration | custom | F15 REGEN | blood #bf0514 flesh knit + heal #99ffcc glow | self | — | no |

### Megumi (`ab:megumi`) — 13 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `dogs` | Divine Dogs | custom | summon (existing) | black/white dogs | — | bites | no |
| `totality` | Ten Shadows: Divine Dog Totality | custom | summon (existing) | — | — | — | no |
| `nue` | Ten Shadows: Nue | custom | summon + F11 PINK LIGHTNING | nue #ff52d9 pink bolts | dives from sky | pink flash | no |
| `toad` | Ten Shadows: Toad | custom | summon (tongue) | — | tongue pull | — | no |
| `serpent` | Ten Shadows: Great Serpent | custom | summon (grab from below) | — | — | — | no |
| `ox` | Ten Shadows: Piercing Ox | custom | summon (charge) | — | straight charge | I2 | no |
| `tigerfuneral` | Ten Shadows: Tiger Funeral | custom | summon | — | — | — | no |
| `rabbits` | Ten Shadows: Rabbit Escape | custom | summon swarm | white rabbits | — | — | no |
| `rounddeer` | Ten Shadows: Round Deer | custom | F15 HEAL (fx_heal_glow) | heal #99ffcc | — | — | no |
| `shadowsword` | Shadow Sword | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → black #050505 edge | on target (close) | cut flash + I4 hairline | no |
| `maxelephant` | Ten Shadows: Max Elephant | custom | F12 WATER (existing fx_water_jet/wave) | water #59b8ff, white foam | drops from sky, sprays | splash waves | no |
| `garden` | Domain Expansion: Chimera Shadow Garden | wave | F16 shadow field | black | — | — | no |
| `mahoraga` | Ten Shadows: Mahoraga | custom | summon (existing) | — | — | — | no |

### Aizen (`ab:aizen`) — 6 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `kyoka` | Kyoka Suigetsu | strike-blade | F5 | white | illusion cut | I4 | no |
| `raikoho` | Hado #63: Raikoho | beam | F11 LIGHTNING BEAM | kiYellow #ffed8c yellow lightning | straight | E2 | no |
| `kurohitsugi` | Hado #90: Kurohitsugi | custom | F9 BLACK COFFIN | black #050505 panels with violet #0a0a1a edges, spears inside | black box forms around target, spears pierce | shatters | no |
| `reiatsu` | Overwhelming Reiatsu | wave | F7 RING | purple | pressure | R1 | no |
| `hogyokuorbs` | Hogyoku Blasts | ball | F2 ORB | purple | volley | E1 | no |
| `regen` | Hogyoku Regeneration | custom | F15 REGEN | blood #bf0514 flesh knit + heal #99ffcc glow | self | — | no |

### Byakuya (`ab:byakuya`) — 6 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `petals` | Scatter, Senbonzakura | ball | F13 PETALS swarm | petal pink #ff9ed1 tiny blades, white glints | stream flows to target | many tiny cuts | no |
| `senka` | Senka | strike-blade | F5 | white | behind-the-back cut | I4 | no |
| `byakurai` | Hado #4: Byakurai | beam | F11 thin LIGHTNING BEAM | white #ffffff | finger, straight | pierce | no |
| `kageyoshi` | Bankai: Senbonzakura Kageyoshi | wave | F13 PETAL TIDE | petal pink, millions | wave of petals around | cuts | no |
| `gokei` | Gokei | ball | F13 PETAL SPHERE | petal pink | sphere surrounds target, collapses | cuts | no |
| `senkei` | Senkei: Senbonzakura Kageyoshi | wave | F13 BLADE ROWS | white blades | rows of swords | cuts | no |

### Power (`ab:power`) — 6 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `hammer` | Blood Hammer | strike | F17 BLOOD HAMMER | blood pixel reds | smash | splat + I2 | no |
| `spear` | Blood Spear | beam | F17 BLOOD BEAM spear | blood | straight thrown | pierce | no |
| `scythe` | Blood Scythe | strike-blade | F17 + F5 | blood | swing | I4 | no |
| `bloodrain` | Blood Rain | ball | F17 blood drops | blood | falling | splats | no |
| `powerburst` | Power is the best! | wave | F7 RING | blood | around | R1 | no |
| `regen` | Drink Blood | custom | F15 REGEN | blood #bf0514 flesh knit + heal #99ffcc glow | self | — | no |

### Makima (`ab:makima`) — 4 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `bang` | Bang | custom | F17 blood burst at target | blood #bf0514 | finger gun — target bursts | blood splat | no |
| `kneel` | Kneel | custom | F15 | black | pressure | — | no |
| `dominate` | Control: Domination | custom | F15 chains | red / gold rings | control | — | no |
| `devils` | Contract Devils | ball | F2 ORB | blood | volley | E1 | no |

### All Might (`ab:allmight`) — 6 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `texas` | Texas Smash | ball | F7 WIND CONE | white | punch wind | knockback | no |
| `detroit` | Detroit Smash | custom | F14 WIND PUNCH | white wind cone | punch | clears path, I2 | no |
| `carolina` | Carolina Smash | strike-blade | F6 X-SLASH (chop) | white | cross chop | X mark | no |
| `oklahoma` | Oklahoma Smash | wave | F7 spin | white | tornado | R1 | no |
| `newhampshire` | New Hampshire Smash | rush | F14 FIST IMPACT ×N | white star → white #ffffff lines | teleport-dash multi-hit | star bursts; last hit I2 cracks | no |
| `uss` | United States of Smash | custom | F14 GIANT WIND (USS) | white wind pillar, green/blue lightning | punch downward | E2 + I3 crater | yes |

### Todoroki (`ab:todoroki`) — 6 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `icespikes` | Ice Spikes | ball | F9 ICE SPIKES | pale #e6f7ff ice, kameBlue edge | row of ice spikes racing along ground | freeze/pierce | no |
| `icewall` | Heaven-Piercing Ice Wall | custom | F9 ICE GLACIER WALL | white / kameBlue | giant ice wall erupts | I2 | no |
| `glacier` | Ice Floor | wave | F7 ICE FLOOR | kameBlue | spreads across ground | freeze | no |
| `jetburn` | Flashfire Fist: Jet Burn | beam | F10 FIRE BEAM | fire | straight | scorch | no |
| `phosphor` | Flashfire Fist: Phosphor | wave | F10 flame ring | fire | around | scorch | no |
| `heatwave` | Flashfreeze Heatwave | beam | F10 FIRE WAVE | fire | straight wide | scorch | no |

### Hisoka (`ab:hisoka`) — 5 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `cards` | Playing Cards | ball | F13 CARDS | white cards, red suits | thrown volley | small I4 | no |
| `cardcut` | Card Slash | strike-blade | F5 | white | card cut | I4 | no |
| `bungee` | Bungee Gum | custom | F13 pink gum strand | gum pink #ff78c7 | stretch/pull | — | no |
| `slingshot` | Bungee Gum Slingshot | ball | F2 pink gum-sling | gum pink | launch | E1 | no |
| `bloodlust` | Bloodlust | rush | F14 FIST IMPACT ×N | white star → purple #b333ff lines | teleport-dash multi-hit | star bursts; last hit I2 cracks | no |

### Kurapika (`ab:kurapika`) — 6 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `dowsing` | Dowsing Chain | ball | F13 chain | silver chain links | straight | E1 | no |
| `chainlash` | Chain Lash | strike-blade | F13 chain | silver | lash | I4 | no |
| `chainjail` | Chain Jail | custom | F13 chain wrap | silver | wrap target | bind | no |
| `judgment` | Judgment Chain | custom | F13 chain | silver / red | chain to heart | — | no |
| `allchains` | Emperor Time: all five chains | rush | F14 FIST IMPACT ×N | white star → red #ff1f1f lines | teleport-dash multi-hit | star bursts; last hit I2 cracks | no |
| `regen` | Holy Chain | custom | F15 REGEN | blood #bf0514 flesh knit + heal #99ffcc glow | self | — | no |

### Beerus (`ab:beerus`) — 7 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `hakai` | Hakai | custom | F15 HAKAI | ego magenta #bf33f2 sparks, white | palm at target | target dissolves into motes | no |
| `sphere` | Sphere of Destruction | drop | F3 GIANT ORB (sun) | white-yellow → fire orange | raised, hurled | E2 + I3 | yes |
| `dbc` | Destruction Before Creation | wave | F3 + F7 | sun gold #ffb840 | orb blooms | E2 | yes |
| `chop` | Neck Chop | strike | F14 FIST IMPACT | white star → hakai #730d99 | dash in, close hit | E1 star + I2 small cracks | no |
| `godfist` | God's Fist | strike | F14 FIST IMPACT | white star → ego #bf33f2 | dash in, close hit | E1 star + I2 small cracks | no |
| `orbs` | Destruction Spheres | ball | F2 ORB (volley) | white core → hakai #730d99 | straight / slight homing volley, ~36 blocks | E1 pop + I1 scorch | no |
| `godbeam` | Destruction Beam | beam | F1 BEAM | white core → ego #bf33f2 | straight from cupped hands, extends to full length then thins | head explodes E1 + I2 cracks | no |

### Whis (`ab:whis`) — 7 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `rewind` | Temporal Do-Over | custom | F15 time ripple | bigBang pale blue | — | — | no |
| `staff` | Staff Strike | strike | F14 FIST IMPACT | white star → white #ffffff | dash in, close hit | E1 star + I2 small cracks | no |
| `neckchop` | Neck Chop | strike | F14 FIST IMPACT | white star → silver #d9e0ff | dash in, close hit | E1 star + I2 small cracks | no |
| `barrier` | Angelic Barrier | custom | F15 dome | bigBang | — | — | no |
| `lighttravel` | Light Travel | custom | F15 | white | — | — | no |
| `pearl` | Finger-Flick Ki | ball | F2 ORB (volley) | white core → bigBang #99d9ff | straight / slight homing volley, ~36 blocks | E1 pop + I1 scorch | no |
| `restore` | Restoration | custom | F15 | bigBang | — | — | no |

### Giyu (`ab:giyu`) — 5 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `surface` | First Form: Water Surface Slash | strike-blade | F12 WATER ARC | water #59bfff + white foam | horizontal slash | I4 | no |
| `tide` | Fourth Form: Striking Tide | strike-blade | F12 WATER ×N | water | multi strikes | I4 | no |
| `whirlpool` | Sixth Form: Whirlpool | wave | F12 WATER SPIRAL | water | spinning | splash | no |
| `waterwheel` | Second Form: Water Wheel | slash | F12 WATER CRESCENT | water | flips | I4 | no |
| `deadcalm` | Eleventh Form: Dead Calm | custom | F15 / F7 calm ring | pale blue still-water ripple | self counter | — | no |

### Shinobu (`ab:shinobu`) — 4 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `beesting` | Dance of the Bee Sting: True Flutter | custom | F5 thrust + butterfly | lilac #cc99ff, butterfly wings | thrust | poison mark | no |
| `centipede` | Dance of the Centipede: Hundred-Legged Zigzag | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → #cc99ff edge | on target (close) | cut flash + I4 hairline | no |
| `dragonfly` | Dance of the Dragonfly: Compound Eye Hexagon | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → #cc99ff edge | on target (close) | cut flash + I4 hairline | no |
| `caprice` | Butterfly Dance: Caprice | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → #cc99ff edge | on target (close) | cut flash + I4 hairline | no |

### Tengen (`ab:tengen`) — 4 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `roar` | First Form: Roar | custom | F14 explosive slash | gold #ffcc4d sparks + orange explosions | close | E1 ×N | no |
| `resounding` | Fourth Form: Constant Resounding Slashes | rush | F14 FIST IMPACT ×N | white star → #ffcc4c lines | teleport-dash multi-hit | star bursts; last hit I2 cracks | no |
| `bombs` | Gunpowder Bombs | ball | F2 small bombs | orange #ff8026 | thrown | E1 ×N | no |
| `score` | Musical Score | custom | F15 music notes | gold | — | — | no |

### Mitsuri (`ab:mitsuri`) — 4 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `catlove` | Fifth Form: Swaying Love — Wildclaw | slash | F4(c) whip-sword ribbons | pink #ff8cbf | swirling ribbon blade | I4 | no |
| `firstlove` | First Form: Shivers of First Love | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → #ff8cbf edge | on target (close) | cut flash + I4 hairline | no |
| `lovepangs` | Second Form: Love Pangs | wave | F7 RING WAVE | #ff8cbf ring, white inner edge | expands from caster (radius 3–6) | knockback, R1 ground ring | no |
| `whipsword` | Her Whip-Thin Sword | custom | F4 ribbon | pink | lash | I4 | no |

### Muichiro (`ab:muichiro`) — 4 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `obscuring` | Seventh Form: Obscuring Clouds | custom | F15 MIST | mist #d9ebf2 | fog | — | no |
| `seaclouds` | Fourth Form: Shifting Flow Slash | slash | F4(c) CRESCENT | white core → #d9ebf2 edge | flies straight ~28 blocks | I4 cut + sparks | no |
| `lingering` | Second Form: Eight-Layered Mist | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → #d9ebf2 edge | on target (close) | cut flash + I4 hairline | no |
| `distant` | First Form: Low Clouds, Distant Haze | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → #d9ebf2 edge | on target (close) | cut flash + I4 hairline | no |

### Gyomei (`ab:gyomei`) — 4 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `serpentinite` | First Form: Serpentinite Bipolar | ball | F13 flail + axe | stone #b89e7a, chain | thrown flail | E1 + I2 | no |
| `volcanic` | Fourth Form: Volcanic Rock, Rapid Conquest | rush | F14 FIST IMPACT ×N | white star → #b89e7a lines | teleport-dash multi-hit | star bursts; last hit I2 cracks | no |
| `arcs` | Fifth Form: Arcs of Justice | drop | F3 flail falls | stone | from above | I3 | no |
| `skin` | Second Form: Upper Smash | wave | F7 RING WAVE | #b89e7a ring, white inner edge | expands from caster (radius 3–6) | knockback, R1 ground ring | no |

### Obanai (`ab:obanai`) — 4 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `winding` | First Form: Winding Serpent Slash | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → #a673d9 edge | on target (close) | cut flash + I4 hairline | no |
| `twinhead` | Fifth Form: Slithering Serpent | slash | F4(c) CRESCENT | white core → #a673d9 edge | flies straight ~28 blocks | I4 cut + sparks | no |
| `coil` | Fourth Form: Twin-Headed Reptile | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → #a673d9 edge | on target (close) | cut flash + I4 hairline | no |
| `venom` | Second Form: Venom Fangs of the Narrow Head | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → #a673d9 edge | on target (close) | cut flash + I4 hairline | no |

### Sanemi (`ab:sanemi`) — 4 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `dustwhirl` | First Form: Dust Whirlwind Cutter | wave | F7 RING WAVE | #99ffb2 ring, white inner edge | expands from caster (radius 3–6) | knockback, R1 ground ring | no |
| `gale` | Third Form: Clean Storm Wind Tree | slash | F4(c) CRESCENT | white core → #99ffb2 edge | flies straight ~28 blocks | I4 cut + sparks | no |
| `blackwind` | Seventh Form: Gale, Sudden Gusts | rush | F14 FIST IMPACT ×N | white star → #99ffb2 lines | teleport-dash multi-hit | star bursts; last hit I2 cracks | no |
| `idaten` | Ninth Form: Idaten Typhoon | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → #99ffb2 edge | on target (close) | cut flash + I4 hairline | no |

### Piccolo (`ab:piccolo`) — 5 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `sbc` | Special Beam Cannon | beam | F1 SPIRAL BEAM (SBC) | kiYellow #ffed8c core, yellow-white corkscrew coil | two fingers, straight | drill hole | no |
| `hellzone` | Hellzone Grenade | ball | F2 ORB cage (homing) | kiYellow | many orbs surround then close in | E1 ×N | no |
| `lightgrenade` | Light Grenade | ball | F2 ORB (green) | ofa green #73ff8c | straight | E2 | no |
| `giantfist` | Giant Fist | strike | F14 giant arm | fire | stretch | I2 | no |
| `regen` | Regeneration | custom | F15 REGEN | blood #bf0514 flesh knit + heal #99ffcc glow | self | — | no |

### Cell (`ab:cell`) — 5 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `cellkame` | Kamehameha | beam | F1 BEAM | white core → kameBlue #59bfff | straight from cupped hands, extends to full length then thins | head explodes E1 + I2 cracks | no |
| `solarkame` | Solar Kamehameha | beam | F1 BEAM (glow) | white → kameBlue | straight huge | E2 + I3 | yes |
| `barrier` | Perfect Barrier | wave | F15 dome | green | — | — | no |
| `cellbeam` | Death Beam Barrage | ball | F2 ORB (volley) | white core → death #e64dd9 | straight / slight homing volley, ~36 blocks | E1 pop + I1 scorch | no |
| `regen` | Namekian Regeneration | custom | F15 REGEN | blood #bf0514 flesh knit + heal #99ffcc glow | self | — | no |

### Toji (`ab:toji`) — 4 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `invspear` | Inverted Spear of Heaven | custom | F5 | silver | thrust | nullify | no |
| `playfulcloud` | Playful Cloud | strike | F14 | silver | staff hits | stars | no |
| `splitsoul` | Split Soul Katana | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → white #ffffff edge | on target (close) | cut flash + I4 hairline | no |
| `killer` | Heavenly Restriction | rush | F14 FIST IMPACT ×N | white star → silver #d9e0ff lines | teleport-dash multi-hit | star bursts; last hit I2 cracks | no |

### Mahito (`ab:mahito`) — 5 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `idletrans` | Idle Transfiguration | custom | F15 soul touch | ce #598cff stitches | touch | — | no |
| `isomer` | Polymorphic Soul Isomer | ball | summon (transfigured humans) | ce | — | — | no |
| `bodyrepel` | Body Repel | wave | F7 RING WAVE | ce #598cff ring, white inner edge | expands from caster (radius 3–6) | knockback, R1 ground ring | no |
| `distorted` | Distorted Killing | strike | F14 FIST IMPACT | white star → ce #598cff | dash in, close hit | E1 star + I2 small cracks | no |
| `regen` | Reshape His Own Soul | custom | F15 REGEN | blood #bf0514 flesh knit + heal #99ffcc glow | self | — | no |

### Kaido (`ab:kaido`) — 5 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `bagua` | Thunder Bagua | strike | F14 + haki | haki black/red lightning | club hit | I3 | no |
| `blastbreath` | Blast Breath | beam | F10 FIRE BEAM (dragon breath) | white-yellow core → fire | straight | E2 + I3 | yes |
| `dragon` | Azure Dragon | custom | summon (Azure Dragon) + F10 | fire | — | — | no |
| `conqkaido` | Conqueror's Haki | wave | F7 RING (haki) | black with red bolts | around | R1 | no |
| `raimei` | Raimei Hakke | rush | F14 FIST IMPACT ×N | white star → haki #8c0d1a lines | teleport-dash multi-hit | star bursts; last hit I2 cracks | no |

### Shanks (`ab:shanks`) — 4 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `kamusari` | Divine Departure | custom | F4(c) GIANT CRESCENT (Divine Departure) | black #050505 haki body, red #d91a26 crackle | horizontal huge slash | I4 + split ground | yes |
| `shankshaki` | Conqueror's Haki | custom | F7 RING (haki) | black/red bolts | around | R1 | no |
| `gryphon` | Gryphon | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → #d91a26 edge | on target (close) | cut flash + I4 hairline | no |
| `hakipunch` | Armament Haki | strike | F14 FIST IMPACT | white star → haki #8c0d1a | dash in, close hit | E1 star + I2 small cracks | no |

### Pain (`ab:pain`) — 4 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `shinra` | Shinra Tensei | custom | F7 RING (Shinra Tensei) | white #ffffff faint distortion dome | repels all | R1 + I3 big crater | yes |
| `bansho` | Bansho Ten'in | custom | F15 pull | black lines | pull | — | no |
| `chibaku` | Chibaku Tensei | custom | F3 GRAVITY CORE | black core, rock rings | thrown above | I3 | yes |
| `rods` | Chakra Receivers | ball | F13 black rods | black | thrown | pierce | no |

### Minato (`ab:minato`) — 4 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `raijin` | Flying Raijin | custom | F15 + kunai seal | kiYellow / blue | teleport | — | no |
| `minatorasen` | Rasengan | custom | F2 SWIRL ORB (Rasengan) | white → kameBlue | held thrust | I2 | no |
| `kunai` | Marked Kunai | ball | F13 kunai | silver | thrown | nicks | no |
| `tbb` | Tailed Beast Bomb | ball | F3 tailed beast bomb | black core | thrown | E2 | no |

### Kenpachi (`ab:kenpachi`) — 4 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `kendo` | Kendo | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → gold #ffd933 edge | on target (close) | cut flash + I4 hairline | no |
| `berserk` | Berserk | rush | F14 FIST IMPACT ×N | white star → gold #ffd933 lines | teleport-dash multi-hit | star bursts; last hit I2 cracks | no |
| `nozarashi` | Nozarashi | slash | F4(c) CRESCENT | white core → gold #ffd933 edge | flies straight ~28 blocks | I4 cut + sparks | no |
| `bankaiken` | Bankai Strike | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → blood #bf0514 edge | on target (close) | cut flash + I4 hairline | no |

### Ulquiorra (`ab:ulquiorra`) — 5 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `cero` | Cero | beam | F1 BEAM | green #4df28c, white core | finger | E2 | no |
| `oscuras` | Cero Oscuras | beam | F1 BEAM (inverted) | black #050505 core, green #4df28c rim | straight | E2 + I3 | no |
| `lanza` | Lanza del Relampago | drop | F3 LIGHTNING JAVELIN | green #4df28c spear, white core | thrown | huge green E2 + I3 | yes |
| `sonido` | Sonido | strike | F14 FIST IMPACT | white star → #4cf28c | dash in, close hit | E1 star + I2 small cracks | no |
| `regen` | High-Speed Regeneration | custom | F15 REGEN | blood #bf0514 flesh knit + heal #99ffcc glow | self | — | no |

### Endeavor (`ab:endeavor`) — 5 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `prominence` | Prominence Burn | beam | F10 FIRE BEAM | white-blue core → fire | straight | E2 + I3 | no |
| `hellspider` | Hell Spider | custom | F10 FIRE THREADS | fire | thin fire lines | cuts | no |
| `hellflame` | Hellflame | ball | F10 FLAME BALL | fire | straight | E2 | no |
| `jetburn` | Jet Burn | strike | F14 FIST IMPACT | white star → fire #ff7314 | dash in, close hit | E1 star + I2 small cracks | no |
| `flashfire` | Flashfire Fist | wave | F10 flame ring | fire | around | scorch | no |

### Shigaraki (`ab:shigaraki`) — 4 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `decay` | Decay | custom | F7 DECAY CRACKS | dust #8c8073 grey, fragmenting | spreads from hand along ground | I2 cracks (cosmetic, crumble) | no |
| `touch` | Five-Finger Touch | strike | F14 FIST IMPACT | white star → #8c8073 | dash in, close hit | E1 star + I2 small cracks | no |
| `crumble` | Crumbling Debris | ball | F13 debris | dust | thrown chunks | E1 | no |
| `allforone` | All For One's Power | rush | F14 FIST IMPACT ×N | white star → black #050505 lines | teleport-dash multi-hit | star bursts; last hit I2 cracks | no |

### Netero (`ab:netero`) — 4 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `guanyin` | 100-Type Guanyin Bodhisattva | custom | summon (Guanyin) + F14 | gold #ffd933 | palm strike | I3 | no |
| `zerohand` | Zero Hand | beam | F1 BEAM (Zero Hand) | gold #ffd933, white core | from the Guanyin's mouth/hands | E2 + I3 | yes |
| `first` | First Hand | strike | F14 FIST IMPACT | white star → gold #ffd933 | dash in, close hit | E1 star + I2 small cracks | no |
| `prayer` | Prayer | rush | F14 FIST IMPACT ×N | white star → gold #ffd933 lines | teleport-dash multi-hit | star bursts; last hit I2 cracks | no |

### Meruem (`ab:meruem`) — 10 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `tail` | Tail Strike | custom | F14 tail | purple / white / blood | tail strike | I2 | no |
| `kingspeed` | The King's Speed | custom | F15 | purple | — | — | no |
| `en` | En | custom | F7 RING | purple | aura sense | — | no |
| `enhance` | Aura Enhancement | strike | F14 FIST IMPACT | white star → purple #b333ff | dash in, close hit | E1 star + I2 small cracks | no |
| `synthesis` | Aura Synthesis | custom | F15 | purple | — | — | no |
| `gungi` | Gungi Genius | custom | F15 | gold / purple | — | — | no |
| `absorb` | Absorbing the Royal Guards | custom | F15 | death / red | — | — | no |
| `rageblast` | Rage Blast | custom | F7 RING | red | burst | R1 | no |
| `beelzebub` | Beelzebub | custom | F15 | death pink | — | — | no |
| `regen` | Absorbed Power | custom | F15 REGEN | blood #bf0514 flesh knit + heal #99ffcc glow | self | — | no |

### Mahoraga (`ab:mahoraga_general`) — 4 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `extermination` | Sword of Extermination | strike-blade | F5/F6 white blade (positive energy) | white #ffffff, pale gold | close | I4 | no |
| `swordwave` | Severing Slash | slash | F4(c) CRESCENT | white | flies | I4 | no |
| `barrage` | Divine General's Barrage | rush | F14 FIST IMPACT ×N | white star → white #ffffff lines | teleport-dash multi-hit | star bursts; last hit I2 cracks | no |
| `wheelturn` | The Wheel Turns | custom | F15 wheel | gold #ffd933 dharma wheel | — | — | no |

### Aki (`ab:aki`) — 4 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `fox` | Fox Devil | custom | summon (Fox Devil) | — | bite | — | no |
| `curse` | Curse Devil | custom | F15 nails | purple / black | — | — | no |
| `katana` | Katana | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → silver #d9e0ff edge | on target (close) | cut flash + I4 hairline | no |
| `future` | Future Devil: Foresight | custom | F15 | white / silver | — | — | no |

### Reze (`ab:reze`) — 4 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `boom` | Explosive Punch | strike | F14 FIST IMPACT | white star → #ff8026 | dash in, close hit | E1 star + I2 small cracks | no |
| `torpedo` | Torpedo | ball | F2 ORB (volley) | white core → #ff8026 | straight / slight homing volley, ~36 blocks | E1 pop + I1 scorch | no |
| `bombs` | Bomb Scatter | ball | F2 ORB (volley) | white core → #ff8026 | straight / slight homing volley, ~36 blocks | E1 pop + I1 scorch | no |
| `detonate` | Detonation | wave | F7 RING WAVE | #ff8026 ring, white inner edge | expands from caster (radius 3–6) | knockback, R1 ground ring | no |

### Gogeta (`ab:gogeta`) — 6 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `bbkame` | Big Bang Kamehameha | beam | F1 BEAM (glow) | white → bigBang #99d9ff | straight | E2 + I3 | yes |
| `stardust` | Stardust Breaker | ball | F2 ORB rainbow | white → galick #bf4dff, rainbow sheen | single orb, straight | E2 | no |
| `soulpunisher` | Soul Punisher | ball | F2 ORB | ssbBlue | straight | E2 | no |
| `punisher` | Punisher Drive | rush | F14 FIST IMPACT ×N | white star → kiYellow #ffed8c lines | teleport-dash multi-hit | star bursts; last hit I2 cracks | no |
| `itflick` | Instant Transmission | custom | F15 | — | — | — | no |
| `kivolley` | Ki Barrage | ball | F2 ORB (volley) | white core → kiYellow #ffed8c | straight / slight homing volley, ~36 blocks | E1 pop + I1 scorch | no |

### Jiren (`ab:jiren`) — 6 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `glare` | Power Impact | custom | F7 RING (gaze) | red #ff1f1f | glare burst | R1 | no |
| `meditate` | Meditation Counter | custom | F15 | red | — | — | no |
| `infinityrush` | Infinity Rush | rush | F14 FIST IMPACT ×N | white star → red #ff1f1f lines | teleport-dash multi-hit | star bursts; last hit I2 cracks | no |
| `barrage` | Energy Barrage | ball | F2 ORB (volley) | white core → red #ff1f1f | straight / slight homing volley, ~36 blocks | E1 pop + I1 scorch | no |
| `barrier` | Unbreakable Guard | custom | F15 dome | red | — | — | no |
| `fullblast` | Full Power Blast | beam | F1 BEAM | red #ff1f1f | straight | E2 + I3 | yes |

### Goku Black (`ab:goku_black`) — 6 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `blackkame` | Black Kamehameha | beam | F1 BEAM | white core → rose pink #e64dd9, black rim | straight | E2 | no |
| `lasso` | Divine Lasso | custom | F13 ki lasso | rose pink | wrap | bind | no |
| `holywrath` | Holy Wrath | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → death #e64dd9 edge | on target (close) | cut flash + I4 hairline | no |
| `roseslash` | Rose Blade | slash | F4(c) CRESCENT | white core → death #e64dd9 edge | flies straight ~28 blocks | I4 cut + sparks | no |
| `kiblade` | Ki Blade | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → galick #bf4dff edge | on target (close) | cut flash + I4 hairline | no |
| `teleport` | Teleport | custom | F15 | — | — | — | no |

### Saitama (`ab:saitama`) — 6 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `normalpunch` | Normal Punch | strike | F14 FIST IMPACT | white star → white #ffffff | dash in, close hit | E1 star + I2 small cracks | no |
| `cnp` | Consecutive Normal Punches | strike | F14 FIST IMPACT | white star → white #ffffff | dash in, close hit | E1 star + I2 small cracks | no |
| `seriouspunch` | Serious Punch | custom | F14 GIANT WIND (Serious Punch) | white wind cone, splitting clouds | straight forward | clears everything, I3 trench | yes |
| `sidehops` | Serious Side Hops | custom | F15 afterimages | white | — | — | no |
| `tableflip` | Serious Table Flip | custom | F7 GROUND UPHEAVAL | brown earth slabs | ground flipped | I3 | yes |
| `okay` | Ok. | wave | F7 | white | — | — | no |

### Yoriichi (`ab:yoriichi`) — 14 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `dance` | First Form: Dance | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → #ff801f edge | on target (close) | cut flash + I4 hairline | no |
| `clearsky` | Second Form: Clear Blue Sky | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → #ff801f edge | on target (close) | cut flash + I4 hairline | no |
| `raging` | Third Form: Raging Sun | rush | F14 FIST IMPACT ×N | white star → #ff801f lines | teleport-dash multi-hit | star bursts; last hit I2 cracks | no |
| `burningbones` | Fourth Form: Burning Bones, Summer Sun | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → #ff801f edge | on target (close) | cut flash + I4 hairline | no |
| `settingsun` | Fifth Form: Setting Sun Transformation | wave | F7 RING WAVE | #ff801f ring, white inner edge | expands from caster (radius 3–6) | knockback, R1 ground ring | no |
| `heathaze` | Sixth Form: Solar Heat Haze | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → #ff801f edge | on target (close) | cut flash + I4 hairline | no |
| `radiance` | Seventh Form: Beneficent Radiance | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → #ff801f edge | on target (close) | cut flash + I4 hairline | no |
| `sunflower` | Eighth Form: Sunflower Thrust | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → #ff801f edge | on target (close) | cut flash + I4 hairline | no |
| `halo` | Ninth Form: Dragon Sun Halo Head Dance | custom | F10 SUN DRAGON | sun #ffb840, gold | serpentine sun-flame dragon dash | I4 ×N | no |
| `firewheel` | Tenth Form: Fire Wheel | slash | F4(c) CRESCENT | white core → #ff801f edge | flies straight ~28 blocks | I4 cut + sparks | no |
| `rainbow` | Eleventh Form: Fake Rainbow | rush | F14 FIST IMPACT ×N | white star → #ff801f lines | teleport-dash multi-hit | star bursts; last hit I2 cracks | no |
| `flamedance` | Twelfth Form: Flame Dance | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → #ff801f edge | on target (close) | cut flash + I4 hairline | no |
| `thirteenth` | Thirteenth Form | rush | F14 FIST IMPACT ×N | white star → #ff4714 lines | teleport-dash multi-hit | star bursts; last hit I2 cracks | no |
| `deadcalm` | See-Through World | custom | F15 | — | — | — | no |

### Kokushibo (`ab:kokushibo`) — 9 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `evening` | First Form: Dark Moon, Evening Palace | strike-blade | F4 MOON CRESCENTS | moon violet #b86bff, white small crescent moons | horizontal + tiny moon blades | I4 ×N | no |
| `pearl` | Second Form: Pearl Flower Moongazing | custom | F4 MOON crescents ×N | violet #b86bff, gold-white mini moons | two sweeps | I4 | no |
| `loathsome` | Third Form: Loathsome Moon, Chains | custom | F4 MOON chains | violet | chain of crescents | I4 | no |
| `eddy` | Fifth Form: Moon Spirit Calamitous Eddy | wave | F7 RING WAVE | #b86bff ring, white inner edge | expands from caster (radius 3–6) | knockback, R1 ground ring | no |
| `perpetual` | Sixth Form: Perpetual Night, Lonely Moon | custom | F4 MOON crescents | violet | wide | I4 | no |
| `tenman` | Fourteenth Form: Catastrophe, Tenman Crescent Moon | custom | F4 MOON storm | violet | spiral of crescents | I4 | no |
| `moonbow` | Sixteenth Form: Moonbow, Half Moon | custom | F4 GIANT MOON crescents | violet | vertical giant crescents | I4 carve | yes |
| `regen` | Upper Moon Regeneration | custom | F15 REGEN | blood #bf0514 flesh knit + heal #99ffcc glow | self | — | no |
| `deadcalm` | See-Through World | custom | F15 / F7 calm ring | pale blue still-water ripple | self counter | — | no |

### Whitebeard (`ab:whitebeard`) — 6 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `quakepunch` | Gura Gura no Mi: Quake Punch | custom | F7 QUAKE BUBBLE + crack | quake white #dbf2ff glass-crack lines in the air | punch cracks the air | I2 radial cracks | no |
| `quakebubble` | Quake Bubble | custom | F2 QUAKE BUBBLE | white glassy sphere with crack lines | on fist/thrown | shatter E2 | no |
| `bisento` | Bisento Sweep | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → #dbf2ff edge | on target (close) | cut flash + I4 hairline | no |
| `seaquake` | Sea-Quake | custom | F7 QUAKE WAVE | white cracks + water | massive | I3 | yes |
| `wbhaki` | Conqueror's Haki | custom | F7 RING haki | black/red | around | R1 | no |
| `gekishin` | Quake Bisento: Gekishin | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → #dbf2ff edge | on target (close) | cut flash + I4 hairline | no |

### Rimuru (`ab:rimuru_slime`) — 4 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `predator` | Predator | custom | F15 black sphere swallow | black #050505 with purple rim | engulf | — | no |
| `watercutter` | Water Cutter | slash | F4(c) CRESCENT | white core → kameBlue #59bfff edge | flies straight ~28 blocks | I4 cut + sparks | no |
| `slimebounce` | Slime Tackle | strike | F14 FIST IMPACT | white star → #73c7ff | dash in, close hit | E1 star + I2 small cracks | no |
| `spark` | Black Lightning | custom | F11 BLACK LIGHTNING | black bolts, purple #521f6b glow | strike | burst | no |

### Rimuru (`ab:rimuru_human`) — 5 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `katana` | Katana Combo | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → white #ffffff edge | on target (close) | cut flash + I4 hairline | no |
| `watercutter` | Water Cutter | slash | F4(c) CRESCENT | white core → kameBlue #59bfff edge | flies straight ~28 blocks | I4 cut + sparks | no |
| `blackflame` | Black Flame | ball | F10 BLACK FLAME orbs | #521f6b | thrown | E1 | no |
| `blacklightning` | Black Lightning | custom | F11 BLACK LIGHTNING | black / purple | strike | burst | no |
| `predator` | Predator | custom | F15 black sphere swallow | black #050505 with purple rim | engulf | — | no |

### Rimuru (`ab:rimuru_demon_lord`) — 7 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `disintegration` | Disintegration | beam | F1 BEAM | white core → #fff5d1 | straight from cupped hands, extends to full length then thins | head explodes E1 + I2 cracks | no |
| `beelzebuth` | Beelzebuth | custom | F15 black sphere | black / void | engulf | — | no |
| `raphael` | Raphael: Analysis | custom | F15 | gold | — | — | no |
| `storm` | Black Lightning Storm | custom | F11 BLACK LIGHTNING STORM | black bolts, purple glow | from sky many | I3 | yes |
| `hellflare` | Hell Flare | custom | F9 HELL FLARE (black-flame dome) | black dome with purple fire | appears at target | engulf, I3 | yes |
| `dlkatana` | Demon Lord's Blade | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → gold #ffd933 edge | on target (close) | cut flash + I4 hairline | no |
| `dlpredator` | Predator | custom | F15 | black | engulf | — | no |

### Jinwoo (`ab:jinwoo`) — 8 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `daggers` | Dual Daggers | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → #9452ff edge | on target (close) | cut flash + I4 hairline | no |
| `mutilation` | Mutilation | rush | F14 FIST IMPACT ×N | white star → #9452ff lines | teleport-dash multi-hit | star bursts; last hit I2 cracks | no |
| `authority` | Ruler's Authority | custom | F15 telekinesis | blue-violet #9452ff | — | — | no |
| `exchange` | Shadow Exchange | custom | F15 shadow swap | black | — | — | no |
| `arise` | ARISE | custom | summon (existing shadows) | black / violet | — | — | no |
| `igris` | Igris | custom | summon (existing) | — | — | — | no |
| `beru` | Beru | custom | summon (existing) | — | — | — | no |
| `monarchdomain` | Monarch's Domain | wave | F7 RING WAVE | #9452ff ring, white inner edge | expands from caster (radius 3–6) | knockback, R1 ground ring | no |

### Eren (`ab:eren`) — 7 abilities

| id | label | helper | family | colours (core → edge) | travel | impact | arena |
|---|---|---|---|---|---|---|---|
| `odm` | ODM Gear | custom | F15 wire | silver / steam | — | — | no |
| `blades` | Dual Blades | strike-blade | F5/F6 THIN CUT / X-SLASH | white line → silver #d9e0ff edge | on target (close) | cut flash + I4 hairline | no |
| `titanpunch` | Titan Punch | strike | F14 FIST IMPACT | white star → #ffd966 | dash in, close hit | E1 star + I2 small cracks | no |
| `harden` | Hardened Fist | strike | F14 FIST IMPACT | white star → #b2e0ff | dash in, close hit | E1 star + I2 small cracks | no |
| `roar` | Titan's Roar | wave | F7 RING | steam pink | roar | R1 | no |
| `rumbling` | The Rumbling | custom | summon titans + F7 | steam | — | I3 | yes |
| `scream` | Coordinate Scream | wave | F7 RING | white | scream | — | no |

---

## 3. Build checklist (minimum texture set)

1. `beam_strip` (greyscale, tinted) + `beam_head` + `beam_strip_inverted` (dark core) — F1.
2. `orb` (greyscale) + `orb_swirl` overlay (Rasengan / spiral) + `orb_crackle` overlay — F2/F3.
3. `rasenshuriken` (white core, 4 wind blades + ring, spins) — Naruto wind/lava/ultra/bijuu shuriken.
4. Cuts: `cut_sukuna_pixel` (APPROVED), `cut_yuji_thin` (APPROVED), `crescent_clean` (greyscale), `crescent_dark` (black body / tinted rim).
5. `ring_wave` (greyscale) + `ring_haki` (black + red bolts) — F7.
6. Decals: `crack_radial`, `crater`, `fissure` — F8 (no tint).
7. `pillar` (greyscale vertical gradient) + `ice_spike` + `wood_pillar` — F9.
8. `flame_sheet` (orange) + `flame_black` + `flame_dragon_head` — F10.
9. `bolt_a/b/c` (greyscale jagged) + `kirin_head` — F11.
10. Existing `fx_water_jet`, `fx_water_wave` + new `water_arc` (ukiyo-e wave crest arc for Breathing forms) — F12.
11. Atlas: petal, card, kunai, shuriken, senbon, chain link, butterfly, moon-crescent mini, rock chunk — F13.
12. `impact_star` (greyscale) + `black_flash` (fixed) — F14.
13. Keep: Gojo painted Blue / Red / Purple sheet (F18), Yuji pixel blood (F17), domains (F16), summon creatures.

Family usage across the 663 rows (counted): F14 fist impact 123, F15 self/buff 83, F7 ring 57, F2 orb 55, F10 flame 54,
F4 crescent 53, F5/F6 close cuts ~90 (incl. strike-blade default), F1 beam 37, F11 lightning 33, F13 swarm 27, F3 giant orb 21,
F12 water 16, F17 blood 14, F18 Gojo 8, F16 domain 8, F9 pillar 7; the rest are summons (existing creatures).
