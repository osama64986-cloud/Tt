#!/usr/bin/env python3
"""Anime Multiverse Clash (formerly Anime Battles) add-on builder.

Generates the cube models (geometry), pixel textures, item icons, particle
texture and pack icons, then zips BP + RP into dist/AnimeMultiverseClashV2.mcaddon.

Run:  python3 tools/build.py
"""
import json
import os
import random
import sys
import zipfile

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import constructs  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RP = os.path.join(ROOT, "RP")
BP = os.path.join(ROOT, "BP")
DIST = os.path.join(ROOT, "dist")

def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)


EXPRS = [None, "shout", "hurt", "blink"]
EXPR_MOLANG = ("(query.property('ab:expr') > 0 ? query.property('ab:expr') : "
               "(math.mod(query.life_time + query.property('ab:form') * 0.37, 3.7) < 0.13 ? 3 : 0))")


def form_scale(ch, form):
    cfg = FIGHTERS[ch]
    return (cfg.get("form_scale") or [cfg.get("scale", 1.0)] * len(cfg["geo"]))[cfg["geo"].index(form)]


def build_characters():
    import models
    heads = {}
    for ch, forms in models.FORMS.items():
        tdir = os.path.join(RP, "textures", "entity", ch)
        os.makedirs(tdir, exist_ok=True)
        for form in forms:
            for expr in EXPRS:  # same model, four faces: normal, shout, pain, blink
                models.EXPR = expr
                mdl = models.build(ch, form)
                old_s = models.S
                models.S = getattr(mdl, "S", old_s)  # style 2 paints at 8 px per unit
                try:
                    geo, img, head = models.export(mdl, f"geometry.ab.{ch}_{form}")
                    if ch in FIGHTERS:  # a Susanoo / Kurama / Gamabunta built into this form's own model
                        geo, img = constructs.attach(ch, form, geo, img, form_scale(ch, form))
                    portrait = None
                    if expr is None and getattr(mdl, "S", None):  # style 2: the face spans the skull and the jaw
                        _, uvs = models.pack(mdl.cubes)
                        sk = models.face_rects(*uvs[0], mdl.cubes[0]["size"])["north"]
                        jw = models.face_rects(*uvs[1], mdl.cubes[1]["size"])["north"]
                        a = img.crop((sk[0], sk[1], sk[0] + sk[2], sk[1] + sk[3]))
                        b = img.crop((jw[0], jw[1], jw[0] + jw[2], jw[1] + jw[3]))
                        portrait = Image.new("RGBA", (a.width, a.height + b.height), (0, 0, 0, 0))
                        portrait.paste(a, (0, 0))
                        portrait.paste(b, ((a.width - b.width) // 2, a.height))
                finally:
                    models.S = old_s
                if expr is None:
                    with open(os.path.join(RP, "models", "entity", f"{ch}_{form}.geo.json"), "w") as f:
                        json.dump(geo, f, indent=1)
                    img.save(os.path.join(tdir, f"{form}.png"))
                    if head is None:  # sculpted model without a painted face
                        heads[(ch, form)] = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
                    else:
                        x, y, w, h = head
                        heads[(ch, form)] = portrait if portrait is not None else img.crop((x, y, x + w, y + h))
                else:
                    img.save(os.path.join(tdir, f"{form}_{expr}.png"))
            models.EXPR = None
    return heads


# ---------------------------------------------------------------- icons
def stick_icon(path, low, high, tip, glow):
    img = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = img.load()
    for i in range(12):
        x, y = 2 + i, 13 - i
        col = low if i < 6 else high
        px[x, y] = col + (255,)
        px[x + 1, y] = shade(col, 0.7) + (255,)
        if 0 < i < 11 and i % 3 == 0:
            px[x, y - 1] = shade(col, 1.25) + (255,)
    for dx in range(-1, 2):
        for dy in range(-1, 2):
            x, y = 13 + dx, 2 + dy
            px[x, y] = (glow if (dx or dy) else tip) + (255,)
    img.save(path)


HEADS = {}


def build_icons():
    idir = os.path.join(RP, "textures", "items")
    stick_icon(os.path.join(idir, "kill_stick.png"), (40, 20, 50), (70, 10, 20), (255, 255, 255), (230, 20, 30))
    stick_icon(os.path.join(idir, "team_stick.png"), (40, 80, 230), (225, 40, 40), (255, 255, 255), (250, 210, 80))
    # arena builder: a little round arena seen from above (stone floor, red and blue gates, gold centre)
    ar = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y in range(16):
        for x in range(16):
            d = ((x - 7.5) ** 2 + (y - 7.5) ** 2) ** 0.5
            if d <= 7.6:
                col = (70, 70, 80) if d > 6.4 else (168, 168, 160) if (x // 3 + y // 3) % 2 else (140, 140, 136)
                if d < 1.6:
                    col = (250, 210, 80)
                if 6.4 < d and abs(y - 7.5) < 1.6:
                    col = (220, 40, 40) if x < 8 else (40, 80, 230)
                ar.putpixel((x, y), col + (255,))
    ar.save(os.path.join(idir, "arena_builder.png"))
    # Boss Crown: a dark-red spiked crown with a gold rim; Tournament Trophy: a gold cup on a dark base
    crown = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y in range(4, 14):
        for x in range(2, 14):
            spike = y < 9 and (abs(x - 2.5) <= (y - 3) * 0.45 or abs(x - 7.5) <= (y - 3) * 0.45 or abs(x - 12.5) <= (y - 3) * 0.45)
            if y >= 9 or spike:
                col = (250, 205, 70) if y >= 12 or y == 9 else (150, 20, 30) if y >= 9 else (200, 30, 40)
                crown.putpixel((x, y), col + (255,))
    for x in (2, 7, 12):
        crown.putpixel((x, 3), (255, 240, 150, 255))
    crown.putpixel((7, 10), (90, 200, 255, 255))
    crown.save(os.path.join(idir, "boss_crown.png"))
    cup = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    for y in range(16):
        for x in range(16):
            col = None
            if 2 <= y <= 7 and 3 + (y - 2) * 0.35 <= x <= 12 - (y - 2) * 0.35:
                col = (255, 214, 80) if x < 9 else (214, 160, 40)
            elif 2 <= y <= 5 and x in (1, 2, 13, 14):
                col = (230, 180, 50)
            elif 8 <= y <= 10 and 7 <= x <= 8:
                col = (214, 160, 40)
            elif 11 <= y <= 12 and 5 <= x <= 10:
                col = (240, 190, 60)
            elif 13 <= y <= 14 and 4 <= x <= 11:
                col = (70, 50, 40)
            if col:
                cup.putpixel((x, y), col + (255,))
    cup.save(os.path.join(idir, "tournament_trophy.png"))

    orb = Image.new("RGBA", (16, 16), (0, 0, 0, 0))
    px = orb.load()
    for y in range(16):
        for x in range(16):
            d = ((x - 7.5) ** 2 + (y - 7.5) ** 2) ** 0.5 / 7.5
            a = max(0.0, 1.0 - d) ** 1.4
            px[x, y] = (255, 255, 255, int(255 * a))
    orb.save(os.path.join(RP, "textures", "particle", "ab_orb.png"))

    # pack icon: nine faces from nine anime around the title, on a red-to-blue split (the two teams)
    from PIL import ImageDraw, ImageFont
    S_ = 512
    icon = Image.new("RGBA", (S_, S_), (18, 18, 30, 255))
    px = icon.load()
    for y in range(S_):
        for x in range(S_):
            t = (x + y) / (2 * S_)
            px[x, y] = (int(200 * (1 - t) + 30 * t), int(30 + 20 * t), int(50 * (1 - t) + 210 * t), 255)
    picks = [("goku", "ssb"), ("naruto_war", "kcm"), ("luffy", "g5"), ("gojo", "eyes"), ("deku", "cowl45"), ("tanjiro", "hinokami")]
    cell = S_ // 3
    for k, key in enumerate(picks):  # six faces from six anime, two rows across the top
        face = HEADS.get(key)
        if face is None:
            continue
        f = face.convert("RGBA").resize((cell - 24, cell - 24), Image.NEAREST)
        cx, cy = (k % 3) * cell + 12, (k // 3) * cell + 12
        ImageDraw.Draw(icon).rectangle([cx - 4, cy - 4, cx + cell - 20, cy + cell - 20], fill=(10, 10, 18, 255))
        icon.paste(f, (cx, cy), f)
    d = ImageDraw.Draw(icon)
    try:  # the name across the bottom third
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 46)
        small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 52)
        d.rectangle([0, 2 * cell, S_, S_], fill=(10, 10, 20, 235))
        for text, f_, y, col in (("ANIME MULTIVERSE", font, 2 * cell + 26, (255, 214, 80)), ("CLASH", small, 2 * cell + 86, (255, 255, 255))):
            w = d.textlength(text, font=f_)
            d.text(((S_ - w) / 2 + 2, y + 2), text, font=f_, fill=(0, 0, 0))
            d.text(((S_ - w) / 2, y), text, font=f_, fill=col)
    except OSError:
        pass
    custom = os.path.join(ROOT, "docs", "mod_icon.png")  # the official logo chosen by the author, when present
    if os.path.exists(custom):
        icon = Image.open(custom).convert("RGBA")
    icon.save(os.path.join(ROOT, "docs", "curseforge_logo.png"))
    if os.path.exists(custom):  # tight square crop round the logo so the title fills the small pack icon, crisp at 512
        w, h = icon.size
        m = 0  # the logo is already a tight circle: keep its gold ring whole
        icon_small_src = icon.crop((m, m, w - m, h - m))
        from PIL import ImageFilter
        small_icon = icon_small_src.resize((512, 512), Image.LANCZOS).filter(ImageFilter.UnsharpMask(radius=1.2, percent=60, threshold=2))
    else:
        small_icon = icon.resize((256, 256), Image.LANCZOS)
    small_icon.save(os.path.join(RP, "pack_icon.png"))
    small_icon.save(os.path.join(BP, "pack_icon.png"))


# ---------------------------------------------------------------- animation files
# Bedrock (seen on iPhone) does not load an animation file larger than about 2 MB: from 2.1.4 on the single
# ab.animation.json was 3.1-3.3 MB and NO animation of the pack played (every character stood frozen). The
# generators below still work on one ab.animation.json while building; split_animations() then ships it as
# several small files (each well under 1 MB) and join_animations() puts them back together for the next build.
ANIM_DIR = os.path.join(RP, "animations")
ANIM_MASTER = os.path.join(ANIM_DIR, "ab.animation.json")
ANIM_PART_MAX = 700_000  # bytes per shipped animation file


def _anim_parts():
    return sorted(f for f in os.listdir(ANIM_DIR) if f.startswith("ab_") and f.endswith(".animation.json"))


def join_animations():
    """Rebuild the one working ab.animation.json from the shipped parts (unless a build left it in place)."""
    if os.path.exists(ANIM_MASTER):
        return
    out = {"format_version": "1.10.0", "animations": {}}
    for f in _anim_parts():
        out["animations"].update(json.load(open(os.path.join(ANIM_DIR, f)))["animations"])
    json.dump(out, open(ANIM_MASTER, "w"), indent=1)


def split_animations():
    """Ship the animations as ab_NN.animation.json files of at most ANIM_PART_MAX bytes each."""
    an = json.load(open(ANIM_MASTER))
    parts, cur, size = [], {}, 0
    for k, v in an["animations"].items():
        n = len(json.dumps({k: v}, separators=(",", ":")))
        if cur and size + n > ANIM_PART_MAX:
            parts.append(cur)
            cur, size = {}, 0
        cur[k] = v
        size += n
    if cur:
        parts.append(cur)
    for f in _anim_parts():
        os.remove(os.path.join(ANIM_DIR, f))
    for i, part in enumerate(parts):
        with open(os.path.join(ANIM_DIR, f"ab_{i:02d}.animation.json"), "w") as f:
            json.dump({"format_version": an.get("format_version", "1.10.0"), "animations": part}, f, separators=(",", ":"))
    os.remove(ANIM_MASTER)
    return len(parts)


def build_zip():
    os.makedirs(DIST, exist_ok=True)
    out = os.path.join(DIST, "AnimeMultiverseClashV2.mcaddon")
    if os.path.exists(out):
        os.remove(out)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for pack, name in ((BP, "AnimeBattles_BP"), (RP, "AnimeBattles_RP")):
            for base, _, files in os.walk(pack):
                for fn in sorted(files):
                    full = os.path.join(base, fn)
                    z.write(full, os.path.join(name, os.path.relpath(full, pack)))
    return out


def validate_json():
    bad = []
    for pack in (BP, RP):
        for base, _, files in os.walk(pack):
            for fn in files:
                if fn.endswith(".json"):
                    p = os.path.join(base, fn)
                    try:
                        with open(p) as f:
                            json.load(f)
                    except Exception as e:  # noqa: BLE001
                        bad.append(f"{p}: {e}")
    if bad:
        raise SystemExit("Invalid JSON:\n" + "\n".join(bad))


# ---------------------------------------------------------------- entities
# name, max HP, per-form (melee damage, speed), form keys (texture, geometry),
# spawn egg colours. Numbers follow the agreed power order: Goku > Vegeta > Gojo.
FIGHTERS = {
    "goku": {
        "hp": 1000,
        "forms": [(14, 0.33), (20, 0.36), (24, 0.37), (27, 0.38), (34, 0.4), (42, 0.42), (58, 0.46)],
        "tex": ["base", "ssj", "ssj2", "ssj3", "ssg", "ssb", "ui"],
        "geo": ["base", "ssj", "ssj2", "ssj3", "ssg", "ssb", "ui"],
        "egg": ("#f6801a", "#223aaa"),
    },
    "vegeta": {
        "scale": 0.94,  # canon: noticeably shorter than Goku
        "hp": 1000,
        "forms": [(13, 0.33), (19, 0.36), (23, 0.37), (31, 0.39), (40, 0.41), (52, 0.43)],
        "tex": ["base", "ssj", "ssj2", "ssg", "ssb", "ue"],
        "geo": ["base", "ssj", "ssj2", "ssg", "ssb", "ue"],
        "egg": ("#223496", "#eeeee4"),
    },
    "gojo": {
        "hp": 1000,
        "forms": [(10, 0.32), (13, 0.34)],
        "tex": ["blindfold", "eyes"],
        "geo": ["blindfold", "eyes"],
        "egg": ("#1a1d2c", "#f4f4fa"),
        "scale": 1.06,
    },
}

FIGHTERS.update({
    "yuji": {"hp": 1000, "forms": [(8, 0.35)], "tex": ["base"], "geo": ["base"], "egg": ("#1e2238", "#ee9696")},
    "yuji_final": {"hp": 1000, "forms": [(20, 0.39)], "tex": ["base"], "geo": ["base"], "egg": ("#1e2238", "#c41e28")},
    "sukuna": {"hp": 1000, "forms": [(18, 0.37), (24, 0.39), (30, 0.4)], "tex": ["yuji", "megumi", "heian"], "geo": ["yuji", "megumi", "heian"],
               "egg": ("#10080c", "#e28c96"), "form_scale": [1.0, 1.0, 1.15]},
    "luffy": {"hp": 1000, "forms": [(10, 0.34), (16, 0.42), (22, 0.36), (42, 0.4), (40, 0.44), (36, 0.3), (58, 0.42)],
              "tex": ["base", "g2", "g3", "g4b", "g4s", "g4t", "g5"], "geo": ["base", "g2", "g3", "g4b", "g4s", "g4t", "g5"],
              "egg": ("#ce2226", "#eece68"), "gigant": True, "form_scale": [1, 1, 1, 1, 1, 1.35, 1]},  # Tankman: far bigger than a man
})

FIGHTERS.update({
    "zoro": {"hp": 1000, "forms": [(22, 0.37), (34, 0.39)], "tex": ["base", "king"], "geo": ["base", "king"], "egg": ("#3a5c40", "#78b05c"),
             "scale": 1.03},
    "naruto_kid": {"hp": 1000, "forms": [(8, 0.36), (12, 0.42)], "tex": ["base", "cloak"], "geo": ["base", "cloak"],
                   "egg": ("#ff8a1e", "#2a40a0"), "scale": 0.8},
    "naruto_teen": {"hp": 1000, "forms": [(12, 0.38), (15, 0.41), (17, 0.42), (20, 0.41), (25, 0.43)], "tex": ["base", "v1", "v2", "sage", "eight"], "geo": ["base", "v1", "v2", "sage", "eight"],
                    "egg": ("#ff8a1e", "#26262e")},
    "naruto_war": {"hp": 1000, "forms": [(28, 0.4), (34, 0.42), (38, 0.43), (46, 0.45)], "tex": ["kcm", "kurama", "sagekurama", "spsm"], "geo": ["kcm", "kurama", "sagekurama", "spsm"],
                   "egg": ("#ffce40", "#1c1410")},
    "naruto_adult": {"hp": 1000, "forms": [(28, 0.38), (34, 0.4), (40, 0.42), (56, 0.46)], "tex": ["hokage", "sage", "link", "baryon"],
                     "geo": ["hokage", "sage", "link", "baryon"], "egg": ("#ff8a1e", "#f6f6f2")},
    "sasuke_kid": {"hp": 1000, "forms": [(9, 0.37), (11, 0.4), (14, 0.42)], "tex": ["sharingan", "cs1", "cs2"], "geo": ["sharingan", "cs1", "cs2"],
                   "egg": ("#2c3e8a", "#e2e2d8"), "scale": 0.8},
    "sasuke": {"hp": 1000, "forms": [(18, 0.4), (21, 0.42), (26, 0.42)], "tex": ["sharingan", "cs2", "susanoo"], "geo": ["sharingan", "cs2", "susanoo"],
               "egg": ("#eeeef2", "#5a3a8a")},
    "sasuke_war": {"hp": 1000, "forms": [(30, 0.41), (36, 0.42), (44, 0.44)], "tex": ["ems", "perfect", "rinnegan"], "geo": ["ems", "perfect", "rinnegan"],
                   "egg": ("#c4c6ce", "#9650de")},
    "sasuke_adult": {"hp": 1000, "forms": [(32, 0.42), (40, 0.43)], "tex": ["adult", "adult_sus"], "geo": ["adult", "adult_sus"],
                     "egg": ("#1e1e26", "#9696cc"), "scale": 1.04},
    "ichigo": {"hp": 1000, "forms": [(24, 0.38), (30, 0.42), (34, 0.44), (44, 0.44), (52, 0.46), (60, 0.46), (68, 0.47)],
               "tex": ["shikai", "fullbring", "bankai", "hollow", "vasto", "mugetsu", "true"],
               "geo": ["shikai", "fullbring", "bankai", "hollow", "vasto", "mugetsu", "true"], "egg": ("#1e1e24", "#ff8428")},
    "broly": {"hp": 1000, "forms": [(18, 0.4), (28, 0.42), (40, 0.44), (54, 0.45)], "tex": ["base", "wrath", "ssj", "lssj"], "geo": ["base", "wrath", "ssj", "lssj"],
              "egg": ("#6c3a96", "#6ab446"), "scale": 1.14, "form_scale": [1, 1.05, 1.1, 1.3]},
    "madara": {"hp": 1000, "forms": [(30, 0.42), (36, 0.43), (46, 0.45)], "tex": ["edo", "susanoo", "sixpaths"], "geo": ["edo", "susanoo", "sixpaths"],
               "egg": ("#96201e", "#2a2c40")},
    "tanjiro_demon": {"hp": 1000, "forms": [(14, 0.42), (18, 0.44)], "tex": ["feral", "sun"], "geo": ["feral", "sun"], "egg": ("#56282e", "#d62840")},
    "muzan": {"hp": 1000, "forms": [(16, 0.4), (22, 0.43)], "tex": ["disguise", "final"], "geo": ["disguise", "final"], "egg": ("#1e1c22", "#eceae4"), "scale": 1.06},
    "tanjiro": {"hp": 1000, "forms": [(11, 0.38), (13, 0.4), (16, 0.42)], "tex": ["water", "hinokami", "mark"], "geo": ["water", "hinokami", "mark"],
                "egg": ("#287a5a", "#18181c")},
    "itachi": {"hp": 1000, "forms": [(20, 0.4), (26, 0.42), (32, 0.42)], "tex": ["sharingan", "ms", "susanoo"], "geo": ["sharingan", "ms", "susanoo"],
               "egg": ("#18181e", "#c41c24")},
    "kakashi": {"hp": 1000, "forms": [(16, 0.4), (20, 0.42), (30, 0.44)], "tex": ["base", "sharingan", "dms"], "geo": ["base", "sharingan", "dms"],
                "egg": ("#5c7046", "#cfd2dc")},
    "deku": {"hp": 1000, "forms": [(18, 0.42), (26, 0.45), (40, 0.46)], "tex": ["cowl20", "cowl45", "dark"], "geo": ["cowl20", "cowl45", "dark"],
             "egg": ("#2e784e", "#d22828")},
    "killua": {"hp": 1000, "forms": [(16, 0.44), (28, 0.5)], "tex": ["base", "godspeed"], "geo": ["base", "godspeed"], "egg": ("#eceef4", "#5a8cdc"),
               "scale": 0.9},
    "denji": {"hp": 1000, "forms": [(10, 0.38), (28, 0.42), (36, 0.43)], "tex": ["human", "chainsaw", "black"], "geo": ["human", "chainsaw", "black"],
              "egg": ("#e2622e", "#c4c8d0")},
    "rengoku": {"hp": 1000, "forms": [(20, 0.4), (26, 0.42)], "tex": ["flame", "ninth"], "geo": ["flame", "ninth"], "egg": ("#fac832", "#dc3c1e")},
    "ace": {"hp": 1000, "forms": [(20, 0.4), (30, 0.42)], "tex": ["base", "flame"], "geo": ["base", "flame"], "egg": ("#ec8228", "#1c1a20")},
    "gohan": {"hp": 1000, "forms": [(22, 0.4), (27, 0.41), (32, 0.42), (40, 0.44), (50, 0.46)], "tex": ["base", "ssj", "ssj2", "ultimate", "beast"],
              "geo": ["base", "ssj", "ssj2", "ultimate", "beast"], "egg": ("#4e3278", "#c82424")},
    "bakugo": {"hp": 1000, "forms": [(20, 0.42), (28, 0.44)], "tex": ["base", "cluster"], "geo": ["base", "cluster"], "egg": ("#1e1e22", "#f0821e")},
    "gon": {"hp": 1000, "forms": [(14, 0.42), (22, 0.44), (30, 0.44), (36, 0.44)], "tex": ["base", "jajanken", "dark", "adult"],
            "geo": ["base", "jajanken", "dark", "adult"], "egg": ("#328246", "#181e1a"), "scale": 0.9, "form_scale": [0.9, 0.9, 1.35, 1.35]},  # Adult Gon: suddenly a tall grown man
    "akaza": {"hp": 1000, "forms": [(22, 0.44), (28, 0.46)], "tex": ["base", "compass"], "geo": ["base", "compass"], "egg": ("#ee8caa", "#283c96")},
    "megumi": {"hp": 1000, "forms": [(14, 0.4), (20, 0.42)], "tex": ["base", "shadows"], "geo": ["base", "shadows"], "egg": ("#1c2034", "#286e6e")},
    "aizen": {"hp": 1000, "forms": [(26, 0.42), (32, 0.44), (38, 0.46)], "tex": ["base", "hogyoku", "final"], "geo": ["base", "hogyoku", "final"],
              "egg": ("#eeeef0", "#643a22")},
    "byakuya": {"hp": 1000, "forms": [(22, 0.42), (28, 0.44)], "tex": ["shikai", "bankai"], "geo": ["shikai", "bankai"], "egg": ("#18181e", "#fa96c8")},
    "power": {"hp": 1000, "forms": [(18, 0.42), (24, 0.44)], "tex": ["fiend", "devil"], "geo": ["fiend", "devil"], "egg": ("#f6cea0", "#c81e24"), "scale": 0.95},
    "makima": {"hp": 1000, "forms": [(22, 0.42), (28, 0.42)], "tex": ["base", "devil"], "geo": ["base", "devil"], "egg": ("#be5c46", "#e6be5a"), "scale": 0.97},
    "allmight": {"hp": 1000, "forms": [(30, 0.44), (40, 0.46)], "tex": ["base", "uss"], "geo": ["base", "uss"], "egg": ("#2846aa", "#fad646"), "scale": 1.2},
    "todoroki": {"hp": 1000, "forms": [(18, 0.42), (24, 0.44)], "tex": ["base", "flashfire"], "geo": ["base", "flashfire"], "egg": ("#ececf0", "#c83232")},
    "hisoka": {"hp": 1000, "forms": [(20, 0.44), (26, 0.46)], "tex": ["base", "serious"], "geo": ["base", "serious"], "egg": ("#dc4678", "#e2d6ec"), "scale": 1.05},
    "kurapika": {"hp": 1000, "forms": [(16, 0.42), (24, 0.44)], "tex": ["base", "emperor"], "geo": ["base", "emperor"], "egg": ("#2846a0", "#f6d878")},
    "frieza": {"hp": 1000, "forms": [(26, 0.37), (44, 0.42), (70, 0.46)], "tex": ["final", "golden", "black"], "geo": ["final", "golden", "black"],
               "egg": ("#eeeef6", "#7e40be"), "scale": 0.92},
    "beerus": {"hp": 1000, "forms": [(60, 0.44), (72, 0.46), (84, 0.48)], "tex": ["bored", "serious", "full"], "geo": ["bored", "serious", "full"],
               "egg": ("#967da0", "#1e91cd")},
    "whis": {"hp": 1000, "forms": [(90, 0.5), (110, 0.52)], "tex": ["attendant", "angel"], "geo": ["attendant", "angel"],
             "egg": ("#82bece", "#7d192d"), "scale": 1.1},
    "giyu": {"hp": 1000, "forms": [(18, 0.42), (22, 0.44)], "tex": ['water', 'mark'], "geo": ['water', 'mark'], "egg": ('#2a3a7a', '#c03030')},
    "shinobu": {"hp": 1000, "forms": [(14, 0.46), (17, 0.48)], "tex": ['insect', 'final'], "geo": ['insect', 'final'], "egg": ('#1e1e2a', '#b88ad8'), "scale": 0.88},
    "tengen": {"hp": 1000, "forms": [(18, 0.44), (22, 0.46)], "tex": ['sound', 'score'], "geo": ['sound', 'score'], "egg": ('#e8e8e8', '#d8a030'), "scale": 1.12},
    "mitsuri": {"hp": 1000, "forms": [(18, 0.44), (22, 0.46)], "tex": ['love', 'mark'], "geo": ['love', 'mark'], "egg": ('#f080b0', '#78c060'), "scale": 0.95},
    "muichiro": {"hp": 1000, "forms": [(19, 0.46), (23, 0.48)], "tex": ['mist', 'mark'], "geo": ['mist', 'mark'], "egg": ('#20283a', '#70c8c8'), "scale": 0.86},
    "gyomei": {"hp": 1000, "forms": [(24, 0.38), (28, 0.4)], "tex": ['stone', 'mark'], "geo": ['stone', 'mark'], "egg": ('#3a3028', '#a09080'), "scale": 1.28},
    "obanai": {"hp": 1000, "forms": [(18, 0.46), (22, 0.48)], "tex": ['serpent', 'mark'], "geo": ['serpent', 'mark'], "egg": ('#20202a', '#e8e8f0'), "scale": 0.92},
    "sanemi": {"hp": 1000, "forms": [(20, 0.44), (24, 0.46)], "tex": ['wind', 'mark'], "geo": ['wind', 'mark'], "egg": ('#e8e8e8', '#70c070')},
    "piccolo": {"hp": 1000, "forms": [(24, 0.4), (30, 0.42), (52, 0.44)], "tex": ['cape', 'battle', 'orange'], "geo": ['cape', 'battle', 'orange'], "egg": ('#4a9a3a', '#6a3a9a'), "scale": 1.1, "form_scale": [1.1, 1.1, 1.25]},
    "cell": {"hp": 1000, "forms": [(30, 0.42), (36, 0.44)], "tex": ['perfect', 'super'], "geo": ['perfect', 'super'], "egg": ('#4a9a5a', '#1a1a1a'), "scale": 1.06},
    "toji": {"hp": 1000, "forms": [(22, 0.46), (24, 0.48)], "tex": ['sorcerer', 'resurrected'], "geo": ['sorcerer', 'resurrected'], "egg": ('#1a1a1a', '#c8c8d0'), "scale": 1.06},
    "mahito": {"hp": 1000, "forms": [(20, 0.42), (24, 0.44)], "tex": ['spirit', 'true'], "geo": ['spirit', 'true'], "egg": ('#7a8aa0', '#3a4a60')},
    "kaido": {"hp": 1000, "forms": [(30, 0.38), (34, 0.4)], "tex": ['human', 'hybrid'], "geo": ['human', 'hybrid'], "egg": ('#3a2a5a', '#d0d0d0'), "scale": 2.1},  # a giant: about twice a man's height
    "shanks": {"hp": 1000, "forms": [(28, 0.42), (32, 0.44)], "tex": ['captain', 'conqueror'], "geo": ['captain', 'conqueror'], "egg": ('#b02020', '#1a1a1a'), "scale": 1.05},
    "pain": {"hp": 1000, "forms": [(22, 0.4), (25, 0.42)], "tex": ['deva', 'six'], "geo": ['deva', 'six'], "egg": ('#1a1a2a', '#c82020')},
    "minato": {"hp": 1000, "forms": [(24, 0.5), (30, 0.52)], "tex": ['hokage', 'kcm'], "geo": ['hokage', 'kcm'], "egg": ('#f0e060', '#f0f0f0')},
    "kenpachi": {"hp": 1000, "forms": [(24, 0.4), (30, 0.42), (38, 0.44)], "tex": ['patch', 'nozarashi', 'bankai'], "geo": ['patch', 'nozarashi', 'bankai'], "egg": ('#1a1a1a', '#f0f0f0'), "scale": 1.22},
    "ulquiorra": {"hp": 1000, "forms": [(24, 0.44), (28, 0.46), (34, 0.48)], "tex": ['espada', 'murcielago', 'segunda'], "geo": ['espada', 'murcielago', 'segunda'], "egg": ('#f0f0f0', '#3a8a5a')},
    "endeavor": {"hp": 1000, "forms": [(22, 0.42), (25, 0.44)], "tex": ['hero', 'prominence'], "geo": ['hero', 'prominence'], "egg": ('#1a2a4a', '#f06020'), "scale": 1.16},
    "shigaraki": {"hp": 1000, "forms": [(22, 0.42), (26, 0.44)], "tex": ['league', 'awakened'], "geo": ['league', 'awakened'], "egg": ('#a8b0b8', '#1a1a1a')},
    "netero": {"hp": 1000, "forms": [(22, 0.44), (26, 0.46)], "tex": ['chairman', 'bodhisattva'], "geo": ['chairman', 'bodhisattva'], "egg": ('#f0f0f0', '#d8b040'), "scale": 0.9},
    "meruem": {"hp": 1000, "forms": [(28, 0.48), (34, 0.5)], "tex": ['king', 'awakened'], "geo": ['king', 'awakened'], "egg": ('#3a6a3a', '#d0d0a0')},
    "mahoraga_general": {"hp": 1000, "forms": [(30, 0.4)], "tex": ["base"], "geo": ["base"], "egg": ("#ececf0", "#d8a830"),
                         "creature_model": True},  # the shikigami's own model (summons.mahoraga), no cloth shroud
    "aki": {"hp": 1000, "forms": [(16, 0.44), (19, 0.46)], "tex": ['hunter', 'future'], "geo": ['hunter', 'future'], "egg": ('#1a1a2a', '#e8e8e8')},
    "reze": {"hp": 1000, "forms": [(15, 0.46), (22, 0.48)], "tex": ['girl', 'bomb'], "geo": ['girl', 'bomb'], "egg": ('#3a2a4a', '#e05020')},
})

# v2.1 batch C
FIGHTERS.update({
    "yoriichi": {"hp": 1000, "forms": [(26, 0.44), (32, 0.46)], "tex": ["sun", "selfless"], "geo": ["sun", "selfless"], "egg": ("#701e24", "#f08c28"), "scale": 1.04},
    "kokushibo": {"hp": 1000, "forms": [(24, 0.42), (28, 0.44)], "tex": ["moon", "final"], "geo": ["moon", "final"], "egg": ("#62347e", "#c41c28"), "scale": 1.08},
    "whitebeard": {"hp": 1000, "forms": [(32, 0.37), (36, 0.38)], "tex": ["captain", "laststand"], "geo": ["captain", "laststand"], "egg": ("#f0f0ec", "#2a2c48"), "scale": 2.1},  # a giant: same skeleton as Kaido, so the same scale stands him exactly as tall
})

# 2.1 batch A
FIGHTERS.update({
    "gogeta": {"hp": 1000, "forms": [(44, 0.42), (58, 0.45), (68, 0.47)], "tex": ["base", "ssj", "ssb"], "geo": ["base", "ssj", "ssb"],
               "egg": ("#1e2238", "#ee7818"), "scale": 1.02},
    "jiren": {"hp": 1000, "forms": [(32, 0.4), (52, 0.42)], "tex": ["base", "full"], "geo": ["base", "full"], "egg": ("#c42228", "#b0b6c4"), "scale": 1.2},  # a little taller than most fighters
    "goku_black": {"hp": 1000, "forms": [(24, 0.41), (42, 0.43)], "tex": ["base", "rose"], "geo": ["base", "rose"], "egg": ("#383a44", "#f078b2")},
    "saitama": {"hp": 1000, "forms": [(70, 0.42), (80, 0.46)], "tex": ["casual", "serious"], "geo": ["casual", "serious"], "egg": ("#fad628", "#d21e22")},
})
# ===== v2.1 batch B =====  Rimuru (slime / human / True Demon Lord: three fighters), Sung Jinwoo, Eren Yeager
FIGHTERS.update({
    "rimuru_slime": {"hp": 1000, "forms": [(16, 0.44)], "tex": ["slime"], "geo": ["slime"], "egg": ("#6cbaf0", "#2a5ea8")},
    "rimuru_human": {"hp": 1000, "forms": [(22, 0.44)], "tex": ["human"], "geo": ["human"], "egg": ("#b0cee8", "#1a1c28"), "scale": 0.94},
    "rimuru_demon_lord": {"hp": 1000, "forms": [(20, 0.46), (26, 0.47), (32, 0.48), (40, 0.5)], "tex": ["demon_lord"] * 4, "geo": ["demon_lord"] * 4, "egg": ("#16141e", "#e0b040"), "scale": 0.94},
    "jinwoo": {"hp": 1000, "forms": [(28, 0.46), (36, 0.5)], "tex": ["hunter", "monarch"], "geo": ["hunter", "monarch"], "egg": ("#1a1a22", "#9a5aff")},
    "eren": {"hp": 1000, "forms": [(12, 0.4), (26, 0.4), (34, 0.36)], "tex": ["human", "attack", "founding"], "geo": ["human", "attack", "founding"],
             "egg": ("#4a6a40", "#b08858"), "form_scale": [1.0, 2.1, 2.7]},  # Attack Titan exactly Kaido's height (same skeleton, same scale); Founding Titan ~1.3x Kaido
})
# ===== end v2.1 batch B =====

TEAM_FILTER = {
    "any_of": [
        {"all_of": [{"test": "has_tag", "subject": "self", "value": "ab_red"},
                    {"test": "has_tag", "subject": "other", "value": "ab_blue"}]},
        {"all_of": [{"test": "has_tag", "subject": "self", "value": "ab_blue"},
                    {"test": "has_tag", "subject": "other", "value": "ab_red"}]},
    ]
}


def behavior_entity(name, cfg):
    n = len(cfg["forms"])
    groups = {
        "ab:combat": {
            "minecraft:behavior.nearest_attackable_target": {
                "priority": 1, "must_see": False, "reselect_targets": True,
                "within_radius": 48, "scan_interval": 10,
                "entity_types": [{"filters": TEAM_FILTER, "max_dist": 48}],
            },
            "minecraft:behavior.melee_attack": {
                "priority": 2, "speed_multiplier": 1.35, "track_target": True, "reach_multiplier": 1.6,
            },
        }
    }
    events = {
        "minecraft:entity_spawned": {"add": {"component_groups": ["ab:form_0"]}},
        "ab:enter_combat": {"add": {"component_groups": ["ab:combat"]}},
        "ab:leave_combat": {"remove": {"component_groups": ["ab:combat"]}},
    }
    all_forms = [f"ab:form_{i}" for i in range(n)]
    for i, (dmg, speed) in enumerate(cfg["forms"]):
        groups[f"ab:form_{i}"] = {
            "minecraft:attack": {"damage": dmg},
            "minecraft:movement": {"value": speed},
        }
        events[f"ab:form_{i}"] = {"sequence": [
            {"remove": {"component_groups": all_forms}},
            {"add": {"component_groups": [f"ab:form_{i}"]}},
            {"set_property": {"ab:form": i}},
        ]}
    comps_scale = {"minecraft:scale": {"value": cfg.get("scale", 1.0)}}
    if cfg.get("form_scale"):  # size changes with the form (Heian Sukuna towers over Yuji's body)
        for i, sc in enumerate(cfg["form_scale"]):
            groups[f"ab:form_{i}"]["minecraft:scale"] = {"value": sc}
        comps_scale = {}
    if cfg.get("gigant"):
        groups["ab:normal_size"] = {"minecraft:scale": {"value": 1.0}}
        groups["ab:gigant"] = {"minecraft:scale": {"value": 2.4}}
        events["minecraft:entity_spawned"] = {"add": {"component_groups": ["ab:form_0", "ab:normal_size"]}}
        events["ab:gigant_on"] = {"sequence": [{"remove": {"component_groups": ["ab:normal_size"]}}, {"add": {"component_groups": ["ab:gigant"]}}]}
        events["ab:gigant_off"] = {"sequence": [{"remove": {"component_groups": ["ab:gigant"]}}, {"add": {"component_groups": ["ab:normal_size"]}}]}
        comps_scale = {}
    # Boss Raid (main.js startBossRaid / crownBoss): the boss towers over everyone, shows the boss health bar and is
    # not pushed around. boss_on is a remove+add so it can be re-applied after a form change resets the scale.
    tall = max(cfg.get("form_scale") or [cfg.get("scale", 1.0)])
    groups["ab:boss"] = {"minecraft:scale": {"value": round(min(3.2, tall * 1.6), 2)},
                         "minecraft:boss": {"hud_range": 64, "should_darken_sky": False},
                         "minecraft:knockback_resistance": {"value": 1.0}}
    groups["ab:unboss"] = {"minecraft:knockback_resistance": {"value": 0.75}}
    if comps_scale:
        groups["ab:unboss"]["minecraft:scale"] = {"value": cfg.get("scale", 1.0)}
    events["ab:boss_on"] = {"sequence": [{"remove": {"component_groups": ["ab:boss", "ab:unboss"]}}, {"add": {"component_groups": ["ab:boss"]}}]}
    events["ab:boss_off"] = {"sequence": [{"remove": {"component_groups": ["ab:boss"]}}, {"add": {"component_groups": ["ab:unboss"]}}]}
    return {
        "format_version": "1.21.60",
        "minecraft:entity": {
            "description": {
                "identifier": f"ab:{name}",
                "is_spawnable": True,
                "is_summonable": True,
                "properties": {
                    "ab:form": {"type": "int", "range": [0, n - 1], "default": 0, "client_sync": True},
                    "ab:pose": {"type": "int", "range": [0, 180], "default": 0, "client_sync": True},
                    "ab:expr": {"type": "int", "range": [0, 3], "default": 0, "client_sync": True},
                    "ab:stance": {"type": "bool", "default": False, "client_sync": True},
                    **constructs.fighter_properties(name),
                },
            },
            "component_groups": groups,
            "components": {
                "minecraft:type_family": {"family": ["anime_fighter", f"ab_{name}", "mob"]},
                "minecraft:health": {"value": cfg["hp"], "max": cfg["hp"]},
                **comps_scale,
                "minecraft:collision_box": {"width": 0.6, "height": 1.9},
                "minecraft:physics": {},
                "minecraft:pushable": {"is_pushable": True, "is_pushable_by_piston": True},
                "minecraft:persistent": {},
                "minecraft:nameable": {"always_show": True, "allow_name_tag_renaming": False},
                "minecraft:knockback_resistance": {"value": 0.75},
                "minecraft:follow_range": {"value": 48, "max": 64},
                "minecraft:movement.basic": {},
                "minecraft:navigation.walk": {"can_path_over_water": True, "avoid_damage_blocks": True, "can_open_doors": True},
                "minecraft:jump.static": {},
                "minecraft:can_climb": {},
                "minecraft:breathable": {"total_supply": 15, "suffocate_time": 0},
                "minecraft:damage_sensor": {"triggers": [
                    {"cause": "fall", "deals_damage": "no"},
                ]},
                "minecraft:behavior.float": {"priority": 0},
                "minecraft:behavior.random_stroll": {"priority": 6, "speed_multiplier": 0.8},
                "minecraft:behavior.look_at_player": {"priority": 7, "look_distance": 8},
                "minecraft:behavior.random_look_around": {"priority": 8},
            },
            "events": events,
        },
    }


EXTRA_POSES = ["pistol", "gatling", "bazooka", "giant_fist", "whip", "giant_up", "slash", "fuga", "handsign", "powerup", "finger_up", "spin", "two_fingers", "void_sign", "arms_wide", "slash_l", "dodge", "pump", "cross", "tie_bandana", "tail_whip", "scratch", "seal", "rasengan",  # poses 13..36
               # weapon / technique poses 37..46, animated in combat_anims.py
               "cleave", "thrust", "prayer", "tail_strike", "palm", "beam_fire", "rising", "blade_rush", "sweep", "ground_touch",
               # signature-technique, guard and knockback poses 47.., animated in combat_anims.py (SIG_POSES)
               "ff_fire", "galick_charge", "galick_fire", "bigbang", "hurl", "masenko", "hurl_one", "purple_split", "purple_join",
               "shrine_sign", "flick_r", "flick_l", "shinra", "big_slash", "leap_cleave", "vspin", "hakai", "windup", "haymaker",
               "volley", "finger_beam", "fire_breath", "chidori", "chidori_thrust", "onigiri", "blaze", "thumb_blow", "mask_pull",
               "block", "guard_break", "knocked"]


def extra_animations():
    st = "math.sin(query.life_time * 2400.0)"
    SCR = "math.clamp(math.sin(query.life_time * 60.0) * 4.0 - 2.8, 0.0, 1.0)"  # 0..1, on for ~1.5 s every 6 s
    A = {
        "pistol": {"rightArm": {"rotation": [-90, 0, 0], "scale": [1, 7, 1]}, "leftArm": {"rotation": [-30, 0, 20]}, "body": {"rotation": [0, -20, 0]}},
        "gatling": {"rightArm": {"rotation": [f"-90 + {st} * 12", f"{st} * 25", 0], "scale": [1, f"4.5 + {st} * 1.5", 1]},
                    "leftArm": {"rotation": [f"-90 - {st} * 12", f"-{st} * 25", 0], "scale": [1, f"4.5 - {st} * 1.5", 1]}},
        "bazooka": {"rightArm": {"rotation": [-90, -12, 0], "scale": [1, 5, 1]}, "leftArm": {"rotation": [-90, 12, 0], "scale": [1, 5, 1]}},
        "giant_fist": {"rightArm": {"rotation": [-90, 0, 0], "scale": [4.2, 4.2, 4.2]}, "body": {"rotation": [0, -25, 0]}},
        "whip": {"rightLeg": {"rotation": [-80, 0, 70], "scale": [1, 6, 1]}, "body": {"rotation": [0, -30, 0]}},
        "giant_up": {"rightArm": {"rotation": [-175, 0, 0], "scale": [6, 6, 6]}, "leftArm": {"rotation": [-40, 0, 25]}},
        "slash": {"rightArm": {"rotation": [-85, 65, 0]}, "leftArm": {"rotation": [-20, 0, 25]}, "body": {"rotation": [0, -35, 0]}},
        "fuga": {"leftArm": {"rotation": [-90, 0, 0]}, "rightArm": {"rotation": [-90, -55, 0]}, "body": {"rotation": [0, 30, 0]}},
        "handsign": {"rightArm": {"rotation": [-75, -35, 0]}, "leftArm": {"rotation": [-75, 35, 0]}},
        # recoil while the pain face is showing
        "flinch": {"body": {"rotation": [-10, 0, 0]}, "head": {"rotation": [-14, 0, 6]},
                   "rightArm": {"rotation": [-20, 0, 18]}, "leftArm": {"rotation": [-20, 0, -18]},
                   "rightLeg": {"rotation": [6, 0, 0]}, "leftLeg": {"rotation": [-4, 0, 0]}},
        # transformation power-up: crouched, arms driven down and out, fists clenched, head thrown back, trembling
        "powerup": {"root": {"position": ["math.sin(query.life_time * 3100.0) * 0.25", -0.8, "math.cos(query.life_time * 2700.0) * 0.25"]},
                    "body": {"rotation": [-10, 0, 0]}, "head": {"rotation": [-24, 0, 0]},
                    "rightArm": {"rotation": [-12, 0, 28]}, "leftArm": {"rotation": [-12, 0, -28]},
                    "rightLeg": {"rotation": [-8, 0, 10]}, "leftLeg": {"rotation": [-8, 0, -10]}},
        # Frieza's Death Ball: one arm straight up, one finger raised
        "finger_up": {"rightArm": {"rotation": [-178, 0, -6]}, "leftArm": {"rotation": [-10, 0, 12]}, "head": {"rotation": [-12, 0, 0]}},
        # Zoro's Tatsumaki: the whole body whirls with both swords held out
        "spin": {"root": {"rotation": [0, "query.life_time * 1800.0", 0]},
                 "rightArm": {"rotation": [-80, 0, 70]}, "leftArm": {"rotation": [-80, 0, -70]}},
        # Goku's Instant Transmission: index and middle finger to the forehead
        "two_fingers": {"rightArm": {"rotation": [-150, -38, 0]}, "leftArm": {"rotation": [-8, 0, 8]}, "head": {"rotation": [6, 0, 0]}},
        # Gojo's Unlimited Void: one hand raised before the face, fingers crossed
        "void_sign": {"rightArm": {"rotation": [-120, -12, 0]}, "leftArm": {"rotation": [-8, 0, 10]}, "head": {"rotation": [6, 0, 0]}},
        # Vegeta's Final Flash charge: both arms thrown wide before the palms come together
        "arms_wide": {"rightArm": {"rotation": [-8, 0, 88]}, "leftArm": {"rotation": [-8, 0, -88]}, "body": {"rotation": [-6, 0, 0]},
                      "rightLeg": {"rotation": [-6, 0, 8]}, "leftLeg": {"rotation": [-6, 0, -8]}},
        # Luffy's Gear 2: bent low, hands toward the ground, legs pumping the blood
        "pump": {"root": {"position": [0, -1.6, 0]}, "body": {"rotation": [34, 0, 0]}, "head": {"rotation": [-26, 0, 0]},
                 "rightArm": {"rotation": [-38, 0, 10]}, "leftArm": {"rotation": [-38, 0, -10]},
                 "rightLeg": {"rotation": ["math.sin(query.life_time * 1400.0) * 14", 0, 12]},
                 "leftLeg": {"rotation": ["-math.sin(query.life_time * 1400.0) * 14", 0, -12]}},
        # victory "hmph": arms crossed (Vegeta, Frieza)
        "cross": {"rightArm": {"rotation": [-60, -50, 0]}, "leftArm": {"rotation": [-52, 50, 0]}, "head": {"rotation": [-10, 28, 6]}},  # chin up, face turned away: "Tch."
        # Zoro getting serious: both hands up behind his head, tying the bandana
        "tie_bandana": {"rightArm": {"rotation": [-165, -32, 0]}, "leftArm": {"rotation": [-165, 32, 0]}, "head": {"rotation": [10, 0, 0]}},
        # Goku after a win: hand to the back of his head, laughing
        "scratch": {"rightArm": {"rotation": [-168, "-24 + math.sin(query.life_time * 900.0) * 5", 0]}, "head": {"rotation": [-6, 0, -8]}},
        # style-2 (jointed) poses — Naruto
        "seal": {"rightArm": {"rotation": [-75, -35, 0]}, "leftArm": {"rotation": [-75, 35, 0]}, "head": {"rotation": [6, 0, 0]}},
        "rasengan": {"rightArm": {"rotation": [-78, -12, 0]}, "leftArm": {"rotation": [-60, 34, 0]}, "body": {"rotation": [0, -15, 0]}},
        # ninja run: arms swept back, torso pitched forward from the waist, chin up
        "nrun": {"rightArm": {"rotation": [64, 0, -8]}, "leftArm": {"rotation": [64, 0, 8]},
                 "body": {"rotation": [28, 0, 0], "position": [0, -1.41, -5.63]}, "head": {"rotation": [-24, 0, 0]}},
        "cape_sway": {"cape": {"rotation": ["6 + math.sin(query.life_time * 150.0) * 3 + query.modified_move_speed * 45", 0, 0]}},
        "orbs_spin": {"orbs": {"rotation": [0, 0, "query.life_time * 40.0"]}},
        # signature idles out of combat
        "arms_crossed": {"rightArm": {"rotation": [-48, -52, 0]}, "leftArm": {"rotation": [-42, 52, 0]}, "head": {"rotation": [-4, 0, 0]}},
        "cool_idle": {"head": {"rotation": [-6, 0, 10]}, "rightArm": {"rotation": [6, 0, 4]}, "leftArm": {"rotation": [6, 0, -4]}},
        "hover": {"root": {"position": [0, "2.2 + math.sin(query.life_time * 110.0) * 0.6", 0]},
                   "rightLeg": {"rotation": [6, 0, 0]}, "leftLeg": {"rotation": [-4, 0, 0]}},
        # Gear 5 toon wobble: squash and stretch like rubber
        "toon": {"body": {"scale": ["1 + math.sin(query.life_time * 300.0) * 0.04", "1 - math.sin(query.life_time * 300.0) * 0.05", 1]},
                 "head": {"scale": ["1 - math.sin(query.life_time * 300.0) * 0.03", "1 + math.sin(query.life_time * 300.0) * 0.04", 1]}},
        # Luffy, base form: can't keep still, a light springy bounce on his sandals
        "happy_bounce": {"root": {"position": [0, "math.abs(math.sin(query.life_time * 200.0)) * 0.7", 0]},
                         "head": {"rotation": [0, 0, "math.sin(query.life_time * 100.0) * 4"]}},
        # base Goku off duty: scratching the back of his head with a grin
        # ...now and then (about 1.5 s of every 6 s): the arm is not held up the whole time he stands there
        "head_scratch": {"rightArm": {"rotation": [f"-168 * {SCR}", f"(-24 + math.sin(query.life_time * 900.0) * 5) * {SCR}", 0]},
                         "head": {"rotation": [f"-4 * {SCR}", 0, f"-8 * {SCR}"]}},
        "tail_sway": {"tail": {"rotation": ["math.sin(query.life_time * 120.0) * 6", "math.sin(query.life_time * 80.0) * 18", 0]}},
    }
    additive = {"stance", "flinch", "arms_crossed", "cool_idle", "tail_sway", "hover", "toon", "happy_bounce", "head_scratch",
                "cape_sway", "orbs_spin"}  # layered on walk/look, never replacing them
    out = {f"animation.ab.{k}": {"loop": True, "override_previous_animation": k not in additive, "bones": v} for k, v in A.items()}
    # strikes with motion: chamber -> snap out (slight overshoot) -> hold, replayed every time the pose is set
    def strike(bones, length=0.14):
        return {"loop": "hold_on_last_frame", "animation_length": length, "override_previous_animation": True, "bones": bones}
    out["animation.ab.jab_r"] = strike({
        "rightArm": {"rotation": {"0.0": [-30, 0, 0], "0.06": [-102, 0, 0], "0.12": [-94, 0, 0]}},
        "leftArm": {"rotation": {"0.0": [-70, 0, 10], "0.06": [-38, 0, 15]}},
        "body": {"rotation": {"0.0": [0, 14, 0], "0.06": [0, -26, 0], "0.12": [0, -22, 0]}},
        "rightLeg": {"rotation": [-15, 0, 0]}, "leftLeg": {"rotation": [15, 0, 0]}})
    out["animation.ab.jab_l"] = strike({
        "leftArm": {"rotation": {"0.0": [-30, 0, 0], "0.06": [-102, 0, 0], "0.12": [-94, 0, 0]}},
        "rightArm": {"rotation": {"0.0": [-70, 0, -10], "0.06": [-38, 0, -15]}},
        "body": {"rotation": {"0.0": [0, -14, 0], "0.06": [0, 26, 0], "0.12": [0, 22, 0]}},
        "rightLeg": {"rotation": [15, 0, 0]}, "leftLeg": {"rotation": [-15, 0, 0]}})
    out["animation.ab.kick"] = strike({
        "rightLeg": {"rotation": {"0.0": [-25, 0, 0], "0.07": [-102, 0, 0], "0.14": [-92, 0, 0]}},
        "leftLeg": {"rotation": [10, 0, 0]},
        "rightArm": {"rotation": [-30, 0, -25]}, "leftArm": {"rotation": [-30, 0, 25]},
        "body": {"rotation": {"0.0": [0, 0, 0], "0.07": [10, 0, 0]}}}, 0.16)
    out["animation.ab.round"] = strike({
        "rightLeg": {"rotation": {"0.0": [-15, 0, 15], "0.08": [-25, 0, 90], "0.16": [-25, 0, 80]}},
        "leftLeg": {"rotation": [5, 0, -5]},
        "body": {"rotation": {"0.0": [0, 15, 0], "0.08": [0, -42, -10], "0.16": [0, -35, -10]}},
        "rightArm": {"rotation": [-20, 0, 50]}, "leftArm": {"rotation": [-40, 0, -35]}}, 0.18)
    # beam release: from the cupped charge at the hip, thrust both palms forward
    out["animation.ab.pose_beam"] = strike({
        "rightArm": {"rotation": {"0.0": [-55, -30, 0], "0.08": [-96, -8, 0], "0.16": [-90, -6, 0]}},
        "leftArm": {"rotation": {"0.0": [-55, 30, 0], "0.08": [-96, 8, 0], "0.16": [-90, 6, 0]}},
        "body": {"rotation": {"0.0": [0, 20, 0], "0.08": [4, 0, 0]}},
        "rightLeg": {"rotation": [-12, 0, 0]}, "leftLeg": {"rotation": [12, 0, 0]}}, 0.16)
    # sword slash: raised overhead, cut down and across
    out["animation.ab.slash"] = strike({
        "rightArm": {"rotation": {"0.0": [-170, -15, 0], "0.05": [-115, 15, 0], "0.1": [-38, 45, 0], "0.16": [-44, 40, 0]}},
        "leftArm": {"rotation": [-20, 0, 25]},
        "body": {"rotation": {"0.0": [-6, 20, 0], "0.1": [6, -38, 0], "0.16": [4, -35, 0]}}}, 0.16)
    # axe kick (pose 10): leg swung high overhead, then hammered down onto the target
    out["animation.ab.knee"] = strike({
        "rightLeg": {"rotation": {"0.0": [-120, 0, 0], "0.07": [-165, 0, 0], "0.13": [-35, 0, 0], "0.2": [-28, 0, 0]}},
        "leftLeg": {"rotation": [10, 0, 0]},
        "body": {"rotation": {"0.0": [-14, 0, 0], "0.13": [10, 0, 0]}},
        "rightArm": {"rotation": [-30, 0, -35]}, "leftArm": {"rotation": [-30, 0, 35]}}, 0.2)
    # left roundhouse (pose 12), mirror of the right one
    out["animation.ab.elbow"] = strike({
        "leftLeg": {"rotation": {"0.0": [-15, 0, -15], "0.08": [-25, 0, -90], "0.16": [-25, 0, -80]}},
        "rightLeg": {"rotation": [5, 0, 5]},
        "body": {"rotation": {"0.0": [0, -15, 0], "0.08": [0, 42, 10], "0.16": [0, 35, 10]}},
        "leftArm": {"rotation": [-20, 0, -50]}, "rightArm": {"rotation": [-40, 0, 35]}}, 0.18)
    # left-hand sword cut (pose 28), mirror of the right slash
    out["animation.ab.slash_l"] = strike({
        "leftArm": {"rotation": {"0.0": [-170, 15, 0], "0.05": [-115, -15, 0], "0.1": [-38, -45, 0], "0.16": [-44, -40, 0]}},
        "rightArm": {"rotation": [-20, 0, -25]},
        "body": {"rotation": {"0.0": [-6, -20, 0], "0.1": [6, 38, 0], "0.16": [4, 35, 0]}}}, 0.16)
    # dodge (pose 29): a sharp sway away from the blow, then back
    out["animation.ab.dodge"] = strike({
        "body": {"rotation": {"0.0": [0, 0, 0], "0.06": [-8, 0, 24], "0.25": [-4, 0, 12]}},
        "head": {"rotation": {"0.0": [0, 0, 0], "0.06": [-6, 0, 10]}},
        "rightArm": {"rotation": {"0.0": [0, 0, 0], "0.06": [-30, 0, 30]}},
        "leftArm": {"rotation": {"0.0": [0, 0, 0], "0.06": [-40, 0, -10]}},
        "rightLeg": {"rotation": [0, 0, 10]}, "leftLeg": {"rotation": [0, 0, -4]}}, 0.25)
    # Gum-Gum Pistol: the arm stretches far back behind him, then snaps forward
    out["animation.ab.pistol"] = strike({
        "rightArm": {"rotation": {"0.0": [-30, 0, 0], "0.1": [40, 0, 10], "0.18": [-92, 0, 0], "0.3": [-90, 0, 0]},
                     "scale": {"0.0": [1, 1, 1], "0.1": [1, 3.5, 1], "0.18": [1, 7.5, 1], "0.3": [1, 7, 1]}},
        "leftArm": {"rotation": [-30, 0, 20]},
        "body": {"rotation": {"0.0": [0, 10, 0], "0.1": [0, 25, 0], "0.18": [0, -22, 0]}}}, 0.3)
    # Gum-Gum Bazooka: both arms stretch back, then both palms slam forward
    out["animation.ab.bazooka"] = strike({
        "rightArm": {"rotation": {"0.0": [-60, -12, 0], "0.1": [35, -12, 0], "0.18": [-92, -12, 0], "0.3": [-90, -12, 0]},
                     "scale": {"0.0": [1, 1, 1], "0.1": [1, 3, 1], "0.18": [1, 5.5, 1], "0.3": [1, 5, 1]}},
        "leftArm": {"rotation": {"0.0": [-60, 12, 0], "0.1": [35, 12, 0], "0.18": [-92, 12, 0], "0.3": [-90, 12, 0]},
                    "scale": {"0.0": [1, 1, 1], "0.1": [1, 3, 1], "0.18": [1, 5.5, 1], "0.3": [1, 5, 1]}},
        "body": {"rotation": {"0.0": [0, 0, 0], "0.1": [-8, 0, 0], "0.18": [8, 0, 0]}}}, 0.3)
    # Frieza's tail whip (pose 33): body whips round, the tail lashes across
    out["animation.ab.tail_whip"] = strike({
        "root": {"rotation": {"0.0": [0, 0, 0], "0.1": [0, 150, 0], "0.2": [0, 180, 0]}},
        "tail": {"rotation": {"0.0": [10, -40, 0], "0.1": [45, 60, 0], "0.2": [35, 40, 0]}},
        "rightArm": {"rotation": [-20, 0, 40]}, "leftArm": {"rotation": [-20, 0, -40]}}, 0.2)
    out["animation.ab.upper"] = strike({
        "rightArm": {"rotation": {"0.0": [-15, 0, -10], "0.08": [-176, 0, -10], "0.16": [-168, 0, -10]}},
        "leftArm": {"rotation": [-30, 0, 20]},
        "body": {"rotation": {"0.0": [8, 10, 0], "0.08": [-14, -15, 0]}},
        "rightLeg": {"rotation": [-20, 0, 0]}, "leftLeg": {"rotation": [20, 0, 0]}}, 0.18)
    out["animation.ab.bounce"] = {"loop": True, "bones": {"root": {"position": [0, "math.abs(math.sin(query.life_time * 240.0)) * 3.0", 0]}}}
    out["animation.ab.arms2"] = {"loop": True, "bones": {
        "rightArm2": {"rotation": ["math.sin(query.life_time * 120.0) * 12.0 - 10.0", 0, 0]},
        "leftArm2": {"rotation": ["-math.sin(query.life_time * 120.0) * 12.0 - 10.0", 0, 0]}}}
    return out


# pose index -> animation (ab:pose, set by the script); 0 = no pose
POSE_NAMES = ["", "pose_beam", "pose_cup", "pose_raise", "pose_point",
              "jab_r", "jab_l", "kick", "round", "upper", "knee", "rush", "elbow"] + EXTRA_POSES


def pose_controller():
    """One state per pose. Entering a pose plays it from frame 0 (its anticipation); leaving it for pose 0 plays
    recover_<pose>, an eased 0.2 s return to the guard (or the idle out of combat), so the fighter never pops
    back to the stance; a new pose can cut in at any moment, including mid-recovery."""
    P = "query.property('ab:pose')"
    to = lambda skip: [{n: f"{P} == {i}"} for i, n in enumerate(POSE_NAMES) if i and n != skip]
    states = {"default": {"transitions": to(None)}}
    for i, n in enumerate(POSE_NAMES):
        if not i:
            continue
        states[n] = {"animations": [n], "transitions": [{f"r_{n}": f"{P} == 0"}] + to(n)}
        states[f"r_{n}"] = {"animations": [f"recover_{n}"],
                            "transitions": to(None) + [{"default": "query.all_animations_finished || query.anim_time > 0.25"}]}
    return {"format_version": "1.10.0", "animation_controllers": {
        "controller.animation.ab.pose": {"initial_state": "default", "states": states}}}


def base_animations():
    """Idle breathing, the fighting-stance guard, walk/run and the plain melee swing (all additive layers)."""
    import combat_anims as ca
    gv = ca._static_values(ca.G)
    S = "math.min(query.modified_move_speed, 0.75)"   # a full sprint still keeps the stride plausible
    D = "query.modified_distance_moved * 38.17"
    I = f"math.clamp(1.0 - {S} * 6.0, 0.0, 1.0)"         # 1 standing still, 0 once walking
    br = "math.sin(query.life_time * 150.0)"              # breathing
    sw = "math.sin(query.life_time * 70.0)"               # slow weight shift
    LEG, ARM = 58.0, 28.0  # arm swing kept modest: a run never throws the arms up in front
    leg = f"math.cos({D}) * {LEG} * {S}"
    R = f"math.clamp(({S} - 0.3) * 3.0, 0.0, 1.0)"       # 0 walking, 1 sprinting
    lean = f"(math.clamp({S} * 1.6, 0.0, 1.0) * 13.0 + {R} * 9.0)"  # forward lean grows into the run
    n = lambda v: combat_anims_num(v)
    g = {k: [n(x) for x in v] for k, v in gv.items()}
    A = {}
    # stance: the guard of combat_anims.G (so strikes start and end exactly here), alive: breathing, a light
    # bounce on the toes, the weight rocking between the feet, the lead fist circling. While walking the legs
    # and hips hand over to the walk cycle and the arm swing is mostly cancelled so the guard stays up.
    A["stance"] = {"loop": True, "override_previous_animation": False, "bones": {
        "root": {"rotation": [0, f"{g[('root', 'rotation')][1]} * {I}", f"{sw} * 1.2 * {I}"],
                 "position": [f"{sw} * 0.25 * {I}", f"({g[('root', 'position')][1]} + math.abs(math.sin(query.life_time * 220.0)) * 0.35) * {I}", 0]},
        "body": {"rotation": [f"{g[('body', 'rotation')][0]} + {br} * 1.5", f"{g[('body', 'rotation')][1]} + {sw} * 3", 0],
                 "position": g[("body", "position")]},
        "head": {"rotation": [f"{g[('head', 'rotation')][0]} - {br} * 1.2", f"-{g[('body', 'rotation')][1]} - {g[('root', 'rotation')][1]} * {I} - {sw} * 3", f"-{sw} * 1.2 * {I}"]},
        "rightArm": {"rotation": [f"{g[('rightArm', 'rotation')][0]} + {br} * 2.5 - math.cos({D}) * {ARM} * {S} * 0.85",
                                  f"{g[('rightArm', 'rotation')][1]} + math.cos(query.life_time * 190.0) * 2", 0]},
        "leftArm": {"rotation": [f"{g[('leftArm', 'rotation')][0]} + math.sin(query.life_time * 190.0) * 3 + math.cos({D}) * {ARM} * {S} * 0.85",
                                 f"{g[('leftArm', 'rotation')][1]} + math.cos(query.life_time * 190.0) * 3", 0]},
        "rightLeg": {"rotation": [f"{g[('rightLeg', 'rotation')][0]} * {I}", 0, f"{g[('rightLeg', 'rotation')][2]} * {I} - {sw} * 1.2 * {I}"]},
        "leftLeg": {"rotation": [f"{g[('leftLeg', 'rotation')][0]} * {I}", 0, f"{g[('leftLeg', 'rotation')][2]} * {I} - {sw} * 1.2 * {I}"]},
    }}
    # idle: always on underneath - chest breathing, arms hanging loose and swaying a little
    A["idle"] = {"loop": True, "bones": {
        "body": {"rotation": [f"{br} * 1.2", 0, 0]},
        "head": {"rotation": [f"-{br} * 1.0", f"math.sin(query.life_time * 40.0) * 2", 0]},
        "rightArm": {"rotation": [f"-{br} * 1.5", 0, f"math.cos(query.life_time * 90.0) * 2.5 + 3.0"]},
        "leftArm": {"rotation": [f"-{br} * 1.5", 0, f"-math.cos(query.life_time * 90.0) * 2.5 - 3.0"]}}}
    # walk / run: legs and arms in opposition, the shoulders counter-rotating against the hips, the hips
    # dropping as the straight legs split (feet stay on the ground) and a forward lean that grows into a run
    A["move"] = {"loop": True, "bones": {
        # the hips drop as the straight legs split (feet planted); sprinting adds a flight phase at full stride
        "root": {"position": [0, f"-12.0 * (1.0 - math.cos({leg})) + {R} * math.abs(math.cos({D})) * 2.2", 0]},
        "body": {"rotation": [lean, f"math.cos({D}) * (9.0 + {R} * 6.0) * {S}", 0],
                 "position": [0, f"-12.0 * (1.0 - math.cos({lean}))", f"-12.0 * math.sin({lean})"]},
        "head": {"rotation": [f"-{lean} * 0.8", f"-math.cos({D}) * 9.0 * {S}", 0]},
        "rightLeg": {"rotation": [f"-{leg}", 0, 0]},
        "leftLeg": {"rotation": [leg, 0, 0]},
        # arms pump harder (and a little wider) in the sprint, driving against the legs
        # (the arms hang from the leaning torso: half the lean is given back so they hang down instead of trailing behind)
        "rightArm": {"rotation": [f"math.cos({D}) * {ARM} * {S} * (1.0 + {R} * 0.25) - {lean} * 0.5", 0, f"{S} * 6.0 + {R} * 4.0"]},
        "leftArm": {"rotation": [f"-math.cos({D}) * {ARM} * {S} * (1.0 + {R} * 0.25) - {lean} * 0.5", 0, f"-{S} * 6.0 - {R} * 4.0"]}}}
    # airborne (jumps, falls, being hurled): legs tucked under, arms out for balance; layered over walk/stance
    A["airborne"] = {"loop": True, "override_previous_animation": False, "bones": {
        "rightLeg": {"rotation": [-34, 0, 4]}, "leftLeg": {"rotation": [14, 0, -4]},
        "rightArm": {"rotation": [0, 0, 7]}, "leftArm": {"rotation": [0, 0, -7]},  # out a little to the side, never lifted
        "body": {"rotation": [6, 0, 0]}}}
    # plain melee swing (behaviour attack): a rear cross thrown from the guard - hips, shoulders, then the fist.
    # The arm only comes up for the middle of the swing (sin squared): a short punch, straight back to the guard.
    at = "math.sin(variable.attack_time * 180.0)"
    at2 = f"math.pow({at}, 2)"
    A["attack"] = {"loop": True, "bones": {
        "root": {"rotation": [0, f"-{at} * 18", 0]},
        "body": {"rotation": [f"{at} * 5", f"-{at} * 30", 0]},
        "head": {"rotation": [0, f"{at} * 44", 0]},
        "rightArm": {"rotation": [f"-{at2} * (query.property('ab:stance') ? 14 : 60)", f"{at2} * 50", 0], "scale": [1, f"1 + {at2} * 0.1", 1]},
        "leftArm": {"rotation": [f"-{at} * 6", f"{at} * 16", 0]}}}
    return {f"animation.ab.{k}": v for k, v in A.items()}


def combat_anims_num(v):
    v = round(float(v), 2)
    return int(v) if v == int(v) else v


IDLE_COND = ("!query.property('ab:stance') && query.property('ab:pose') == 0 && query.modified_move_speed < 0.1 && variable.attack_time <= 0.0"
             " && query.property('ab:expr') != 2")  # never layered on the hurt flinch (crossed arms + flinch = arms up)
CHAR_ANIMS = {
    "luffy": [("bounce", "animation.ab.bounce", "query.property('ab:form') == 3"), ("toon", "animation.ab.toon", "query.property('ab:form') == 6"), ("happy_bounce", "animation.ab.happy_bounce", "query.property('ab:form') == 0 && " + IDLE_COND)],
    "sukuna": [("arms2", "animation.ab.arms2", "query.property('ab:form') == 2"), ("arms_crossed", "animation.ab.arms_crossed", IDLE_COND)],
    "naruto_kid": [("nrun", "animation.ab.nrun", "query.modified_move_speed > 0.45 && query.property('ab:pose') == 0 && query.property('ab:form') == 0"),
                ("beast_run", "animation.ab.beast_run", "query.modified_move_speed > 0.3 && query.property('ab:pose') == 0 && query.property('ab:form') == 1"),
                ("beast_idle", "animation.ab.beast_idle", "query.modified_move_speed <= 0.3 && query.property('ab:pose') == 0 && query.property('ab:form') == 1"),
                ("tail_sway", "animation.ab.tail_sway", "query.property('ab:form') == 1")],
    "naruto_teen": [("nrun", "animation.ab.nrun", "query.modified_move_speed > 0.45 && query.property('ab:pose') == 0 && !(query.property('ab:form') == 1 || query.property('ab:form') == 2 || query.property('ab:form') == 4)"),
                ("beast_run", "animation.ab.beast_run", "query.modified_move_speed > 0.3 && query.property('ab:pose') == 0 && (query.property('ab:form') == 1 || query.property('ab:form') == 2 || query.property('ab:form') == 4)"),
                ("beast_idle", "animation.ab.beast_idle", "query.modified_move_speed <= 0.3 && query.property('ab:pose') == 0 && (query.property('ab:form') == 1 || query.property('ab:form') == 2 || query.property('ab:form') == 4)"),
                ("jaw", "animation.ab.jaw", "1.0"),
                ("cape_sway", "animation.ab.cape_sway", "1.0")],
    "naruto_war": [("nrun", "animation.ab.nrun", "query.modified_move_speed > 0.45 && query.property('ab:pose') == 0"),
                ("cape_sway", "animation.ab.cape_sway", "1.0"), ("orbs_spin", "animation.ab.orbs_spin", "query.property('ab:form') == 3"),
                   ("hover", "animation.ab.hover", "query.property('ab:form') == 3")],
    "naruto_adult": [("nrun", "animation.ab.nrun", "query.modified_move_speed > 0.45 && query.property('ab:pose') == 0"),
                ("cape_sway", "animation.ab.cape_sway", "1.0")],
    "sasuke_kid": [("nrun", "animation.ab.nrun", "query.modified_move_speed > 0.45 && query.property('ab:pose') == 0")],
    "sasuke": [("nrun", "animation.ab.nrun", "query.modified_move_speed > 0.45 && query.property('ab:pose') == 0")],
    "sasuke_war": [("nrun", "animation.ab.nrun", "query.modified_move_speed > 0.45 && query.property('ab:pose') == 0")],
    "sasuke_adult": [("nrun", "animation.ab.nrun", "query.modified_move_speed > 0.45 && query.property('ab:pose') == 0")],
    "itachi": [("nrun", "animation.ab.nrun", "query.modified_move_speed > 0.45 && query.property('ab:pose') == 0")],
    "kakashi": [("nrun", "animation.ab.nrun", "query.modified_move_speed > 0.45 && query.property('ab:pose') == 0")],
    "killua": [("nrun", "animation.ab.nrun", "query.modified_move_speed > 0.45 && query.property('ab:pose') == 0")],
    "rengoku": [("nrun", "animation.ab.nrun", "query.modified_move_speed > 0.45 && query.property('ab:pose') == 0")],
    "goku": [("head_scratch", "animation.ab.head_scratch", "query.property('ab:form') == 0 && " + IDLE_COND)],
    "meruem": [("tail_sway", "animation.ab.tail_sway", "1.0")],
    "frieza": [("tail_sway", "animation.ab.tail_sway", "1.0"), ("hover", "animation.ab.hover", "query.property('ab:pose') != 24"), ("arms_crossed", "animation.ab.arms_crossed", IDLE_COND)],
    "vegeta": [("arms_crossed", "animation.ab.arms_crossed", IDLE_COND)],
    "beerus": [("arms_crossed", "animation.ab.arms_crossed", IDLE_COND)],
    "whis": [("hover", "animation.ab.hover", "query.property('ab:pose') != 24")],
    "gojo": [("cool_idle", "animation.ab.cool_idle", IDLE_COND)],
}
CHAR_ANIMS.update({  # 2.1 batch A
    "jiren": [("arms_crossed", "animation.ab.arms_crossed", IDLE_COND)],
    "goku_black": [("cool_idle", "animation.ab.cool_idle", IDLE_COND)],
    "saitama": [("cape_sway", "animation.ab.cape_sway", "1.0"), ("cool_idle", "animation.ab.cool_idle", IDLE_COND)],
})


# ===== v2.1 batch B =====  the slime's own hop (it has no legs), the Demon Lord's wings and flight, Eren's cloak
_LT = "query.life_time"
_MV = "math.clamp(query.modified_move_speed * 4.0, 0.0, 1.0)"   # 0 standing .. 1 moving
V21B_ANIMS = {
    "animation.ab.wing_beat": {"loop": True, "override_previous_animation": False, "bones": {
        "wings": {"rotation": [f"math.sin({_LT} * 160.0) * 5.0", 0, 0], "scale": [f"1.0 + math.sin({_LT} * 160.0) * 0.07", 1, 1]}}},
}


# ---- Rimuru's slime: its own animation set. The slime has no arms and no legs (its jelly hangs off the root, not
# the body), so every humanoid animation the client entity would play is swapped for one of these (SLIME_REMAP):
# idle wobble and squish, a hop that squashes on each landing, a stretch in the air, and a body-only move for every
# pose the script sets: tackle, spring, tendril whip, Predator's maw, Water Cutter's spit, Black Lightning's spark.
def _slime_hop():
    P = f"{_LT} * (170.0 + 330.0 * {_MV})"
    hop = f"math.abs(math.sin({P}))"                                    # 0 on the ground .. 1 at the top of a hop
    sy = (f"(1.0 + math.sin({_LT} * 230.0) * 0.04 * (1.0 - {_MV}) + {_MV} * (0.14 * {hop}"
          f" - 0.26 * math.pow(1.0 - {hop}, 4.0)))")                     # squish idling; stretch up, squash on landing
    sxz = f"(1.6 - 0.6 * {sy})"
    return {"loop": True, "override_previous_animation": True, "bones": {
        "slime": {"position": [0, f"{hop} * 3.0 * {_MV}", 0],
                  "rotation": [f"{_MV} * 7.0 * {hop}", 0, f"math.sin({_LT} * 150.0) * 1.5 * (1.0 - {_MV})"],
                  "scale": [sxz, sy, sxz]},
        "slime_top": {"rotation": [f"math.abs(math.sin({_LT} * 115.0 - 25.0)) * 2.0 * (1.0 - {_MV}) + {_MV} * 4.0 * {hop}", 0,
                                   f"math.sin({_LT} * 150.0 - 40.0) * 2.5"]}}}


def _k(**chans):
    """{bone: {channel: {time: vec}}} from keyword bone=dict(channel={t: v}); times as strings."""
    return {b: {ch: {f"{t:g}": v for t, v in keys.items()} for ch, keys in cs.items()} for b, cs in chans.items()}


def _pose(length, bones):
    return {"loop": "hold_on_last_frame", "animation_length": length, "override_previous_animation": True, "bones": bones}


ONE = [1, 1, 1]
SLIME_ANIMS = {
    "animation.ab.slime_still": {"loop": True, "bones": {"slime": {"rotation": [0, 0, 0]}}},
    "animation.ab.slime_hop": _slime_hop(),
    "animation.ab.slime_air": {"loop": True, "override_previous_animation": True, "bones": {
        "slime": {"scale": [0.88, 1.16, 0.88]}, "slime_top": {"rotation": [4, 0, 0]}}},
    "animation.ab.slime_flinch": {"loop": True, "override_previous_animation": True, "bones": {
        "slime": {"scale": [1.14, 0.84, 1.14], "rotation": [-10, 0, 0]}, "slime_top": {"rotation": [6, 0, 0]}}},
    "animation.ab.slime_bump": {"loop": True, "override_previous_animation": True, "bones": {  # the vanilla swing
        "slime": {"position": [0, 0, "-math.sin(variable.attack_time * 180.0) * 2.5"],
                  "scale": ["1.0 - math.sin(variable.attack_time * 180.0) * 0.06", "1.0 - math.sin(variable.attack_time * 180.0) * 0.12",
                            "1.0 + math.sin(variable.attack_time * 180.0) * 0.22"]}}},
    # body slam: rear back, launch forward stretched out, splat on the foe, wobble back
    "animation.ab.slime_tackle": _pose(0.44, _k(
        slime=dict(position={0: [0, 0, 0], 0.1: [0, 0.3, 1.5], 0.2: [0, 1.2, -5.5], 0.28: [0, 0, -6], 0.44: [0, 0, 0]},
                   rotation={0: [0, 0, 0], 0.1: [-8, 0, 0], 0.2: [14, 0, 0], 0.28: [4, 0, 0], 0.44: [0, 0, 0]},
                   scale={0: ONE, 0.1: [1.15, 0.82, 1.12], 0.2: [0.86, 0.92, 1.35], 0.28: [1.22, 0.8, 0.9], 0.36: [0.95, 1.06, 0.98], 0.44: ONE}),
        slime_top=dict(rotation={0: [0, 0, 0], 0.1: [6, 0, 0], 0.22: [2, 0, 0], 0.3: [8, 0, 0], 0.44: [0, 0, 0]}))),
    # spring: squash flat, shoot up into the foe stretched tall, land with a squash
    "animation.ab.slime_spring": _pose(0.52, _k(
        slime=dict(position={0: [0, 0, 0], 0.08: [0, 0, 0.5], 0.2: [0, 7, -2.5], 0.32: [0, 4.5, -1.5], 0.44: [0, 0, 0], 0.52: [0, 0, 0]},
                   rotation={0: [0, 0, 0], 0.2: [16, 0, 0], 0.44: [0, 0, 0]},
                   scale={0: ONE, 0.08: [1.2, 0.72, 1.2], 0.2: [0.8, 1.32, 0.8], 0.32: [0.95, 1.08, 0.95], 0.44: [1.2, 0.8, 1.2], 0.52: ONE}))),
    # tendril whip: a jelly tendril shoots out of the side and lashes across in front
    "animation.ab.slime_whip": _pose(0.5, _k(
        tendril=dict(rotation={0: [0, 55, 0], 0.1: [-10, 55, 0], 0.22: [-4, -40, 0], 0.32: [0, -70, 0], 0.44: [0, 0, 0]},
                     scale={0: ONE, 0.1: [1, 1, 9], 0.32: [0.9, 0.9, 10], 0.44: ONE}),
        slime=dict(rotation={0: [0, 0, 0], 0.1: [0, -14, 0], 0.3: [0, 16, 0], 0.5: [0, 0, 0]},
                   scale={0: ONE, 0.1: [1.08, 0.92, 1.08], 0.3: [0.96, 1.05, 0.96], 0.5: ONE}))),
    # Water Cutter: a breath in, the body opens a slit and spits a thin wide blade of water
    "animation.ab.slime_cutter": _pose(0.4, _k(
        slime_top=dict(rotation={0: [0, 0, 0], 0.08: [4, 0, 0], 0.14: [-22, 0, 0], 0.26: [-18, 0, 0], 0.36: [0, 0, 0]}),
        slime=dict(position={0: [0, 0, 0], 0.14: [0, 0, 1.0], 0.36: [0, 0, 0]},
                   scale={0: ONE, 0.08: [1.08, 1.1, 1.08], 0.14: [0.94, 0.95, 1.1], 0.3: ONE}),
        spit=dict(position={0: [0, 0, 0], 0.13: [0, 0, 0], 0.16: [0, 0, -4], 0.3: [0, 0, -14], 0.31: [0, 0, 0]},
                  scale={0: ONE, 0.13: ONE, 0.16: [7, 1, 2], 0.28: [11, 0.8, 2], 0.3: [0, 0, 0], 0.31: ONE}))),
    # Predator: the whole body opens into a huge maw (the top hinged back), lunges, chomps shut, gulps
    "animation.ab.slime_predator": _pose(0.76, _k(
        slime_top=dict(rotation={0: [0, 0, 0], 0.12: [-55, 0, 0], 0.45: [-60, 0, 0], 0.55: [4, 0, 0], 0.62: [0, 0, 0]}),
        slime=dict(position={0: [0, 0, 0], 0.12: [0, 0, -1.5], 0.55: [0, 0, -2], 0.76: [0, 0, 0]},
                   scale={0: ONE, 0.12: [1.3, 1.15, 1.3], 0.45: [1.35, 1.15, 1.35], 0.55: [1.25, 0.85, 1.25], 0.64: [1.15, 1.12, 1.15], 0.76: ONE}))),
    # Black Lightning: the tip draws up into a point and dark violet sparks crackle off it
    "animation.ab.slime_spark": _pose(0.62, _k(
        slime_top=dict(scale={0: ONE, 0.1: [1, 1.25, 1], 0.5: [1, 1.25, 1], 0.62: ONE}),
        slime=dict(scale={0: ONE, 0.1: [1.05, 0.92, 1.05], 0.5: [1.05, 0.92, 1.05], 0.62: ONE}),
        spark=dict(scale={0: ONE, 0.1: [5, 5, 5], 0.2: [3, 6, 3], 0.3: [6, 5, 6], 0.4: [4, 7, 4], 0.5: [5, 5, 5], 0.58: ONE},
                   rotation={0: [0, 0, 0], 0.1: [0, 60, 0], 0.2: [0, 150, 0], 0.3: [0, 200, 0], 0.4: [0, 290, 0], 0.5: [0, 340, 0], 0.58: [0, 360, 0]}))),
    # guard: flattens and firms up
    "animation.ab.slime_guard": _pose(0.12, _k(
        slime=dict(scale={0: ONE, 0.12: [1.22, 0.72, 1.22]}), slime_top=dict(rotation={0: [0, 0, 0], 0.12: [6, 0, 0]}))),
    # knocked back: tumbles over backwards, splats, rights itself
    "animation.ab.slime_knocked": _pose(0.6, _k(
        slime=dict(position={0: [0, 0, 0], 0.1: [0, 2, 2.5], 0.25: [0, 0.5, 4], 0.4: [0, 0, 3], 0.6: [0, 0, 0]},
                   rotation={0: [0, 0, 0], 0.1: [-25, 0, 0], 0.25: [-40, 0, 0], 0.4: [-10, 0, 0], 0.6: [0, 0, 0]},
                   scale={0: ONE, 0.25: [1.2, 0.8, 1.2], 0.4: [0.92, 1.1, 0.92], 0.6: ONE}))),
    # dodge: a quick sideways hop
    "animation.ab.slime_dodge": _pose(0.45, _k(
        slime=dict(position={0: [0, 0, 0], 0.1: [3, 2.5, 0.5], 0.25: [4, 0, 0.8], 0.45: [0, 0, 0]},
                   scale={0: ONE, 0.1: [0.85, 1.2, 0.85], 0.25: [1.2, 0.8, 1.2], 0.45: ONE}))),
    # a hard hit: the jelly wobbles
    "animation.ab.slime_wobble": _pose(0.36, _k(
        slime=dict(rotation={0: [0, 0, 0], 0.05: [-12, 0, 0], 0.15: [6, 0, 0], 0.25: [-3, 0, 0], 0.36: [0, 0, 0]},
                   scale={0: ONE, 0.05: [1.2, 0.8, 1.2], 0.15: [0.9, 1.12, 0.9], 0.25: [1.08, 0.94, 1.08], 0.36: ONE}))),
}
SLIME_POSE = {"handsign": "predator", "slash": "cutter", "slash_l": "cutter", "finger_up": "spark",
              "kick": "whip", "round": "whip", "sweep": "whip", "tail_strike": "whip", "tail_whip": "whip", "whip": "whip",
              "upper": "spring", "rising": "spring", "knee": "spring", "block": "guard", "knocked": "knocked",
              "dodge": "dodge", "guard_break": "wobble"}   # every other pose: the body slam


def _slime_recover(anim, length=0.15):
    """recover_<pose> for the slime: from the pose's last frame back to rest, eased."""
    bones = {}
    for bone, chans in anim["bones"].items():
        for ch, keys in chans.items():
            last = keys[max(keys, key=float)] if isinstance(keys, dict) else keys
            rest = ONE if ch == "scale" else [0, 0, 0]
            mid = [round(a + (b - a) * 0.72, 3) for a, b in zip(last, rest)]
            bones.setdefault(bone, {})[ch] = {"0.0": last, f"{length * 0.4:g}": mid, f"{length:g}": rest}
    return {"loop": "hold_on_last_frame", "animation_length": length, "override_previous_animation": True, "bones": bones}


for _n in sorted(set(SLIME_POSE.values()) | {"tackle"}):
    SLIME_ANIMS[f"animation.ab.slime_rec_{_n}"] = _slime_recover(SLIME_ANIMS[f"animation.ab.slime_{_n}"])
V21B_ANIMS.update(SLIME_ANIMS)
SLIME_REMAP = {"move": "slime_still", "idle": "slime_still", "stance": "slime_still", "attack": "slime_bump",
               "airborne": "slime_air", "flinch": "slime_flinch"}
_SLIME_REST = "query.property('ab:pose') == 0 && query.is_on_ground && query.property('ab:expr') != 2 && variable.attack_time <= 0.0"


def slime_client(d):
    """Swap every humanoid animation of the slime's client entity for its own (see SLIME_ANIMS)."""
    for k, v in SLIME_REMAP.items():
        d["animations"][k] = f"animation.ab.{v}"
    for p in POSE_NAMES[1:]:
        n = SLIME_POSE.get(p, "tackle")
        d["animations"][p] = f"animation.ab.slime_{n}"
        d["animations"][f"recover_{p}"] = f"animation.ab.slime_rec_{n}"


CHAR_ANIMS.update({
    "rimuru_slime": [("slime_hop", "animation.ab.slime_hop", _SLIME_REST)],
    "rimuru_demon_lord": [("hover", "animation.ab.hover", "query.property('ab:pose') != 24"), ("wing_beat", "animation.ab.wing_beat", "1.0")],
    "eren": [("cape_sway", "animation.ab.cape_sway", "query.property('ab:form') == 0")],
})
# ===== end v2.1 batch B =====

def client_entity(name, cfg):
    textures = {}
    for t in dict.fromkeys(cfg["tex"]):
        textures[t] = f"textures/entity/{name}/{t}"
        for ex in EXPRS[1:]:
            textures[f"{t}_{ex}"] = f"textures/entity/{name}/{t}_{ex}"
    geometry = {g: f"geometry.ab.{name}_{g}" for g in dict.fromkeys(cfg["geo"])}
    out = _client_entity(name, cfg, textures, geometry)
    for key, anim, cond in CHAR_ANIMS.get(name, []):
        d = out["minecraft:client_entity"]["description"]
        d["animations"][key] = anim
        d["scripts"]["animate"].append({key: cond})
    import anims_v21  # v2.1 fighters: their own poses, after the shared pose controller
    anims_v21.client(name, out["minecraft:client_entity"]["description"])
    if name == "mahoraga_general":  # Mahoraga's own rig: its own walk, guard, blows, sword and pose controller
        import maho_anims
        maho_anims.client(out["minecraft:client_entity"]["description"])
    if name == "rimuru_slime":  # v2.1 batch B: the slime's own animations
        slime_client(out["minecraft:client_entity"]["description"])
    return out


def _client_entity(name, cfg, textures, geometry):
    return {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": f"ab:{name}",
                "materials": {"default": "entity_alphatest", "shroud": "entity_alphablend"},
                "textures": textures,
                "geometry": geometry,
                "animations": {
                    "look": "animation.ab.look_at_target",
                    "move": "animation.ab.move",
                    "idle": "animation.ab.idle",
                    "stance": "animation.ab.stance",
                    "flinch": "animation.ab.flinch",
                    "attack": "animation.ab.attack",
                    "airborne": "animation.ab.airborne",
                    "pose_beam": "animation.ab.pose_beam",
                    "pose_cup": "animation.ab.pose_cup",
                    "pose_raise": "animation.ab.pose_raise",
                    "pose_point": "animation.ab.pose_point",
                    "jab_r": "animation.ab.jab_r", "jab_l": "animation.ab.jab_l", "kick": "animation.ab.kick",
                    "round": "animation.ab.round", "upper": "animation.ab.upper", "knee": "animation.ab.knee",
                    "rush": "animation.ab.rush", "elbow": "animation.ab.elbow",
                    **{k: f"animation.ab.{k}" for k in EXTRA_POSES},
                    **{f"recover_{k}": f"animation.ab.recover_{k}" for k in POSE_NAMES[1:]},
                    "pose_ctrl": "controller.animation.ab.pose",
                },
                "scripts": {"animate": [
                    "look", "move", "idle",
                    {"stance": "query.property('ab:stance') && query.property('ab:pose') == 0"},
                    {"attack": "variable.attack_time > 0.0 && query.property('ab:pose') == 0"},
                    {"flinch": "query.property('ab:expr') == 2 && query.property('ab:pose') == 0"},
                    {"airborne": "!query.is_on_ground && query.property('ab:pose') == 0"},
                    "pose_ctrl",
                ]},
                "render_controllers": [f"controller.render.ab.{name}"],
                "spawn_egg": {"texture": f"ab_egg_{name}", "texture_index": 0},
            }
        },
    }


