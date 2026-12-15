# Osama: Black Thunder (story mod)

A standalone Minecraft Bedrock story mod, kept apart from Anime Multiverse Clash: this branch shares no history,
files or characters with it.

Nothing here is in a pack yet: these are design sketches to review.

- `docs/OSAMA_STORY_PLAN.md`: the story and production plan; `docs/story_state_example.json`: save-state example.
- `docs/NPC_DESIGNS.md`, `docs/MONSTER_DESIGNS.md`: the cast and the monsters (looks + abilities); pictures in `docs/previews/`.
- `design/`: the model code. `osama.py` (Osama), `npc_story.py` (Kasir, Ghurab, Hadi, the Shade twins, the Static Husks),
  `monsters.py` (Shardfang, Storm Ray, the Knell, Riverback, Warden-Engine).
- `tools/models.py`, `tools/sculpt.py`: the drawing engine (generic only). `tools/preview_sheet.py` renders a sheet:

```
pip install pillow
(cd tools/preview && npm install)      # three.js; Playwright + Chromium must be available
python3 tools/preview_sheet.py design/monsters.py out.png shardfang,knell
CAMY=17 FAR=1.6 python3 tools/preview_sheet.py design/monsters.py out.png riverback   # camera height / distance
```
