"""W4 (2.8.x): the Dragon Ball round. Everything lives here so the four parallel agents merge cleanly; tools/build.py
only calls patch() (one line, next to audit_a).

patch(FIGHTERS, CHAR_ANIMS)
  vegeta   "ssbe"  Super Saiyan Blue Evolution, inserted at form index 5 (Ultra Ego moves to 6): Vegeta's own model
                   with the darker, deeper blue hair and eyes of the Evolution (the aura and its electricity are drawn
                   in game, BP/scripts/main.js W4 block)
  jiren    "full"  Full Power: the upper half of the Pride Trooper suit is torn away - bare, heavily muscled grey torso
                   and shoulders, rags of red and charcoal cloth hanging at the waist and the shoulder seams; the long
                   white gloves, the charcoal pants, the belt and the tall white boots stay intact. The red aura is the
                   game's energy aura (ab:aura), never painted on the skin.
  beerus / whis    line and shading detail over the existing models (cel shading, folds, ornaments)
  kestrel          a new, original fighter of this add-on (not from any series): a lone ki marksman of the Dragon
                   Ball power tier - see kestrel() below
"""
import math

import models as M
import sculpt as SC
from models import SIDES, _put, both_arms, both_legs, base_body, dark, head_paint, layered, light, lines, mix, solid

# ===================================================================== Vegeta: Super Saiyan Blue Evolution
# The Evolution's hair is a darker, more saturated royal blue than Blue's sky-cyan (40, 176, 255); the eyes too.
SSBE_HAIR = (26, 92, 222)
SSBE_IRIS = (18, 60, 190)


def _vegeta_ssbe(prev_build):
    ob, oh = M.vegeta_body, M.vegeta_hair
    M.vegeta_body = lambda m, hair, iris: ob(m, SSBE_HAIR, SSBE_IRIS)
    M.vegeta_hair = lambda m, hair: oh(m, SSBE_HAIR)
    try:
        return prev_build("vegeta", "ssb")
    finally:
        M.vegeta_body, M.vegeta_hair = ob, oh


