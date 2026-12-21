#!/usr/bin/env python3
"""unmark.py <work dir>: copies of supplier photos without the site address and the logo of the supplier -> clean/<file>.png; photos.json then points to them.
Address (six main photos, box by eye): below the edge of the object white, above it the texture from the left at the same distance to the edge.
Logo (photo_logo.tsv): white rectangle in the lower right corner."""
import hashlib, json, os, sys
from PIL import Image
W = sys.argv[1]; H = os.path.dirname(os.path.abspath(__file__)); F = json.load(open(W + '/facts.json')); U = json.load(open(W + '/photos.json')); os.makedirs(W + '/clean', exist_ok=True)
BOX = {'19V510': (1974, 918, 2343, 978), '19V520': (1974, 948, 2343, 1008), '19V525': (1974, 948, 2343, 1008), '19V536': (1974, 948, 2343, 1008), '148017': (2028, 926, 2398, 986), '23V325': (1416, 1604, 1786, 1666)}
kid = lambda f: hashlib.md5(f.encode()).hexdigest()[:8]; LOGO = {tuple(l.split('\t')[:2]) for l in open(H + '/photo_logo.tsv') if l[0] != '#'}
def rgb(f): q = Image.open(f).convert('RGBA'); b = Image.new('RGBA', q.size, 'white'); b.alpha_composite(q); return b.convert('RGB')
def put(f, a): o = 'clean/' + os.path.splitext(os.path.basename(f))[0] + '.png'; a.save(W + '/' + o); return o
def curve(a, x0, x1, y0):
    """lower edge of the object as a parabola through three clean columns"""
    q = a.load(); edge = lambda x: max([y for y in range(y0 - 200, a.size[1]) if min(q[x, y]) < 235], default=y0); X = [x0 - 300, x0 - 8, x1 + 8]; Y = [sum(edge(x + i) for i in (-3, 0, 3)) / 3 for x in X]
    return lambda x: round(sum(Y[i] * (x - X[j]) * (x - X[k]) / ((X[i] - X[j]) * (X[i] - X[k])) for i, j, k in ((0, 1, 2), (1, 0, 2), (2, 0, 1))))
for p, u in U.items():
    c = F[p]['code']
    if c in BOX and u['main'].startswith('img/'):
        a = rgb(W + '/' + u['main']); x0, y0, x1, y1 = BOX[c]
        if c == '148017': a.paste('white', BOX[c])
        else:
            e = curve(a, x0, x1, y0); s = a.copy().load(); q = a.load(); d = x1 - x0
            for x in range(x0, x1):
                for y in range(y0, y1): q[x, y] = (255, 255, 255) if y > e(x) else s[x - d, min(max(y + e(x - d) - e(x), 0), a.size[1] - 1)]
        u['main'] = put(u['main'], a)
    for i, f in enumerate(u['extra']):
        if f.startswith('img/') and (p, kid(f)) in LOGO: a = rgb(W + '/' + f); w, h = a.size; a.paste('white', (int(w * .805), int(h * .77), w, h)); u['extra'][i] = put(f, a)
json.dump(U, open(W + '/photos.json', 'w'), indent=1); print(len(os.listdir(W + '/clean')), 'clean files')
