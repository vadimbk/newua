#!/usr/bin/env python3
"""sheet_dir.py <out.jpg> <row spec>...: one contact sheet, a row per spec "label=file1,file2,..." (numbers under each picture)."""
import sys
from PIL import Image, ImageDraw, ImageFont
T = 150; FT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 12)
def th(f):
    try:
        im = Image.open(f); im.draft('RGB', (T * 2, T * 2)); im = im.convert('RGBA'); bg = Image.new('RGBA', im.size, 'white'); bg.alpha_composite(im); im = bg.convert('RGB')
    except Exception: return Image.new('RGB', (T, T), 'pink'), '?'
    s = '%dx%d' % im.size; im.thumbnail((T, T)); c = Image.new('RGB', (T, T), 'white'); c.paste(im, ((T - im.width) // 2, (T - im.height) // 2)); return c, s
rows = [(a.split('=', 1)[0], [x for x in a.split('=', 1)[1].split(',') if x]) for a in sys.argv[2:]]
W = max(len(r[1]) for r in rows) * (T + 6) + 10; sh = Image.new('RGB', (W, len(rows) * (T + 36)), 'white'); d = ImageDraw.Draw(sh); y = 0
for lab, fs in rows:
    d.text((4, y + 1), lab, fill='black', font=FT); y += 16
    for i, f in enumerate(fs):
        im, s = th(f); x = 4 + i * (T + 6); sh.paste(im, (x, y)); d.rectangle([x - 1, y - 1, x + T, y + T], outline='grey')
        d.text((x + 2, y + T + 1), '%d %s' % (i, s), fill='black', font=FT)
    y += T + 20
sh.save(sys.argv[1], quality=80)
