# Anime Multiverse Clash (AMC) v2.0

**70 anime fighters. One Minecraft world. Spawn them, pick teams, and watch the multiverse go to war.**

![Anime Multiverse Clash](cover.png)

Anime Multiverse Clash brings heroes and villains from **Dragon Ball, Naruto, One Piece, Jujutsu Kaisen, Bleach, Demon Slayer, My Hero Academia, Hunter x Hunter and Chainsaw Man** into Minecraft Bedrock. Every fighter has a custom model, four facial expressions per form, signature animations, step-by-step transformations and its own move set. Put them on the red or blue team and they fight on their own.

---

## Features

### 70 fighters across 9 anime
Goku, Vegeta, Gohan, Broly, Frieza, Cell, Piccolo, Beerus, Whis, Naruto (kid, teen, war, adult), Sasuke (kid, teen, war, adult), Itachi, Kakashi, Madara, Minato, Pain, Luffy, Zoro, Ace, Shanks, Kaido, Gojo, Sukuna, Yuji, Megumi, Mahoraga, Toji, Mahito, Ichigo, Aizen, Byakuya, Kenpachi, Ulquiorra, Tanjiro, every Hashira, Akaza, Muzan, Deku, Bakugo, All Might, Todoroki, Endeavor, Shigaraki, Gon, Killua, Kurapika, Hisoka, Meruem, Netero, Denji, Power, Makima, Aki, Reze and more.

![Roster](roster.png)

### Step-by-step transformations
Fighters power up one form at a time, as in the anime:
- **Goku:** Base → Super Saiyan → SSJ2 → SSJ3 → Super Saiyan God → Super Saiyan Blue → Ultra Instinct
- **Vegeta:** Base → SSJ → SSJ2 → SSG → SSB → Ultra Ego
- **Luffy:** Base → Gear 2 → Gear 3 → Gear 4 (Boundman, Snakeman, Tankman) → **Gear 5**
- **Ichigo:** Shikai → Fullbring → Bankai → Hollow → Vasto Lorde → Mugetsu → True Bankai
- **Frieza:** Final Form → Golden → **Black Frieza**, and many more

### Signature abilities and beams
Kamehameha, Galick Gun, Final Flash, Hakai, Death Ball, Rasengan, Chidori, Amaterasu, Hollow Purple, Unlimited Void, Malevolent Shrine, Black Flash, Getsuga Tensho, Hinokami Kagura, Gum-Gum Bajrang Gun, Conqueror's Haki and many more. When two big attacks meet head-on they **clash** in the middle, push back and forth, and the stronger side wins.

![Goku vs Black Frieza](battle_dbz.png)

### Giant constructs
- **Susanoo** for Sasuke, Itachi, Madara and Kakashi. Sasuke's **Perfect Susanoo** hovers with Sasuke hidden inside. It **shatters** after taking 100 damage or when he drops to a quarter of his health, then re-forms 15 seconds later.
- **Kurama** fights beside Naruto in Kurama mode.
- **Gamabunta** can be summoned by Naruto.

![Perfect Susanoo vs Naruto and Kurama](battle_naruto.png)

### Megumi's Ten Shadows and Mahoraga
Megumi summons his shikigami: Divine Dogs, Nue, Toad, Great Serpent, Max Elephant, Rabbit Escape, Round Deer, Piercing Ox, Tiger Funeral and **Mahoraga**. Mahoraga is also a fighter of its own. Its wheel turns as it **adapts** to the techniques that hit it and heals its wounds.

![Ten Shadows](ten_shadows.png)
![Gojo vs Sukuna and Mahoraga](battle_jjk.png)

### Smart AI with power scaling
Fighters read big attacks, keep their distance, follow up combos, dodge, block, charge their energy and transform at the right moment. Power levels follow the canon order: the stronger fighter usually wins, and a smarter one can turn a close fight around. Classic rivals (Goku & Vegeta, Naruto & Sasuke, Gojo & Sukuna, Luffy & Kaido...) get a special intro.

