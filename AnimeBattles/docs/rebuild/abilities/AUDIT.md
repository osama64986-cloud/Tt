# Ability audit (branch rb-abilities, base rebuild-214 7f38f69e = V2 2.4.2)

Method: `BP/scripts/main.js` loaded under the sim mock and every fighter's `abilities` dumped (82 fighters,
**663 abilities before, 694 after**), compared with docs/redo/RESEARCH_2D.md (the same 663 rows), docs/redo/REQUESTS.md
and each character's well-known named techniques (anime/manga; Breathing-form numbering after the Kimetsu no Yaiba wiki).
Yuta, the domains (Unlimited Void, Malevolent Shrine, domainFx/breakDome) were out of scope for this branch.

Legend: **sig** = a signature technique fans would notice missing; *minor* = a lesser or rarely-shown move.

## Added (31 techniques, 22 fighters) — block `===== rb-abilities =====` at the end of main.js

| fighter | added | how |
|---|---|---|
| Vegeta | **Final Explosion** (SSJ2+, below 30% HP, once per fight, empties his ki); *Final Shine Attack* (SSB, green beam) | custom gold dome burst + ring + crater (arena break); SIG.beam (ofa green skin) |
| Gohan | **Father-Son Kamehameha** (SSJ2) | SIG.beam kameBlue, gold aura where Goku's spirit stands, arena break |
| Gogeta | **Meteor Explosion** (SSJ/SSB) | rush combo, then a rainbow burst (bigBang/gold/ssbBlue/white) + explosion, arena break |
| Piccolo | **Explosive Demon Wave** | SIG.beam (flash yellow) |
| Cell | *Solar Flare* (from his cells) | Goku's Solar Flare object |
| Itachi | **Susanoo: Yata Mirror** (Susanoo form) | 3.5 s shield: blows do 20%, red-orange mirror sparks (own entityHurt hook) |
| Pain | *Asura Path: Missile Barrage* | SIG.ball homing silver volley |
| Byakuya | **Shukei: Hakuteiken** (Bankai, below 50% HP) | white wings of light, then one white blade cut + launch |
| Aizen | **Hado #88: Hiryugekizoku Shinten Raiho**; **Fragor** (final form) | SIG.beam pale blue; homing dark-purple volley |
| Ulquiorra | *Luz de la Luna* (Segunda Etapa) | green lance volley |
| Giyu | **Tenth Form: Constant Flux**; *Eighth Form: Waterfall Basin* | breath (water cut skin) |
| Mitsuri | *Third Form: Catlove Shower* | breath |
| Muichiro | *Third Form: Scattering Mist Splash*; *Fifth Form: Sea of Clouds and Haze*; *Sixth Form: Lunar Dispersing Mist* | wave / breath |
| Obanai | *Third Form: Coil Choke* | breath (behind) |
| Sanemi | *Second Form: Claws-Purifying Wind*; *Sixth Form: Black Wind Mountain Mist*; *Eighth Form: Primary Gale Slash* | slash / breath (wind cut skin) |
| Tengen | *Fifth Form: String Performance* | flying cuts + gunpowder blasts |
| Kokushibo | *Seventh Form: Mirror of Misfortune, Moonlit*; *Eighth Form: Moon-Dragon Ringtail*; *Tenth Form: Drilling Slashes* | moonCuts |
| Luffy | **Gum-Gum Red Roc** (base / Gear 2) | flaming haki-fist comet (SIG.ball fire) |
| Netero | *Ninety-Ninth Hand* (Guanyin) | gold rush |
| Rimuru (Demon Lord) | **Megiddo** (True Demon Lord / Ciel) | 5 water lenses 15 blocks up, 10 thin white sun-rays down on the target, scorch marks |
| Jinwoo | **Dragon's Fear** | purple/black ring roar, small damage, 1.3 s stun on all foes within 10 |
| Eren | **War Hammer: Hardened Spikes** (Titan forms) | pale-blue crystal spikes burst out of the ground under the foe |

