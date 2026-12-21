#!/usr/bin/env python3
"""photo_sheet.py <dir> <image root> [cards per sheet]: contact sheets <dir>/sheet_NN.jpg to look through photos_use.json. A row = one card:
its present photos (grey frame), the new main photo (red), the added ones (green, numbered)."""
import html, json, os, sys
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageDraw, ImageFont
D, IMG = sys.argv[1:3]; N = int(sys.argv[3]) if len(sys.argv) > 3 else 10; T = 150
U = json.load(open(f'{D}/photos_use.json')); C = json.load(open(f'{D}/cards_ls.json')); F = json.load(open(f'{D}/facts.json'))
FT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 13) if os.path.exists('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf') else ImageFont.load_default()
def th(f):
    try: im = Image.open(f).convert('RGBA')
    except Exception: return Image.new('RGB', (T, T), 'pink')
    b = Image.new('RGBA', im.size, 'white'); b.alpha_composite(im); im = b.convert('RGB'); im.thumbnail((T, T)); return im
def sheet(a):
    k, ps = a; rows = []
    for p in ps:
        u = U[p]; r = [('grey', IMG + '/' + html.unescape(i), '') for i in ([C[p]['image']] + C[p]['i'])[:4] if i]
        r += [('red', f'{D}/img/{u["main"]}', 'main')] * bool(u['main']) + [('green', f'{D}/img/{g}', str(i + 1)) for i, g in enumerate(u['extra'])]; rows.append((p, r))
    im = Image.new('RGB', (max(len(r) for _, r in rows) * (T + 8) + 8, len(ps) * (T + 28)), 'white'); d = ImageDraw.Draw(im)
    for y, (p, r) in enumerate(rows):
        d.text((4, y * (T + 28) + 3), f'{p}  {F.get(p, {}).get("model", "")}  |  {html.unescape(C[p]["d"]["2"]["name"])}', fill='black', font=FT)
        for x, (c, f, t) in enumerate(r):
            X, Y = 4 + x * (T + 8), y * (T + 28) + 21; im.paste(th(f), (X + 2, Y + 2)); d.rectangle((X, Y, X + T + 3, Y + T + 3), outline=c, width=3); d.text((X + 6, Y + 5), t, fill=c, font=FT)
    im.save(f'{D}/sheet_{k:02d}.jpg', quality=80); return im.size
if __name__ == '__main__':
    ps = sorted(U, key=lambda p: (F.get(p, {}).get('model', ''), p)); parts = [ps[i:i + N] for i in range(0, len(ps), N)]
    with ProcessPoolExecutor(6) as ex: print(len(parts), 'sheets', list(ex.map(sheet, enumerate(parts)))[:40])
