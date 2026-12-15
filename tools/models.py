"""Osama story mod: the drawing engine (geometry, texture painting, faces, Bedrock export).

Built from the house drawing tools: only the generic functions, no character of any other mod."""
import math
from PIL import Image, ImageDraw
import PIL.Image as Image
import math
BONES = [{'name': 'root', 'pivot': [0, 0, 0]}, {'name': 'body', 'parent': 'root', 'pivot': [0, 24, 0]}, {'name': 'head', 'parent': 'body', 'pivot': [0, 24, 0]}, {'name': 'hair', 'parent': 'head', 'pivot': [0, 24, 0]}, {'name': 'rightArm', 'parent': 'body', 'pivot': [-5, 22, 0]}, {'name': 'leftArm', 'parent': 'body', 'pivot': [5, 22, 0]}, {'name': 'rightLeg', 'parent': 'root', 'pivot': [-1.9, 12, 0]}, {'name': 'leftLeg', 'parent': 'root', 'pivot': [1.9, 12, 0]}]
DARK_HAIR = [(10, 10, 14), (24, 24, 32), (40, 40, 52), (70, 72, 92), (112, 116, 142)]
FACE_LIGHT = {'north': 0.0, 'east': -0.35, 'west': -0.7, 'south': -0.9, 'up': 0.5, 'down': -1.6}
FACE_TONE = {'up': 3, 'north': 2, 'west': 2, 'east': 1, 'south': 1, 'down': 0}
SIDES = ('north', 'south', 'east', 'west')
SKIN = (246, 202, 164)
SKIN_SH = (214, 150, 118)
SWATCH_FACES = ('north', 'south', 'east', 'west', 'up', 'down')
SWATCH_TONE = {'up': 2, 'north': 2, 'west': 2, 'east': 2, 'south': 2, 'down': 1}
WHITE_E = (250, 250, 250)
_ZF_STEP = 0.02
FACE32 = {'calm': dict(eye='calm', brow='flat', mouth='neutral')}
MARKS = {}
EXPR = None
S = 4

class Model:
    pass

class _Face:
    """What a mark painter gets: put/both helpers, the expression state and the face's palette."""

    def __init__(self, px, W, H, spec, hair, iris, skin):
        self.px, self.W, self.H, self.spec, self.hair, self.iris, self.skin = (px, W, H, spec, hair, iris, tuple(skin))
        self.k = W / 32.0
        self.expr = EXPR
        self.open = EXPR not in ('blink', 'hurt')
        self.mouth_free = EXPR in (None, 'blink')
        self.sr = ramp(skin)
        self.marks = spec.get('marks', [])

    def put(self, x, y, c):
        k = self.k
        for dx in range(max(1, int((x + 1) * k) - int(x * k))):
            for dy in range(max(1, int((y + 1) * k) - int(y * k))):
                xx, yy = (int(x * k) + dx, int(y * k) + dy)
                if 0 <= xx < self.W and 0 <= yy < self.H:
                    self.px[xx, yy] = tuple(c[:3]) + (255,)

    def both(self, x, y, c):
        self.put(x, y, c)
        self.put(31 - x, y, c)

    def get(self, x, y):
        return self.px[min(self.W - 1, int(x * self.k)), min(self.H - 1, int(y * self.k))][:3]

    def art(self, x0, y0, rows, pal, mirror=False):
        """Pixel art from strings: '.' = leave, any other char looks up pal. mirror: also at 31-x."""
        for r, row in enumerate(rows):
            for c, ch in enumerate(row):
                if ch != '.' and ch in pal:
                    self.put(x0 + c, y0 + r, pal[ch])
                    if mirror:
                        self.put(31 - (x0 + c), y0 + r, pal[ch])

    def wipe_eyes(self, y0=14, y1=22, x0=5, x1=14):
        for y in range(y0, y1 + 1):
            for x in range(x0, x1 + 1):
                self.both(x, y, self.sr[2])

def __init__(self):
    self.cubes = []

def box(self, bone, frm, size, paint, rot=None, pivot=None, inflate=0.0):
    size = [max(0.0, round(s * 4) / 4) for s in size]
    self.cubes.append(dict(bone=bone, frm=list(frm), size=size, rot=rot, pivot=pivot, inflate=inflate, paint=paint))

def _box_no_caps(self, bone, frm, size, paint, rot=None, pivot=None, inflate=0.0):
    if getattr(paint, '_is_cap', False):
        return
    return box(self, bone, frm, size, paint, rot, pivot, inflate)

def clampf(x):
    return max(-1.0, min(1.0, x))

def norm(v):
    l = math.sqrt(sum((x * x for x in v))) or 1
    return [x / l for x in v]

def strand(self, base, d, length, width, paint, bend=(0, 0, 0), segs=3, bone='hair', thick=None):
    """A tapered hair spike from `base` along direction `d`, optionally curving by `bend`."""
    widths = [width, width * 0.64, width * 0.32][:segs]
    lens = [0.46, 0.38, 0.34][:segs]
    p = list(base)
    d = norm(d)
    for i in range(segs):
        w = max(0.5, round(widths[i] * 4) / 4)
        t = max(0.5, round((thick or 0.8) * w * 4) / 4)
        seg_len = max(0.75, round(length * lens[i] * 4) / 4) + (0.5 if i < segs - 1 else 0)
        ax, az = (math.degrees(math.asin(clampf(d[2]))), math.degrees(math.atan2(-d[0], d[1])))
        self.box(bone, [p[0] - w / 2, p[1], p[2] - t / 2], [w, seg_len, t], paint, rot=[round(ax, 2), 0, round(az, 2)], pivot=[round(p[0], 3), round(p[1], 3), round(p[2], 3)])
        step = seg_len * 0.72
        p = [p[k] + d[k] * step for k in range(3)]
        d = norm([d[k] + bend[k] for k in range(3)])

