"""Agent item pass: item icons redrawn after the item audit.  Runs after
items.build and items_fix.build, so entries here override them.

Most icons are redrawn by `clean()`: the game's simple silhouette is kept and
its colours are regrouped into a few clean tones per material (3-5 each),
slightly brightened and saturated for the pack's cheerful look, with one solid
dark outline tone and stray pixels tidied away.  Every family (tools, ingots,
dyes, discs ...) goes through the same recipe, so families stay alike."""
import os

import numpy as np
from PIL import Image

from .core import Tex

VAN = "/home/user/mojang/bedrock-samples/resource_pack/textures/items/"


# ------------------------------------------------------------------ colour
def _lin(c):
    c = c / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _gam(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055) * 255.0


_M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
_W = np.array([0.95047, 1.0, 1.08883])


def lab(rgb):
    xyz = _lin(np.asarray(rgb, float)) @ _M.T / _W
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def rgb_of(lab_):
    lab_ = np.asarray(lab_, float)
    fy = (lab_[..., 0] + 16) / 116
    fx, fz = fy + lab_[..., 1] / 500, fy - lab_[..., 2] / 200
    f = np.stack([fx, fy, fz], -1)
    xyz = np.where(f > 0.2069, f ** 3, (f - 16 / 116) / 7.787) * _W
    return _gam(xyz @ np.linalg.inv(_M).T)


def _kmeans(x, k, iters=20, seed=1):
    """Deterministic k-means (farthest-point start)."""
    x = np.asarray(x, float)
    if len(x) <= k:
        return np.arange(len(x)), x.copy()
    c = [x[np.argmin(((x - x.mean(0)) ** 2).sum(-1))]]
    for _ in range(k - 1):
        d = np.min([((x - ci) ** 2).sum(-1) for ci in c], 0)
        c.append(x[d.argmax()])
    c = np.array(c)
    for _ in range(iters):
        lab_ = ((x[:, None] - c[None]) ** 2).sum(-1).argmin(1)
        for j in range(k):
            if (lab_ == j).any():
                c[j] = x[lab_ == j].mean(0)
    return lab_, c


# ------------------------------------------------------------------ redraw
def vimg(name):
    for ext in (".png", ".tga"):
        p = VAN + name + ext
        if os.path.exists(p):
            return np.array(Image.open(p).convert("RGBA")).astype(float)
    return None


def _nb4(a):
    return [np.roll(a, 1, 0), np.roll(a, -1, 0), np.roll(a, 1, 1), np.roll(a, -1, 1)]


