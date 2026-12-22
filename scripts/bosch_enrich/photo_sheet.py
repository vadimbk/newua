#!/usr/bin/env python3
"""photo_sheet.py <work dir> [cards per sheet]: contact sheets sheets/sheet_NN.jpg of photos_use.json. A row = one card: label (pid, article,
source), its present photos (grey frame, crossed = dropped as a repeat), the new main photo (red), the added ones (green, numbered from 1)."""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
W = sys.argv[1]; N = int(sys.argv[2]) if len(sys.argv) > 2 else 16; T = 110; IMG = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../html/image/')
U = json.load(open(W + '/photos_use.json')); F = json.load(open(W + '/facts.json')); D = json.load(open(W + '/before_ls_dump.json'))
FT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 11)
def th(f):
    try: im = Image.open(f).convert('RGBA')
    except Exception: return Image.new('RGB', (T, T), 'pink')
    b = Image.new('RGBA', im.size, 'white'); b.alpha_composite(im); im = b.convert('RGB'); im.thumbnail((T, T)); return im
os.makedirs(W + '/sheets', exist_ok=True); keys = list(U)
for s in range(0, len(keys), N):
    rows = keys[s:s + N]; sh = Image.new('RGB', (200 + 12 * (T + 6), len(rows) * (T + 8)), 'white'); d = ImageDraw.Draw(sh)
    for i, pid in enumerate(rows):
        u = U[pid]; y = i * (T + 8) + 4; x = 200
        d.text((4, y), '%s %s' % (pid, F[pid]['article']), fill='black', font=FT); d.text((4, y + 14), u['src'][:30], fill='blue', font=FT)
        d.text((4, y + 28), D[pid]['name']['2'][:34], fill='black', font=FT); d.text((4, y + 42), D[pid]['name']['2'][34:68], fill='black', font=FT)
        for o in u['old'][:4]:
            sh.paste(th(IMG + o), (x, y)); d.rectangle([x - 2, y - 2, x + T + 1, y + T + 1], outline='grey', width=2)
            if o in u['drop_old']: d.line([x, y, x + T, y + T], fill='grey', width=2)
            x += T + 6
        x += 10
        for k, f in enumerate([u['main']] + u['add']):
            if not f: x += T + 6; continue
            sh.paste(th(os.path.join(W, f)), (x, y)); d.rectangle([x - 2, y - 2, x + T + 1, y + T + 1], outline='red' if k == 0 else 'green', width=3)
            if k: d.text((x + 2, y + 2), str(k), fill='green', font=FT)
            x += T + 6
            if x > sh.width - T: break
    sh.save('%s/sheets/sheet_%02d.jpg' % (W, s // N + 1), quality=80)
print((len(keys) + N - 1) // N, 'sheets')
