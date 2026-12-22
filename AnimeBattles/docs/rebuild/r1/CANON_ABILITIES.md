# R1 canon-ability audit (2.9.9 era)

**The rule (from the user):** no character may have an ability, technique or effect that it does not have in the
anime or manga. Generic martial moves are fine: punches, kicks, blocks, dashes, and sword cuts for sword users. The
black ground crack (mark2d "crack" / "crater") is approved and stays.

## How it was checked

1. I dumped every ability of every fighter from the built script, including everything the later blocks added
   (rb-abilities, rb-jinwoo2, rb-verify, AUDIT-A, AUDIT-B, MOVES-C, W1-W4). That is 80 fighters, or about 750
   abilities. Kestrel and the three Rimurus were skipped, as the task asks.
2. I checked each ability against its series. Where I was unsure, I read the fandom wikis through the MediaWiki API:
   - jujutsu-kaisen.fandom.com: the Ten Shadows, Megumi and Sukuna pages;
   - dragonball.fandom.com: Atomic Blast, Gamma Burst Flash, Final Impact, Destruction before Creation and Silver
     Dragon Flash;
   - bleach.fandom.com: Aizen.
3. The earlier blocks (rb-verify, AUDIT-A, AUDIT-B) had already removed most invented techniques and noted their
   sources in their comments, and those sources hold up.

## Removed

| Character | What | Why |
|---|---|---|
| Mahoraga (fighter) | "Severing Slash" (`swordwave`): two cuts thrown through the air | Mahoraga never throws flying cuts. It fights with the Sword of Extermination in hand, with its fists, and by adapting. It is removed from the ability list in the R1 block. The sword strike, the barrage and the Wheel stay. |
| Toji, Saitama, Eren (human form), Denji, Power, Aki, Reze, Makima, Tanjiro, Giyu, Shinobu, Rengoku, Tengen, Mitsuri, Muichiro, Gyomei, Obanai, Sanemi, Yoriichi | The energy glow that gathered on the fist or blade during the charged heavy strike (MOVES-C) | None of them shows an energy aura in canon: Toji has no cursed energy at all, Saitama is plain strength, and Breathing is not a glowing aura. The wind-up and the heavy blow stay, but the glow is no longer drawn for them (the `mcHandGlow` override in the R1 block). |

## Checked and kept (canon)

These looked doubtful at first, but they are canon:

- **Megumi:**
  - The Well's Unknown Abyss is canon: Nue and Toad fused into winged toads, chapter 17.
  - Playful Cloud is canon: he kept it in his shadow for Maki.
  - The shadow sword is canon: his black blade.
  - Shadow Sink is canon.
- **Sukuna:**
  - All his Ten Shadows are on his wiki page: Divine Dogs and Totality, Nue, Max Elephant, Piercing Ox, Round Deer,
    Rabbit Escape (used against Gojo), Mahoraga, and Agito.
  - Max Elephant as a water attack is canon: he imitates Piercing Blood with Max Elephant's water without summoning it.
  - Domain Amplification and the World-Cutting Slash are canon.
- **Cell:** Special Beam Cannon, Big Bang Attack, Galick Gun, Destructo Disc and Instant Transmission are canon in the
  manga or anime (sources in AUDIT-A).
- **Vegeta:**
  - Atomic Blast: from the anime.
  - Gamma Burst Flash: from the Super manga, chapter 25.
  - Final Impact: from the manga ("Boo Gets Mad").
  - Galaxy Breaker, Hakai and Forced Spirit Fission: from the manga.
- **Beerus:** Destruction before Creation is from Battle of Gods. God's Fist and the destruction beam are generic blows
  and energy.
- **Aizen:** Fragor and Ultrafragor are on his wiki page (against Ichigo).
- **Meruem:** Rage Blast and Beelzebub are the powers of Youpi and Pouf, which he absorbed.
- **Kenpachi:** splitting Gremmy's meteor with Nozarashi is canon.
- **Yuta:** Cursed Speech, Granite Blast and Sky Manipulation are copied techniques, which is canon.
- **Final Yuji:** blood manipulation, Dismantle and Cleave, and his domain are canon (manga).
- **Goku:** "Silver Dragon Flash" is a game name, but the move itself is only a rush of punches in Ultra Instinct
  (a generic martial move). Labels are never shown on screen, so it is kept.

## Not touched here (other owners)

- **The Dragon Ball power balance** (Saiyans capped at Blue against non-Dragon Ball fighters, Saitama not above
  Dragon Ball, Gohan's Ultimate form) belongs to W4 and the lead.
- **2D effects** (purple and ground 2D, fx2d_burst/fx2d_wave) belong to the lead and R2. I did not recreate them.