### Arena, tournaments and boss raids
- **Arena Builder:** builds a full arena around you in seconds. Big attacks crack the floor and blast craters, and the arena repairs itself after the fight.
- **Tournament Trophy:** 8- or 16-fighter knockout tournaments with a bracket, a countdown and a champion's celebration.
- **Boss Crown:** Boss Raid. A giant boss (Kaido, Meruem, final Muzan, Broly or Madara) fights 4 heroes. It has a boss health bar and enrage phases at 66% and 33%.

---

## How to install
1. Download **AnimeMultiverseClashV2.mcaddon**.
2. Open it. Minecraft imports both packs automatically.
3. Create or edit a world and activate **both** packs: **Anime Multiverse Clash V2** (behavior pack) and **Anime Multiverse Clash V2 Resources** (resource pack).
4. Enter the world. The add-on uses the stable Script API (`@minecraft/server` 2.9.0), so **you don't need Beta APIs or any experimental toggle**.

**Updating from an older version:** if Minecraft says the pack is already installed, delete the old packs (Settings → Storage), then import the new file.

## How to use
When you first join, you get the kit items. Fighter **spawn eggs** are in the Creative inventory, or run `/scriptevent ab:eggs` to get all of them.

| Item | Hit | Use (hold / right-click) | Sneak + Use |
|---|---|---|---|
| **Team Stick** | 1st hit puts the mob on **red**, 2nd hit puts it on **blue** | switch the next team | clear all teams |
| **Kill Stick** | instantly kills any mob | turn block breaking by abilities on/off | toggle effects quality (full / low for weak phones) |
| **Arena Builder** | – | build an arena around you | – |
| **Tournament Trophy** | – | start a knockout tournament (shows the bracket while one is running) | choose 8 / 16 random fighters or the ones around you (stops a running tournament) |
| **Boss Crown** | hit a fighter to make it the boss | start a Boss Raid | choose the boss |

Red and blue fight automatically, and no one attacks its own team. A name, team, current form, health bar and energy bar (Ki / CE) show above every fighter. Abilities only hurt you if you put yourself on a team.

**Optional commands**
- `/scriptevent ab:kit`: get the kit items again
- `/scriptevent ab:eggs`: get all spawn eggs
- `/scriptevent ab:war 4`: 4v4 team war (2–6)
- `/scriptevent ab:tournament 16` (or `here` / `stop`)
- `/scriptevent ab:boss kaido 4`
- `/scriptevent ab:griefing off`: abilities don't break blocks
- `/scriptevent ab:fx low`: lighter effects for phones
- `/scriptevent ab:regen off`: damage to the arena stays
- `/scriptevent ab:cinema off`: no cinematic camera shots
- `/scriptevent ab:clash off`: turn off attack clashes

## Requirements
- Minecraft Bedrock **1.26.50 or newer**
- No experimental toggles needed

---

## Changelog: v2.0
- **New models** for **Frieza**, **Black Frieza** and **Meruem**, redone from the anime and manga references
- **Lighter auras**, so you can see the fighter inside the aura. Frieza's tail and Meruem's tail sway.
- **Weapon fixes:** weapons sit in the fist (for example, Power's blood hammer and scythe)
- **Constructs rebuilt** so they show in game: Susanoo, Kurama and Gamabunta are built into the fighter models, and every small part renders
- **Perfect Susanoo** hovers with Sasuke inside, shatters when broken and re-forms 15 s later
- **Ten Shadows:** all of Megumi's shikigami are their own creatures
- **Mahoraga** is a new fighter, with adaptation
- **One-step transformations:** every fighter climbs one form at a time
- **Super Saiyan God:** Goku and Vegeta always pass through SSG
- **Audit fixes:** many bug fixes from a full audit of the add-on (abilities, summons, reload safety, form timings)

## Credits and disclaimer
Anime Multiverse Clash is a **fan-made** add-on. It is **not affiliated with, endorsed by, or associated with** Mojang, Microsoft, or the creators, publishers or studios of Dragon Ball, Naruto, One Piece, Jujutsu Kaisen, Bleach, Demon Slayer, My Hero Academia, Hunter x Hunter or Chainsaw Man. All characters and names belong to their respective owners. All models, textures, animations and scripts were made for this add-on.
