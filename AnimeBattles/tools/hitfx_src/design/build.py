"""Build everything: frames, sprite sheets, previews, GIFs, tint row. Run: python3 -I build.py"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import math
from PIL import Image, ImageDraw, ImageFont
import fxlib
from fxlib import PALETTES
from effects import PUNCHES, KICKS

OUT = HERE
FONT_B = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
FONT_R = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"
def font(sz, bold=True):
    return ImageFont.truetype(FONT_B if bold else FONT_R, sz)

SLOTS = 8          # every strip has 8 slots -> power-of-two width
TINTS = ["gold", "red", "purple", "blue"]

# world size of the billboard quad (blocks) and contact anchor inside the cell (unit coords, -1..1)
QUAD = {"P1": .7, "P2": .7, "P3": .7, "P4": .7, "P5": .7, "P-light": .55, "P-heavy": 1.0}
P_ANCHOR = {"P4": (-0.34, 0.04)}
K_QUAD = 1.0
def k_anchor(key, side):
    d = -30 * math.pi / 180 if side else 0.0
    return {"K1": (-0.12, 0.0),
            "K2": (-0.42 * math.cos(d), -0.42 * math.sin(d)),
            "K3": (-0.30 * math.cos(d), -0.30 * math.sin(d)),
            "K4": (-0.40 * math.cos(d), -0.40 * math.sin(d))}[key]


def render(fn, size, pal="default"):
    fxlib.RENDER["size"] = size
    return fn(PALETTES[pal])


def strip(frames, cell):
    s = Image.new("RGBA", (SLOTS * cell, cell), (0, 0, 0, 0))
    for i, f in enumerate(frames):
        s.paste(f, (i * cell, 0))
    return s


def all_effects():
    """(label, file, fn(pal), desc, quad, anchor)"""
    out = []
    for lab, fname, fn, desc in PUNCHES:
        out.append((lab, fname, fn, desc, QUAD[lab], P_ANCHOR.get(lab, (0.0, 0.0)), "punch", False))
    for lab, fname, fn, desc in KICKS:
        for side in (False, True):
            f = (lambda fn_, s_: (lambda p: fn_(p, s_)))(fn, side)
            out.append((lab, fname + ("_side" if side else "_front"), f, desc, K_QUAD, k_anchor(lab, side),
                        "kick", side))
    return out


# ------------------------------------------------------------------ sheets + frames
def build_sheets(effects):
    os.makedirs(f"{OUT}/sheets", exist_ok=True)
    os.makedirs(f"{OUT}/sheets/tint", exist_ok=True)
    os.makedirs(f"{OUT}/frames", exist_ok=True)
    info = []
    for lab, fname, fn, desc, quad, anc, kind, side in effects:
        big = 256 if kind == "kick" else 128
        small = big // 2
        fr = render(fn, big)
        d = f"{OUT}/frames/{fname}"
        os.makedirs(d, exist_ok=True)
        for i, f in enumerate(fr):
            f.save(f"{d}/{fname}_f{i}.png")
        strip(fr, big).save(f"{OUT}/sheets/{fname}_{SLOTS*big}x{big}.png")
        strip(render(fn, small), small).save(f"{OUT}/sheets/{fname}_{SLOTS*small}x{small}.png")
        for t in TINTS:
            strip(render(fn, big, t), big).save(f"{OUT}/sheets/tint/{fname}_{t}_{SLOTS*big}x{big}.png")
        info.append((fname, len(fr), big, small))
    return info


# ------------------------------------------------------------------ Minecraft-like scene
SKY = (124, 172, 255)
SKY2 = (150, 192, 255)
GRASS = (98, 156, 64)
GRASS_D = (86, 138, 56)
SKIN = (214, 160, 122)
SKIN_D = (186, 132, 98)
SHIRT = (0, 168, 168)
SHIRT_D = (0, 140, 140)
PANTS = (62, 60, 156)
PANTS_D = (48, 46, 128)
SHOE = (90, 90, 96)
HAIR = (70, 46, 28)
TGT_SHIRT = (196, 92, 52)     # target (a "sparring dummy" player)
TGT_SHIRT_D = (164, 72, 40)
TGT_SKIN = (120, 170, 90)     # zombie-ish green so it reads as a different mob
TGT_SKIN_D = (98, 146, 72)


def blockrect(d, x0, y0, x1, y1, col, dark, px):
    """Rectangle with a 1-texel darker bottom/right edge (blocky shading)."""
    d.rectangle([x0, y0, x1 - 1, y1 - 1], fill=dark)
    d.rectangle([x0, y0, x1 - 1 - px, y1 - 1 - px], fill=col)


def scene(W, H, ppb, kind, side, label=None):
    """Return (image, contact_xy, unit_px). Horizon at ~58%."""
    px = ppb / 16.0                      # one Minecraft texel
    img = Image.new("RGB", (W, H), SKY)
    d = ImageDraw.Draw(img)
    hz = int(H * 0.58)
    d.rectangle([0, int(H * 0.30), W, hz], fill=SKY2)
    # blocky clouds
    for cx, cy, w in ((0.12, 0.10, 5), (0.70, 0.16, 7)):
        x, y = int(W * cx), int(H * cy)
        d.rectangle([x, y, x + int(w * px * 2), y + int(px * 2)], fill=(240, 246, 255))
        d.rectangle([x + int(px * 2), y - int(px * 1.4), x + int(w * px * 1.4), y], fill=(240, 246, 255))
    d.rectangle([0, hz, W, H], fill=GRASS)
    t = int(px * 2)
    for gy in range(hz, H, t):
        for gx in range((gy // t) % 2 * t, W, t * 2):
            d.rectangle([gx, gy, gx + t - 1, gy + t - 1], fill=GRASS_D)

    # target: front view; torso 8x12 texels, head 8x8, arms 4x12 each side
    tx = int(W * (0.60 if kind == "punch" else 0.58))   # torso left face (contact plane)
    ty = int(H * 0.36)                                   # torso top
    head = (tx, ty - 8 * px, tx + 8 * px, ty)
    blockrect(d, *map(int, head), TGT_SKIN, TGT_SKIN_D, int(px))
    d.rectangle([int(tx + 1.5 * px), int(ty - 4.5 * px), int(tx + 3 * px), int(ty - 3.5 * px)], fill=(20, 20, 20))
    d.rectangle([int(tx + 5 * px), int(ty - 4.5 * px), int(tx + 6.5 * px), int(ty - 3.5 * px)], fill=(20, 20, 20))
    blockrect(d, int(tx), int(ty), int(tx + 8 * px), int(ty + 12 * px), TGT_SHIRT, TGT_SHIRT_D, int(px))
    blockrect(d, int(tx + 8 * px), int(ty), int(tx + 12 * px), int(ty + 12 * px), TGT_SKIN_D, (80, 120, 60), int(px))
    blockrect(d, int(tx), int(ty + 12 * px), int(tx + 8 * px), int(ty + 24 * px), (60, 64, 120), (46, 50, 100), int(px))

    if kind == "punch":
        cy = ty + 5 * px                     # chest height
        # attacker arm: sleeve + skin forearm + fist (4 texels thick), coming from the left
        x1 = tx
        d.rectangle([0, int(cy - 2 * px), int(x1 - 9 * px), int(cy + 2 * px)], fill=SHIRT)
        d.rectangle([0, int(cy + 1 * px), int(x1 - 9 * px), int(cy + 2 * px)], fill=SHIRT_D)
        d.rectangle([int(x1 - 9 * px), int(cy - 2 * px), int(x1 - 4 * px), int(cy + 2 * px)], fill=SKIN)
        d.rectangle([int(x1 - 4 * px), int(cy - 2.4 * px), int(x1), int(cy + 2.4 * px)], fill=SKIN)  # fist
        d.rectangle([int(x1 - 4 * px), int(cy + 1.4 * px), int(x1), int(cy + 2.4 * px)], fill=SKIN_D)
        for k in range(3):  # knuckle lines
            yy = int(cy - 2.4 * px + (k + 1) * 1.2 * px)
            d.line([int(x1 - 1.2 * px), yy, int(x1 - 0.2 * px), yy], fill=SKIN_D, width=max(1, int(px * 0.25)))
        contact = (x1, cy)
    else:
        cy = ty + 6 * px
        if not side:   # front kick: horizontal leg at belly height
            x1 = tx
            d.rectangle([0, int(cy - 2 * px), int(x1 - 3 * px), int(cy + 2 * px)], fill=PANTS)
            d.rectangle([0, int(cy + 1 * px), int(x1 - 3 * px), int(cy + 2 * px)], fill=PANTS_D)
            d.rectangle([int(x1 - 3 * px), int(cy - 2.3 * px), int(x1), int(cy + 2.3 * px)], fill=SHOE)
            contact = (x1, cy)
        else:          # side / roundhouse kick: leg rising from lower-left at 30 deg
            a = -30 * math.pi / 180
            ux, uy = math.cos(a), math.sin(a)
            vx, vy = -uy, ux
            cx_, cy_ = tx, ty + 3 * px
            L = 22 * px
            def quad(s0, s1, hw):
                return [(cx_ + ux * s0 + vx * hw, cy_ + uy * s0 + vy * hw), (cx_ + ux * s1 + vx * hw, cy_ + uy * s1 + vy * hw),
                        (cx_ + ux * s1 - vx * hw, cy_ + uy * s1 - vy * hw), (cx_ + ux * s0 - vx * hw, cy_ + uy * s0 - vy * hw)]
            d.polygon(quad(-L * 2, -3 * px, 2 * px), fill=PANTS)
            d.polygon(quad(-3 * px, 0, 2.3 * px), fill=SHOE)
            contact = (cx_, cy_)
    return img, contact


def place(bg, frame, contact, anchor):
    """Composite an effect frame so that its anchor sits on the contact point."""
    s = frame.width
    ox = contact[0] - (anchor[0] + 1) * 0.5 * s
    oy = contact[1] - (anchor[1] + 1) * 0.5 * s
    im = bg.convert("RGBA")
    im.alpha_composite(frame, (int(round(ox)), int(round(oy))))
    return im.convert("RGB")


# ------------------------------------------------------------------ preview sheets
PPB = 160
TILE = {"punch": (340, 300), "kick": (440, 340)}


def preview_frames(eff, pal="default"):
    lab, fname, fn, desc, quad, anc, kind, side = eff
    return render(fn, int(round(quad * PPB)), pal)


def label_col(d, x, y, w, h, title, sub, title_sz=52):
    d.rectangle([x, y, x + w, y + h], fill=(28, 31, 38))
    d.text((x + 18, y + h // 2 - 8), title, font=font(title_sz), fill=(255, 255, 255), anchor="lb")
    yy = y + h // 2 + 6
    for line in sub:
        d.text((x + 18, yy), line, font=font(22, False), fill=(190, 205, 225), anchor="lt")
        yy += 28


def preview_sheet(effects, kind, path, extra_rows=None):
    tw, th = TILE[kind]
    rows = [e for e in effects if e[6] == kind]
    ncol = 7
    LW = 300
    head = 112
    gap = 6
    nrows = len(rows) + (len(extra_rows) if extra_rows else 0)
    W = LW + ncol * (tw + gap)
    H = head + nrows * (th + gap) + 90
    sheet = Image.new("RGB", (W, H), (18, 20, 26))
    d = ImageDraw.Draw(sheet)
    title = "PUNCH hit sparks (style F, 60% opacity)" if kind == "punch" else "KICK hit effects (60% opacity)"
    d.text((20, 18), title, font=font(36), fill=(255, 255, 255))
    for c in range(ncol):
        d.text((LW + c * (tw + gap) + tw // 2, head - 8), f"frame {c+1}  ({c*50} ms)", font=font(24, False),
               fill=(200, 210, 230), anchor="mb")
    r = 0
    for e in rows:
        fr = preview_frames(e)
        y = head + r * (th + gap)
        lab = e[0] + (" side" if e[7] else (" front" if kind == "kick" else ""))
        label_col(d, 0, y, LW - 8, th, lab, wrap(e[3], 24))
        bg, contact = scene(tw, th, PPB, kind, e[7])
        for c in range(ncol):
            x = LW + c * (tw + gap)
            if c < len(fr):
                sheet.paste(place(bg, fr[c], contact, e[5]), (x, y))
            else:
                sheet.paste(bg.point(lambda v: int(v * 0.45)), (x, y))
                d.text((x + tw // 2, y + th // 2), "(end)", font=font(26, False), fill=(200, 200, 200), anchor="mm")
        r += 1
    if extra_rows:
        for title_, sub, tiles in extra_rows:
            y = head + r * (th + gap)
            label_col(d, 0, y, LW - 8, th, title_, sub, 40)
            for c, (img, cap) in enumerate(tiles):
                x = LW + c * (tw + gap)
                sheet.paste(img, (x, y))
                d.rectangle([x, y + th - 40, x + tw, y + th], fill=(28, 31, 38))
                d.text((x + tw // 2, y + th - 20), cap, font=font(26), fill=(255, 255, 255), anchor="mm")
            r += 1
    d.text((20, H - 60), f"Scale: 1 block = {PPB}px. Punch quad 0.7 block (light 0.55, heavy 1.0), kick quad 1 block. "
           "Game speed 20 ticks/s = 50 ms per frame.", font=font(24, False), fill=(200, 210, 230))
    sheet.save(path)


def wrap(s, n):
    words, lines, cur = s.split(), [], ""
    for w in words:
        if len(cur) + len(w) + 1 > n:
            lines.append(cur); cur = w
        else:
            cur = (cur + " " + w).strip()
    lines.append(cur)
    return lines[:3]


def tint_rows(effects, key, kind):
    e = [x for x in effects if x[0] == key and not x[7]][0]
    tw, th = TILE[kind]
    tiles = []
    bg, contact = scene(tw, th, PPB, kind, False)
    for pal in ["default"] + TINTS:
        fr = preview_frames(e, pal)
        tiles.append((place(bg, fr[2], contact, e[5]), pal))
    return [(f"{key} tints", ["outer spikes = character", "energy colour (frame 3)"], tiles)]



def checker(w, h, t=16):
    im = Image.new("RGB", (w, h), (52, 56, 66))
    d = ImageDraw.Draw(im)
    for y in range(0, h, t):
        for x in range((y // t) % 2 * t, w, 2 * t):
            d.rectangle([x, y, x + t - 1, y + t - 1], fill=(66, 70, 82))
    return im


def closeup_sheet(effects, kind, path, disp):
    rows = [e for e in effects if e[6] == kind]
    LW, head, gap = 300, 112, 6
    W = LW + 7 * (disp + gap)
    H = head + len(rows) * (disp + gap) + 70
    sheet = Image.new("RGB", (W, H), (18, 20, 26))
    d = ImageDraw.Draw(sheet)
    d.text((20, 18), f"{kind.upper()} close-up: raw sprite frames (60% alpha) on a checkerboard",
           font=font(34), fill=(255, 255, 255))
    for c in range(7):
        d.text((LW + c * (disp + gap) + disp // 2, head - 8), f"frame {c+1}", font=font(26, False),
               fill=(200, 210, 230), anchor="mb")
    for r, e in enumerate(rows):
        y = head + r * (disp + gap)
        lab = e[0] + (" side" if e[7] else (" front" if kind == "kick" else ""))
        label_col(d, 0, y, LW - 8, disp, lab, wrap(e[3], 24))
        fr = render(e[2], disp)
        for c, f in enumerate(fr):
            t = checker(disp, disp)
            t.paste(f, (0, 0), f)
            sheet.paste(t, (LW + c * (disp + gap), y))
    d.text((20, H - 50), "Grey checkerboard = transparent. Each tile = one sprite-sheet cell.", font=font(24, False),
           fill=(200, 210, 230))
    sheet.save(path)

# ------------------------------------------------------------------ GIFs
def anim_grid(effects, kind, cols, slow, path, extra=None):
    items = [e for e in effects if e[6] == kind] + (extra or [])
    tw, th = TILE[kind]
    rows_n = math.ceil(len(items) / cols)
    capH = 44
    W, H = cols * tw + (cols - 1) * 4, rows_n * (th + capH) + 54
    seqs = []
    for e in items:
        pal = e[8] if len(e) > 8 else "default"
        fr = preview_frames(e[:8], pal)
        bg, contact = scene(tw, th, PPB, kind, e[7])
        seqs.append((e, [place(bg, f, contact, e[5]) for f in fr], bg))
    nfr = max(len(s[1]) for s in seqs)
    hold = 8  # idle frames between loops (0.4 s at game speed)
    frames = []
    for t in range(nfr + hold):
        im = Image.new("RGB", (W, H), (18, 20, 26))
        d = ImageDraw.Draw(im)
        title = ("x4 SLOW MOTION" if slow else "REAL GAME SPEED (20 ticks/s)")
        d.text((12, 10), title, font=font(30), fill=(255, 220, 120) if slow else (255, 255, 255))
        if slow and t < nfr:
            d.text((W - 12, 12), f"frame {t+1}", font=font(28), fill=(255, 255, 255), anchor="ra")
        for i, (e, fr, bg) in enumerate(seqs):
            x = (i % cols) * (tw + 4)
            y = 54 + (i // cols) * (th + capH)
            im.paste(fr[t] if t < len(fr) else bg, (x, y))
            lab = e[0] + (" side" if e[7] else (" front" if kind == "kick" else ""))
            if len(e) > 8:
                lab += f" ({e[8]})"
            d.rectangle([x, y + th, x + tw, y + th + capH], fill=(28, 31, 38))
            d.text((x + tw // 2, y + th + capH // 2), lab, font=font(30), fill=(255, 255, 255), anchor="mm")
        frames.append(im)
    dur = 200 if slow else 50
    pal_frames = [f.quantize(colors=255, method=Image.Quantize.MEDIANCUT, dither=Image.Dither.NONE) for f in frames]
    durations = [dur] * nfr + [100 if slow else 50] * hold
    pal_frames[0].save(path, save_all=True, append_images=pal_frames[1:], duration=durations, loop=0, optimize=False,
                       disposal=1)


def contact_check(effects):
    pass


if __name__ == "__main__":
    effs = all_effects()
    what = sys.argv[1] if len(sys.argv) > 1 else "all"
    if what in ("all", "sheets"):
        info = build_sheets(effs)
        for i in info:
            print(i)
    if what in ("all", "preview"):
        preview_sheet(effs, "punch", f"{OUT}/punch_preview.png", tint_rows(effs, "P1", "punch"))
        preview_sheet(effs, "kick", f"{OUT}/kick_preview.png", tint_rows(effs, "K4", "kick"))
    if what in ("all", "preview", "closeup"):
        closeup_sheet(effs, "punch", f"{OUT}/punch_closeup.png", 256)
        closeup_sheet(effs, "kick", f"{OUT}/kick_closeup.png", 256)
    if what in ("all", "gif"):
        p1 = [e for e in effs if e[0] == "P1"][0]
        gold = [p1 + ("gold",)]
        anim_grid(effs, "punch", 4, False, f"{OUT}/punch_anim.gif", gold)
        anim_grid(effs, "punch", 4, True, f"{OUT}/punch_anim_slow_x4.gif", gold)
        anim_grid(effs, "kick", 4, False, f"{OUT}/kick_anim.gif")
        anim_grid(effs, "kick", 4, True, f"{OUT}/kick_anim_slow_x4.gif")