def render_controllers():
    out = {"format_version": "1.10.0", "render_controllers": {}}
    for name, cfg in FIGHTERS.items():
        out["render_controllers"][f"controller.render.ab.{name}"] = {
            "arrays": {
                "textures": {"Array.skins": [f"Texture.{t}{'_' + ex if ex else ''}" for t in cfg["tex"] for ex in EXPRS]},
                "geometries": {"Array.geos": [f"Geometry.{g}" for g in cfg["geo"]]},
            },
            "geometry": "Array.geos[query.property('ab:form')]",
            "materials": [{"*": "Material.default"}] + ([] if cfg.get("creature_model") else [{"shroud*": "Material.shroud"}]),
            "textures": ["Array.skins[query.property('ab:form') * 4 + " + EXPR_MOLANG + "]"],
        }
    return out


def build_entities():
    an_path = os.path.join(RP, "animations", "ab.animation.json")
    an = json.load(open(an_path))
    extra = extra_animations()
    an["animations"].update(extra)
    an["animations"].update(base_animations())
    an["animations"].update(V21B_ANIMS)  # v2.1 batch B
    D = "query.modified_distance_moved * 38.17"
    an["animations"]["animation.ab.beast_run"] = {"loop": True, "override_previous_animation": True, "bones": {
        "body": {"rotation": [40, 0, 0]}, "head": {"rotation": [-34, 0, 0]},
        "rightArm": {"rotation": [f"-52 + math.sin({D}) * 42", 0, -6]}, "leftArm": {"rotation": [f"-52 - math.sin({D}) * 42", 0, 6]}}}
    an["animations"]["animation.ab.beast_idle"] = {"loop": True, "override_previous_animation": True, "bones": {
        "body": {"rotation": ["20 + math.sin(query.life_time * 200.0) * 2", 0, 0]}, "head": {"rotation": [-16, 0, 0]},
        "rightArm": {"rotation": [-32, 8, -8]}, "leftArm": {"rotation": [-32, -8, 8]}}}
    an["animations"]["animation.ab.jaw"] = {"loop": True, "override_previous_animation": False, "bones": {
        "jaw": {"rotation": ["query.property('ab:expr') == 1 ? 34 : 12", 0, 0]}}}
    import combat_anims  # hand-tuned strikes, sword work and ability poses override the defaults
    combat_anims.apply(an["animations"])
    combat_anims.settle_all(an["animations"], POSE_NAMES[1:])  # every pose drops back to the guard on its own
    missing = [k for k in EXTRA_POSES if f"animation.ab.{k}" not in an["animations"]]
    assert not missing, f"poses without an animation: {missing}"
    for k in POSE_NAMES[1:]:  # eased return from every pose to the guard / idle, played by the pose controller
        an["animations"][f"animation.ab.recover_{k}"] = combat_anims.recovery(an["animations"][f"animation.ab.{k}"])
    an["animations"].update(constructs.construct_animations())
    import anims_v21  # v2.1 fighters: their own poses (ab:pose >= 100) and controller
    anims_v21.add_animations(an["animations"])
    import maho_anims  # Mahoraga the fighter: its own rig and moves (the creature's are in constructs.CREATURES)
    an["animations"].update(maho_anims.fighter_animations())
    ac = pose_controller()
    anims_v21.add_controller(ac)
    ac["animation_controllers"].update(maho_anims.controller())
    ac["animation_controllers"].update(constructs.construct_controllers())
    rc = render_controllers()
    constructs.build_creatures(RP, BP, rc["render_controllers"], an["animations"], ac["animation_controllers"])
    json.dump(an, open(an_path, "w"), indent=1)
    os.makedirs(os.path.join(RP, "animation_controllers"), exist_ok=True)
    with open(os.path.join(RP, "animation_controllers", "ab.animation_controllers.json"), "w") as f:
        json.dump(ac, f, separators=(",", ":"))
    for name, cfg in FIGHTERS.items():
        with open(os.path.join(BP, "entities", f"{name}.json"), "w") as f:
            json.dump(behavior_entity(name, cfg), f, indent=1)
        client = client_entity(name, cfg)
        constructs.fighter_client(name, cfg, client, rc)
        with open(os.path.join(RP, "entity", f"{name}.entity.json"), "w") as f:
            json.dump(client, f, indent=1)
    with open(os.path.join(RP, "render_controllers", "ab.render_controllers.json"), "w") as f:
        json.dump(rc, f, indent=1)
    constructs.script_constants(os.path.join(BP, "scripts", "main.js"), FIGHTERS)