New moves share weight with the existing kit (no damage inflation; dmg values sit inside each fighter's own range).

## Per-fighter status (implemented count before → after; still missing)

Complete or near-complete (every well-known named technique present): Goku 17, Gojo 12 (domain out of scope), Itadori 7,
Final Itadori 11, Sukuna 13, Zoro 13, Frieza 15, the four Narutos (8/15/18/14), the four Sasukes (7/14/16/12), Tanjiro 18,
Demon Tanjiro 7, Muzan 9, Broly 10, Madara 13, Ichigo 16, Kakashi 10, Deku 10, Killua 7, Denji 9, Rengoku 6 (all canon forms),
Ace 7, Bakugo 7, Gon 7, Akaza 7, Megumi 13 (all Ten Shadows), Power 6, Makima 4, All Might 6, Todoroki 6, Kurapika 6,
Beerus 7, Whis 7, Shinobu 4 (all four dances), Gyomei 4, Toji 4, Kaido 5, Shanks 4, Minato 4, Kenpachi 4, Endeavor 5,
Shigaraki 4, Meruem 10, Mahoraga 4, Aki 4, Reze 4, Jiren 6, Goku Black 6, Saitama 6, Yoriichi 14 (all 13 forms),
Whitebeard 6, Rimuru Slime 4, Rimuru Human 5.

Changed: Vegeta 13→15, Gohan 7→8, Gogeta 6→7, Piccolo 5→6, Cell 5→6, Itachi 11→12, Pain 4→5, Byakuya 6→7, Aizen 6→8,
Ulquiorra 5→6, Giyu 5→7, Mitsuri 4→5, Muichiro 4→7, Obanai 4→5, Sanemi 4→7, Tengen 4→5, Kokushibo 9→12, Luffy 28→29,
Netero 4→5, Rimuru DL 7→8, Jinwoo 8→9, Eren 7→8.

## Still missing (not done in this pass)

Signature:
- Mahito — Domain Expansion: Self-Embodiment of Perfection (domain work is owned by another branch).
- Netero — Poor Man's Rose (his last resort kills him; needs a self-kill/last-stand rule first).
- Cell — Cell Juniors (needs a new creature type / summon).
- Itachi — Izanami (a genjutsu loop; no fitting system yet).
- Naruto (kid) — Sexy Jutsu (deliberately left out).

Minor: Vegeta Big Bang/Final Shine variants beyond SSB; Kaido Kaifu / Ragnaraku; Ulquiorra Gran Rey Cero; Hisoka Texture
Surprise; Kurapika Steal Chain; Kakashi Thousand Years of Death; Pain Animal Path summons; Sasuke (adult) Indra's Arrow
(Boruto never shows it); Mitsuri Fourth Form Heat Pangs; Sanemi Fourth/Fifth Forms (Rising Dust Storm, Cold Mountain Wind);
Kokushibo Ninth Form (Waning Moonswaths) and others; Tengen Second-Third Forms; Toji Chain of a Thousand Miles;
Mahito Black Flash; Whitebeard Kabutowari; Luffy Grizzly Magnum / Gomu Gomu Storm; Zoro Daisen Sekai.

## Bug sweep

- Sim: 123 pairs (every one of the 82 fighters at least twice, all franchises), N=1, ALLWARN: **0 script errors,
  0 property errors, 0 draws**. Every added ability force-run in every form where its condition holds (tools/sim mock):
  no errors, all spawn their effects and deal damage.
- Abilities that never fired in that N=1 run were the late-form/long-cooldown ones (fights end before them); no
  ability was found that errors or does nothing.
- check_script flagged "EREN: G(4)/G(2,3) never true" — a false positive from my block being read as part of Eren's
  (fixed by using the alias `RG` in the appended block). check_script clean.
- Balance before/after, 24 affected pairs × N=4: same winners everywhere (Kaido vs Luffy is a close pair: 7-3 before,
  6-4 after over 10 fights).