def _strand_smooth(self, base, d, length, width, paint, bend=(0, 0, 0), segs=3, bone='hair', thick=None):
    if bone != 'hair':
        return strand(self, base, d, length, width, paint, bend, segs, bone, thick)
    n = 6 if length >= 5 else 4 if length >= 3 else 3
    width *= 1.15
    thick = thick or 0.62
    p = list(base)
    d = norm(d)
    step = length / n
    seg_len = step * 1.7
    bscale = 3.0 / n
    for i in range(n):
        f = i / (n - 1)
        w = max(0.5, round(width * (1 - 0.8 * f) * 4) / 4)
        tk = max(0.5, round(thick * w * 4) / 4)
        L = max(0.75, round(seg_len * 4) / 4)
        ax, az = (math.degrees(math.asin(clampf(d[2]))), math.degrees(math.atan2(-d[0], d[1])))
        self.box(bone, [p[0] - w / 2, p[1], p[2] - tk / 2], [w, L, tk], paint, rot=[round(ax, 2), 0, round(az, 2)], pivot=[round(p[0], 3), round(p[1], 3), round(p[2], 3)])
        p = [p[k] + d[k] * step for k in range(3)]
        d = norm([d[k] + bend[k] * bscale for k in range(3)])

def mirror_strand(self, base, d, length, width, paint, bend=(0, 0, 0), **kw):
    self.strand(base, d, length, width, paint, bend, **kw)
    self.strand([-base[0], base[1], base[2]], [-d[0], d[1], d[2]], length, width, paint, (-bend[0], bend[1], bend[2]), **kw)

def _plane(m, bone, center, w, h, ry, rx, paint):
    cx, cy, cz = center
    m.cubes.append(dict(bone=bone, frm=[cx - w / 2, cy - h / 2, cz], size=[w, h, 0], rot=[rx, ry, 0], pivot=[cx, cy, cz], inflate=0.0, paint=paint))

def mix(a, b, t):
    return tuple((int(a[i] + (b[i] - a[i]) * t) for i in range(3)))

def dark(c, f=0.75):
    return tuple((max(0, int(v * f)) for v in c))

def light(c, f=0.35):
    return mix(c, (255, 255, 255), f)

def tones(base):
    return [mix(dark(base, 0.48), (22, 18, 60), 0.18), mix(dark(base, 0.74), (34, 28, 86), 0.08), tuple(base), mix(light(base, 0.2), (255, 244, 220), 0.06), mix(light(base, 0.46), (255, 248, 230), 0.1)]