# ---------------------------------------------------------------- 3D VFX entity (beams + energy balls)
VFX_COLORS = [  # (core, edge) per colour slot used by the script
    ((255, 255, 255), (80, 180, 255)),   # 0 Kamehameha
    ((255, 240, 255), (190, 80, 255)),   # 1 Galick Gun
    ((255, 255, 235), (255, 220, 60)),   # 2 Final Flash
    ((255, 255, 255), (150, 215, 255)),  # 3 Big Bang
    ((255, 245, 240), (255, 40, 40)),    # 4 Red
    ((240, 250, 255), (40, 110, 255)),   # 5 Blue
    ((255, 240, 255), (170, 50, 255)),   # 6 Hollow Purple
    ((230, 160, 255), (90, 10, 130)),    # 7 Hakai
    ((255, 255, 255), (110, 200, 255)),  # 8 Spirit Bomb
    ((255, 255, 240), (255, 200, 40)),   # 9 gold
    ((255, 255, 255), (220, 230, 255)),  # 10 white/silver
    ((255, 240, 200), (255, 110, 20)),   # 11 fire (Fuga)
    ((255, 200, 200), (170, 0, 20)),     # 12 blood
    ((255, 120, 120), (30, 0, 6)),       # 13 black-red (haki / black flash / cleave)
    ((255, 255, 255), (255, 240, 200)),  # 14 Nika white
    ((255, 220, 255), (210, 60, 200)),   # 15 Frieza death beam (magenta)
    ((240, 255, 240), (120, 200, 120)),  # 16 Zoro sword aura (green)
]


