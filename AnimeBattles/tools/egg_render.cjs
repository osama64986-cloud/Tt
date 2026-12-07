// Spawn-egg portraits: each fighter's real model, head + shoulders, 3/4 view, transparent background.
// node egg_render.cjs <RP> <outdir> '<json [[ch, form], ...]>'
const fs = require("fs"), path = require("path"); const { chromium } = require("playwright");
const RP = process.argv[2], OUTD = process.argv[3], LIST = JSON.parse(process.argv[4]);
const S = 256;
const b64 = (f) => "data:image/png;base64," + fs.readFileSync(f).toString("base64");
const MODELS = {};
for (const [ch, form] of LIST) MODELS[ch + ":" + form] = { geo: JSON.parse(fs.readFileSync(`${RP}/models/entity/${ch}_${form}.geo.json`))["minecraft:geometry"][0], tex: b64(`${RP}/textures/entity/${ch}/${form}.png`) };
const three = fs.readFileSync(path.join(__dirname, "node_modules/three/build/three.module.js"), "utf8");
const html = `<!doctype html><html><body style="margin:0;background:transparent"><script type="module">
${three.replace(/export \{[\s\S]*?\};\s*$/m, "")}
const MODELS = ${JSON.stringify(MODELS)}, LIST = ${JSON.stringify(LIST)}, S = ${S};
const r = new WebGLRenderer({ antialias: true, alpha: true, preserveDrawingBuffer: true }); r.setSize(S, S); r.setClearColor(0x000000, 0); r.outputColorSpace = SRGBColorSpace;
document.body.appendChild(r.domElement);
const L = new TextureLoader(); const ld = (s) => new Promise((res) => L.load(s, res));
const order = ["px", "nx", "py", "ny", "pz", "nz"];
const boxRects = (u, v, s) => { const [w, h, d] = s; return { px: [u, v + d, d, h], nx: [u + d + w, v + d, d, h], py: [u + d, v, w, d], ny: [u + d + w, v, w, d], pz: [u + 2 * d + w, v + d, w, h], nz: [u + d, v + d, w, h] }; };
const D = Math.PI / 180;
async function build(key, poseRot) {
  const m = MODELS[key];
  const tx = await ld(m.tex); tx.magFilter = NearestFilter; tx.minFilter = NearestFilter; tx.colorSpace = SRGBColorSpace;
  const T = m.geo.description.texture_width, TH = m.geo.description.texture_height || T;
  const mat = new MeshLambertMaterial({ map: tx, alphaTest: 0.5, side: DoubleSide });
  const groups = {}, root = new Group();
  for (const b of m.geo.bones) { const g = new Group(); g.userData.bone = b.name; g.userData.pv = [-(b.pivot?.[0] ?? 0), b.pivot?.[1] ?? 0, b.pivot?.[2] ?? 0]; groups[b.name] = g; }
  for (const b of m.geo.bones) {
    const g = groups[b.name], par = b.parent && groups[b.parent] ? groups[b.parent] : root;
    const ppv = b.parent && groups[b.parent] ? groups[b.parent].userData.pv : [0, 0, 0];
    const pr = poseRot[b.name] || {};
    const off = pr.p ? [-pr.p[0], pr.p[1], pr.p[2]] : [0, 0, 0];
    g.position.set(g.userData.pv[0] - ppv[0] + off[0], g.userData.pv[1] - ppv[1] + off[1], g.userData.pv[2] - ppv[2] + off[2]);
    g.rotation.order = "ZYX";
    const br = b.rotation || [0, 0, 0], ar = pr.r || [0, 0, 0];
    g.rotation.set(-(br[0] + ar[0]) * D, -(br[1] + ar[1]) * D, (br[2] + ar[2]) * D);
    if (pr.s) g.scale.set(pr.s[0] || 1e-3, pr.s[1] || 1e-3, pr.s[2] || 1e-3);
    par.add(g);
    for (const c of b.cubes || []) {
      const inf = c.inflate || 0;
      const geo = new BoxGeometry(Math.max(c.size[0] + 2 * inf, 0.01), Math.max(c.size[1] + 2 * inf, 0.01), Math.max(c.size[2] + 2 * inf, 0.01));
      const uv = geo.attributes.uv;
      if (Array.isArray(c.uv)) { const rr = boxRects(c.uv[0], c.uv[1], c.size.map(Math.floor));
        order.forEach((f, fi) => { const [x, y, w, h] = rr[f]; const u0 = x / T, u1 = (x + w) / T, vt = 1 - y / TH, vb = 1 - (y + h) / TH; [[u0, vt], [u1, vt], [u0, vb], [u1, vb]].forEach((q, k) => uv.setXY(fi * 4 + k, q[0], q[1])); });
      } else if (c.uv) { const map = { px: "east", nx: "west", py: "up", ny: "down", pz: "south", nz: "north" };
        order.forEach((f, fi) => { const fu = c.uv[map[f]]; if (!fu) { [[0, 0], [0, 0], [0, 0], [0, 0]].forEach((q, k) => uv.setXY(fi * 4 + k, 0, 0)); return; }
          let [x, y] = fu.uv, [w, h] = fu.uv_size; if (w < 0) { x += w; w = -w; } if (h < 0) { y += h; h = -h; } let u0 = x / T, u1 = (x + w) / T, vt = 1 - y / TH, vb = 1 - (y + h) / TH;
          if (f === "py" || f === "ny") { [[u0, vt], [u1, vt], [u0, vb], [u1, vb]].forEach((q, k) => uv.setXY(fi * 4 + k, q[0], q[1])); }
          else [[u0, vt], [u1, vt], [u0, vb], [u1, vb]].forEach((q, k) => uv.setXY(fi * 4 + k, q[0], q[1])); });
      }
      const mesh = new Mesh(geo, mat); mesh.userData.headCube = b.name === "head";
      const from = [-(c.origin[0] + c.size[0]), c.origin[1], c.origin[2]];
      const ctr = [from[0] + c.size[0] / 2, from[1] + c.size[1] / 2, from[2] + c.size[2] / 2];
      const pv = g.userData.pv;
      if (c.rotation) { const cp = [-(c.pivot?.[0] ?? 0), c.pivot?.[1] ?? 0, c.pivot?.[2] ?? 0];
        const pg = new Group(); pg.position.set(cp[0] - pv[0], cp[1] - pv[1], cp[2] - pv[2]); pg.rotation.order = "ZYX"; pg.rotation.set(-c.rotation[0] * D, -c.rotation[1] * D, c.rotation[2] * D);
        mesh.position.set(ctr[0] - cp[0], ctr[1] - cp[1], ctr[2] - cp[2]); pg.add(mesh); g.add(pg);
      } else { mesh.position.set(ctr[0] - pv[0], ctr[1] - pv[1], ctr[2] - pv[2]); g.add(mesh); }
    }
  }
  return root;
}

window.OUT = {};
(async () => {
  for (const [ch, form] of LIST) {
    const scene = new Scene();
    scene.add(new AmbientLight(0xffffff, 1.9)); const d = new DirectionalLight(0xffffff, 1.5); d.position.set(-20, 30, -40); scene.add(d);
    const pose = { head: { r: [-4, 18, 0] }, body: { r: [0, 8, 0] }, rightArm: { r: [0, 0, 4] }, leftArm: { r: [0, 0, -4] } };
    const root = await build(ch + ":" + form, pose); scene.add(root); root.rotation.y = -0.45;
    root.updateMatrixWorld(true);
    // frame the head (with hair, horns, hats) and the top of the shoulders
    let head = null; root.traverse((o) => { if (!head && o.isGroup && o !== root) { /* first bone group named head */ } });
    const groups = []; root.traverse((o) => { if (o.isGroup) groups.push(o); });
    const all = new Box3().setFromObject(root);
    const hb = new Box3(); let got = false;
    root.traverse((o) => { if (o.isMesh && o.userData.headCube) { const bb = new Box3().setFromObject(o); const sz = new Vector3(); bb.getSize(sz); if (Math.max(sz.x, sz.y, sz.z) < 14) { got ? hb.union(bb) : hb.copy(bb); got = true; } } });
    const box = got ? hb : all;
    const size = new Vector3(), c = new Vector3(); box.getSize(size); box.getCenter(c);
    const hh = Math.min(Math.max(size.y, size.x * 0.8, 8), 10);
    const h = hh * 2.7; c.y -= hh * 0.3;
    const cam = new PerspectiveCamera(30, 1, 0.1, 2000);
    const dist = (h * 1.0) / (2 * Math.tan(15 * Math.PI / 180));
    cam.position.set(c.x, c.y + h * 0.1, c.z - dist); cam.lookAt(c);
    r.clear(); r.render(scene, cam);
    window.OUT[ch] = r.domElement.toDataURL("image/png");
  }
  document.title = "done";
})();
</script></body></html>`;
const f = path.join(__dirname, "egg_render.html"); fs.writeFileSync(f, html);
(async () => {
  const b = await chromium.launch({ args: ["--use-gl=swiftshader", "--enable-unsafe-swiftshader"] }); const p = await b.newPage({ viewport: { width: S, height: S } });
  p.on("pageerror", (e) => console.log("pageerror:", e.message));
  await p.goto("file://" + f); await p.waitForFunction(() => document.title === "done", null, { timeout: 600000 });
  const out = await p.evaluate(() => window.OUT); fs.mkdirSync(OUTD, { recursive: true });
  for (const [k, v] of Object.entries(out)) fs.writeFileSync(path.join(OUTD, k + ".png"), Buffer.from(v.split(",")[1], "base64"));
  await b.close(); console.log("rendered", Object.keys(out).length);
})();
