#!/usr/bin/env python3
"""sheets.py <work dir> <image root>: contact sheets <dir>/sheets/NN.jpg, one block per maker handle: the photos of our cards of
that handle (grey frame, product_id), then the maker photos (number, size, blue = tied to a variant)."""
import collections, json, os, sys
from PIL import Image, ImageDraw, ImageFont
W, IMG = sys.argv[1:3]; T = 150; PER = 9
B = json.load(open(W + '/bundles.json')); D = json.load(open(W + '/dump_ls_first.json')); M = json.load(open(W + '/img_meta.json'))
FT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 12)
os.makedirs(W + '/sheets', exist_ok=True)


def th(f):
    try:
        im = Image.open(f); im.draft('RGB', (T * 2, T * 2)); im = im.convert('RGBA')
        bg = Image.new('RGBA', im.size, 'white'); bg.alpha_composite(im); im = bg.convert('RGB')
    except Exception:
        return Image.new('RGB', (T, T), 'pink')
    im.thumbnail((T, T)); c = Image.new('RGB', (T, T), 'white'); c.paste(im, ((T - im.width) // 2, (T - im.height) // 2)); return c


by = collections.OrderedDict()
for pid, b in B.items():
    if b['handle']: by.setdefault(b['handle'], []).append(pid)
rows = []  # (label, [(file, caption, colour)])
for h, pids in by.items():
    for pid in pids:
        p = D[pid]; f = [p['image']] + p['images']
        rows.append(('%s %s %s' % (pid, B[pid]['model'], B[pid]['variant']), [(IMG + x, str(i), 'grey') for i, x in enumerate(f) if x]))
    ims = sorted(k for k in M if k.startswith(h + '/'))
    for s in range(0, len(ims), PER * 2):
        rows.append(('maker ' + h, [(W + '/img/' + k, '%s %sx%s' % (k.split('/')[1].split('.')[0], M[k]['w'], M[k]['h']), 'blue' if M[k]['variant_ids'] else 'green') for k in ims[s:s + PER * 2]]))
n = 0; cur = []; H = 0
def flush():
    global n, cur, H
    if not cur: return
    sh = Image.new('RGB', (PER * 2 * (T + 6) + 10, H), 'white'); d = ImageDraw.Draw(sh); y = 0
    for lab, cells in cur:
        d.text((4, y + 2), lab, fill='black', font=FT); y += 18
        for i, (f, cap, col) in enumerate(cells):
            x = 4 + i * (T + 6); sh.paste(th(f), (x, y)); d.rectangle([x - 1, y - 1, x + T, y + T], outline=col, width=2)
            d.text((x + 2, y + T + 1), cap, fill='black', font=FT)
        y += T + 18
    n += 1; sh.save('%s/sheets/%02d.jpg' % (W, n), quality=80); cur = []; H = 0
for r in rows:
    if H + T + 36 > 1900: flush()
    cur.append(r); H += T + 36
flush(); print(n, 'sheets')
