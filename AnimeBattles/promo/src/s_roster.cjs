const fs = require("fs"), path = require("path");
const { css, title } = require("./common.cjs");
const RP = process.env.RP || path.join(__dirname, "../../RP");
const P = Math.PI;
const NAME = { ace: "Ace", aizen: "Aizen", akaza: "Akaza", aki: "Aki", allmight: "All Might", bakugo: "Bakugo", beerus: "Beerus", broly: "Broly", byakuya: "Byakuya", cell: "Cell", deku: "Deku", denji: "Denji",
  endeavor: "Endeavor", frieza: "Frieza", giyu: "Giyu", gohan: "Gohan", gojo: "Gojo", goku: "Goku", gon: "Gon", gyomei: "Gyomei", hisoka: "Hisoka", ichigo: "Ichigo", itachi: "Itachi", kaido: "Kaido",
  kakashi: "Kakashi", kenpachi: "Kenpachi", killua: "Killua", kurapika: "Kurapika", luffy: "Luffy", madara: "Madara", mahito: "Mahito", mahoraga_general: "Mahoraga", makima: "Makima", megumi: "Megumi",
  meruem: "Meruem", minato: "Minato", mitsuri: "Mitsuri", muichiro: "Muichiro", muzan: "Muzan", naruto_adult: "Naruto (Adult)", naruto_kid: "Naruto (Kid)", naruto_teen: "Naruto (Teen)", naruto_war: "Naruto (War)",
  netero: "Netero", obanai: "Obanai", pain: "Pain", piccolo: "Piccolo", power: "Power", rengoku: "Rengoku", reze: "Reze", sanemi: "Sanemi", sasuke: "Sasuke", sasuke_adult: "Sasuke (Adult)", sasuke_kid: "Sasuke (Kid)",
  sasuke_war: "Sasuke (War)", shanks: "Shanks", shigaraki: "Shigaraki", shinobu: "Shinobu", sukuna: "Sukuna", tanjiro: "Tanjiro", tanjiro_demon: "Demon Tanjiro", tengen: "Tengen", todoroki: "Todoroki", toji: "Toji",
  ulquiorra: "Ulquiorra", vegeta: "Vegeta", whis: "Whis", yuji: "Yuji", yuji_final: "Yuji (Final)", zoro: "Zoro" };
const PICK = { sasuke_war: "sasuke_war_rinnegan", naruto_war: "naruto_war_sagekurama", itachi: "itachi_ms", madara: "madara_sixpaths", sasuke: "sasuke_cs2", sasuke_adult: "sasuke_adult_adult", frieza: "frieza_black", sukuna: "sukuna_heian", goku: "goku_ui", vegeta: "vegeta_ssb", gojo: "gojo_eyes", tanjiro: "tanjiro_hinokami" };
const order = ["goku", "vegeta", "gohan", "broly", "frieza", "cell", "piccolo", "beerus", "whis", "naruto_war", "naruto_teen", "naruto_kid", "naruto_adult", "sasuke_war", "sasuke", "sasuke_kid", "sasuke_adult", "itachi", "kakashi", "madara", "minato", "pain",
  "luffy", "zoro", "ace", "shanks", "kaido", "gojo", "sukuna", "yuji", "yuji_final", "megumi", "mahoraga_general", "toji", "mahito", "ichigo", "aizen", "byakuya", "kenpachi", "ulquiorra",
  "tanjiro", "tanjiro_demon", "rengoku", "giyu", "shinobu", "tengen", "mitsuri", "muichiro", "gyomei", "obanai", "sanemi", "akaza", "muzan", "deku", "bakugo", "allmight", "todoroki", "endeavor", "shigaraki",
  "gon", "killua", "kurapika", "hisoka", "meruem", "netero", "denji", "power", "makima", "aki", "reze"];
const ents = {};
for (const ch of order) { const d = JSON.parse(fs.readFileSync(path.join(RP, "entity", ch + ".entity.json")))["minecraft:client_entity"].description; ents[ch] = Object.values(d.geometry).map((g) => g.replace("geometry.ab.", "")); }
const COLS = 14, CW = 132, CH = 150, X0 = (1920 - COLS * CW) / 2, Y0 = 230;
const actors = [], cells = []; let labels = "";
order.forEach((ch, i) => {
  const m = PICK[ch] || ents[ch][ents[ch].length - 1];
  const g = JSON.parse(fs.readFileSync(path.join(RP, "models/entity", m + ".geo.json")))["minecraft:geometry"][0];
  let y1 = -1e9;
  for (const b of g.bones) if (["head", "body"].includes(b.name)) for (const c of b.cubes || []) y1 = Math.max(y1, c.origin[1] + c.size[1]);
  const top = y1, hh = top / 4.1, cy = top * 0.78;
  actors.push({ m, pose: "cool_idle", ry: P - 0.4 });
  const col = i % COLS, row = Math.floor(i / COLS), x = X0 + col * CW, y = Y0 + row * CH;
  const dist = top * 1.32;
  cells.push({ x: x + 4, y: y + 4, w: CW - 8, h: CH - 34, pos: [dist * 0.25, cy + hh * 0.2, dist], look: [0, cy, 0], fov: 30 });
  labels += `<div class="card" style="left:${x + 4}px;top:${y + 4}px;width:${CW - 8}px;height:${CH - 8}px"></div><div class="nm" style="left:${x + 4}px;top:${y + CH - 30}px;width:${CW - 8}px">${NAME[ch]}</div>`;
});
module.exports = {
  W: 1920, H: 1080, css: css + `.card{position:absolute;border-radius:12px;background:linear-gradient(180deg,#2c2350,#151026);border:2px solid rgba(255,190,90,.45);box-shadow:0 4px 12px rgba(0,0,0,.6),inset 0 0 18px rgba(140,90,255,.25)}
   .nm{position:absolute;text-align:center;font:700 15px 'Russo One',sans-serif;color:#fff;text-shadow:0 2px 0 #000;white-space:nowrap;overflow:hidden}`,
  bg: `<div style="position:absolute;inset:0;background:radial-gradient(ellipse at 50% 0%,#5a2a8a 0%,#1a0f30 55%,#08060f 100%)"></div>` + labels,
  shadowFloor: false, actors, cells,
  light: { keyPos: [60, 100, 160], keyI: 2.4, amb: 1.2, rimPos: [-100, 60, -100], rim: 0xa080ff, rimI: 2.5 },
  overlay: title(["70+ FIGHTERS"], 960, 30, 118, { center: true }) +
    `<div class="tag" style="left:0;right:0;text-align:center;top:152px;font-size:32px">EVERY FIGHTER HAS STEP-BY-STEP TRANSFORMATIONS &amp; SIGNATURE MOVES</div>
     <div class="tag" style="left:0;right:0;text-align:center;bottom:22px;font-size:30px;font-family:Anton,sans-serif;letter-spacing:2px">ANIME MULTIVERSE CLASH <span style="color:#ffd23a">v2.0</span></div>`,
};