def vfx_textures():
    from PIL import ImageDraw
    d = os.path.join(RP, "textures", "entity", "vfx")
    os.makedirs(d, exist_ok=True)
    for i, (core, edge) in enumerate(VFX_COLORS):
        core = tuple(int(edge[k] + (255 - edge[k]) * 0.5) for k in range(3))  # tinted core, not pure white
        img = Image.new("RGBA", (32, 32))
        px = img.load()
        for y in range(32):
            for x in range(32):
                r = max(abs(x - 15.5), abs(y - 15.5)) / 16.0  # 0 centre .. 1 edge
                t = min(1.0, r ** 1.1)
                c = tuple(int(core[k] + (edge[k] - core[k]) * t) for k in range(3))
                # streaks of brighter energy
                if (x + y * 3) % 11 == 0:
                    c = tuple(min(255, int(v * 1.15) + 20) for v in c)
                px[x, y] = c + (int(255 * (1 - 0.55 * t)),)
        img.save(os.path.join(d, f"vfx_{i}.png"))
    # particle textures: ring (shockwave) and 4-point star (impact flash)
    ring = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    rp = ring.load()
    for y in range(32):
        for x in range(32):
            dd = ((x - 15.5) ** 2 + (y - 15.5) ** 2) ** 0.5
            a = max(0.0, 1 - abs(dd - 13) / 3.0)
            rp[x, y] = (255, 255, 255, int(255 * a))
    ring.save(os.path.join(RP, "textures", "particle", "ab_ring.png"))
    star = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
    sp = star.load()
    for y in range(32):
        for x in range(32):
            dx, dy = abs(x - 15.5) / 16, abs(y - 15.5) / 16
            a = max(0.0, 1 - (dx * dy) ** 0.5 * 4 - (dx * dx + dy * dy) * 0.6)
            sp[x, y] = (255, 255, 255, int(255 * min(1, a)))
    star.save(os.path.join(RP, "textures", "particle", "ab_star.png"))