# ===================================================================== Jiren: Full Power, the suit torn
def _jiren_full(prev_build):
    import chars_v21a as A
    from chars_extra import region
    m = prev_build("jiren", "full")
    skin = A.JIR_SKIN
    sr = M.ramp(skin)
    sh, sh2, hi = mix(sr[1], sr[2], 0.45), sr[1], light(skin, 0.18)

    def torso_bare(face, px, w, h, base):
        """bare muscled torso: pecs, the sternum line, a six-pack, obliques; the back: shoulder blades and spine"""
        if face == "north":
            for y in range(int(h * 0.12), int(h * 0.42)):         # the pectorals: a shadow under each, lit on top
                for x in range(int(w * 0.08), int(w * 0.47)):
                    u = (x + 0.5) / w
                    v = (y + 0.5) / h
                    if v > 0.36 - abs(u - 0.28) * 0.25:
                        _put(px, w, h, x, y, sh); _put(px, w, h, w - 1 - x, y, sh)
                    elif v < 0.17:
                        _put(px, w, h, x, y, hi); _put(px, w, h, w - 1 - x, y, hi)
            for y in range(int(h * 0.1), int(h * 0.95)):           # the sternum / linea alba
                _put(px, w, h, w // 2, y, sh2)
            for k in range(3):                                      # three rows of abs
                y = int(h * (0.55 + 0.12 * k))
                for x in range(int(w * 0.22), int(w * 0.78)):
                    _put(px, w, h, x, y, sh)
            for y in range(int(h * 0.48), h):                       # obliques: the flanks in shade
                for x in range(0, max(1, int(w * 0.1))):
                    _put(px, w, h, x, y, sh2); _put(px, w, h, w - 1 - x, y, sh2)
        elif face == "south":
            for y in range(int(h * 0.12), int(h * 0.5)):            # shoulder blades
                for x in (int(w * 0.25), int(w * 0.75)):
                    _put(px, w, h, x, y, sh)
            for y in range(int(h * 0.1), h):
                _put(px, w, h, w // 2, y, sh2)                       # the spine
        elif face in ("east", "west"):
            for y in range(int(h * 0.5), h):
                _put(px, w, h, w // 2, y, sh)

    def rags(face, px, w, h, base):
        """the torn hem of the suit round the waist: charcoal and red rags in a jagged edge"""
        if face in ("up", "down"):
            return
        for x in range(w):
            top = int(h * (0.25 + 0.35 * ((x * 37 % 11) / 10.0)))
            for y in range(0, top):
                px[x, y] = (0, 0, 0, 0)
            if 0 < top < h:
                _put(px, w, h, x, top, dark(A.JIR_BLACK, 0.7))
        for x in range(1, w, 3):                                    # a few strips of the red panel left on the cloth
            for y in range(int(h * 0.62), h - 1):
                if (x // 3) % 2 == 0:
                    _put(px, w, h, x, y, A.JIR_RED if face in ("north", "east") else dark(A.JIR_RED, 0.86))

    bare = layered(skin, [torso_bare], grain=0.0)
    arm_bare = layered(skin, [lines((SIDES, [[(0.5, 0.08), (0.45, 0.55)]]), sh)], grain=0.0)
    keep = []
    for c in m.cubes:
        b, fr, sz = c["bone"], c["frm"], c["size"]
        if b == "body" and sz == [8, 12, 4] and fr == [-4, 12, -2]:
            c["paint"] = bare                                       # the inner torso
        elif b == "body" and sz == [9.25, 9, 5] and abs(fr[1] - 15.0) < 0.01:
            c["paint"] = bare                                       # the broad chest shell (was the red-on-charcoal suit)
        elif b in ("rightArm", "leftArm") and sz == [4, 12, 4] and fr[1] == 12:
            c["paint"] = layered(skin, [region((0, 0.6, 1, 1), A.JIR_WHITE), region((0, 0.58, 1, 0.62), (206, 206, 216))])
        elif b in ("rightArm", "leftArm") and abs(fr[1] - 18.4) < 0.01:
            c["paint"] = arm_bare                                   # the deltoids: bare now (the red sleeves are gone)
        keep.append(c)
    m.cubes[:] = keep
    # the rags of the suit hanging over the belt, front and back, and a torn strip at each shoulder seam
    m.box("body", [-4.7, 10.4, -2.75], [9.4, 3.4, 5.5], layered(A.JIR_BLACK, [rags], grain=0.0))
    for s_ in (1, -1):
        m.box("body", [s_ * 4.6 - (1.0 if s_ > 0 else 0.0), 22.6, -2.4], [1.0, 1.4, 4.8],
              layered(A.JIR_RED, [lines((SIDES, [[(0, 1), (0.5, 0.3), (1, 1)]]), dark(A.JIR_RED, 0.6))], grain=0.0))
    return m


# ===================================================================== Beerus and Whis: anime-style line and shading
def _wrap(paint, extra):
    def p(face, img):
        paint(face, img)
        extra(face, img)
    return p


def _ink_rect(img, x0, y0, x1, y1, col):
    px = img.load()
    w, h = img.size
    for y in range(max(0, y0), min(h, y1)):
        for x in range(max(0, x0), min(w, x1)):
            if px[x, y][3]:
                px[x, y] = tuple(col) + (255,)


def _cel(col, depth=0.78, line=0.55, bottom=True, sides=True):
    """cel shading for a box face: a darker band down the right/bottom side and a fine ink line at the edge"""
    def ex(face, img):
        if face in ("up", "down"):
            return
        w, h = img.size
        if w < 3 or h < 3:
            return
        sh, ink = dark(col, depth), dark(col, line)
        if sides:
            bw = max(1, w // 5)
            _ink_rect(img, w - bw, 0, w, h, sh) if face in ("north", "east") else _ink_rect(img, 0, 0, bw, h, sh)
            _ink_rect(img, w - 1, 0, w, h, ink) if face in ("north", "east") else _ink_rect(img, 0, 0, 1, h, ink)
        if bottom:
            _ink_rect(img, 0, h - max(1, h // 10), w, h, sh)
    return ex


BEERUS_SKIN = (150, 125, 160)


def _beerus_detail(m, form):
    skin = BEERUS_SKIN
    sh, ink = (112, 88, 130), (62, 44, 78)
    gold, gold_d, gold_l = (235, 190, 40), (176, 128, 22), (255, 226, 110)
    pants = (30, 145, 205)
    for c in m.cubes:
        b, sz, fr = c["bone"], c["size"], c["frm"]
        if b == "head" and sz == [8, 8, 8]:
            def face(face, img, _p=c["paint"]):
                if face != "north":
                    if face in ("east", "west"):        # the jaw's shading and the soft line of the cheek on the sides
                        w, h = img.size
                        _ink_rect(img, 0, int(h * 0.8), w, h, sh)
                    if face == "south":                 # the back of the skull: a darker crown
                        w, h = img.size
                        _ink_rect(img, 0, 0, w, int(h * 0.2), sh)
                    return
                w, h = img.size
                k = w / 32.0
                P = lambda x, y, col: _ink_rect(img, int(x * k), int(y * k), int((x + 1) * k), int((y + 1) * k), col)
                for y in range(13, 24):                 # the deep purple shadow of the eye sockets and the cheekbones
                    for x in (5, 26):
                        P(x, y, sh)
                for x in range(6, 14):                  # the heavy dark eyeshadow over each eye (his purple-black lids)
                    P(x, 15, ink); P(31 - x, 15, ink)
                for x in range(4, 8):                   # the long liner flick toward the temples
                    P(x, 14 + (7 - x) // 2, ink); P(31 - x, 14 + (7 - x) // 2, ink)
                for x in range(12, 20):                 # the muzzle: lighter cat cheeks round the nose, a line down to the lip
                    P(x, 22, mix(skin, (255, 255, 255), 0.12))
                P(15, 22, ink); P(16, 22, ink); P(15, 23, sh); P(16, 23, sh)
                for x in range(9, 23):                  # the cheek line from the nose out (his feline cheeks)
                    if x < 13 or x > 18:
                        P(x, 24 - abs(x - 16) // 4, sh)
                for y in range(28, 32):                 # the chin's shadow
                    for x in range(9, 23):
                        P(x, y, sh) if y > 29 else None
            c["paint"] = _wrap(c["paint"], face)
        elif b == "body" and sz == [8, 12, 4]:          # the bare torso: pecs, ribs, abs in purple shade
            def tor(face, img):
                w, h = img.size
                if face == "north":
                    for y in range(int(h * 0.42), int(h * 0.48)):
                        _ink_rect(img, int(w * 0.12), y, int(w * 0.88), y + 1, sh)
                    for k in range(3):
                        y = int(h * (0.55 + 0.11 * k))
                        _ink_rect(img, int(w * 0.28), y, int(w * 0.72), y + 1, sh)
                    _ink_rect(img, w // 2, int(h * 0.36), w // 2 + 1, int(h * 0.95), sh)
                    _ink_rect(img, 0, 0, max(1, w // 10), h, sh); _ink_rect(img, w - max(1, w // 10), 0, w, h, sh)
                elif face == "south":
                    _ink_rect(img, w // 2, int(h * 0.3), w // 2 + 1, h, sh)
            c["paint"] = _wrap(c["paint"], tor)
        elif b in ("rightArm", "leftArm") and sz == [4, 12, 4]:
            def armd(face, img):
                if face in ("up", "down"):
                    return
                w, h = img.size
                _ink_rect(img, 0, int(h * 0.3), w, int(h * 0.3) + 1, gold_l)        # bright rim on the upper bands
                _ink_rect(img, 0, int(h * 0.36) - 1, w, int(h * 0.36), gold_d)
                _ink_rect(img, 0, int(h * 0.76), w, int(h * 0.76) + 1, gold_l)
                _ink_rect(img, 0, int(h * 0.86) - 1, w, int(h * 0.86), gold_d)
                for x in range(1, w, 3):                                             # the bands' engraved dots
                    _ink_rect(img, x, int(h * 0.81), x + 1, int(h * 0.81) + 1, (40, 140, 200))
                _ink_rect(img, int(w * 0.45), int(h * 0.42), int(w * 0.45) + 1, int(h * 0.72), sh)  # the forearm muscle
            c["paint"] = _wrap(c["paint"], armd)
        elif b in ("rightLeg", "leftLeg") and sz[0] >= 4.75 and sz[1] >= 9:          # the baggy pants: folds and a gold hem
            def pnt(face, img):
                if face in ("up", "down"):
                    return
                w, h = img.size
                pd = dark(pants, 0.62)
                for k, x in enumerate((int(w * 0.25), int(w * 0.55), int(w * 0.8))):
                    for y in range(int(h * 0.15), int(h * 0.95)):
                        if (y + k * 3) % 7 < 5:
                            _ink_rect(img, x + (y // 9) % 2, y, x + 1 + (y // 9) % 2, y + 1, pd)
                _ink_rect(img, 0, h - 2, w, h, gold)
                _ink_rect(img, 0, h - 3, w, h - 2, gold_d)
            c["paint"] = _wrap(c["paint"], pnt)
        elif b == "head" and sz == [0.75, 1.5, 0.75]:
            pass
    # the earrings: a gold ring with a blue stone under each ear lobe; a gold ear cuff at each ear's base
    for s_ in (1, -1):
        x = s_ * 4.2 - 0.35
        SC.box_at(m, "head", [x + 0.35, 24.6, -0.15], [0.9, 0.5, 0.9], SC.swatch(gold))
        SC.box_at(m, "head", [x + 0.35, 24.05, -0.15], [0.55, 0.55, 0.55], SC.swatch((40, 150, 220)))
    for c in m.cubes:  # the usekh collar's diamonds and the sash get a fine ink outline
        if c["bone"] == "body" and c["size"] in ([9.5, 3.5, 5.5], [9.75, 3.5, 5.5], [9.5, 3.75, 5.5]):
            c["paint"] = _wrap(c["paint"], _cel((40, 190, 200), 0.7, 0.45, bottom=False))


WHIS_SKIN = (130, 190, 205)


def _whis_detail(m, form):
    angel = form == "angel"
    skin = WHIS_SKIN
    sh, ink = dark(skin, 0.78), (30, 44, 60)
    robe = (125, 25, 45)
    rd, rl = dark(robe, 0.66), light(robe, 0.18)
    for c in m.cubes:
        b, sz = c["bone"], c["size"]
        if b == "head" and sz == [8, 8, 8]:
            def face(face, img):
                w, h = img.size
                if face != "north":
                    if face in ("east", "west"):
                        _ink_rect(img, 0, int(h * 0.82), w, h, sh)
                    return
                k = w / 32.0
                P = lambda x, y, col: _ink_rect(img, int(x * k), int(y * k), int((x + 1) * k), int((y + 1) * k), col)
                for x in range(6, 14):          # the long dark lashes over his half-closed eyes, flicking out
                    P(x, 15, ink); P(31 - x, 15, ink)
                P(5, 14, ink); P(26, 14, ink)
                for x in range(7, 13):          # violet eyeshadow above the lid
                    P(x, 14, (120, 90, 170)); P(31 - x, 14, (120, 90, 170))
                for y in (19, 20):              # the soft shadow under each eye and down the cheek
                    for x in (6, 7, 24, 25):
                        P(x, y, sh)
                for y in range(18, 23):         # the thin straight nose
                    P(16, y, sh)
                P(15, 23, sh)
                for x in range(13, 19):         # his lavender lips with a darker line between them
                    P(x, 25, (160, 112, 182))
                for x in range(14, 18):
                    P(x, 26, (120, 80, 140))
                for y in range(28, 32):
                    for x in range(10, 22):
                        P(x, y, sh) if y > 29 else None
            c["paint"] = _wrap(c["paint"], face)
        elif b == "body" and sz == [8, 12, 4]:
            def tor(face, img):  # the black cuirass: a white rim and a raised central ridge; the robe's fold lines below
                w, h = img.size
                if face in ("north", "south"):
                    _ink_rect(img, w // 2, int(h * 0.08), w // 2 + 1, int(h * 0.5), (70, 70, 86))
                    for x in range(int(w * 0.1), int(w * 0.9), 3):
                        _ink_rect(img, x, int(h * 0.62), x + 1, h, rd)
                    _ink_rect(img, 0, int(h * 0.58), w, int(h * 0.58) + 1, (240, 200, 90))    # a gold seam under the cuirass
            c["paint"] = _wrap(c["paint"], tor)
        elif b in ("rightArm", "leftArm") and sz == [4, 12, 4]:
            def armd(face, img):
                if face in ("up", "down"):
                    return
                w, h = img.size
                for y in range(int(h * 0.36), int(h * 0.86), 4):    # the robe sleeve's folds, lit and shaded
                    _ink_rect(img, 0, y, w, y + 1, rd)
                    _ink_rect(img, 0, y + 1, w, y + 2, rl)
                _ink_rect(img, 0, int(h * 0.84), w, int(h * 0.88), (240, 240, 240))       # the white cuff
            c["paint"] = _wrap(c["paint"], armd)
        elif b == "body" and sz[1] >= 9 and abs(c["frm"][1] - 2.0) < 0.01:   # the robe skirt: a diamond pattern and its hem
            def skirt(face, img):
                if face in ("up", "down"):
                    return
                w, h = img.size
                for y in range(2, h - 3, 6):
                    for x in range(2 + (y // 6) % 2 * 3, w - 1, 6):
                        _ink_rect(img, x, y, x + 1, y + 1, (60, 120, 190))           # small blue diamonds (the robe's dots)
                        _ink_rect(img, x - 1, y + 1, x + 2, y + 2, (60, 120, 190))
                        _ink_rect(img, x, y + 2, x + 1, y + 3, (60, 120, 190))
                _ink_rect(img, 0, h - 3, w, h - 1, (230, 230, 236))                   # the white hem band
                _ink_rect(img, 0, h - 1, w, h, rd)
                for x in range(1, w, 4):
                    _ink_rect(img, x, int(h * 0.1), x + 1, h - 3, rd)
            c["paint"] = _wrap(c["paint"], skirt)
    # the halo ring: a second, inner ring of light so it reads as one glowing band round his neck
    halo = SC.swatch((200, 245, 255) if angel else (150, 225, 255), 240)
    for k in range(16):
        a = 2 * math.pi * (k + 0.5) / 16
        x, z = math.cos(a) * 6.2, math.sin(a) * 5.2
        m.box("body", [x - 0.5, 23.8, z - 0.5], [1.0, 0.4, 1.0], halo, rot=[0, -math.degrees(a), 0], pivot=[x, 24.0, z])
    # the staff: a dark grip band and a gold collar under the ring head
    SC.box_at(m, "rightArm", [6.05, 13.0, 0.0], [0.8, 2.0, 0.8], SC.swatch((60, 60, 74)))
    SC.box_at(m, "rightArm", [6.05, 31.6, 0.0], [0.9, 0.6, 0.9], SC.swatch((236, 196, 80)))


# ===================================================================== Kestrel (original fighter)
# Kestrel, "the Last Marksman": an original character of this add-on, not taken from any series. The last of a
# people of sharpshooters whose world went dark; he fights alone, from far away, with ki bullets he fires from his
# fingertips and a hawk-lens - a golden glass monocle over his LEFT eye - that reads a target's ki from across the
# arena. A Dragon Ball-tier fighter (the Dragon Ball rules apply to him, docs/PLAN_NEXT.md section 6).
# Look: warm bronze skin, long silver-white hair swept straight back into a low tail, a sand-coloured wrap-scarf
# round neck and shoulders, a deep-teal sleeveless bodysuit, a brown leather bandolier across the chest with brass
# rounds, fingerless brown gloves, charcoal trousers with knee guards, tall brown boots. His ki is teal.
# Forms: 0 Marksman, 1 Lens Unsealed (the lens burns gold, teal aura), 2 Last Flight (his whole life's ki burns at
# once: white-teal aura, the hair's tips glow teal, the scarf's ends flare).
KS_SKIN = (184, 126, 90)
KS_HAIR = (232, 234, 240)
KS_SUIT, KS_SCARF, KS_LEATHER = (22, 92, 96), (204, 180, 132), (112, 72, 44)
KS_BRASS, KS_TROUSER, KS_BOOT, KS_LENS = (214, 170, 72), (52, 54, 62), (92, 60, 38), (255, 196, 48)
KS_TEAL = (40, 220, 200)

M.FACE32.update({
    "kestrel": dict(eye="narrow", brow="sharp", mouth="neutral", marks=["kestrel_lens"]),
    "kestrel_unsealed": dict(eye="narrow", brow="sharp", mouth="neutral", marks=["kestrel_lens", "kestrel_lens_glow"]),
    "kestrel_flight": dict(eye="narrow", brow="sharp", mouth="neutral", marks=["kestrel_lens", "kestrel_lens_glow", "kestrel_scar_glow"]),
})


def _register_marks():
    from chars_new22 import mark

    @mark("kestrel_lens")
    def _lens(F):
        """the hawk-lens over his LEFT eye (x >= 16 on the face): a round gold-rimmed glass, its strap running back over
        the temple; a thin old scar down through his right brow"""
        rim, glass = (150, 110, 40), (240, 200, 120)
        for x, y in ((19, 14), (20, 14), (21, 14), (22, 14), (23, 14), (18, 15), (24, 15), (18, 16), (24, 16), (18, 17), (24, 17),
                     (18, 18), (24, 18), (18, 19), (24, 19), (19, 20), (20, 20), (21, 20), (22, 20), (23, 20)):
            F.put(x, y, rim)
        for y in range(15, 20):
            for x in range(19, 24):
                if F.get(x, y) != (20, 12, 14) or not F.open:
                    F.put(x, y, mix(F.get(x, y), glass, 0.55))
        F.put(20, 15, (255, 250, 230)); F.put(21, 15, (255, 250, 230))
        for x in range(25, 32):
            F.put(x, 16, (60, 44, 30))                       # the strap toward his ear
        for y in range(11, 16):
            F.put(9, y, mix(F.sr[1], (120, 70, 60), 0.5))   # the scar through his right brow

    @mark("kestrel_lens_glow")
    def _lens_glow(F):
        for y in range(15, 20):
            for x in range(19, 24):
                F.put(x, y, KS_LENS if (x + y) % 3 else (255, 240, 180))
        F.put(21, 17, (255, 255, 255))

    @mark("kestrel_scar_glow")
    def _scar_glow(F):
        for y in range(11, 16):
            F.put(9, y, (120, 255, 235))


def _kestrel_hair(m, c, glow=None):
    hp = M.hair_paint(c)
    tip = M.hair_paint(glow) if glow else hp
    m.box("hair", [-4.25, 29.6, -4.25], [8.5, 2.9, 8.5], hp)                  # the cap of hair, combed straight back
    m.box("hair", [-4.5, 26.0, -1.0], [9.0, 5.0, 5.5], hp)                    # the sides, swept behind the ears
    m.box("hair", [-4.0, 24.0, 2.5], [8.0, 8.0, 2.0], hp)                     # the back
    for x, l in ((-2.6, 7.0), (-0.9, 7.5), (0.9, 7.5), (2.6, 7.0)):          # swept-back locks lying over the crown
        m.strand([x, 31.9, -3.8], [x * 0.03, 0.12, 1], l, 2.4, hp, bend=(0, -0.12, 0), thick=0.6)
    m.mirror_strand([3.9, 30.6, -2.6], [0.25, 0.0, 1], 6.0, 2.0, hp, bend=(0, -0.15, 0), thick=0.6)
    m.strand([0, 27.0, 4.2], [0, -1, 0.35], 9.0, 2.6, tip, bend=(0, 0, -0.1))  # the long low tail
    m.mirror_strand([1.8, 31.6, -4.3], [0.6, -1, -0.2], 2.5, 1.5, hp, segs=2)   # two short loose strands at the brow


def kestrel(m, form):
    unsealed, flight = form in ("unsealed", "flight"), form == "flight"
    key = "kestrel_flight" if flight else "kestrel_unsealed" if unsealed else "kestrel"
    head = head_paint(KS_HAIR, (70, 120, 110), True, key)
    sd = dark(KS_SUIT, 0.68)

    def suit_front(face, px, w, h, base):  # the bodysuit's seams and a teal-lit chest plate
        if face == "north":
            for y in range(int(h * 0.1), int(h * 0.45)):
                for x in range(int(w * 0.18), int(w * 0.82)):
                    if y == int(h * 0.1) or x in (int(w * 0.18), int(w * 0.82) - 1):
                        _put(px, w, h, x, y, light(KS_SUIT, 0.3))
            for y in range(int(h * 0.5), h):
                _put(px, w, h, w // 2, y, sd)
    torso = layered(KS_SUIT, [suit_front])
    arm = layered(KS_SKIN, [lines((SIDES, [[(0.5, 0.05), (0.45, 0.5)]]), dark(KS_SKIN, 0.8))])
    leg = layered(KS_TROUSER, [lines((SIDES, [[(0.5, 0.0), (0.5, 1.0)]]), dark(KS_TROUSER, 0.7))])
    old = M.SKIN
    M.SKIN = KS_SKIN
    try:
        base_body(m, torso, arm, leg, head)
    finally:
        M.SKIN = old
    # the wrap-scarf round the neck and over both shoulders, its two ends hanging down the back
    scarf = layered(KS_SCARF, [lines((SIDES, [[(0, 0.35), (1, 0.45)], [(0, 0.7), (1, 0.8)]]), dark(KS_SCARF, 0.72))])
    m.box("body", [-4.6, 21.6, -2.7], [9.2, 2.8, 5.4], scarf)
    for x0 in (2.6, -4.6):  # the scarf draped over each shoulder
        m.box("body", [x0, 20.4, -2.5], [2.0, 1.6, 5.0], scarf)
    tail_c = KS_TEAL if flight else KS_SCARF
    end = layered(tail_c, [lines((("north", "south"), [[(0.2, 0), (0.25, 1)], [(0.75, 0), (0.7, 1)]]), dark(tail_c, 0.7))])
    m.box("body", [0.6, 13.6, 2.3], [2.2, 8.0, 0.5], end, rot=[8, 0, -6], pivot=[1.7, 21.6, 2.3])
    m.box("body", [-2.4, 15.0, 2.3], [2.0, 6.6, 0.5], end, rot=[6, 0, 8], pivot=[-1.4, 21.6, 2.3])
    # the bandolier across his chest (right shoulder to left hip), brass rounds along it, a buckle
    for k in range(7):
        y = 21.0 - k * 1.45
        x = 3.0 - k * 1.0
        m.box("body", [x - 0.7, y - 0.7, -2.55], [1.4, 1.4, 0.4], solid(KS_LEATHER), rot=[0, 0, -35], pivot=[x, y, -2.55])
        if k % 2 == 0:
            m.box("body", [x - 0.25, y - 0.25, -2.85], [0.5, 0.5, 0.35], solid(KS_BRASS))
    m.box("body", [-4.4, 11.6, -2.45], [8.8, 1.4, 4.9], layered(KS_LEATHER, [region_c((0.42, 0, 0.58, 1), KS_BRASS)]))  # the belt
    # fingerless gloves and wrist guards
    both_arms(m, [3.85, 11.9, -2.15], [4.3, 3.2, 4.3], layered(KS_LEATHER, [lines((SIDES, [[(0, 0.3), (1, 0.3)]]), dark(KS_LEATHER, 0.7))]))
    both_arms(m, [3.8, 15.0, -2.2], [4.4, 1.0, 4.4], solid(KS_BRASS))
    # knee guards and tall boots
    both_legs(m, [-0.3, 5.6, -2.6], [4.4, 1.8, 1.0], solid((70, 72, 80)))
    both_legs(m, [-0.3, 0, -2.3], [4.4, 5.2, 4.6], layered(KS_BOOT, [lines((SIDES, [[(0, 0.85), (1, 0.85)]]), dark(KS_BOOT, 0.65))]))
    both_legs(m, [0.1, 0, -3.1], [3.6, 1.4, 1.0], solid(KS_BOOT))
    _kestrel_hair(m, KS_HAIR, (150, 250, 236) if flight else None)


def region_c(box, col):
    from chars_extra import region
    return region(box, col)


# ===================================================================== hooks
NEW = {("vegeta", "ssbe"): _vegeta_ssbe, ("jiren", "full"): _jiren_full}
KESTREL_FORMS = ["base", "unsealed", "flight"]


def patch(FIGHTERS, CHAR_ANIMS):
    v = FIGHTERS["vegeta"]
    if "ssbe" not in v["geo"]:
        v["forms"].insert(5, (46, 0.42))
        v["tex"].insert(5, "ssbe")
        v["geo"].insert(5, "ssbe")
    FIGHTERS["kestrel"] = {"hp": 1000, "forms": [(24, 0.42), (34, 0.44), (48, 0.46)], "tex": list(KESTREL_FORMS),
                           "geo": list(KESTREL_FORMS), "egg": ("#165c60", "#d6b47a")}
    CHAR_ANIMS.setdefault("kestrel", [])
    _register_marks()
    if "ssbe" not in M.FORMS["vegeta"]:
        M.FORMS["vegeta"] = list(M.FORMS["vegeta"]) + ["ssbe"]
    M.FORMS["kestrel"] = list(KESTREL_FORMS)
    prev_build = M.build

    def build(char, form):
        fn = NEW.get((char, form))
        if fn:
            return fn(prev_build)
        if char == "kestrel":
            m = M.Model()
            kestrel(m, form)
            return m
        m = prev_build(char, form)
        if char == "beerus":
            _beerus_detail(m, form)
        elif char == "whis":
            _whis_detail(m, form)
        return m
    M.build = build
