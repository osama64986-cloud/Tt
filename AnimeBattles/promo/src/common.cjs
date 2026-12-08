const css = `
.vig{position:absolute;inset:0;background:radial-gradient(ellipse at 50% 55%,rgba(0,0,0,0) 45%,rgba(0,0,0,.72) 100%);pointer-events:none}
.title{position:absolute;white-space:nowrap;font-family:'Anton','Impact',sans-serif;letter-spacing:2px;line-height:.92;text-transform:uppercase}
.title .l{position:relative;display:block}
.title .l::before{content:attr(data-t);position:absolute;left:0;top:0;white-space:nowrap;width:max-content;-webkit-text-stroke:var(--sw,14px) #12051f;z-index:0;filter:drop-shadow(0 0 18px rgba(255,140,40,.65)) drop-shadow(0 8px 0 #000)}
.title .l span{position:relative;z-index:1;background:linear-gradient(180deg,#fff9d0 0%,#ffd23a 38%,#ff8a00 62%,#ff3d00 100%);-webkit-background-clip:text;background-clip:text;color:transparent}
.badge{position:absolute;font-family:'Russo One','Anton',sans-serif;color:#fff;background:linear-gradient(135deg,#ff2d55,#8a2be2);border:4px solid #fff;border-radius:14px;padding:6px 18px;box-shadow:0 0 24px rgba(255,45,85,.8),0 6px 0 rgba(0,0,0,.5);transform:rotate(-6deg)}
.tag{position:absolute;font-family:'Russo One',sans-serif;color:#fff;text-shadow:0 0 10px rgba(0,0,0,.9),0 3px 0 #000;letter-spacing:1px}
.vs{position:absolute;font-family:'Bangers',sans-serif;color:#fff;-webkit-text-stroke:5px #000;text-shadow:0 0 30px #ff3d00,0 0 60px #ffae00}
`;
// sky backdrop with clouds
function sky(top, mid, bot, cloud = "255,200,170", sun = null) {
  let c = "";
  const rnd = (() => { let s = 5; return () => (s = (s * 16807) % 2147483647) / 2147483647; })();
  for (let i = 0; i < 26; i++) { const x = rnd() * 100, y = 8 + rnd() * 50, w = 200 + rnd() * 500, h = 40 + rnd() * 70, o = 0.12 + rnd() * 0.3;
    c += `<div style="position:absolute;left:${x}%;top:${y}%;width:${w}px;height:${h}px;margin-left:-${w / 2}px;border-radius:50%;background:radial-gradient(ellipse,rgba(${cloud},${o}) 0%,rgba(${cloud},0) 70%);filter:blur(6px)"></div>`; }
  const s = sun ? `<div style="position:absolute;left:${sun[0]}%;top:${sun[1]}%;width:${sun[2]}px;height:${sun[2]}px;margin:-${sun[2] / 2}px;border-radius:50%;background:radial-gradient(circle,#fff 0%,${sun[3]} 25%,rgba(0,0,0,0) 70%)"></div>` : "";
  return `<div style="position:absolute;inset:0;background:linear-gradient(180deg,${top} 0%,${mid} 55%,${bot} 100%)"></div>${s}${c}`;
}
function title(lines, x, y, size, opts = {}) {
  return `<div class="title" style="left:${x}px;top:${y}px;font-size:${size}px;--sw:${opts.sw || Math.round(size / 7)}px;${opts.center ? "transform:translateX(-50%);text-align:center" : ""}">` +
    lines.map((t) => `<div class="l" data-t="${t}"><span>${t}</span></div>`).join("") + `</div>`;
}
module.exports = { css, sky, title };