def pixel_mat(img, base, face, noise=0.0, vgrad=1.0, ao=True, seed=0):
    """Clean tones + bevel: darker outer columns give each part a rounded, sculpted read."""
    w, h = img.size
    px = img.load()
    t = tones(base)
    main = FACE_TONE[face]
    for y in range(h):
        for x in range(w):
            k = main
            if face not in ('up', 'down'):
                if h >= 6 and y >= h - max(1, h // 9):
                    k -= 1
                elif y == 0 and face in ('north', 'west') and (h >= 6):
                    k += 1
                if w >= 8 and (x == 0 or x == w - 1):
                    k -= 1
                elif w >= 12 and face in ('north', 'west') and (x in (2, 3)) and (y < h * 0.6):
                    k += 1
            px[x, y] = t[max(0, min(4, k))] + (255,)

def layered(base, details, grain=0.0, shadow=0.26):

    def p(face, img):
        pixel_mat(img, base, face, seed=sum(base))
        px = img.load()
        for f in details:
            f(face, px, img.size[0], img.size[1], base)
    return p

def _put(px, w, h, x, y, c):
    if 0 <= x < w and 0 <= y < h:
        px[x, y] = c + (255,)

def lines(spec, col, width=1):
    faces, polys = spec

    def f(face, px, w, h, base):
        if face not in faces:
            return
        for poly in polys:
            for (x0, y0), (x1, y1) in zip(poly, poly[1:]):
                n = max(abs((x1 - x0) * w), abs((y1 - y0) * h), 1)
                for s in range(int(n) + 1):
                    t = s / n
                    _put(px, w, h, int((x0 + (x1 - x0) * t) * (w - 1)), int((y0 + (y1 - y0) * t) * (h - 1)), col)
    return f

def ramp(base):
    """5-tone ramp: deep shadow (hue-shifted cool), shadow, base, light, highlight (warm)."""
    return [mix(dark(base, 0.52), (30, 20, 70), 0.18), mix(dark(base, 0.74), (40, 30, 80), 0.08), base, mix(light(base, 0.18), (255, 240, 200), 0.05), mix(light(base, 0.4), (255, 245, 210), 0.1)]

def shell_paint_v2(base, hairline=29.3, peak=False, back_to=25.0, sideburn=True, teeth=1.0):
    """Head-hugging hair layer: transparent face, jagged hairline, hair on top/sides/back."""
    rp = ramp(base)
    ink = dark(base, 0.4) if sum(base) > 360 else (8, 8, 12)

    def p(face, img):
        W, H = img.size
        px = img.load()
        if face == 'down':
            for y in range(H):
                for x in range(W):
                    px[x, y] = (0, 0, 0, 0)
            return
        mask = [[False] * W for _ in range(H)]
        for y in range(H):
            for x in range(W):
                yy = 32 - (y + 0.5) * 8 / H
                fx = (x + 0.5) / W
                if face == 'up':
                    on = True
                elif face == 'south':
                    on = yy >= back_to - 0.8 * abs(math.sin(fx * math.pi * 4)) * teeth
                elif face in ('east', 'west'):
                    front = fx if face == 'east' else 1 - fx
                    lim = 28.6 - 0.7 * abs(math.sin(fx * math.pi * 3)) * teeth
                    if sideburn and front > 0.8:
                        lim = 26.6
                    lim = min(lim, back_to + (28.6 - back_to) * front)
                    on = yy >= lim
                else:
                    lim = hairline - 0.9 * teeth * abs(math.sin(fx * math.pi * 5))
                    if peak:
                        lim = min(lim, hairline + 0.6 - 2.2 * max(0.0, 1 - abs(fx - 0.5) * 6))
                    on = yy >= lim
                mask[y][x] = on
        for y in range(H):
            for x in range(W):
                if not mask[y][x]:
                    px[x, y] = (0, 0, 0, 0)
                    continue
                edge = face != 'up' and (y + 1 >= H or not mask[y + 1][x])
                t = 1 - y / max(1, H - 1)
                k = 1.6 + 2.0 * t + FACE_LIGHT[face] * 0.6 + (0.6 if x % 3 == 1 else 0) - (0.6 if x % 3 == 0 and t < 0.6 else 0)
                px[x, y] = (ink if edge else rp[max(0, min(4, int(k)))]) + (255,)
    return p

def hair_tones(base):
    return DARK_HAIR if sum(base) < 200 else tones(base)

def shell_paint(base, **kw):
    inner = shell_paint_v2(base, **kw)
    t = hair_tones(base)

    def p(face, img):
        inner(face, img)
        px = img.load()
        w, h = img.size
        main = {'up': 3, 'north': 2, 'west': 2, 'east': 1, 'south': 1, 'down': 0}[face]
        for y in range(h):
            for x in range(w):
                if px[x, y][3] == 0:
                    continue
                k = main
                below_empty = y + 1 >= h or px[x, y + 1][3] == 0
                if face != 'up' and below_empty:
                    k = 0
                elif face == 'up' and 0.35 < y / h < 0.45:
                    k = 4
                px[x, y] = t[k] + (255,)
    return p

def shell(m, c, **kw):
    m.box('hair', [-4, 24, -4], [8, 8, 8], shell_paint(c, **kw), inflate=0.45)

def _expr_put(px, W, H):
    k = W / 32.0

    def put(x, y, c):
        for dx in range(max(1, int((x + 1) * k) - int(x * k))):
            for dy in range(max(1, int((y + 1) * k) - int(y * k))):
                xx, yy = (int(x * k) + dx, int(y * k) + dy)
                if 0 <= xx < W and 0 <= yy < H:
                    px[xx, yy] = c + (255,)
    return put

def face32_v2(px, W, H, spec, hair, iris, skin):
    sr = ramp(skin)
    ink, white = ((20, 12, 14), (252, 252, 252))
    iris = iris or (60, 60, 60)
    hr = ramp(hair)
    k = W / 32.0

    def put(x, y, c):
        for dx in range(max(1, int((x + 1) * k) - int(x * k))):
            for dy in range(max(1, int((y + 1) * k) - int(y * k))):
                xx, yy = (int(x * k) + dx, int(y * k) + dy)
                if 0 <= xx < W and 0 <= yy < H:
                    px[xx, yy] = c + (255,)

    def both(x, y, c):
        put(x, y, c)
        put(31 - x, y, c)
    for y in range(32):
        for x in range(32):
            c = sr[2]
            if x < 2 or x > 29:
                c = sr[1]
            if y >= 30 and 5 < x < 26:
                c = sr[1]
            put(x, y, c)
    for y in range(0, 12):
        for x in range(32):
            put(x, y, hr[2])
    for x in range(32):
        put(x, 12, sr[1])
        if x % 4 in (1, 2):
            put(x, 13, sr[1])
    brow_c = spec.get('brow_col') or (dark(hair, 0.8) if sum(hair) > 360 else (28, 22, 26))
    e = spec['eye']
    if e == 'band':
        for y in range(14, 22):
            for x in range(32):
                put(x, y, (18, 18, 24) if y not in (14, 21) else (40, 40, 52))
        for x in range(4, 12):
            put(x, 17 + (x % 3 == 0), (34, 34, 44))
            put(31 - x, 18, (34, 34, 44))
    elif e == 'big':
        for y in range(16, 23):
            for x in range(6, 14):
                both(x, y, white)
        for y in range(16, 23):
            for x in range(8, 13):
                t = (y - 16) / 6
                both(x, y, mix(light(iris, 0.45), dark(iris, 0.55), t))
        for y in range(18, 21):
            both(10, y, (16, 40, 96))
            both(11, y, (16, 40, 96))
        put(9, 17, white)
        put(20, 17, white)
        put(12, 20, white)
        put(23, 20, white)
        for x in range(5, 15):
            both(x, 15, (246, 246, 252))
        both(4, 16, (246, 246, 252))
        both(5, 16, (200, 200, 214))
    elif e == 'round':
        for y in range(16, 22):
            for x in range(7, 13):
                if x in (7, 12) and y in (16, 21):
                    continue
                both(x, y, white)
        for y in range(17, 21):
            for x in range(9, 12):
                both(x, y, dark(iris, 0.55) if y == 17 else iris)
        for y in (19, 20):
            both(10, y, dark(iris, 0.3))
        put(9, 18, white)
        put(20, 18, white)
        for x in range(7, 13):
            both(x, 15, ink)
    elif e != '__none__':
        narrow = e == 'narrow'
        top = 17 if narrow else 16
        bot = 20 if narrow else 21
        for y in range(top + 1, bot + 1):
            for x in range(7, 13):
                both(x, y, white)
        ic = iris
        for y in range(top + 1, bot + 1):
            for x in range(9, 12 if narrow else 13):
                both(x, y, dark(ic, 0.6) if y == top + 1 else ic)
        for y in range(top + 2, bot):
            both(10, y, dark(ic, 0.3))
            both(11, y, dark(ic, 0.3)) if not narrow else None
        r0 = 20 if narrow else 19
        put(9, top + 2, white)
        put(r0, top + 2, white)
        if not narrow:
            put(10, top + 2, white)
            put(r0 + 1, top + 2, white)
            put(9, top + 3, (232, 236, 244))
            put(r0, top + 3, (232, 236, 244))
            put(12, bot, light(ic, 0.45))
            put(22, bot, light(ic, 0.45))
        lash = ink
        for x in range(6, 14):
            both(x, top, lash)
        both(5, top + 1, lash)
        if narrow:
            for x in range(8, 14):
                both(x, top + 1, lash) if x > 10 else None
        else:
            both(13, top + 1, lash)
        for x in range(8, 13):
            both(x, bot + 1, sr[1])
        if e == 'calm':
            for x in range(7, 13):
                both(x, top + 1, lash) if x < 9 else None
    b = spec['brow']
    if b == 'angled':
        for x in range(5, 14):
            y = 12 + (x - 5) // 3
            both(x, y + 1, brow_c)
            both(x, y + 2, brow_c)
    elif b == 'sharp':
        for x in range(4, 14):
            y = 11 + (x - 4) // 2
            both(x, y + 1, brow_c)
            both(x, y + 2, brow_c) if x > 6 else None
    elif b == 'flat':
        for x in range(6, 13):
            both(x, 13, brow_c)
            both(x, 14, brow_c)
    elif b == 'thin':
        for x in range(6, 13):
            both(x, 13 if 7 < x < 12 else 14, (240, 240, 248))
    elif b == 'arch':
        for x, y in ((6, 15), (7, 14), (8, 13), (9, 13), (10, 13), (11, 13), (12, 14)):
            both(x, y, brow_c)
    elif b == 'fine':
        for x in range(7, 13):
            both(x, 14, brow_c)
        both(6, 15, brow_c)
    elif b == 'none':
        for x in range(6, 14):
            both(x, 14, sr[1])
        for x in range(8, 13):
            both(x, 13, sr[0])
    put(16, 23, sr[1])
    put(16, 24, sr[1])
    put(15, 24, sr[0])
    m = spec['mouth']
    mc = (130, 62, 56)
    if m == 'neutral':
        for x in range(13, 19):
            put(x, 27, mc)
    elif m == 'smile':
        for x in range(13, 19):
            put(x, 27, mc)
        put(12, 26, mc)
        put(19, 26, mc)
    elif m == 'smirk':
        for x in range(13, 19):
            put(x, 27, mc)
        put(19, 26, mc)
        put(20, 25, mc)
    elif m == 'corner':
        for x in range(13, 19):
            put(x, 27, mc)
        put(19, 28, mc)
    elif m in ('grin', 'big_grin', 'grin_evil'):
        x0, x1 = (10, 21) if m == 'big_grin' else (11, 20)
        for x in range(x0, x1 + 1):
            put(x, 25, ink)
            put(x, 29 if m == 'big_grin' else 28, ink)
        for x in range(x0 + 1, x1):
            put(x, 26, white)
            put(x, 27, (120, 30, 40) if m != 'grin_evil' else white)
            if m == 'big_grin':
                put(x, 28, (150, 40, 50))
        put(x0, 26, ink)
        put(x1, 26, ink)
        put(x0 - 1, 25, ink)
        put(x1 + 1, 25, ink)
        if m == 'grin_evil':
            for x in range(x0 + 1, x1, 2):
                put(x, 27, ink)
    for mk in spec.get('marks', []):
        if mk == 'scars':
            for d in range(4):
                put(21 + d, 22 + d, (196, 120, 110))
            put(6, 24, (196, 120, 110))
            put(7, 25, (196, 120, 110))
        if mk == 'second_eyes':
            for x in range(8, 13):
                both(x, 23, ink)
            for x in range(9, 12):
                both(x, 24, (210, 30, 40))
        if mk == 'mask':
            bone = (226, 214, 196)
            for y in range(12, 30):
                for x in range(1, 11):
                    if (x - 5) ** 2 / 30 + (y - 20) ** 2 / 90 < 1:
                        put(x, y, bone)
            for x in range(4, 8):
                put(x, 18, ink)
                put(x, 19, (210, 30, 40) if 4 < x < 7 else ink)
            for x in range(3, 9):
                put(x, 26, ink)

def draw_expr(px, W, H, expr, skin, marks=(), eye_type='', left_only=False, mouth=True, mouth_skin=None, mouth_type=''):
    put = _expr_put(px, W, H)
    sr = ramp(skin)
    ms = ramp(mouth_skin) if mouth_skin else sr
    ink, white = ((20, 12, 14), (250, 250, 250))
    sides = (False,) if left_only else (False, True)

    def P(x, y, c):
        for mirror in sides:
            put(31 - x if mirror else x, y, c)
    lid = (238, 238, 246) if eye_type == 'big' else ink
    if expr == 'blink' and eye_type != 'band':
        for x in range(6, 14):
            P(x, 20 if 7 <= x <= 12 else 19, lid)
            if eye_type == 'big':
                P(x, 21 if 7 <= x <= 12 else 20, sr[0])
        P(5, 19, lid)
        P(13, 19, lid)
        for x in (7, 9, 11):
            P(x, 21, sr[1])
    if expr == 'hurt' and eye_type != 'band':
        for x, y in ((6, 16), (7, 17), (8, 17), (9, 18), (10, 18), (11, 19), (12, 19), (11, 20), (10, 20), (9, 21), (8, 21), (7, 22), (6, 22)):
            P(x, y, ink if eye_type != 'big' else sr[0])
        for x in range(5, 13):
            P(x, 14 if x > 7 else 15, dark(skin, 0.55))
    if not mouth:
        return
    if expr == 'shout' and False:
        for y in range(24, 30):
            for x in range(9, 23):
                put(x, y, ms[2])
        rows = {24: (11, 20), 25: (10, 21), 26: (10, 21), 27: (11, 20), 28: (13, 18)}
        for y, (a, b) in rows.items():
            for x in range(a, b + 1):
                edge = x in (a, b) or y in (24, 28)
                put(x, y, ink if edge else white if y == 25 else (70, 14, 22))
        put(9, 24, ink)
        put(22, 24, ink)
        put(8, 23, ink)
        put(23, 23, ink)
        for x in (12, 19):
            put(x, 26, white)
        for x in range(13, 19, 2):
            put(x, 25, (190, 190, 196))
        return
    if expr == 'shout' and mouth_type == 'smirk' and (eye_type in ('big', 'band')):
        for y in range(24, 30):
            for x in range(10, 22):
                put(x, y, ms[2])
        rows = {25: (12, 20), 26: (12, 20), 27: (13, 19)}
        for y, (a, b) in rows.items():
            for x in range(a, b + 1):
                edge = x in (a, b) or y == 27
                put(x, y, ink if edge else white if y == 25 else (150, 50, 60))
        put(11, 24, ink)
        put(21, 24, ink)
        put(20, 24, ink)
        put(21, 23, ink)
        return
    if expr == 'shout' and (mouth_type == 'corner' or False):
        for y in range(24, 30):
            for x in range(10, 22):
                put(x, y, ms[2])
        for x in range(11, 21):
            put(x, 24, ink)
            put(x, 29, ink)
            for y in (25, 26, 27, 28):
                put(x, y, white if y in (25, 28) else (150, 30, 40) if y == 26 else (120, 24, 34))
        for y in range(25, 29):
            put(10, y, ink)
            put(21, y, ink)
        for x in (13, 15, 17, 19):
            put(x, 25, (170, 170, 178))
            put(x, 28, (170, 170, 178))
        return
    if expr == 'shout':
        for y in range(24, 31):
            for x in range(11, 21):
                put(x, y, ms[2])
        rows = {24: (13, 18), 25: (12, 19), 26: (11, 20), 27: (11, 20), 28: (11, 20), 29: (12, 19), 30: (13, 18)}
        for y, (a, b) in rows.items():
            for x in range(a, b + 1):
                edge = x in (a, b) or y in (24, 30)
                c = ink if edge else (246, 246, 246) if y == 25 else (196, 74, 86) if y >= 29 else (96, 22, 34)
                put(x, y, c)
    if expr in ('hurt', 'mouth_hurt'):
        for y in range(24, 30):
            for x in range(11, 21):
                put(x, y, ms[2])
        for x in range(12, 20):
            put(x, 25, ink)
            put(x, 28, ink)
            put(x, 26, white)
            put(x, 27, white)
        put(11, 26, ink)
        put(11, 27, ink)
        put(20, 26, ink)
        put(20, 27, ink)
        for x in (14, 16, 18):
            put(x, 26, (160, 160, 168))
            put(x, 27, (160, 160, 168))

def face32_base(px, W, H, spec, hair, iris, skin):
    expr = EXPR
    marks = spec.get('marks', [])
    eye = spec.get('eye', '')
    own_eyes = False
    closed = expr in ('blink', 'hurt') and eye != 'band' and (not own_eyes)
    face32_v2(px, W, H, dict(spec, eye='__none__') if closed else spec, hair, iris, skin)
    if False:
        put = _expr_put(px, W, H)
        hr = ramp(hair)
        for y, (a, b) in {12: (10, 21), 13: (12, 19), 14: (13, 18), 15: (14, 17), 16: (15, 16)}.items():
            for x in range(a, b + 1):
                put(x, y, hr[1] if x in (a, b) else hr[2])
    if expr:
        if closed and False:
            put = _expr_put(px, W, H)
            for x in (8, 9):
                for y in (18, 19, 20):
                    put(x, y, ramp(skin)[2])
        if closed and False:
            put = _expr_put(px, W, H)
            for x in (9, 10, 11, 12):
                put(x, 24, ramp(skin)[2])
                put(31 - x, 24, ramp(skin)[2])
        masked = any((m in marks for m in ('mask',)))
        draw_expr(px, W, H, expr if closed or expr == 'shout' else 'mouth_' + expr, skin, marks, eye, left_only=False, mouth=not masked, mouth_type=spec.get('mouth', ''))

def face32(px, W, H, spec, hair, iris, skin):
    face32_base(px, W, H, spec, hair, iris, skin)
    marks = spec.get('marks', [])
    if not any((mk in MARKS for mk in marks)):
        return
    F = _Face(px, W, H, spec, hair, iris, skin)
    done = set()
    for mk in marks:
        fn = MARKS.get(mk)
        if fn and fn not in done:
            done.add(fn)
            fn(F)

def head_paint(hair, iris, brows=True, style='calm', blindfold=False):
    if style == 'calm' and (not brows):
        style = 'ssj3'
    key = 'band' if blindfold else style
    spec = FACE32.get(key, FACE32['calm'])
    hr = ramp(hair)

    def p(face, img):
        w, h = img.size
        px = img.load()
        if face == 'north':
            face32(px, w, h, spec, hair, iris, SKIN)
            return
        if face == 'up':
            pixel_mat(img, hair, face, seed=11)
            return
        if face == 'down':
            pixel_mat(img, SKIN_SH, face, seed=12)
            return
        pixel_mat(img, SKIN, face, noise=0.4, seed=13)
        hair_rows = h * 7 // 8 if face == 'south' else h * 6 // 16
        for y in range(hair_rows):
            for x in range(w):
                px[x, y] = hr[2] + (255,)
        if face in ('east', 'west'):
            front = w - 1 if face == 'east' else 0
            for y in range(hair_rows, h * 10 // 16):
                for dx in range(max(2, w // 8)):
                    xx = front - dx if face == 'east' else front + dx
                    px[xx, y] = hr[1] + (255,)
            if blindfold:
                for y in range(h * 7 // 16, h * 11 // 16):
                    for x in range(w):
                        px[x, y] = (18, 18, 24, 255)
            if 'mask' in spec.get('marks', []) and face == 'east':
                for y in range(h * 6 // 16, h * 15 // 16):
                    for x in range(w // 4, w):
                        px[x, y] = (220, 208, 190, 255)
                for x in range(w // 3, w * 2 // 3):
                    px[x, h // 2] = (20, 12, 14, 255)
                    px[x, h // 2 + 1] = (210, 30, 40, 255)
    return p

def hair_paint(base):
    t = hair_tones(base)

    def p(face, img):
        w, h = img.size
        px = img.load()
        main = {'up': 2, 'north': 2, 'west': 3, 'east': 1, 'south': 1, 'down': 0}[face]
        for y in range(h):
            for x in range(w):
                k = main
                if face == 'north' and x == w - 1 and (w >= 3):
                    k = min(k, 1)
                if face == 'west' and x == 0 and (w >= 3):
                    k = 4
                px[x, y] = t[max(0, min(4, k))] + (255,)
    return p

def solid(base, outline=True, grain=0.0, shadow=0.26):

    def p(face, img):
        pixel_mat(img, base, face, seed=sum(base))
    return p

def ears(m):
    for sx in (1, -1):
        x = 4 if sx == 1 else -4.75
        m.box('head', [x, 26.25, -0.75], [0.75, 2.25, 1.5], solid(SKIN, shadow=0.3))

def face_rects(u, v, size):
    w, h, d = [int(round(s * S)) for s in size]
    return {'east': (u, v + d, d, h), 'north': (u + d, v + d, w, h), 'west': (u + d + w, v + d, d, h), 'south': (u + 2 * d + w, v + d, w, h), 'up': (u + d, v, w, d), 'down': (u + d + w, v, w, d)}

def pack(cubes):
    rects = []
    for i, c in enumerate(cubes):
        w, h, d = [int(round(s * S)) for s in c['size']]
        rects.append((i, 2 * d + 2 * w, d + h))
    order = sorted(rects, key=lambda r: -r[2])
    for tex in (256, 512, 1024):
        x = y = shelf = 0
        out = {}
        ok = True
        for i, bw, bh in order:
            if x + bw > tex:
                x, y, shelf = (0, y + shelf, 0)
            if y + bh > tex:
                ok = False
                break
            out[i] = (x, y)
            x += bw
            shelf = max(shelf, bh)
        if ok:
            return (tex, [out[i] for i in range(len(cubes))])
    raise RuntimeError('texture too small')

def _export_box(m, identifier):
    tex, uvs = pack(m.cubes)
    img = Image.new('RGBA', (tex, tex), (0, 0, 0, 0))
    for c, (u, v) in zip(m.cubes, uvs):
        for face, (x, y, w, h) in face_rects(u, v, c['size']).items():
            if w <= 0 or h <= 0:
                continue
            fimg = Image.new('RGBA', (w, h), (0, 0, 0, 0))
            c['paint'](face, fimg)
            img.paste(fimg, (x, y))
    bone_list = getattr(m, 'bones', BONES)
    bones = {b['name']: dict(b, cubes=[]) for b in bone_list}
    for c, (u, v) in zip(m.cubes, uvs):
        fx, fy, fz = c['frm']
        sx, sy, sz = c['size']
        cube = {'origin': [round(-(fx + sx), 3), round(fy, 3), round(fz, 3)], 'size': c['size'], 'uv': [u / S, v / S]}
        if c['inflate']:
            cube['inflate'] = c['inflate']
        if c['rot']:
            px, py, pz = c['pivot']
            cube['pivot'] = [round(-px, 3), py, pz]
            rx, ry, rz = c['rot']
            cube['rotation'] = [round(-rx, 2), round(-ry, 2), round(rz, 2)]
        bones[c['bone']]['cubes'].append(cube)
    out_bones = []
    for b in bone_list:
        bb = bones[b['name']]
        if not bb['cubes']:
            del bb['cubes']
        out_bones.append(bb)
    geo = {'format_version': '1.12.0', 'minecraft:geometry': [{'description': {'identifier': identifier, 'texture_width': tex // S, 'texture_height': tex // S, 'visible_bounds_width': 4, 'visible_bounds_height': 4.5, 'visible_bounds_offset': [0, 1.75, 0]}, 'bones': out_bones}]}
    head = face_rects(*uvs[0], m.cubes[0]['size'])['north']
    return (geo, img, head)

def export_base(m, identifier):
    sw = [i for i, c in enumerate(m.cubes) if getattr(c['paint'], 'swatch', None)]
    if not sw and (not any((c.get('hires') for c in m.cubes))):
        return _export_box(m, identifier)
    keys = sorted({m.cubes[i]['paint'].swatch for i in sw})
    tile = 2
    A, B = (tile * len(SWATCH_FACES), tile * len(keys))
    regular = [c for i, c in enumerate(m.cubes) if i not in set(sw)]
    dummy = {'bone': 'root', 'frm': [0, 0, 0], 'size': [A / (2 * S), B / S, 0], 'rot': None, 'pivot': None, 'inflate': 0.0, 'paint': lambda face, img: None}
    proxies = [dict(c, size=[v * c['hires'] for v in c['size']]) if c.get('hires') else c for c in regular]
    tex, uvs = pack(proxies + [dummy])
    img = Image.new('RGBA', (tex, tex), (0, 0, 0, 0))
    for c, (u, v) in zip(proxies, uvs):
        for face, (x, y, w, h) in face_rects(u, v, c['size']).items():
            if w <= 0 or h <= 0:
                continue
            fimg = Image.new('RGBA', (w, h), (0, 0, 0, 0))
            c['paint'](face, fimg)
            img.paste(fimg, (x, y))
    au, av = uvs[-1]
    tile_at = {}
    for r, (base, a) in enumerate(keys):
        t = tones(base)
        for f, face in enumerate(SWATCH_FACES):
            x0, y0 = (au + f * tile, av + r * tile)
            for yy in range(tile):
                for xx in range(tile):
                    img.putpixel((x0 + xx, y0 + yy), t[SWATCH_TONE[face]] + (a,))
            tile_at[base, a, face] = (x0, y0)
    bone_list = getattr(m, 'bones', BONES)
    bones = {b['name']: dict(b, cubes=[]) for b in bone_list}
    reg_uv = {id(c): uv for c, uv in zip(regular, uvs)}
    for c in m.cubes:
        fx, fy, fz = c['frm']
        sx, sy, sz = c['size']
        cube = {'origin': [round(-(fx + sx), 3), round(fy, 3), round(fz, 3)], 'size': c['size']}
        swc = getattr(c['paint'], 'swatch', None)
        if swc:
            cube['uv'] = {face: {'uv': [tile_at[swc[0], swc[1], face][0] / S, tile_at[swc[0], swc[1], face][1] / S], 'uv_size': [tile / S, tile / S]} for face in SWATCH_FACES}
        elif c.get('hires'):
            u, v = reg_uv[id(c)]
            big = [x * c['hires'] for x in c['size']]
            cube['uv'] = {face: {'uv': [x / S, y / S], 'uv_size': [w / S, h / S]} for face, (x, y, w, h) in face_rects(u, v, big).items() if w > 0 and h > 0}
        else:
            u, v = reg_uv[id(c)]
            cube['uv'] = [u / S, v / S]
        if c['inflate']:
            cube['inflate'] = c['inflate']
        if c['rot']:
            px, py, pz = c['pivot']
            cube['pivot'] = [round(-px, 3), py, pz]
            rx, ry, rz = c['rot']
            cube['rotation'] = [round(-rx, 3), round(-ry, 3), round(rz, 3)]
        bones[c['bone']]['cubes'].append(cube)
    out_bones = []
    for b in bone_list:
        bb = bones[b['name']]
        if not bb['cubes']:
            del bb['cubes']
        out_bones.append(bb)
    geo = {'format_version': '1.12.0', 'minecraft:geometry': [{'description': {'identifier': identifier, 'texture_width': tex // S, 'texture_height': tex // S, 'visible_bounds_width': 4, 'visible_bounds_height': 4.5, 'visible_bounds_offset': [0, 1.75, 0]}, 'bones': out_bones}]}
    head = None
    if regular and m.cubes[0] is regular[0]:
        head = face_rects(*uvs[0], regular[0]['size'])['north']
    return (geo, img, head)

def box_to_faces(geo):
    """Bedrock FLOORS a cube's size when it lays out box UV (bedrock.dev, "Bedrock Modeling"): a 1.75-wide cube reads a
    1-wide strip of its texture and anything under 1 unit reads a 0-pixel strip, so small and fractional cubes show
    the wrong texels or nothing at all in game (eyes, toads, tails, ...), while previews built with exact sizes look
    right. Every box-UV cube is rewritten with per-face UVs over the exact rectangles its faces were painted into:
    sides as they are, the top turned 180 degrees and the bottom mirrored (negative uv_size, the box-UV orientation,
    as the voxel exporter writes them). A face too thin to have been painted borrows the cube's front picture."""
    for g in geo['minecraft:geometry']:
        for b in g['bones']:
            for c in b.get('cubes', []):
                if not isinstance(c.get('uv'), list):
                    continue
                u, v = c['uv']
                rects = {f: (x / S, y / S, w / S, h / S) for f, (x, y, w, h) in face_rects(u * S, v * S, c['size']).items()}
                painted = [rects[f] for f in ('north', 'south', 'east', 'west', 'up', 'down') if rects[f][2] > 0 and rects[f][3] > 0]
                if not painted:
                    continue
                faces = {}
                for f, (x, y, w, h) in rects.items():
                    if w <= 0 or h <= 0:
                        x, y, w, h = painted[0]
                        faces[f] = {'uv': [round(x, 4), round(y, 4)], 'uv_size': [round(w, 4), round(h, 4)]}
                    elif f == 'up':
                        faces[f] = {'uv': [round(x + w, 4), round(y + h, 4)], 'uv_size': [round(-w, 4), round(-h, 4)]}
                    elif f == 'down':
                        faces[f] = {'uv': [round(x + w, 4), round(y, 4)], 'uv_size': [round(-w, 4), round(h, 4)]}
                    else:
                        faces[f] = {'uv': [round(x, 4), round(y, 4)], 'uv_size': [round(w, 4), round(h, 4)]}
                c['uv'] = faces
    return geo

def _zf_faces(c):
    o, s, inf = (c['origin'], c['size'], c.get('inflate', 0) or 0)
    lo = [o[i] - inf for i in range(3)]
    hi = [o[i] + s[i] + inf for i in range(3)]
    out = []
    for ax in range(3):
        a, b = [i for i in range(3) if i != ax]
        if hi[a] - lo[a] <= 0 or hi[b] - lo[b] <= 0:
            continue
        rect = (lo[a], hi[a], lo[b], hi[b])
        out.append((ax, -1, lo[ax], rect))
        out.append((ax, 1, hi[ax], rect))
    return out

def unfight(geo):
    g = geo['minecraft:geometry'][0]
    cubes = []
    for b in g['bones']:
        if b.get('rotation') and any(b['rotation']):
            continue
        for c in b.get('cubes', []):
            if not (c.get('rotation') and any(c['rotation'])):
                cubes.append(c)
    for _ in range(6):
        planes = {}
        for i, c in enumerate(cubes):
            for ax, d, p, rect in _zf_faces(c):
                planes.setdefault((ax, d, int(round(p / _ZF_STEP))), []).append((i, p, rect))
        bump = set()
        for (ax, d, k), lst in planes.items():
            near = lst + planes.get((ax, d, k + 1), [])
            for i, p, r in lst:
                for j, p2, r2 in near:
                    if j <= i or abs(p - p2) > _ZF_STEP * 0.75:
                        continue
                    if min(r[1], r2[1]) - max(r[0], r2[0]) > 0.05 and min(r[3], r2[3]) - max(r[2], r2[2]) > 0.05:
                        bump.add(j)
        if not bump:
            break
        for j in bump:
            cubes[j]['inflate'] = round((cubes[j].get('inflate', 0) or 0) + _ZF_STEP, 4)
    return geo

def export(m, identifier):
    geo, img, head = export_base(m, identifier)
    return (box_to_faces(unfight(geo)), img, head)

def region(box, col, faces=SIDES):
    x0, y0, x1, y1 = box

    def f(face, px, w, h, base):
        if face not in faces:
            return
        c = col if face in ('north', 'east', 'up') else dark(col, 0.86)
        for y in range(int(h * y0), int(math.ceil(h * y1))):
            for x in range(int(w * x0), int(math.ceil(w * x1))):
                _put(px, w, h, x, y, c)
    return f

def skin_swap(painter, skin):
    """Paint a head with a different skin colour (dust bodies, masks, glowing skin)."""

    def p(face, img):
        global SKIN
        old = SKIN
        SKIN = skin
        try:
            painter(face, img)
        finally:
            SKIN = old
    return p

def eye_iris(F, cx, rows, cols, top=None, low=None, pupil=None, glint=True, side=0):
    """Repaint one eye's iris (cx = left column of the iris on the viewer's left eye; side 0 both, -1 right eye only,
    1 left eye only). cols: list of colours per row from top to bottom."""
    if not F.open:
        return
    for i, y in enumerate(rows):
        c = cols[min(i, len(cols) - 1)]
        for dx in range(3):
            if side <= 0:
                F.put(cx + dx, y, c)
            if side >= 0:
                F.put(31 - (cx + 2) + dx, y, c)
    if pupil:
        for y in pupil[1]:
            if side <= 0:
                F.put(cx + 1, y, pupil[0])
            if side >= 0:
                F.put(31 - (cx + 1), y, pupil[0])
    if glint:
        if side <= 0:
            F.put(cx, rows[0] + 1 if len(rows) > 2 else rows[0], WHITE_E)
        if side >= 0:
            F.put(31 - (cx + 2), rows[0] + 1 if len(rows) > 2 else rows[0], WHITE_E)

def mark(*names):

    def deco(fn):
        for n in names:
            MARKS[n] = fn
        return fn
    return deco
Model.__init__ = __init__
Model.box = _box_no_caps
Model.strand = _strand_smooth
Model.mirror_strand = mirror_strand
Model.plane = _plane
