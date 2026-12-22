# R1 look audit (2.9.9 era)

What I did: every fighter entity in RP/entity, in every form (214 geometry/texture pairs), was rendered in its idle
pose from the front, the side and the back (the `looks/b00.png` ... `looks/b17.png` contact sheets, in alphabetical
order, with the labels `fighter:form`). Each one was checked against its anime or manga look: hair shape and colour,
eyes and face marks, outfit pieces and colours, weapons, and what changes in each form. Rimuru (all three) and
Kestrel were skipped, as the task asks.

## Changed in this round

| Character | What was missing or wrong | What I did |
|---|---|---|
| Mahoraga (fighter `ab:mahoraga_general`) | It did not move: it had a rig of its own and a broken controller. Its sword showed all the time. | It was rebuilt on the fighters' standard bones and shared animations. It keeps the same look and the wheel turning on its head. The sword shows only in sword poses. See `mahoraga_fighter_moves.png`. |
| Mahoraga (shikigami `ab:mahoraga`) | It had its own rig and appeared out of a burst of white light. | It was rebuilt in the style of the Ten Shadows and rises out of its shadow. See `mahoraga_shikigami_moves.png`. |
| Merged Beast Agito (new) | Sukuna's fused shikigami did not exist. | It was added with the canon look: a feathered mane, Nue's mask, black antlers, feathered arms ending in claws, a striped torso, black hakama, tiger feet, and a tail ending in a snake's head. See `agito_moves.png`. |
| Max Elephant / Ten Shadows | The elephant was summoned from the sky. | Every shikigami now rises out of a pool of shadow on the ground. See `shadows_rise_from_pool.png`. |

## Checked: nothing clearly missing

I could not find a clear mismatch with the anime look in these. Each one has its signature pieces:

- **Dragon Ball:**
  - Goku: the 悟 kanji on the front and back; hair colour and shape for each form; the UI silver hair and torn gi.
  - Vegeta: Saiyan armour; base, SSJ, SSJ2, God, Blue, Blue Evolved and Ultra Ego (purple).
  - Gohan: the purple gi with the red sash; Ultimate with black hair; Beast with white hair.
  - Also Gogeta, Broly, Frieza (final, golden, black), Cell (all stages), Beerus, Whis, Jiren, Goku Black / Rosé and Piccolo.
- **Naruto:** all Naruto and Sasuke ages and forms (headbands, cloaks, Kurama, Susanoo), Itachi, Kakashi (the headband over his eye, the mask), Minato (the flame-hem haori), Madara, Pain.
- **Jujutsu Kaisen:** Gojo (blindfold and eyes), Yuji (red hood), Yuji (Shinjuku), Sukuna (Yuji, Megumi's body in the white kimono, Heian), Megumi, Toji, Mahito, Yuta.
- **Demon Slayer:**
  - Tanjiro: the checkered haori, the hanafuda earrings and the scar.
  - Giyu: the split haori.
  - Also the other Hashira (Shinobu, Rengoku, Tengen, Mitsuri, Muichiro, Gyomei, Obanai, Sanemi), Akaza (tattoo lines), Muzan, Kokushibo and Yoriichi.
- **One Piece:** Luffy (all Gears), Zoro (three swords, the haramaki), Ace, Shanks, Kaido, Whitebeard.
- **Bleach:** Ichigo (all forms), Aizen, Byakuya, Kenpachi (eyepatch, bells), Ulquiorra.
- **Hunter x Hunter:** Gon (including adult), Killua, Hisoka, Kurapika, Netero (the 心 shirt), Meruem.
- **My Hero Academia:** Deku, Bakugo, Todoroki, All Might, Endeavor, Shigaraki.
- **Chainsaw Man:** Denji, Power, Makima (white shirt, black tie, ringed eyes), Aki, Reze.
- **Others:** Eren (all titans), Saitama, Jinwoo.

## Small known differences (left as is, approved style)

- Saitama's "casual" form uses the same hero suit as "serious". This was the approved look, and changing it was not asked for.
- Vegeta's SSJ and SSJ2 differ only in the aura and lightning, which is canon.
