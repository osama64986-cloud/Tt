const { css, sky, title } = require("./common.cjs");
module.exports = {
  W: 1920, H: 1080, css,
  bg: sky("#1a0b3a", "#d2456a", "#ffb35c", "255,190,160", [50, 62, 520, "#ffd27a"]),
  floor: { base: "#5a4a3e", tone: "255,220,180", tiles: 20, ring: "rgba(255,200,120,.25)", size: 900 },
  actors: [
    { m: "goku_ui", pose: "pose_beam", pos: [-46, 0, 0], ry: -2.0 },
    { m: "frieza_black", pose: "finger_beam", pos: [46, 0, 0], ry: 2.0 },
  ],
  light: { keyPos: [-40, 120, 140], rimPos: [120, 70, -100], rim: 0xb070ff, rimI: 3, rim2: 0x80c0ff, rim2Pos: [-120, 60, -100] },
  camera: { pos: [0, 10, 160], look: [0, 26, 0], fov: 32 },
  fx(sc, f) {
    f.beam(sc, [-30, 20, 6], [0, 21, 6], 0x6fc8ff, 2.4);
    f.beam(sc, [30, 22, 6], [0, 21, 6], 0xd05cff, 1.6);
    f.ball(sc, [0, 21, 6], 0xffffff, 8); f.ball(sc, [0, 21, 6], 0xb0a0ff, 10);
    f.sparks(sc, [0, 21, 6], 0xdde8ff, 22, 80, 2.5);
    f.aura(sc, [-46, 0, 0], 0xcfe0ff, 40, 10, 60, 6);
    f.aura(sc, [46, 0, 0], 0x9a5cff, 38, 10, 50, 6);
  },
  overlay: `<div class="vig"></div>` + title(["ANIME MULTIVERSE CLASH"], 960, 40, 110, { center: true }) +
    `<div class="tag" style="left:0;right:0;text-align:center;top:180px;font-size:38px">GOKU ULTRA INSTINCT <span style="color:#ffd23a">VS</span> BLACK FRIEZA</div>
     <div class="badge" style="right:60px;bottom:60px;font-size:44px">v2.0</div>`,
};