def _face_uv(size=32):
    f = {"uv": [0, 0], "uv_size": [size, size]}
    return {k: dict(f) for k in ("north", "south", "east", "west", "up", "down")}


def _sphere_slices(r, n, yaws, uv):
    """A round ball out of n horizontal slices (each a square prism) copied at several yaw angles."""
    import math as _m
    cubes = []
    h = 2 * r / n
    for i in range(n):
        y0 = -r + i * h
        ym = y0 + h / 2
        w = 2 * _m.sqrt(max(r * r - ym * ym, 0)) * 0.94 + 0.2
        w = round(w, 3)
        for yaw in yaws:
            c = {"origin": [-w / 2, round(y0, 3), -w / 2], "size": [w, round(h, 3), w], "uv": uv}
            if yaw:
                c["rotation"] = [0, yaw, 0]
                c["pivot"] = [0, 0, 0]
            cubes.append(c)
    return cubes


def vfx_geometry():
    uv = _face_uv()
    beam = {
        "description": {"identifier": "geometry.ab.vfx_beam", "texture_width": 32, "texture_height": 32,
                        "visible_bounds_width": 128, "visible_bounds_height": 128, "visible_bounds_offset": [0, 0, 0]},
        "bones": [
            {"name": "root", "pivot": [0, 0, 0]},
            {"name": "shaft", "parent": "root", "pivot": [0, 0, 0], "cubes": [
                {"origin": [-2, -2, -16], "size": [4, 4, 16], "uv": uv},
            ]},
            {"name": "outer_shaft", "parent": "root", "pivot": [0, 0, 0], "cubes": [
                {"origin": [-5, -5, -16], "size": [10, 10, 16], "uv": uv},
                {"origin": [-5, -5, -16], "size": [10, 10, 16], "uv": uv, "rotation": [0, 0, 45], "pivot": [0, 0, 0]},
            ]},
            {"name": "spiral", "parent": "root", "pivot": [0, 0, 0], "cubes": [
                {"origin": [-7.5, -0.75, -16], "size": [1.5, 1.5, 16], "uv": uv},
                {"origin": [6, -0.75, -16], "size": [1.5, 1.5, 16], "uv": uv},
                {"origin": [-0.75, 6, -16], "size": [1.5, 1.5, 16], "uv": uv},
                {"origin": [-0.75, -7.5, -16], "size": [1.5, 1.5, 16], "uv": uv},
            ]},
            {"name": "muzzle", "parent": "root", "pivot": [0, 0, 0], "cubes": [
                {"origin": [-6, -6, -6], "size": [12, 12, 12], "uv": uv},
                {"origin": [-6, -6, -6], "size": [12, 12, 12], "uv": uv, "rotation": [45, 45, 0], "pivot": [0, 0, 0]},
            ]},
        ],
    }
    orb = {
        "description": {"identifier": "geometry.ab.vfx_orb", "texture_width": 32, "texture_height": 32,
                        "visible_bounds_width": 64, "visible_bounds_height": 64, "visible_bounds_offset": [0, 0, 0]},
        "bones": [
            {"name": "root", "pivot": [0, 0, 0]},
            {"name": "core", "parent": "root", "pivot": [0, 0, 0], "cubes": _sphere_slices(4, 8, (0, 30, 60), uv)},
            {"name": "outer_shell", "parent": "root", "pivot": [0, 0, 0], "cubes": _sphere_slices(8, 6, (0, 45), uv)},
        ],
    }
    slash = {
        "description": {"identifier": "geometry.ab.vfx_slash", "texture_width": 32, "texture_height": 32,
                        "visible_bounds_width": 64, "visible_bounds_height": 64, "visible_bounds_offset": [0, 0, 0]},
        "bones": [
            {"name": "root", "pivot": [0, 0, 0]},
            {"name": "blade", "parent": "root", "pivot": [0, 0, 0], "cubes": [
                {"origin": [-10, -0.3, -1.5], "size": [20, 0.6, 3], "uv": uv},
                {"origin": [-16, -0.25, -1], "size": [8, 0.5, 2], "uv": uv, "rotation": [0, -18, 0], "pivot": [-9, 0, 0]},
                {"origin": [8, -0.25, -1], "size": [8, 0.5, 2], "uv": uv, "rotation": [0, 18, 0], "pivot": [9, 0, 0]},
            ]},
            {"name": "outer_glow", "parent": "root", "pivot": [0, 0, 0], "cubes": [
                {"origin": [-12, -0.6, -2.5], "size": [24, 1.2, 5], "uv": uv},
            ]},
        ],
    }
    return {"format_version": "1.12.0", "minecraft:geometry": [beam, orb, slash]}


