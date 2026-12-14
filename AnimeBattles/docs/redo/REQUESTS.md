# Rebuild from 2.1.4 — everything the user asked for after 2.1.4

2.1.4 (commit b2d7a4fb) is the last version the user confirmed works in game (animations play).
After it, all animations stopped on the user's iPhone, cause not found. The plan: start again from
2.1.4 and re-add these one at a time, delivering a file after EACH step so the user can test it.
The old work stays in git on branch `anime-battles-addon` (2.1.5 … 2.2.5) as a reference only;
never ship those builds again.

Reference images in this folder (previews made for the user, who approved them):
- Jinwoo's shadows: jw_sheet_*.png, jw_lineup_*.png (Igris, Beru, Tank, shadow soldier)
- Ten Shadows: ts_*.png
- Smaller Susanoo: sus_small.png
- Unlimited Void (black starry space): void_sheet.png
- Hollow Purple, painted 2D (the user loved it): sheet_purple.png / purple_sheet.png
- Malevolent Shrine (improved: pixel skulls, fanged maw, horns, bones): shrine2_sheet.png
- Sukuna's cuts, rough pixel style (user picked the BOTTOM, pixelated one): variants.png
- Final Yuji's cuts: thinner, black edges, white middle, no red glow (bottom rows): cmp.png
- Itadori's blood, pixel art (ball, drop, beam with spear tip): blood_tex.png

## The requests, in the order they came

1. **Jinwoo's shadows finished** (Igris, Beru, Tank, shadow soldiers): rise out of the ground, fight beside Jinwoo, last longer.
2. **Ten Shadows abilities** (as in the anime):
   - Piercing Ox: stares, then charges in a straight line.
   - Nue: dives from the sky like a griffin with PINK lightning.
   - Max Elephant: sprays water (2D water jet + splash waves), drops out of the sky.
   - Great Serpent: grabs from below and throws.
   - Round Deer: heals.
   - Toad: pulls with its tongue.
   - Divine Dog: Totality as its own creature.
3. **Perfect/complete Susanoo smaller**: at most ~6 blocks, owner floats ~6 blocks up.
4. **Mahoraga**: adaptation EXACTLY as originally (do not make it stronger); only its companion health -> 1000.
   Gojo, Sukuna and Final Yuji must beat it (Divine General power 92).
5. **Saitama** below Gojo and Dragon Ball: Caped Baldy 86, Serious 100.
6. **Gojo's Unlimited Void** as a domain (3D dome): opens from his hand sign, black starry space inside with light
   rings/streaks, lasts ~22 s, shatters at the end.
7. **Hollow Purple** painted 2D (Blue in one hand, Red in the other, they meet, the sphere tears forward
   leaving a trench). Must fly TOWARD the target.
8. **Gojo's Blue and Red on their own** use the same new painted look as in the Purple.
9. **Sukuna's Malevolent Shrine**: open domain (no barrier), shrine behind him (skull mound, fanged maw, horns,
   dark red roof), blood pool, slashes all around, ~22 s. (Closed version with a barrier: asked, never done.)
10. **Sukuna's slashes** (Dismantle, Web, Barrage, World-Cutting Slash, Cleave, the domain's slashes):
    rough PIXEL-ART 2D cuts — white with jagged black edge and splinters, red glow, red after-image.
11. **Final Yuji (Itadori, Modulo)** stronger than BOTH Gojo and Sukuna with no contest (power ~190), and:
    - his Dismantle/Cleave thinner than Sukuna's, black edges, white middle, NO red glow;
    - blood techniques (Piercing Blood beam, Supernova, Blood Meteorite) as pixel-art blood; all deal damage.
12. **Name**: "Anime Multiverse Clash V2" (packs + .mcaddon file name).
13. **Pack icon**: the AMC logo the user sent (docs/mod_icon.png).
14. Osama (Black Thunder, the user's own character): saved in OSAMA_PLAN.md, set aside for later.

## Rules that stay
- Exact anime colours; vanilla sounds only; stronger fighter usually wins, IQ matters only at close power;
  near-equal fights 40–90 s.
- No Rimuru abilities copied from the video.
- One change at a time, a file after each, and say plainly what was and was NOT tested
  (the sim and previews cannot show whether animations play in the real game).
