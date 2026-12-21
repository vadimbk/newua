#!/usr/bin/env python3
"""shop_build.py <work dir> <image root>: files of shop_pick.tsv -> image/catalog/product/virok/*.jpg and <work dir>/shops/content.json (photos only) for virok_enrich.php plan|apply --save=<work dir>/shops"""
import json, os, subprocess, sys
from PIL import Image
W, IMG = sys.argv[1:3]; H = os.path.dirname(os.path.abspath(__file__)); S = W + '/shops'; F = json.load(open(W + '/facts.json')); D = json.load(open(S + '/dump_now.json')); C = {}
for p in sorted(F, key=int): C.setdefault(F[p]['code'], p)  # the lower id is the live card, a later double redirects to it
R = {}
for l in open(H + '/shop_pick.tsv'):
    if l[0] == '#': continue
    c, k, role = l.rstrip('\n').split('\t'); p = C[c]; src = S + '/img/' + k
    if c == '44V180': a = Image.open(W + '/img/17f4b8c3bb.jpg').convert('RGB'); w, h = a.size; a.paste('white', (int(w * .78), int(h * .74), w, h)); src = S + '/44V180_trigger.png'; a.save(src)
    n = 'catalog/product/virok/%s-%s.jpg' % (c.lower(), k[:6]); o = IMG + '/' + n; im = Image.open(src).convert('RGBA'); b = Image.new('RGBA', im.size, 'white'); b.alpha_composite(im); b = b.convert('RGB'); w, h = b.size
    trim = max(w, h) >= 800 and all(min(b.getpixel(q)) >= 250 for q in ((2, 2), (w - 3, 2), (2, h - 3), (w - 3, h - 3)))
    b.save(S + '/tmp.png'); subprocess.run(['convert', S + '/tmp.png', *(['-fuzz', '3%', '-trim', '+repage', '-bordercolor', 'white', '-border', '4%'] if trim else []), '-strip', '-resize', '1600x1600>', '-quality', '88', o], check=True)
    r = R.setdefault(p, dict(desc={}, attrs=[], **{'del': []}, main='', extra=[]))
    if role == 'main': r['main'] = n
    else: r['extra'].append(n)
os.remove(S + '/tmp.png'); json.dump(R, open(S + '/content.json', 'w'), indent=1); print(len(R), 'cards', sum(len(r['extra']) for r in R.values()), 'extra', sum(bool(r['main']) for r in R.values()), 'main')