def build_vfx():
    vfx_textures()
    with open(os.path.join(RP, "models", "entity", "vfx.geo.json"), "w") as f:
        json.dump(vfx_geometry(), f, indent=1)
    bp = {
        "format_version": "1.21.60",
        "minecraft:entity": {
            "description": {
                "identifier": "ab:vfx", "is_spawnable": False, "is_summonable": True,
                "properties": {
                    "ab:kind": {"type": "int", "range": [0, 2], "default": 0, "client_sync": True},
                    "ab:color": {"type": "int", "range": [0, len(VFX_COLORS) - 1], "default": 0, "client_sync": True},
                    "ab:len": {"type": "float", "range": [0, 80], "default": 0, "client_sync": True},
                    "ab:size": {"type": "float", "range": [0, 40], "default": 1, "client_sync": True},
                    "ab:pitch": {"type": "float", "range": [-90, 90], "default": 0, "client_sync": True},
                },
            },
            "components": {
                "minecraft:type_family": {"family": ["ab_vfx", "inanimate"]},
                "minecraft:collision_box": {"width": 0.01, "height": 0.01},
                "minecraft:physics": {"has_gravity": False, "has_collision": False},
                "minecraft:pushable": {"is_pushable": False, "is_pushable_by_piston": False},
                "minecraft:damage_sensor": {"triggers": [{"cause": "all", "deals_damage": "no"}]},
                "minecraft:health": {"value": 1, "max": 1},
                "minecraft:knockback_resistance": {"value": 1},
                "minecraft:fire_immune": True,
            },
        },
    }
    with open(os.path.join(BP, "entities", "vfx.json"), "w") as f:
        json.dump(bp, f, indent=1)
    client = {
        "format_version": "1.10.0",
        "minecraft:client_entity": {
            "description": {
                "identifier": "ab:vfx",
                "materials": {"glow": "entity_alphablend", "blend": "entity_alphablend"},
                "textures": {f"c{i}": f"textures/entity/vfx/vfx_{i}" for i in range(len(VFX_COLORS))},
                "geometry": {"beam": "geometry.ab.vfx_beam", "orb": "geometry.ab.vfx_orb", "slash": "geometry.ab.vfx_slash"},
                "animations": {"beam": "animation.ab.vfx_beam", "orb": "animation.ab.vfx_orb", "slash": "animation.ab.vfx_slash"},
                "scripts": {"animate": [{"beam": "query.property('ab:kind') == 0"}, {"orb": "query.property('ab:kind') == 1"},
                                        {"slash": "query.property('ab:kind') == 2"}]},
                "render_controllers": ["controller.render.ab.vfx"],
            }
        },
    }
    with open(os.path.join(RP, "entity", "vfx.entity.json"), "w") as f:
        json.dump(client, f, indent=1)
    rc_path = os.path.join(RP, "render_controllers", "ab.render_controllers.json")
    rc = json.load(open(rc_path))
    rc["render_controllers"]["controller.render.ab.vfx"] = {
        "arrays": {
            "textures": {"Array.c": [f"Texture.c{i}" for i in range(len(VFX_COLORS))]},
            "geometries": {"Array.g": ["Geometry.beam", "Geometry.orb", "Geometry.slash"]},
        },
        "geometry": "Array.g[query.property('ab:kind')]",
        "materials": [{"*": "Material.glow"}, {"outer*": "Material.blend"}],
        "textures": ["Array.c[query.property('ab:color')]"],
        "ignore_lighting": True,
    }
    json.dump(rc, open(rc_path, "w"), indent=1)
    an_path = os.path.join(RP, "animations", "ab.animation.json")
    an = json.load(open(an_path))
    L, W = "query.property('ab:len')", "query.property('ab:size')"
    an["animations"]["animation.ab.vfx_beam"] = {"loop": True, "bones": {
        "root": {"rotation": ["query.property('ab:pitch')", 0, 0]},
        "shaft": {"scale": [W, W, L]},
        "outer_shaft": {"scale": [W, W, L], "rotation": [0, 0, "query.life_time * 360.0"]},
        "spiral": {"scale": [W, W, L], "rotation": [0, 0, "-query.life_time * 900.0"]},
        "muzzle": {"scale": [f"{W} * (1.0 + math.sin(query.life_time * 1800.0) * 0.12)"] * 3,
                   "rotation": [0, "query.life_time * 500.0", 0]},
    }}
    an["animations"]["animation.ab.vfx_slash"] = {"loop": True, "bones": {
        "root": {"rotation": ["query.property('ab:pitch')", 0, "query.property('ab:len') * 4.5"]},
        "blade": {"scale": [W, W, W]},
        "outer_glow": {"scale": [f"{W} * (1.0 + math.sin(query.life_time * 2000.0) * 0.1)", W, W]},
    }}
    an["animations"]["animation.ab.vfx_orb"] = {"loop": True, "bones": {
        "core": {"scale": [f"{W} * 0.9"] * 3, "rotation": ["query.life_time * 300.0", "query.life_time * 420.0", 0]},
        "outer_shell": {"scale": [f"{W} * (1.0 + math.sin(query.life_time * 1500.0) * 0.06)"] * 3,
                        "rotation": [0, "-query.life_time * 260.0", "query.life_time * 180.0"]},
    }}
    json.dump(an, open(an_path, "w"), indent=1)


