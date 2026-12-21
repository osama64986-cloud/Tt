# R2: power balance (2.9.9 -> rb-r2)

## What changed
- Power numbers back to the 2.8.1 scale (c0438ec5). The only power values that had moved since 2.8.1 were W4's:
  Ultra Instinct 1100 -> **1000**, Cell 200/270/340/400 -> **150/200/250/290**, Goku Black base 440 -> **300**.
  Kept the Dragon Ball order with the 2.8.1 numbers: Jiren Full Power **800** < Ultra Ego Vegeta **820** (up to +10% ego)
  < Ultra Instinct Goku **1000** < Beerus 2400+. New since 2.8.1: Vegeta's Blue Evolution **700** (was 760), Kestrel kept
  (300/470/760). Energy, regen, dodge and every ability's damage were already identical to 2.8.1 (checked by script).
- **Gohan:** no Beast form any more (removed from his form list, with the Beast Kamehameha). Ultimate (Mystic) is his top
  form, **600** (close to Vegeta's Blue 600 / Goku's Blue 640). Special Beam Cannon and Ultimate Rush in Ultimate.
- **Saitama:** Caped Baldy **420**, Serious **760** (was 86 / 100): Rimuru Demon Lord's tier (Ciel 800). His everyday self
  is already far above every fighter outside Dragon Ball, so against them he stays casual and never gets serious.
- **Dragon Ball reveal rule** (replaces "God red hair vs non-Dragon Ball / everything vs Rimuru"): against anyone outside
  Dragon Ball (Rimuru and Saitama too) a Dragon Ball fighter climbs only as far as the opponent needs (W3's "stronger
  side" reveal, one form at a time as the fight pushes it, the 20% "goes all out" roll switched off) and never above:
  Goku Blue, Vegeta Blue (no Evolution, no Ultra Ego), Gohan Ultimate, Gogeta Super Saiyan, Broly Super Saiyan (not the
  Legendary Full Power), Frieza Golden (not Black), Goku Black Rose, Jiren base (never Full Power), Kestrel Lens
  Unsealed, Beerus and Whis their first form. Against Dragon Ball fighters every form is open. Boss mode is exempt.

## Sim (tools/sim/sim2.mjs, 3 fights per pair, sides swapped; "highest form" = highest reached in any of the 3)
| pair | wins | length | highest form |
|---|---|---|---|
| goku vs naruto_war | goku 3 | 21-27 s | goku: SSJ2; naruto_war: form 3 |
| goku vs luffy | goku 3 | 10-19 s | goku: SSJ; luffy: form 6 |
| goku vs sasuke_war | goku 3 | 19-22 s | goku: SSJ2; sasuke_war: form 2 |
| goku vs madara | goku 3 | 22-30 s | goku: SSJ3; madara: form 2 |
| gojo vs goku | goku 3 | 12-15 s | gojo: form 1; goku: Base |
| goku vs saitama | saitama 3 | 28-47 s | goku: Blue; saitama: Serious |
| goku vs rimuru_demon_lord | rimuru_demon_lord 3 | 35-56 s | goku: Blue; rimuru_demon_lord: form 3 |
| goku vs vegeta | goku 3 | 86-88 s | goku: UI; vegeta: Ultra Ego |
| goku vs jiren | goku 3 | 34-38 s | goku: UI; jiren: Full Power |
| beerus vs goku | beerus 3 | 4-12 s | beerus: Lord; goku: SSG |
| naruto_war vs vegeta | vegeta 3 | 26-27 s | naruto_war: form 3; vegeta: SSG |
| saitama vs vegeta | saitama 3 | 35-39 s | saitama: Serious; vegeta: Blue |
| jiren vs vegeta | vegeta 3 | 57-62 s | jiren: Full Power; vegeta: Ultra Ego |
| rimuru_demon_lord vs saitama | rimuru_demon_lord 3 | 69-75 s | rimuru_demon_lord: form 3; saitama: Serious |
| naruto_war vs saitama | saitama 3 | 8-10 s | naruto_war: form 3; saitama: Caped Baldy |
| gohan vs naruto_war | gohan 3 | 26-27 s | gohan: Ultimate; naruto_war: form 3 |
| gohan vs vegeta | vegeta 3 | 31-42 s | gohan: Ultimate; vegeta: Ultra Ego |
| naruto_teen vs sasuke | naruto_teen 3 | 53-63 s | naruto_teen: form 4; sasuke: form 2 |
| gojo vs sukuna | sukuna 3 | 26-29 s | gojo: form 1; sukuna: form 2 |
| cell vs frieza | frieza 3 | 12-21 s | cell: form 3; frieza: form 1 |

Goku never passes Blue against Naruto, Luffy, Sasuke, Madara, Gojo, Saitama or Rimuru (he usually needs only SSJ-SSJ3
outside Saitama/Rimuru); Ultra Instinct / Ultra Ego only come out against Dragon Ball fighters (Vegeta, Jiren).
Saitama and Rimuru now beat Blue-capped Goku and Vegeta. Rimuru (800) edges Saitama (760) in 69-75 s fights.
The sim is the add-on's mock harness (no real game): it measures the script's power logic, not how it looks.
