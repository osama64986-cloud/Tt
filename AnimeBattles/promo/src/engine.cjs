// Promo renderer: node engine.cjs <spec.cjs> <out.png>
// Spec: { W, H, actors:[{m:"goku_ui"|{geo,tex}, pose, t, pos, ry, rx, s, glow, hide:[bones], show:[bones]}], camera:{pos,look,fov},
//         bg: css-html behind, overlay: html above, fx: function(ctx) source run in page, light:{key,rim,amb,keyPos,rimPos}, floor }
const fs = require("fs");
const path = require("path");
const { chromium } = require("playwright");
const RP = process.env.RP || path.join(__dirname, "../../RP");
const spec = require(path.resolve(process.argv[2]));
const OUT = path.resolve(process.argv[3]);
const b64 = (p) => "data:image/png;base64," + fs.readFileSync(p).toString("base64");
const ent = {};
for (const f of fs.readdirSync(path.join(RP, "entity"))) {
  const d = JSON.parse(fs.readFileSync(path.join(RP, "entity", f)))["minecraft:client_entity"].description;
  ent[f.replace(".entity.json", "")] = d;
}
function loadModel(id) {
  // id: "<ch>_<form>" for fighters, "creature_x" for creatures
  let geoFile = path.join(RP, "models/entity", id + ".geo.json"), tex;
  if (id.startsWith("creature_")) tex = path.join(RP, "textures/entity/creature", id.slice(9) + ".png");
  else {
    const chars = Object.keys(ent).filter((c) => id.startsWith(c + "_")).sort((a, b) => b.length - a.length);
    const ch = chars[0]; tex = path.join(RP, "textures/entity", ch, id.slice(ch.length + 1) + ".png");
  }
  return { geo: JSON.parse(fs.readFileSync(geoFile))["minecraft:geometry"][0], tex: b64(tex) };
}
const anims = JSON.parse(fs.readFileSync(path.join(RP, "animations/ab.animation.json"))).animations;
// --- molang-ish evaluation
const D2R = Math.PI / 180;
const MATH = { sin: (d) => Math.sin(d * D2R), cos: (d) => Math.cos(d * D2R), clamp: (x, a, b) => Math.min(Math.max(x, a), b), min: Math.min, max: Math.max, abs: Math.abs,
  lerp: (a, b, t) => a + (b - a) * t, pi: Math.PI, sqrt: Math.sqrt, floor: Math.floor, mod: (a, b) => a % b, pow: Math.pow, random: () => 0.5, exp: Math.exp };
