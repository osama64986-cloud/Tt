// Lists every fighter with its forms' powers and full potential (sorted), and prints PAIRS strings for sim2.mjs:
// neighbours in potential (near-equals) and far pairs (mismatches).
console.warn = () => {};
const { FIGHTERS } = await import("./main.mjs");
const rows = Object.entries(FIGHTERS).map(([id, d]) => {
  const top = Math.max(...d.forms.map((f) => f.power)) * (d.ego ? 1 + (d.egoMax ?? 0.1) : 1);
  return { id: id.slice(3), top, forms: d.forms.map((f) => `${f.label}:${f.power}`).join(" | "), thr: (d.thresholds ?? []).length, nf: d.forms.length, abil: d.abilities?.length ?? 0 };
}).sort((a, b) => a.top - b.top);
for (const r of rows) console.log(`${r.id.padEnd(14)} ${String(Math.round(r.top)).padStart(5)}  thr=${r.thr}/${r.nf - 1} ab=${r.abil}  ${r.forms}`);
const near = rows.slice(1).map((r, i) => `${rows[i].id}:${r.id}`);
const far = rows.slice(0, Math.floor(rows.length / 2)).map((r, i) => `${r.id}:${rows[rows.length - 1 - i].id}`);
console.log("NEAR=" + near.join(","));
console.log("FAR=" + far.join(","));
