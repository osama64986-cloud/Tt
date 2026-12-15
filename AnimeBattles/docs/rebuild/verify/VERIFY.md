# Ability verification (branch rb-verify, base rebuild-214 74c52879 = V2 2.6.0)

Request: "make sure each ability belongs to its owner, that each one has his original ability".

## Method

- `BP/scripts/main.js` loaded in the sim mock (tools/sim) and every fighter's `abilities` dumped: **83 fighters,
  716 abilities before, 714 after** (3 removed, 1 added). This includes the appended blocks (rb-abilities, Yuta,
  rb-jinwoo2, the domains).
- For every fighter and every form, each ability's `cond` was evaluated to get the forms it really fires in.
- Each label, announce line, colour and effect family was checked against the series. Where unsure, the wiki was read
  through api.php (bleach, naruto, onepiece, dragonball, kimetsu-no-yaiba .fandom.com). Pages used: Ulquiorra Cifer,
  Hassaikai (Kaido's techniques), Final Shine Attack, Final Galick Cannon, Silver Dragon Flash, Supernova, Water
  Breathing, Sun Breathing, Love Breathing, Tanjiro Kamado, Itachi Uchiha, Water Shark Bullet, Susanoo, Sosuke Aizen,
  Hiryu Gekizoku Shinten Raiho, Ichigo Kurosaki, Gear 2 techniques (Red Hawk), Rasengan.
- All fixes are in one block, `===== rb-verify =====`, at the end of main.js. It overrides abilities by id (`rvSet`,
  `rvSwap`, `rvDrop`). Damage, cooldown and weight stay on each fighter's own scale.

## Problems found and fixed (14)

| fighter | problem | fix |
|---|---|---|
| Vegeta | **Final Shine Attack** was only in Super Saiyan Blue. In canon it is a Super Saiyan move (GT ep. 44, vs Super 17); in games, Super Saiyan 4. | Now Super Saiyan (form 1) only, gold charge aura. The green beam colour was already right. |
| Zoro | **Three Thousand Worlds** (Sanzen Sekai) only worked in King of Hell form. It has been his signature since Enies Lobby. | Now in both forms. |
| Ulquiorra | The forms were swapped. **Luz de la Luna** was only in Segunda Etapa, but the wiki says he used it right after his first Resurreccion (ch. 345). **Lanza del Relampago** was in both releases, but it is a Segunda Etapa move only. | Luz is now in forms 1-2; Lanza is now in form 2 only. |
| Kaido | "Thunder Bagua" and "Raimei Hakke" are the same technique: the English and the Japanese name. The Hybrid "Raimei Hakke" was a multi-hit rush, but the real move is one club swing. | The base move stays Thunder Bagua (Raimei Hakke). The Hybrid one is now **Daiitoku Raimei Hakke**: the swing, then a second, heavier swing as he bulks up (2 blows, same 66 total damage). |
| Kaido | "Ragnaraku" is **Kosanze Ragnaraku**, a Human-Beast (Hybrid) form attack. | Renamed and limited to Hybrid form. |
| Tanjiro | He had **Eleventh Form: Dead Calm**, which is Giyu's personal form; Tanjiro never used it. | Replaced by **Fifth Form: Blessed Rain After the Drought**: a single painless water cut, the one he gave the Mother Spider. |
| Mitsuri | **"Fourth Form: Heat Pangs" was invented.** Love Breathing shows only Forms 1, 2, 3, 5 and 6. Her whip move already announced the Sixth Form but was labelled "Her Whip-Thin Sword". | Heat Pangs removed. The whip move is now labelled **Sixth Form: Cat-Legged Winds of Love**. She now has exactly the 5 forms the series shows. |
| Aizen | **Hado #88 (Hiryu Gekizoku Shinten Raiho)** was cast AT Aizen by Tessai; Aizen never used it. | Replaced by his own **Hado #33: Sokatsui** (blue fire blast), same beam and damage. |
| Ichigo | **"Cero Getsuga"** is not a canon name, and the red colour was wrong. | Renamed to **Cero Creciente**: a Getsuga Tensho fused with a violet Gran Rey Cero (ch. 676). Now violet, and also available in True Bankai (forms 3, 4, 6). |
| Itachi | **"Water Shark Bullet"** belongs to Kisame and Kakashi. | Renamed to **Water Dragon Bullet**; the wiki says Itachi casts it without a water source. |
| Itachi | A "Susanoo Arrow" announced "Yasaka Magatama" and doubled his existing Magatama move. Itachi's Susanoo has no bow. | Removed. He keeps Totsuka, Yata Mirror and Yasaka Magatama. |
| Kakashi | A "Susanoo Arrow" announced "Kamui Shuriken" and doubled his existing Kamui Shuriken. Kakashi's Susanoo has no bow. | Removed. |
| Sasuke (war) | His "Susanoo Arrow" announced "Yasaka Magatama". | The line now matches the label (Susanoo: Arrow). Same damage. |
| Killua | "Narukami" is the Japanese name of Thunderbolt, which he already had (lightning from above), and it was drawn as a **beam**; Killua fires none. Lightning Palm announced "Kanmuru", which is Godspeed's name. | The beam's slot is now **Godspeed: Whirlwind** (Shippu Jinrai), the reflex strike. It is a Godspeed-form rush with the same 44 total damage. Lightning Palm now says "Ikazuchi". |

### Missing signature added

| fighter | added |
|---|---|
| Mahito | **Domain Expansion: Self-Embodiment of Perfection**, the move the earlier audit listed as missing. It is a wave in a cavern of hands: a 26 burst, then a sure-hit Idle Transfiguration (3 x 8 dmg plus a slow) on a foe inside. Available below 75% HP, cd 900. It uses Megumi's lighter domain pattern (Chimera Shadow Garden), with no new entity. |

## Per fighter: checked, no change needed

Each line lists what was checked: the labels and the forms each ability fires in.

- **Dragon Ball**: Goku 17: Kaioken Kamehameha in Super Saiyan Blue matches the Jiren fight; Silver Dragon Flash in Ultra Instinct (see uncertain). Gohan 8: Special Beam Cannon only in Beast (Super Hero); Father-Son Kamehameha in Super Saiyan 2. Gogeta 7. Frieza 15: Black Frieza's one blow (manga ch. 87). Cell 6. Piccolo 6: Light Grenade and Giant Fist in Orange Piccolo. Broly 10. Beerus 7. Whis 7: Temporal Do-Over. Jiren 6. Goku Black 6: Divine Lasso, Holy Wrath, Rose Blade. Vegeta: Final Explosion gated to Majin/Super Saiyan 2 at low HP; Hakai in Ultra Ego (manga).
- **Jujutsu Kaisen**: Gojo 12, including his Black Flash (ch. 222). Yuji 7 and Yuji (final) 11: Blood Manipulation, Shrine and his domain all come from the final arc. Sukuna 13: Max Elephant and World-Cutting Slash only from Megumi's body on; Fuga and the Shrine in Shibuya. Megumi 13: all Ten Shadows. Toji 6: every move is physical, a cursed tool or a blade, with silver and white cuts and dust (no cursed energy). Mahito 6, plus the domain. Mahoraga 4. Yuta 11 was checked but not edited (another agent's area).
- **Naruto**: The four Narutos: Kurama, Six Paths (Lava, Magnet, Planetary) and Baryon are each in the right mode. The four Sasukes: Indra's Arrow and Amenotejikara only with the Rinnegan; Kirin; Yin Release Lightning for adult Sasuke (Boruto movie). Itachi, Kakashi (Purple Lightning, Kamui Raikiri in Double Mangekyo). Madara 13: Limbo, Truth-Seeking Balls and Chibaku Tensei in Ten-Tails form. Pain 5. Minato 5.
- **One Piece**: Luffy 29: every Gear move gated to its own Gear; Red Hawk in Gear 2 (confirmed); Dawn Whip, Dawn Rocket, Bajrang Gun and Gigant in Gear 5. Ace 7. Shanks 4: Divine Departure. Whitebeard 6.
- **Bleach**: Ichigo 16: Bringer Light in Fullbring, Mugetsu, True Bankai. Byakuya 7: Gokei, Senkei, Shukei Hakuteiken in Bankai. Kenpachi 6. Aizen 8: Kurohitsugi, Raikoho, Fragor in the final form.
- **Demon Slayer**: Every form name and number checked against the wiki for Giyu (Water 1, 2, 4, 6, 8, 10, 11), Rengoku (Flame 1-5, 9), Muichiro (Mist 1-7), Gyomei (Stone 1-5), Obanai (Serpent 1-5), Sanemi (Wind 1, 2, 3, 6, 7, 8, 9), Tengen (Sound 1, 4, 5), Shinobu (all four Insect dances) and Kokushibo (Moon 1, 2, 3, 5, 6, 7, 8, 10, 14, 16). Tanjiro's other water forms and his Hinokami forms; Burning Bones and Setting Sun only with the Mark. Akaza 7. Muzan 9. Demon Tanjiro 7. Yoriichi 14.
- **MHA / HxH / Chainsaw Man / others**: Deku 10, All Might 6, Bakugo 7, Todoroki 6, Endeavor 5, Shigaraki 5, Gon 7, Hisoka 5, Kurapika 6, Netero 5, Meruem 10, Denji 9, Power 6, Makima 5, Aki 4, Reze 4, Saitama 6, the three Rimurus (4/5/8, Megiddo with the Lord of Wisdom), Jinwoo 9, Eren 8 (War Hammer only after he takes it).