function ev(x, LT) {
  if (typeof x === "number") return x;
  let s = String(x).replace(/query\.property\('[^']*'\)/g, "0").replace(/(query|q)\.life_time/g, String(LT)).replace(/(query|q)\.anim_time/g, String(LT))
    .replace(/(query|q)\.\w+(\([^)]*\))?/g, "0").replace(/(variable|v)\.\w+/g, "1").replace(/math\.(\w+)/g, "M.$1");
  try { return Number(new Function("M", "return (" + s + ");")(MATH)) || 0; } catch (e) { return 0; }
}
function chan(c, t, LT) {
  if (c == null) return null;
  if (Array.isArray(c) || typeof c !== "object") { const a = Array.isArray(c) ? c : [c, c, c]; return a.map((v) => ev(v, LT)); }
  const keys = Object.keys(c).map(Number).sort((a, b) => a - b);
  const val = (k) => { let v = c[Object.keys(c).find((kk) => Number(kk) === k)]; if (v && !Array.isArray(v)) v = v.post || v.pre || v; return (Array.isArray(v) ? v : [v, v, v]).map((x) => ev(x, LT)); };
  if (t == null || t >= keys[keys.length - 1]) return val(keys[keys.length - 1]);
  if (t <= keys[0]) return val(keys[0]);
  for (let i = 0; i < keys.length - 1; i++) if (t >= keys[i] && t <= keys[i + 1]) { const a = val(keys[i]), b = val(keys[i + 1]), f = (t - keys[i]) / (keys[i + 1] - keys[i]); return a.map((v, j) => v + (b[j] - v) * f); }
}
function pose(names, t, LT, extra) {
  const out = {};
  for (const name of [].concat(names || [])) {
    const a = anims["animation.ab." + name]; if (!a) { console.log("no anim", name); continue; }
    for (const [b, v] of Object.entries(a.bones || {})) {
      const o = out[b] || (out[b] = { r: [0, 0, 0], p: [0, 0, 0], s: null });
      const r = chan(v.rotation, t, LT), p = chan(v.position, t, LT), s = chan(v.scale, t, LT);
      if (r) o.r = o.r.map((x, i) => x + r[i]); if (p) o.p = o.p.map((x, i) => x + p[i]); if (s) o.s = s;
    }
  }
  for (const [b, r] of Object.entries(extra || {})) { const o = out[b] || (out[b] = { r: [0, 0, 0], p: [0, 0, 0], s: null }); o.r = o.r.map((x, i) => x + (r[i] || 0)); if (r.length > 3) o.p = o.p.map((x, i) => x + (r[3 + i] || 0)); }
  return out;
}
const actors = spec.actors.map((a) => ({ ...a, model: loadModel(a.m), poseData: pose(a.pose, a.t, a.lt ?? 0.37, a.rot) }));
const three = fs.readFileSync(path.join(__dirname, "node_modules/three/build/three.module.js"), "utf8");
const orb = b64(path.join(RP, "textures/particle/ab_orb.png"));
const W = spec.W, H = spec.H;
const html = `<!doctype html><html><head><meta charset="utf-8">
<link rel="preconnect" href="https://fonts.googleapis.com"><link href="https://fonts.googleapis.com/css2?family=Anton&family=Bangers&family=Cairo:wght@700;900&family=Russo+One&display=block" rel="stylesheet">
<style>html,body{margin:0;width:${W}px;height:${H}px;overflow:hidden;background:#000}
#bg,#ov,#gl{position:absolute;inset:0;width:${W}px;height:${H}px;overflow:hidden}
canvas{position:absolute;left:0;top:0}
${spec.css || ""}</style></head><body>
<div id="bg">${spec.bg || ""}</div><div id="gl"></div><div id="ov">${spec.overlay || ""}</div>
<script type="module">
${three.replace(/export \{[\s\S]*?\};\s*$/m, "")}
const actors = ${JSON.stringify(actors)}, W = ${W}, H = ${H}, ORB = "${orb}";
const renderer = new WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true });
renderer.setPixelRatio(1); renderer.setSize(W, H); renderer.setClearColor(0x000000, 0);
renderer.shadowMap.enabled = true; renderer.shadowMap.type = PCFSoftShadowMap; renderer.outputColorSpace = SRGBColorSpace;
renderer.toneMapping = ACESFilmicToneMapping; renderer.toneMappingExposure = ${spec.exposure || 1.15};
document.getElementById("gl").appendChild(renderer.domElement);
const TL = new TextureLoader(); const ld = (s) => new Promise((r) => TL.load(s, r));
const order = ["px", "nx", "py", "ny", "pz", "nz"];
const PF_KEY = { px: "east", nx: "west", py: "up", ny: "down", pz: "south", nz: "north" };
const cubeRects = (c) => { if (Array.isArray(c.uv)) return boxRects(c.uv[0], c.uv[1], c.size); const r = {};
  for (const [k, f] of Object.entries(PF_KEY)) { const fd = c.uv[f]; if (!fd) { r[k] = null; continue; }
    let [x, y] = fd.uv, [w, h] = fd.uv_size; if (w < 0) { x += w; w = -w; } if (h < 0) { y += h; h = -h; } r[k] = [x, y, w, h]; }
  return r; };
const boxRects = (u, v, s) => { const [w, h, d] = s.map(Math.floor); return { px: [u, v + d, d, h], nx: [u + d + w, v + d, d, h], py: [u + d, v, w, d], ny: [u + d + w, v, w, d], pz: [u + 2 * d + w, v + d, w, h], nz: [u + d, v + d, w, h] }; };
const D = Math.PI / 180;
async function build(a) {
  const m = a.model;
  const tex = await ld(m.tex); tex.magFilter = NearestFilter; tex.minFilter = NearestFilter; tex.colorSpace = SRGBColorSpace;
  const T = m.geo.description.texture_width, TH = m.geo.description.texture_height || T;
  const tint = a.tint ? new Color(a.tint) : new Color(1, 1, 1);
  const mat = new MeshStandardMaterial({ map: tex, alphaTest: 0.5, side: DoubleSide, roughness: 0.85, metalness: 0, color: tint });
  if (a.emissive) { mat.emissive = new Color(a.emissive); mat.emissiveMap = tex; mat.emissiveIntensity = a.emissiveI ?? 0.5; }
  const shroud = new MeshBasicMaterial({ map: tex, transparent: true, opacity: a.shroudOp ?? 0.55, side: DoubleSide, depthWrite: false, blending: AdditiveBlending });
  const glow = new MeshStandardMaterial({ map: tex, transparent: true, opacity: a.glowOp ?? 0.82, side: DoubleSide, emissive: new Color(1, 1, 1), emissiveMap: tex, emissiveIntensity: a.glowI ?? 0.9, depthWrite: true, alphaTest: 0.05 });
  const groups = {}, root = new Group();
  const hide = new Set([...(a.hide || []), ...(a.construct ? [] : ["sus*", "kur*", "toad*"])]);
  for (const b of m.geo.bones) {
    const g = new Group(); const pv = [-(b.pivot?.[0] || 0), b.pivot?.[1] || 0, b.pivot?.[2] || 0];
    g.userData.pv = pv; groups[b.name] = g; g.rotation.order = "ZYX";
    const br = b.rotation || [0, 0, 0]; const pr = a.poseData[b.name] || { r: [0, 0, 0], p: [0, 0, 0] };
    const r = [br[0] + pr.r[0], br[1] + pr.r[1], br[2] + pr.r[2]];
    g.rotation.set(-r[0] * D, -r[1] * D, r[2] * D); if (pr.s) g.scale.set(...pr.s);
    g.userData.ap = [-(pr.p[0]), pr.p[1], pr.p[2]];
  }
  for (const b of m.geo.bones) {
    const g = groups[b.name], par = b.parent && groups[b.parent] ? groups[b.parent] : root;
    const ppv = b.parent && groups[b.parent] ? groups[b.parent].userData.pv : [0, 0, 0];
    g.position.set(g.userData.pv[0] - ppv[0] + g.userData.ap[0], g.userData.pv[1] - ppv[1] + g.userData.ap[1], g.userData.pv[2] - ppv[2] + g.userData.ap[2]);
    par.add(g);
    if (hide.has(b.name) || [...hide].some((h) => h.endsWith("*") && b.name.startsWith(h.slice(0, -1)))) { g.userData.hidden = true; }
    const hidden = (() => { let x = b; while (x) { if (groups[x.name].userData.hidden) return true; x = x.parent ? m.geo.bones.find((y) => y.name === x.parent) : null; } return false; })();
    if (hidden) continue;
    const isShroud = b.name.startsWith("shroud"), isGlow = (a.glowBones || []).some((p) => b.name.startsWith(p));
    for (const c of b.cubes || []) {
      const inf = c.inflate || 0;
      const geo = new BoxGeometry(c.size[0] + 2 * inf, c.size[1] + 2 * inf, c.size[2] + 2 * inf);
      const uv = geo.attributes.uv, rr = cubeRects(c);
      const idx = [];
      order.forEach((f, fi) => { const q = rr[f]; if (!q) { [0,1,2,3].forEach((k) => uv.setXY(fi * 4 + k, 0, 0)); return; } const [x, y, w, h] = q; const u0 = x / T, u1 = (x + w) / T, vt = 1 - y / TH, vb = 1 - (y + h) / TH;
        [[u0, vt], [u1, vt], [u0, vb], [u1, vb]].forEach((qq, k) => uv.setXY(fi * 4 + k, qq[0], qq[1])); });
      const mesh = new Mesh(geo, isShroud ? shroud : isGlow ? glow : mat);
      mesh.castShadow = !isShroud; mesh.receiveShadow = !isShroud && !isGlow;
      const from = [-(c.origin[0] + c.size[0]), c.origin[1], c.origin[2]];
      const ctr = [from[0] + c.size[0] / 2, from[1] + c.size[1] / 2, from[2] + c.size[2] / 2];
      const pv = g.userData.pv;
      if (c.rotation) {
        const cp = [-(c.pivot?.[0] || 0), c.pivot?.[1] || 0, c.pivot?.[2] || 0];
        const pg = new Group(); pg.position.set(cp[0] - pv[0], cp[1] - pv[1], cp[2] - pv[2]); pg.rotation.order = "ZYX";
        pg.rotation.set(-c.rotation[0] * D, -c.rotation[1] * D, c.rotation[2] * D);
        mesh.position.set(ctr[0] - cp[0], ctr[1] - cp[1], ctr[2] - cp[2]); pg.add(mesh); g.add(pg);
      } else { mesh.position.set(ctr[0] - pv[0], ctr[1] - pv[1], ctr[2] - pv[2]); g.add(mesh); }
    }
  }
  const outer = new Group(); outer.add(root); outer.rotation.order = "YXZ";
  outer.position.set(...(a.pos || [0, 0, 0])); outer.rotation.y = a.ry || 0; outer.rotation.x = a.rx || 0; outer.rotation.z = a.rz || 0; outer.scale.setScalar(a.s || 1);
  return outer;
}
// ---- fx helpers
const canvasTex = (draw, w = 128, h = 128) => { const c = document.createElement("canvas"); c.width = w; c.height = h; draw(c.getContext("2d"), w, h); const t = new CanvasTexture(c); t.colorSpace = SRGBColorSpace; return t; };
const softTex = canvasTex((g, w, h) => { const r = g.createRadialGradient(64, 64, 0, 64, 64, 64); r.addColorStop(0, "rgba(255,255,255,1)"); r.addColorStop(0.25, "rgba(255,255,255,.6)"); r.addColorStop(1, "rgba(255,255,255,0)"); g.fillStyle = r; g.fillRect(0, 0, w, h); });
const rnd = (() => { let s = 11; return () => (s = (s * 16807) % 2147483647) / 2147483647; })();
function glowAt(sc, p, color, size, op = 0.9, stretch = 1, rot = 0) { const m = new SpriteMaterial({ map: softTex, color: new Color(color), blending: AdditiveBlending, depthWrite: false, transparent: true, opacity: op, rotation: rot });
  const s = new Sprite(m); s.position.set(...p); s.scale.set(size, size * stretch, 1); sc.add(s); return s; }
function beam(sc, from, to, color, r, core = 0xffffff) {
  const a = new Vector3(...from), b = new Vector3(...to), len = a.distanceTo(b), mid = a.clone().add(b).multiplyScalar(0.5);
  const mk = (rad, col, op) => { const g = new CylinderGeometry(rad, rad, len, 24, 1, true); const m = new MeshBasicMaterial({ color: new Color(col), transparent: true, opacity: op, blending: AdditiveBlending, depthWrite: false, side: DoubleSide });
    const me = new Mesh(g, m); me.position.copy(mid); me.quaternion.setFromUnitVectors(new Vector3(0, 1, 0), b.clone().sub(a).normalize()); sc.add(me); };
  mk(r * 0.35, core, 1); mk(r * 0.7, color, 0.7); mk(r * 1.2, color, 0.3); mk(r * 2, color, 0.12);
  for (let k = 0; k <= 1; k += 0.04) glowAt(sc, a.clone().lerp(b, k).toArray(), color, r * 4.5, 0.25);
  glowAt(sc, from, core, r * 6, 1); glowAt(sc, from, color, r * 10, 0.8);
}
function ball(sc, p, color, r) { glowAt(sc, p, 0xffffff, r * 1.4, 1); glowAt(sc, p, color, r * 3, 0.95); glowAt(sc, p, color, r * 6, 0.5); }
function aura(sc, c, color, h, rad, n = 70, size = 7) { for (let i = 0; i < n; i++) { const a = rnd() * 6.283, rr = rad * (0.6 + rnd() * 0.6); glowAt(sc, [c[0] + Math.cos(a) * rr, c[1] + rnd() * h, c[2] + Math.sin(a) * rr], color, size * (0.6 + rnd()), 0.35, 2.8); } }
function sparks(sc, c, color, r, n = 60, size = 2) { for (let i = 0; i < n; i++) { const u = rnd() * 2 - 1, t = rnd() * 6.283, q = Math.sqrt(1 - u * u), k = r * Math.cbrt(rnd()); glowAt(sc, [c[0] + q * Math.cos(t) * k, c[1] + u * k, c[2] + q * Math.sin(t) * k], color, size * (0.5 + rnd()), 0.9); } }
function bolt(sc, from, to, color, segs = 10, jit = 4, w = 0.6) { const pts = []; for (let i = 0; i <= segs; i++) { const k = i / segs; const p = from.map((v, j) => v + (to[j] - v) * k + (i && i < segs ? (rnd() - 0.5) * jit * 2 : 0)); pts.push(new Vector3(...p)); }
  for (let i = 0; i < segs; i++) { const a = pts[i], b = pts[i + 1], len = a.distanceTo(b); const g = new CylinderGeometry(w, w, len, 6); const me = new Mesh(g, new MeshBasicMaterial({ color: new Color(color), blending: AdditiveBlending, transparent: true, depthWrite: false }));
    me.position.copy(a.clone().add(b).multiplyScalar(0.5)); me.quaternion.setFromUnitVectors(new Vector3(0, 1, 0), b.clone().sub(a).normalize()); sc.add(me); glowAt(sc, me.position.toArray(), color, w * 10, 0.35); } }
const FXCTX = { glowAt, beam, ball, aura, sparks, bolt, rnd, Vector3, Color };
(async () => {
  await document.fonts.ready;
  const sc = new Scene();
  const L = ${JSON.stringify(spec.light || {})};
  sc.add(new HemisphereLight(L.sky ?? 0xbfd4ff, L.ground ?? 0x40302a, L.amb ?? 1.1));
  const key = new DirectionalLight(L.key ?? 0xfff1dd, L.keyI ?? 2.6); key.position.set(...(L.keyPos || [60, 120, 90])); key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048); const sb = L.shadowBox || 160; Object.assign(key.shadow.camera, { left: -sb, right: sb, top: sb, bottom: -sb, near: 1, far: 800 }); key.shadow.radius = 6; key.shadow.bias = -0.0008;
  key.target.position.set(...(L.target || [0, 0, 0])); sc.add(key); sc.add(key.target);
  const rim = new DirectionalLight(L.rim ?? 0x88aaff, L.rimI ?? 2.2); rim.position.set(...(L.rimPos || [-80, 60, -120])); sc.add(rim);
  if (L.rim2) { const r2 = new DirectionalLight(L.rim2, L.rim2I ?? 1.6); r2.position.set(...(L.rim2Pos || [80, 50, -120])); sc.add(r2); }
  for (const pl of L.points || []) { const p = new PointLight(pl.c, pl.i, pl.d || 0, pl.decay ?? 1.2); p.position.set(...pl.p); sc.add(p); }
  const F = ${JSON.stringify(spec.floor || null)};
  if (F) {
    const ft = canvasTex((g, w, h) => { g.fillStyle = F.base || "#3a3440"; g.fillRect(0, 0, w, h); const n = F.tiles || 16, s = w / n;
      for (let i = 0; i < n; i++) for (let j = 0; j < n; j++) { const v = Math.floor(rnd() * 30); g.fillStyle = "rgba(" + (F.tone || "255,255,255") + "," + (0.02 + v / 600) + ")"; g.fillRect(i * s + 1, j * s + 1, s - 2, s - 2); }
      g.strokeStyle = F.line || "rgba(0,0,0,.35)"; g.lineWidth = 2; for (let i = 0; i <= n; i++) { g.beginPath(); g.moveTo(i * s, 0); g.lineTo(i * s, h); g.stroke(); g.beginPath(); g.moveTo(0, i * s); g.lineTo(w, i * s); g.stroke(); }
      if (F.ring) { g.strokeStyle = F.ring; g.lineWidth = 6; g.beginPath(); g.arc(w / 2, h / 2, w * 0.3, 0, 6.283); g.stroke(); g.beginPath(); g.arc(w / 2, h / 2, w * 0.18, 0, 6.283); g.stroke(); } }, 1024, 1024);
    ft.magFilter = NearestFilter;
    const fm = new MeshStandardMaterial({ map: ft, roughness: 0.9, transparent: true, alphaMap: canvasTex((g, w, h) => { const r = g.createRadialGradient(w / 2, h / 2, w * 0.2, w / 2, h / 2, w / 2); r.addColorStop(0, "#fff"); r.addColorStop(1, "#000"); g.fillStyle = r; g.fillRect(0, 0, w, h); }) });
    const fl = new Mesh(new PlaneGeometry(F.size || 700, F.size || 700), fm); fl.rotation.x = -Math.PI / 2; fl.position.y = F.y || 0; fl.receiveShadow = true; sc.add(fl);
  } else if (${spec.shadowFloor !== false}) { const fl = new Mesh(new PlaneGeometry(900, 900), new ShadowMaterial({ opacity: 0.45 })); fl.rotation.x = -Math.PI / 2; fl.receiveShadow = true; sc.add(fl); }
  for (const a of actors) sc.add(await build(a));
  ${spec.fx ? "({" + (spec.fx.toString().startsWith("fx") ? spec.fx.toString() : "fx: " + spec.fx.toString()) + "}).fx(sc, FXCTX);" : ""}
  const CELLS = ${JSON.stringify(spec.cells || null)};
  if (CELLS) {
    renderer.setScissorTest(true); renderer.autoClear = false; renderer.clear();
    const all = sc.children.filter((o) => o.type === "Group");
    all.forEach((o) => sc.remove(o));
    for (let i = 0; i < CELLS.length; i++) { const c = CELLS[i]; const o = all[i]; sc.add(o);
      const cam = new PerspectiveCamera(c.fov || 30, c.w / c.h, 1, 2000); cam.position.set(...c.pos); cam.lookAt(...c.look);
      const y = H - c.y - c.h; renderer.setViewport(c.x, y, c.w, c.h); renderer.setScissor(c.x, y, c.w, c.h); renderer.render(sc, cam); sc.remove(o); }
    document.title = "done"; return;
  }
  const C = ${JSON.stringify(spec.camera)};
  const cam = new PerspectiveCamera(C.fov || 35, W / H, 1, 5000); cam.position.set(...C.pos); cam.lookAt(...C.look);
  if (C.shift) cam.setViewOffset(W, H, C.shift[0], C.shift[1], W, H);
  renderer.render(sc, cam);
  document.title = "done";
})().catch((e) => { document.title = "err " + e.message; });
</script></body></html>`;
const file = OUT.replace(/\.png$/, ".html");
fs.writeFileSync(file, html);
(async () => {
  const browser = await chromium.launch({ args: ["--use-gl=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"] });
  const page = await browser.newPage({ viewport: { width: W, height: H }, deviceScaleFactor: 1 });
  page.on("pageerror", (e) => console.log("pageerror:", e.message));
  page.on("console", (m) => { if (m.type() === "error") console.log("console:", m.text()); });
  await page.goto("file://" + file);
  await page.waitForFunction(() => document.title === "done" || document.title.startsWith("err"), null, { timeout: 100000 });
  console.log(await page.title());
  await page.waitForTimeout(300);
  await page.screenshot({ path: OUT });
  await browser.close();
  console.log("saved", OUT);
})();
