"""Before / After / Game sheet.  python3 tools/compare.py out.png name1,name2,... [items]
Before = git HEAD, After = pack/, Game = the game's own texture (vanilla reference)."""
from PIL import Image, ImageDraw, ImageFont
import sys, os, subprocess, io
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ITEMS = len(sys.argv) > 3 and sys.argv[3] == 'items'      # add 'items' as a third argument for item icons
SUB = 'pack/subpacks/nabd_items/textures/items/' if ITEMS else 'pack/textures/blocks/'
P = ROOT + '/' + SUB
V = '/home/user/mojang/bedrock-samples/resource_pack/textures/' + ('items/' if ITEMS else 'blocks/')
names = sys.argv[2].split(',')


def old(n):
    for e in ('.png', '.tga'):
        r = subprocess.run(['git', 'show', os.environ.get('BEFORE_REF', 'HEAD') + ':' + SUB + n + e], capture_output=True, cwd=ROOT)
        if r.returncode == 0:
            return Image.open(io.BytesIO(r.stdout)).convert('RGBA')


def ld(b):
    for e in ('.png', '.tga'):
        if os.path.exists(b + e):
            return Image.open(b + e).convert('RGBA')


f = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 11)
fb = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 14)
T = 96
im = Image.new('RGBA', (80 + len(names) * (T + 10), 3 * (T + 10) + 30), (36, 40, 50, 255))
d = ImageDraw.Draw(im)
for r, lab in enumerate(['Before', 'After', 'Game']):
    d.text((8, 24 + r * (T + 10) + T // 2 - 8), lab, font=fb, fill=(255, 255, 255))
for i, n in enumerate(names):
    d.text((80 + i * (T + 10), 6), n.split('/')[-1][:15], font=f, fill=(230, 230, 230))
    for r, img in enumerate((old(n), ld(P + n), ld(V + n))):
        if img is None:
            continue
        w = img.width
        img = img.crop((0, 0, w, w)).resize((T, T), 0)
        bg = Image.new('RGBA', (T, T), (70, 80, 96, 255))
        bg.alpha_composite(img)
        im.alpha_composite(bg, (80 + i * (T + 10), 24 + r * (T + 10)))
im.save(sys.argv[1])