## Left as is / uncertain

- Vegeta's **Final Galick Cannon** (Super Saiyan Blue beam): the wiki gives the name to a game rush attack, a point-blank Galick Gun (the Zarbon kill). The purple Galick beam family fits, and gating it to Blue is a game choice. Kept.
- Goku's **Silver Dragon Flash** (Ultra Instinct): this is a Dragon Ball Heroes technique (Perfected Ultra Instinct), not anime/manga. Kept because the owner and the form are right.
- Frieza's **Supernova** is gated to Golden Frieza. In the Broly movie he fires it in his Final Form. Kept to avoid adding a big attack to his base form (balance).
- Ichigo's plain **Cero** in Hollow-mask form: the masked Ichigo blocks Ceros but is never shown firing one (only the inner Hollow and Vasto Lorde do). Kept as minor.
- Yoriichi's "First Form ... Twelfth Form" numbers: the series never numbers the first 12 Sun forms. The numbers follow the order the wiki lists them in, which matches the label order. Kept.
- Naruto (war) "Flash Rasengan": this name redirects to Rasengan on the wiki. Kept.
- Madara's regeneration is labelled "Rinnegan: Preta Path", which absorbs chakra. This is a stretch for a heal, but he does use the Preta Path. Kept.
- Missing signatures still not added (they need new systems): Netero's Poor Man's Rose, Cell Juniors, Itachi's Izanami, Kaido's Kaifu (air blades) and Bolo Breath in dragon form. Kaido's dragon form is already the Azure Dragon summon.
- The Chainsaw Man and Hunter x Hunter wikis are not on the allowed list. Those kits were checked from knowledge of the series only.

