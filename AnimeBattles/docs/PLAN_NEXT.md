# Next work: rules agreed with the user (after 2.8.1)

Nothing in this file is built yet. It will be split between 3 agents.

## 1. Hit effects (designs approved)
- The approved designs are in the scratchpad `hitfx/` folder (punch_preview.png, kick_preview.png, sheets/, NOTES.md).
- **Punches**
  - Use style F at 60% opacity.
  - Variants P1–P5 rotate so repeated hits look different.
  - P-light is for weak hits and P-heavy for the charged heavy strike.
  - Size 0.7 block; it may go a little bigger in game if it reads too small.
- **Kicks:** the user liked the set but has not picked one (K1 / K2 / K3 / K4; K4 is the agent's pick).
- **Tint:** the outer spikes can take the character's energy colour.

## 2. 2D effects
- Every ability must have a 2D effect.
- Each effect must point the right way.
- Effects should flow smoothly (moving 2D effects are teleported once per tick today).

## 3. Clash of attacks
- Beam/ball/fist clashes already exist.
- Improve them: the stronger side usually wins, and a draw is possible when the two powers are close.

## 4. Combat AI
- Smarter fighters: they choose heavy vs light moves sensibly.

## 5. How much power a fighter shows, by opponent
- A weaker fighter facing a stronger one goes to its maximum quickly.
- A stronger fighter facing a weaker one ramps up gradually; sometimes it goes all out.
- Close-power fighters reveal their power step by step.

## 6. Dragon Ball balance
- **Against everyone outside Dragon Ball (except Rimuru):** Saiyans stop at Super Saiyan God (red hair). Nothing higher.
- **Against Dragon Ball characters, and against Rimuru:** they may use their full forms.
  - e.g. Goku vs Jiren uses Ultra Instinct; Vegeta vs Jiren uses Ultra Ego.
  - Rimuru: Goku may use Blue / Ultra Instinct, and Vegeta may use Blue Evolution.
- **Order inside Dragon Ball does not change:** Jiren is weaker than Goku and Vegeta; Beerus is stronger than both.
- **Vegeta:** add **Super Saiyan Blue Evolution**.
- **Jiren full power:**
  - a REAL red aura (the energy aura, not pixels painted on the skin)
  - his suit tears, showing the upper body
  - his pants stay intact
- **Open question for the user:** does the SSG cap apply to Gohan, Broly, Gogeta, Frieza and Goku Black too?
- Rimuru: leave as is for now.

## 7. Looks
- Beerus and Whis: closer to the anime style. They stay blocky, but get line and shading details.
- Yuta's spawn egg does not match our style; fix it.

## 8. Later (not now)
- Add Granola (the Cerealian, the last of his race; looks Saiyan-like but is not).
- Frieza's earlier forms (1st–3rd). They need the shared transform() effects changed.
- Vegeta Ultra Ego evolved.
- New creatures: Cell Juniors, Pain's Animal Path summons, Sukuna's Merged Beast Agito.
