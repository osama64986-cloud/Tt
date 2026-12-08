const { css, title } = require("./common.cjs");
const P = Math.PI;
let rays = ""; for (let i = 0; i < 24; i++) rays += `<div style="position:absolute;left:200px;top:170px;width:0;height:0;border-left:26px solid transparent;border-right:26px solid transparent;border-bottom:360px solid rgba(255,${180 + (i % 2) * 50},60,${i % 2 ? 0.18 : 0.08});transform-origin:0 0;transform:rotate(${i * 15}deg) translateX(-26px)"></div>`;
module.exports = {
  W: 400, H: 400, css: css + `.ring{position:absolute;inset:6px;border-radius:50%;border:6px solid #ffd23a;box-shadow:0 0 18px #ff8a00, inset 0 0 22px rgba(255,140,0,.6)} #gl{border-radius:50%;clip-path:circle(190px at 200px 200px)}`,
  bg: `<div style="position:absolute;inset:0;background:radial-gradient(circle at 50% 42%,#ff7a1a 0%,#a0216a 45%,#1a0730 80%)"></div>${rays}`,
  shadowFloor: false,
  actors: [
    { m: "sasuke_war_rinnegan", pose: "cool_idle", pos: [-17, 0, -8], ry: P + 0.5 },
    { m: "luffy_g5", pose: "cool_idle", pos: [17, 0, -8], ry: P - 0.5 },
    { m: "goku_ui", pose: "cool_idle", pos: [0, 0, 4], ry: P },
  ],
  light: { keyPos: [40, 80, 120], keyI: 2.6, amb: 1.2, rimPos: [-80, 50, -80], rim: 0xffa040, rimI: 3, rim2: 0xc070ff, rim2Pos: [80, 50, -80] },
  camera: { pos: [0, 30, 78], look: [0, 28.5, 0], fov: 34 },
  overlay: `<div class="vig" style="background:radial-gradient(circle at 50% 45%,rgba(0,0,0,0) 55%,rgba(0,0,0,.6) 100%)"></div>` + title(["AMC"], 200, 262, 112, { center: true, sw: 16 }) + `<div class="ring"></div>`,
};
