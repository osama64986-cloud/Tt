"""Sukuna's and Final Yuji's cuts: the approved rough PIXEL-ART crescent painting (docs/redo/variants.png, bottom;
docs/redo/cmp.png), copied from the anime-battles-addon branch's tools/sukuna_fx.py (painting code only). Used by
tools/fx2d.py for the slash skins "sukuna" and "yuji"."""
import math
import random

from PIL import Image, ImageDraw, ImageFilter


# ------------------------------------------------------------------ the rough, pixelated look (the user's pick)
# Painted big with a jagged, broken ink edge, brush gaps and splinters flying off, then shrunk with no smoothing so it
# reads as chunky pixels like the rest of Minecraft.
PIX = 6   # one texture pixel = PIX painted pixels


def _arc_y(a, H):
    m = math.cos(math.radians(62))
    return (math.cos(a) - m) / (1 - m) * H * 0.6


def rough_crescent(seed, ink=(15, 5, 8), body=(255, 255, 255), core=(255, 236, 230), glow=(210, 20, 30),
                   chips=((255, 255, 255), (200, 20, 30)), alpha=1.0, W=768, H=192, thin=1.0):
    rnd = random.Random(seed)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx, by, R = W / 2, H * 0.9, W * 0.62

    def edge(lift, jag):
        out = []
        for k in range(61):
            a = math.radians(-62 + 124 * k / 60)
            env = max(0.0, 1 - (abs(a) / math.radians(62)) ** 1.3)
            out.append((cx + math.sin(a) * R + rnd.uniform(-3, 3), by - _arc_y(a, H) - env * lift + rnd.uniform(-jag, jag) * env))
        return out

    inner = edge(0, 0)
    for col, lift, jag in ((ink, H * 0.20 * thin, 9 * thin), (body, H * 0.13 * thin, 6 * thin), (core, H * 0.05 * thin, 3 * thin)):
        d.polygon(edge(lift, jag) + inner[::-1], fill=col + (255,))
    for _ in range(4):   # brush breaks through the blade
        a = math.radians(-62 + 124 * rnd.randint(8, 52) / 60)
        x, y = cx + math.sin(a) * R, by - _arc_y(a, H)
        d.polygon([(x - 4, y + 6), (x + 10, y - H * 0.25), (x + 16, y - H * 0.25), (x + 2, y + 6)], fill=(0, 0, 0, 0))
    for _ in range(14):  # splinters
        a = math.radians(-62 + 124 * rnd.randint(4, 56) / 60)
        x, y = cx + math.sin(a) * R, by - _arc_y(a, H) - rnd.uniform(0, H * 0.2 * thin)
        L = rnd.uniform(15, 45) * thin
        ang = a + rnd.uniform(-0.5, 0.5) - math.pi / 2
        d.line([(x, y), (x + math.cos(ang) * L * 0.3 + rnd.uniform(-20, 20), y - L * 0.6)],
               fill=(chips[0] if rnd.random() < 0.6 else chips[1]) + (255,), width=rnd.choice([2, 3, 4]))
    return _pixelate(img, glow, alpha)


def rough_line(seed, W=768, H=72, thin=1.0, ink=(15, 5, 8), core=(255, 236, 230), glow=(210, 20, 30),
               chips=((255, 255, 255), (200, 20, 30))):
    rnd = random.Random(seed)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    m = H / 2

    def lens(half, jag, col):
        top = [(8 + (W - 16) * k / 40, m - half * math.sin(math.pi * k / 40) ** 0.7 + rnd.uniform(-jag, jag)) for k in range(41)]
        bot = [(8 + (W - 16) * k / 40, m + half * math.sin(math.pi * k / 40) ** 0.7 + rnd.uniform(-jag, jag) * 0.4) for k in range(40, -1, -1)]
        d.polygon(top + bot, fill=col + (255,))
    lens(H * 0.26 * thin, 5 * thin, ink)
    lens(H * 0.16 * thin, 3 * thin, (255, 255, 255))
    lens(H * 0.06 * thin, 1 * thin, core)
    for _ in range(3):
        x = rnd.uniform(W * 0.2, W * 0.8)
        d.polygon([(x, 0), (x + 8, 0), (x + 2, H), (x - 6, H)], fill=(0, 0, 0, 0))
    for _ in range(8):
        x = rnd.uniform(W * 0.1, W * 0.9)
        d.line([(x, m), (x + rnd.uniform(-30, 30), m + rnd.choice([-1, 1]) * rnd.uniform(14, 30) * thin)],
               fill=(chips[0] if rnd.random() < 0.6 else chips[1]) + (255,), width=3)
    return _pixelate(img, glow, 1.0)


def _pixelate(img, glow, alpha):
    W, H = img.size
    halo = img
    if glow:   # a soft coloured glow under the strokes (Sukuna's red); None for a clean ink cut
        a = img.getchannel("A")
        halo = Image.new("RGBA", (W, H), glow + (0,))
        halo.putalpha(a.filter(ImageFilter.GaussianBlur(5)).point(lambda v: min(255, int(v * 1.2))))
        halo.alpha_composite(img)
    out = halo.resize((W // PIX, H // PIX), Image.NEAREST)
    if not glow:   # a clean ink cut: a one-pixel black outline all round the white stroke
        al = out.getchannel("A")
        grown = al.filter(ImageFilter.MaxFilter(3))
        ring = Image.new("RGBA", out.size, (8, 8, 8, 255))
        ring.putalpha(grown)
        ring.alpha_composite(out)
        out = ring
    if alpha < 1:
        out.putalpha(out.getchannel("A").point(lambda v: int(v * alpha)))
    return out


# Final Yuji's cuts: the same rough pixel strokes, but thinner, pure black edges round a white middle, no red glow and
# no red after-image (Sukuna keeps his)
CLEAN = dict(ink=(8, 8, 8), core=(255, 255, 255), glow=None, chips=((255, 255, 255), (8, 8, 8)))