## Tests

- Force-run (tools/sim mock, target 6 blocks away, 200 ticks) of every changed or added ability in every form where its
  condition holds: 29 runs, **0 errors, all deal damage**. Examples: Final Shine (SSJ), Sanzen Sekai (both forms), Luz
  (forms 1-2), Lanza (form 2), Daiitoku Raimei Hakke, Kosanze Ragnaraku, Blessed Rain, Cat-Legged Winds, Sokatsui,
  Cero Creciente (forms 3, 4, 6), Water Dragon Bullet, the Sasuke arrow, the Mahito domain, Whirlwind, Lightning Palm.
  Itachi's Magatama and Totsuka and Kakashi's Kamui Shuriken still fire after the duplicates were removed.
- Broad sim: 83 pairs (each fighter against the next one in the roster, so every fighter fights twice, every
  franchise), N=1, ALLWARN: **0 script errors, 0 property errors, 0 draws**.
- Balance before (origin/rebuild-214) vs after, 14 affected pairs x N=4 (both orientations): the same winners
  everywhere. Kaido vs Luffy is the known close pair (3-1 before, 4-0 after); Luffy vs Zoro is 2-2 split before and after.
- Build + checks: check_anims 0 problems, check_frames 0 frozen, check_packs clean (INFO only), check_script clean,
  node --check OK, check_uv_overlap TOTAL 0. ab.animation.json reorder reverted, add-on re-zipped.
- Not tested: in-game on a device (no Minecraft here); the sim mock does not render, so the look of the changed effects
  (the violet Cero Creciente, the blue Sokatsui, the Mahito hand cavern) has not been seen. They reuse existing
  painted effects (SIG builders, ring2d/burst2d) with new colours.
