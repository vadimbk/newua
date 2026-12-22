#!/usr/bin/env python3
"""pick_sheet.py <work dir> <image root>: sheets <dir>/sheets/pick_NN.jpg of photos_use.json: present photos (grey), new main (red), added (green)."""
import json, os, sys
from PIL import Image, ImageDraw, ImageFont
W, IMG = sys.argv[1:3]; T = 120; PER = 17
U = json.load(open(W + '/photos_use.json')); D = json.load(open(W + '/dump_ls_first.json')); B = json.load(open(W + '/bundles.json'))
FT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 11)
def th(f):
    try:
        im = Image.open(f); im.draft('RGB', (T * 2, T * 2)); im = im.convert('RGBA'); bg = Image.new('RGBA', im.size, 'white'); bg.alpha_composite(im); im = bg.convert('RGB')
    except Exception: return Image.new('RGB', (T, T), 'pink')
    im.thumbnail((T, T)); c = Image.new('RGB', (T, T), 'white'); c.paste(im, ((T - im.width) // 2, (T - im.height) // 2)); return c
rows = []
for pid, u in U.items():
    cells = [(IMG + x, 'now', 'grey') for x in [D[pid]['image']] + D[pid]['images'] if x]
    if u['main']: cells.append((W + '/img/' + u['main'], 'MAIN ' + u['main'].split('/')[1][:2], 'red'))
    cells += [(W + '/img/' + x, x.split('/')[1][:2], 'green') for x in u['extra']]
    rows.append(('%s %s %s' % (pid, B[pid]['model'], B[pid]['variant']), cells[:PER]))
n = 0
for s in range(0, len(rows), 11):
    part = rows[s:s + 11]; sh = Image.new('RGB', (PER * (T + 4) + 8, len(part) * (T + 30)), 'white'); d = ImageDraw.Draw(sh); y = 0
    for lab, cells in part:
        d.text((4, y), lab, fill='black', font=FT); y += 14
        for i, (f, cap, col) in enumerate(cells):
            x = 4 + i * (T + 4); sh.paste(th(f), (x, y)); d.rectangle([x - 1, y - 1, x + T, y + T], outline=col, width=3 if col == 'red' else 1)
        y += T + 16
    n += 1; sh.save('%s/sheets/pick_%02d.jpg' % (W, n), quality=78)
print(n, 'sheets')