def clean(name, mats=None, tones=None, lift=4.0, chroma=1.15, outline=True, keep=(), src=None, max_tones=4, smooth=1, smooth_votes=6, contrast=1.1, outline_k=0.42):
    """Redraw the game's icon `name` in clean tones.
    mats: number of materials (None = automatic); tones: tones per material
    (None = automatic, 2..max_tones); lift: lightness added to every tone;
    chroma: saturation factor; keep: extra RGB colours that must survive as-is."""
    v = vimg(name) if src is None else np.asarray(src, float)
    if v is None:
        return None
    h, w = v.shape[:2]
    a = v[..., 3] >= 128
    L = lab(v[..., :3])
    out = np.zeros((h, w, 3))
    base = np.zeros((h, w, 3))                         # each pixel's darkest material tone (Lab)
    hgt = np.zeros((h, w))
    # outline: very dark pixels on the silhouette edge, or very dark overall
    edge = a & ~np.logical_and.reduce([n for n in _nb4(a)])
    dark = a & (L[..., 0] < 22) & edge
    if not outline:
        dark[:] = False
    body = a & ~dark
    # ---- materials: cluster on chroma (a*, b*) and a little lightness
    idx = np.argwhere(body)
    if len(idx):
        px = L[body]
        feat = np.c_[px[:, 1], px[:, 2], px[:, 0] * 0.35]
        if mats is None:
            best = 1
            for k in range(2, 6):
                lab_, c = _kmeans(feat, k)
                # stop adding materials once clusters get close in chroma
                cc = c[:, :2]
                dmin = min(np.hypot(*(cc[i] - cc[j])) for i in range(k) for j in range(i + 1, k))
                if dmin < 14 or np.bincount(lab_, minlength=k).min() < 2:
                    break
                best = k
            mats = best
        lab_, _ = _kmeans(feat, mats)
        mat = np.full((h, w), -1)
        mat[body] = lab_
        # ---- tones inside each material
        for m in range(mats):
            sel = mat == m
            n = sel.sum()
            if n == 0:
                continue
            Lm = L[sel]
            rng_ = np.percentile(Lm[:, 0], 95) - np.percentile(Lm[:, 0], 5)
            t = tones or int(np.clip(round(rng_ / 11) + 1, 2, max_tones))
            t = max(1, min(t, n // 3 if n >= 3 else 1))
            tl, tc = _kmeans(Lm[:, :1], t)
            order = np.argsort(tc[:, 0])
            rank = np.empty(t, int)
            rank[order] = np.arange(t)
            tone = np.full((h, w), -1)
            tone[sel] = rank[tl]
            # tidy texture noise: a pixel outvoted by 5+ of its 8 neighbours
            # (same material) takes their tone; the highlight tone is kept
            for _ in range(smooth):
                tt = np.where(sel, tone, -9)
                votes = np.zeros((t, h, w), int)
                for dy in (-1, 0, 1):
                    for dx in (-1, 0, 1):
                        if dy or dx:
                            nb = np.roll(np.roll(tt, dy, 0), dx, 1)
                            for r in range(t):
                                votes[r] += nb == r
                maj = votes.argmax(0)
                win = votes.max(0) >= smooth_votes
                tone = np.where(sel & win & (tone != maj) & (tone != t - 1), maj, tone)
            mid = L[sel][:, 0].mean()
            for r in range(t):
                s = sel & (tone == r)
                if not s.any():
                    continue
                c = L[s].mean(0)
                c = np.array([min(97.0, max(4.0, mid + (c[0] - mid) * contrast + lift)), c[1] * chroma, c[2] * chroma])
                out[s] = rgb_of(c)
                if r == 0:
                    base[sel] = c
                hgt[s] = 0.45 + 0.4 * r / max(1, t - 1)
    if dark.any():
        # outline: a deep shade of the material it wraps (soft cartoon line);
        # where no material touches it, the game's own dark tone
        acc = np.zeros((h, w, 3))
        cnt = np.zeros((h, w))
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            ok = np.roll(np.roll(body, dy, 0), dx, 1)
            acc += np.roll(np.roll(base, dy, 0), dx, 1) * ok[..., None]
            cnt += ok
        c = L[dark].mean(0)
        fall = np.array([max(8.0, c[0] * 0.9), c[1], c[2]])
        b_ = np.where(cnt[..., None] > 0, acc / np.maximum(cnt, 1)[..., None], fall)
        ol = np.stack([np.clip(b_[..., 0] * outline_k, 7, 20), b_[..., 1] * 0.9, b_[..., 2] * 0.9], -1)
        out[dark] = rgb_of(ol[dark])
        hgt[dark] = 0.3
    for kc in keep:
        m = a & (np.abs(v[..., :3] - np.array(kc)).sum(-1) < 6)
        out[m] = kc
    alpha = np.where(a, 255, 0)
    if not set(np.unique(v[..., 3])) <= {0, 255}:
        alpha = np.where(v[..., 3] >= 128, v[..., 3], 0)
        semi = (v[..., 3] > 0) & ~a                    # glows and glass keep the game's soft alpha
        out[semi] = v[..., :3][semi]
        alpha = np.where(semi, v[..., 3], alpha)
    return Tex(np.clip(out, 0, 255).astype(np.uint8), hgt, alpha=alpha.astype(np.uint8), rough=180, bump=0.6)


# ------------------------------------------------------------------ build
SKIP_PREFIX = ("spawn_eggs/",)
SKIP = {"potion_overlay", "spawn_egg_overlay", "tipped_arrow_base", "tipped_arrow_head"}   # grey masks the game tints
OPTS = {
    "bread": {"tones": 5, "smooth": 0, "contrast": 1.25},
    "fish_cooked": {"tones": 4, "smooth": 0},
    "fish_salmon_cooked": {"smooth": 0},
    "egg_enderman": {"tones": 3, "contrast": 1.6, "lift": 6},
}
for _t in ("sword", "pickaxe", "axe", "shovel", "hoe", "helmet", "chestplate", "leggings", "boots", "ingot", "horse_armor", "scrap"):
    OPTS["netherite_" + _t] = {"lift": 8}      # dark metal still reads in the hotbar


def build(item_out):
    from .items import ISTATS
    for name, st in ISTATS.items():
        if name in SKIP or name.startswith(SKIP_PREFIX) or "tga" in st["ext"]:
            continue
        o = dict(OPTS.get(name, {}))
        if "sign" in name:
            o.setdefault("smooth", 0)                  # keep the carved text lines
        t = clean(name, **o)
        if t is not None and [t.w, t.h] == st["size"]:
            item_out[name] = t
