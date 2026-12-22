#!/usr/bin/env python3
"""photo_conv.py <work dir>: photos_use.json -> jpg (white background, <= 1200 px, q90) in html/image/catalog/product/stanley/m/<article>_<n>.jpg
and photos_final.json pid -> {main, extra: [paths below image/]}. The old main goes to the gallery (as for TOYA) unless it repeats the new main;
nothing is deleted from a card."""
import json, os, re, sys, time
from PIL import Image
W = sys.argv[1]; IMG = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../html/image/'); OUT = 'catalog/product/stanley/m/'
U = json.load(open(W + '/photos_use.json')); F = json.load(open(W + '/facts.json')); D = json.load(open(W + '/before_ls_dump.json'))
os.makedirs(IMG + OUT, exist_ok=True)
def conv(job):
    src, dst = job
    if os.path.exists(IMG + dst): return 0
    im = Image.open(src)
    if im.mode in ('RGBA', 'LA', 'P'): im = im.convert('RGBA'); b = Image.new('RGBA', im.size, 'white'); b.alpha_composite(im); im = b
    im = im.convert('RGB'); im.thumbnail((1200, 1200)); im.save(IMG + dst, 'JPEG', quality=90, optimize=True); time.sleep(.03); return 1
J = []; R = {}
for pid, u in U.items():
    art = re.sub(r'[^a-z0-9-]', '-', F[pid]['article'].lower()) + '_' + pid   # some articles stand on two cards
    files = ([u['main']] if u['main'] else []) + u['add']
    names = ['%s%s_%d.jpg' % (OUT, art, i + 1) for i in range(len(files))]
    J += [(os.path.join(W, f), n) for f, n in zip(files, names)]
    old_main = D[pid]['image']
    if u['main']:
        main, extra = names[0], names[1:]
        if old_main and old_main not in u['drop_old']: extra = [old_main] + extra
    else: main, extra = '', names
    R[pid] = {'main': main, 'extra': extra}
k = 0
for i, j in enumerate(J):   # one process; waits while the server is loaded
    while os.getloadavg()[0] > 6: time.sleep(10)
    k += conv(j)
    if i % 200 == 0: print(i, 'of', len(J), 'load', os.getloadavg()[0], flush=True)
json.dump(R, open(W + '/photos_final.json', 'w'), indent=0)
print(len(J), 'files,', k, 'converted,', len(R), 'cards')