def build_egg_icons():
    """Spawn eggs show the fighter's real model (tools/egg_art, rendered from the models) on a badge in its colours."""
    import models
    data = {"ab_kill_stick": {"textures": "textures/items/kill_stick"},
            "ab_team_stick": {"textures": "textures/items/team_stick"},
            "ab_arena_builder": {"textures": "textures/items/arena_builder"},
            "ab_boss_crown": {"textures": "textures/items/boss_crown"},
            "ab_tournament_trophy": {"textures": "textures/items/tournament_trophy"}}
    idir = os.path.join(RP, "textures", "items")
    art = os.path.join(os.path.dirname(os.path.abspath(__file__)), "egg_art")
    for ch, forms in models.FORMS.items():
        base = tuple(int(FIGHTERS[ch]["egg"][0][i:i + 2], 16) for i in (1, 3, 5)) if ch in FIGHTERS else (90, 90, 90)
        edge = tuple(int(FIGHTERS[ch]["egg"][1][i:i + 2], 16) for i in (1, 3, 5)) if ch in FIGHTERS else (40, 40, 40)
        pf = os.path.join(art, f"{ch}.png")
        if os.path.exists(pf):  # the fighter's real model (head, hair, shoulders) on a badge in its colours, 64x64
            N = 64
            icon = Image.new("RGBA", (N, N), (0, 0, 0, 0))
            for y in range(N):
                for x in range(N):
                    dx, dy = abs(x - 31.5), abs(y - 31.5)
                    rr = max(0.0, dx - 22) ** 2 + max(0.0, dy - 22) ** 2
                    if rr <= 9.5 ** 2:
                        k = 0.55 + 0.45 * (1 - y / N)
                        rim = rr > 8 ** 2 or max(dx, dy) > 30
                        icon.putpixel((x, y), (shade(edge, 0.6) if rim else tuple(int(c * k) for c in shade(base, 0.85))) + (255,))
            por = Image.open(pf).convert("RGBA").resize((62, 62), Image.LANCZOS)
            icon.alpha_composite(por, (1, 2))
            icon.save(os.path.join(idir, f"egg_{ch}.png"))
            data[f"ab_egg_{ch}"] = {"textures": f"textures/items/egg_{ch}"}
            continue
        src = HEADS[(ch, "eyes" if ch == "gojo" else forms[0])].convert("RGBA")
        if src.width != src.height:  # style-2 faces are wider than tall: keep the aspect, show the eyes
            k = min(26 / src.width, 26 / src.height)
            fw, fh = max(1, round(src.width * k)), max(1, round(src.height * k))
            face = Image.new("RGBA", (26, 26), (0, 0, 0, 0))
            face.paste(src.resize((fw, fh), Image.LANCZOS), ((26 - fw) // 2, (26 - fh) // 2))
        else:
            face = src.resize((26, 26), Image.NEAREST)
        icon = Image.new("RGBA", (32, 32), (0, 0, 0, 0))
        for y in range(32):
            for x in range(32):
                dx, dy = abs(x - 15.5), abs(y - 15.5)
                if max(dx, dy) <= 15.5 and (dx + dy) <= 27:
                    icon.putpixel((x, y), (shade(edge, 0.55) if max(dx, dy) > 14.5 or dx + dy > 26 else base) + (255,))
        icon.paste(face, (3, 3), face)
        icon.save(os.path.join(idir, f"egg_{ch}.png"))
        data[f"ab_egg_{ch}"] = {"textures": f"textures/items/egg_{ch}"}
    with open(os.path.join(RP, "textures", "item_texture.json"), "w") as f:
        json.dump({"resource_pack_name": "anime_battles", "texture_name": "atlas.items", "texture_data": data}, f, indent=1)


if __name__ == "__main__":
    join_animations()
    build_entities()
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    HEADS.update(build_characters())
    build_vfx()
    import domains_proto  # PROTOTYPE: the Unlimited Void as a 3D effect entity (branch domains-proto only)
    domains_proto.write(os.path.dirname(BP))
    domains_proto.purple_write(os.path.dirname(BP))
    import orb_fx  # Gojo's Blue and Red on their own, Itadori's blood: painted effect entities
    orb_fx.write(os.path.dirname(BP))
    build_icons()
    build_egg_icons()
    split_animations()
    validate_json()
    print("built", build_zip())
