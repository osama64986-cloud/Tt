"""Lava and water.  Lava: a calm molten surface with drifting crust, glowing seams
and round bubbles (seamless loops), in the same calm spirit as our water."""
import numpy as np

from .core import STATS, Tex, fbm, paint_idx, rng_of, stack_frames

# crust (dark, lit edge), molten (deep, bright), and the hot glow along crust edges
LAVA = [(112, 22, 6), (150, 36, 8), (222, 84, 14), (248, 136, 26), (255, 204, 78)]
LAVA_EMIS = [110, 140, 200, 230, 255]


def lava_frame(fld, bubbles=()):
    """Calm like our water: a molten surface in two warm tones, with dark plates of
    cooling crust drifting on it; every crust plate is lit on its upper-left and
    ringed by a thin line of glowing yellow where it meets the melt.  Round
    bubbles swell and pop."""
    w = fld.shape[0]
    idx = np.where(fld > 0.66, 3, 2)
    crust = fld < 0.30
    idx[crust] = 0
    up = np.roll(crust, 1, 0) | np.roll(crust, 1, 1)
    idx[crust & ~up] = 1                                     # crust lit on its upper-left
    ring = ~crust & (np.roll(crust, 1, 0) | np.roll(crust, -1, 0) | np.roll(crust, 1, 1) | np.roll(crust, -1, 1))
    idx[ring] = 4
    yy, xx = np.mgrid[0:w, 0:w]
    for (bx, by, age) in bubbles:
        d = np.hypot(((xx - bx + w / 2) % w) - w / 2, ((yy - by + w / 2) % w) - w / 2)
        rad = 0.7 + age * 0.3
        idx = np.where(d <= rad - 0.6, 3, idx)
        idx = np.where(np.abs(d - rad) < 0.5, 4, idx)
    t = Tex(paint_idx(idx, LAVA), 0.25 + idx * 0.12, rough=200, bump=0.7)
    t.emis = np.array(LAVA_EMIS)[idx]
    return t


def drifting(w, n, seed, count, rmin, rmax, amp, stretch=1.0):
    """Soft round patches that drift in slow circles and come back to where they
    started, so the loop is seamless.  Returns, per frame, a mask of the patches."""
    r = rng_of(seed)
    c = r.random((count, 2)) * w
    rad = r.uniform(rmin, rmax, count)
    asp = r.uniform(0.75, 1.3, count)
    ph = r.uniform(0, 2 * np.pi, count)
    sp = r.choice([-1, 1], count)
    yy, xx = np.mgrid[0:w, 0:w]
    masks = []
    for f in range(n):
        m = np.zeros((w, w), bool)
        t = 2 * np.pi * f / n
        for k in range(count):
            cx = c[k, 0] + amp * np.cos(sp[k] * t + ph[k])
            cy = c[k, 1] + amp * np.sin(sp[k] * t + ph[k]) * stretch
            dx = ((xx - cx + w / 2) % w) - w / 2
            dy = ((yy - cy + w / 2) % w) - w / 2
            m |= (dx / (rad[k] * asp[k])) ** 2 + (dy / (rad[k] / asp[k] * stretch)) ** 2 <= 1.0
        masks.append(m)
    return masks


def lava_frames(w, n, seed, flow=False):
    crusts = drifting(w, n, seed + "c", 5 if w == 16 else 11, 0.9, 1.9, 1.6, 1.6 if flow else 1.0)
    hot = drifting(w, n, seed + "h", 6 if w == 16 else 14, 1.6, 3.0, 2.2, 1.6 if flow else 1.0)
    r = rng_of(seed + "b")
    bub = [(float(r.integers(1, w - 1)), float(r.integers(1, w - 1)), int(r.integers(n))) for _ in range(3 if w == 16 else 6)]
    fr = []
    for f in range(n):
        fld = np.where(hot[f], 0.8, 0.5)
        fld = np.where(crusts[f], 0.1, fld)
        if flow:                                             # the whole surface slides down once per loop
            fld = np.roll(fld, int(round(f * w / n)), axis=0)
        bubbles = [] if flow else [(bx, by, (f - st) % n) for (bx, by, st) in bub if (f - st) % n < 5]
        fr.append(lava_frame(fld, bubbles))
    return fr


def build(out, flip, variations):
    w, h = STATS["lava_still"]["size"]
    fr = lava_frames(w, h // w, "lava_still6")
    out["lava_still"] = stack_frames(fr)
    out["lava_placeholder"] = fr[0]
    w, h = STATS["lava_flow"]["size"]
    out["lava_flow"] = stack_frames(lava_frames(w, h // w, "lava_flow6", flow=True))


# ------------------------------------------------------------------- water
def water(name, grey):
    """Gentle cartoon ripples: three close tones drifting in a seamless loop.
    Brightness and alpha match what the game expects so biome tinting and
    transparency behave exactly as before."""
    st = STATS[name]
    w, h = st["size"]
    n = h // w
    lo, mid, hi = (st["ramp"][0], st["ramp"][2], st["ramp"][4])
    ramp = [tuple(lo), tuple(mid), tuple(hi)]
    alpha = st["alpha"][0]
    r = rng_of("water:" + str(w))
    flow = "flow" in name
    a = fbm(r, ((2, 1.0), (4, 0.6)), w=w, h=w, sy=2.0 if flow else 1.0, sx=1.0 if flow else 2.0)
    b = fbm(r, ((3, 1.0), (5, 0.5)), w=w, h=w, sy=2.0 if flow else 1.0, sx=1.0 if flow else 2.0)
    base = 0.5 + 0.27 * np.sin(2 * np.pi * a) + 0.23 * np.sin(2 * np.pi * b * 2)
    fr = []
    for f in range(n):
        if flow:
            fld = np.roll(base, int(round(f * w / n)), axis=0)
        else:
            ph = f / n
            fld = 0.5 + 0.27 * np.sin(2 * np.pi * (a + ph)) + 0.23 * np.sin(2 * np.pi * (b * 2 - ph))
        idx = np.where(fld > 0.72, 2, np.where(fld < 0.3, 0, 1))
        t = Tex(paint_idx(idx, ramp), 0.4 + idx * 0.1, alpha=np.full((w, w), alpha, np.uint8), rough=20, bump=0.4)
        fr.append(t)
    return stack_frames(fr) if n > 1 else fr[0]


_lava_build = build


def build(out, flip, variations):          # noqa: F811  (lava first, then water)
    _lava_build(out, flip, variations)
    for name in ("water_still_grey", "water_flow_grey", "water_still", "water_flow", "cauldron_water"):
        if name in STATS:
            out[name] = water(name, "grey" in name or "cauldron" in name)
    for name, src in (("water_placeholder", "water_still"), ("cauldron_water_placeholder", "cauldron_water")):
        if name in STATS and src in out:
            t = out[src]
            ph = Tex(t.rgb[:16].copy(), t.height[:16].copy(), alpha=np.full((16, 16), STATS[name]["alpha"][0], np.uint8), rough=20, bump=0.4)
            out[name] = ph
