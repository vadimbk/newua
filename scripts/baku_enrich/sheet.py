#!/usr/bin/env python3
"""sheet.py <out dir> <dump_ls_0.json>: contact sheets, one row per card:
current photos (grey frame, max 5), downloaded candidates img/<pid>/* (green, numbered as the file names). 10 cards per sheet."""
import json, os, sys, glob
from PIL import Image, ImageDraw, ImageFont
B = '/var/www/ls.radio-shop.com.ua/save/baku_20261223/'; IMG = '/var/www/ls.radio-shop.com.ua/html/image/'
out, cur = sys.argv[1], json.load(open(sys.argv[2])); os.makedirs(out, exist_ok=True)
F = cur; cur = {p: [c['image']] + c['images'] for p, c in F.items()}
for c in F.values(): c['name'] = '%s q%s' % (c['name']['2'], c['quantity'])
T, N = 120, 10
FT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 13)
def th(f):
    try:
        im = Image.open(f); im.draft('RGB', (T * 2, T * 2)); im = im.convert('RGBA')
    except Exception:
        return Image.new('RGB', (T, T), 'pink')
    b = Image.new('RGBA', im.size, 'white'); b.alpha_composite(im); im = b.convert('RGB'); im.thumbnail((T, T)); return im
ps = [p for p in F if glob.glob(B + 'img/%s/*' % p)]
for k in range(0, len(ps), N):
    part = ps[k:k + N]; rows = []
    for p in part:
        r = [('grey', IMG + i, '') for i in cur.get(p, [])[:5] if i]
        r += [('green', f, os.path.basename(f).split('.')[0]) for f in sorted(glob.glob(B + 'img/%s/*' % p))]
        rows.append((p, r))
    W = max(len(r) for _, r in rows) * (T + 6) + 6
    im = Image.new('RGB', (W, len(part) * (T + 26)), 'white'); d = ImageDraw.Draw(im)
    for y, (p, r) in enumerate(rows):
        d.text((4, y * (T + 26) + 3), '%s  %s' % (p, F[p]['name'][:110]), fill='black', font=FT)
        for x, (c, f, t) in enumerate(r):
            X, Y = 4 + x * (T + 6), y * (T + 26) + 20
            im.paste(th(f), (X + 2, Y + 2)); d.rectangle((X, Y, X + T + 3, Y + T + 3), outline=c, width=2); d.text((X + 5, Y + 4), t, fill='red', font=FT)
    im.save('%s/sheet_%02d.jpg' % (out, k // N), quality=78)
print(len(ps), 'cards', (len(ps) + N - 1) // N, 'sheets')
