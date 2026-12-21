#!/usr/bin/env python3
"""pick_photos.py <dir> <image root>: which downloaded photos go to which card -> photos_use.json. A photo the card already has
(perceptual hash) is skipped; a small main photo (< 500 px) is replaced by the first photo of the exact model."""
import json, os, re, sys, hashlib, subprocess, collections, html
from concurrent.futures import ProcessPoolExecutor
D, IMG = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(f'{D}/photos.json')); F = json.load(open(f'{D}/facts.json')); C = json.load(open(f'{D}/cards_ls.json'))
LAB = {l.split('\t')[0]: l.rstrip('\n').split('\t')[1] for l in open(f'{HERE}/series_labels.tsv')}
SKIP = {l.split('\t')[0] for l in open(f'{HERE}/photo_skip.tsv')} if os.path.exists(f'{HERE}/photo_skip.tsv') else set()  # looked through, not suitable
sys.path.insert(0, HERE)
from imgsim import sig, sim
HC = f'{D}/sig_cache.json'; H = json.load(open(HC)) if os.path.exists(HC) else {}
fn = lambda u: hashlib.md5((u + '\n').encode()).hexdigest()[:8] + '_' + u.split('/')[-1]
mk = lambda s: re.sub(r'[\s\-_]+', '', s.upper())
SAME = .82  # checked on 56 pairs: one view of one device 0.83-1.0, other views below 0.5
need = set(); cand = {}
for p, x in P.items():
    if p not in F: continue
    me = mk(F[p]['model']); l = [u for u in x['exact']] + [u for u in x['series'] if LAB.get(u) in ('-', '*') or mk(LAB.get(u, '?')) == me]
    cand[p] = [(u, f'{D}/img/{fn(u)}') for u in l if u not in SKIP and os.path.exists(f'{D}/img/{fn(u)}') and os.path.getsize(f'{D}/img/{fn(u)}')]
    if cand[p]: need |= {f for _, f in cand[p]} | {IMG + '/' + html.unescape(i) for i in [C[p]['image']] + C[p]['i'] if i}
with ProcessPoolExecutor(6) as ex:
    todo = [f for f in need if f not in H]
    for f, r in zip(todo, ex.map(sig, todo, chunksize=8)): H[f] = r
R = {}; n = collections.Counter()
if os.path.exists(f'{D}/cn/photos.json'):  # meters.uni-trend.com.cn, thermal cameras
    for p, l in json.load(open(f'{D}/cn/photos.json')).items(): cand[p] = [('cn', f'{D}/img/{g}') for g in l]
def S(f):
    if f not in H: H[f] = sig(f)
    return H[f]
size = lambda f: max(S(f)[:2]) if S(f) else 0
for p, l in cand.items():
    old = [IMG + '/' + html.unescape(i) for i in [C[p]['image']] + C[p]['i'] if i]; use = []; main = ''
    l = [(u, f) for u, f in l if size(f) >= 300]
    if not l: continue
    # the same picture in a better resolution replaces a small main photo
    if old and size(old[0]) < 500:
        z = sorted(((sim(S(old[0]), S(f)), f) for u, f in l), reverse=True)
        if z and z[0][0] >= SAME and size(z[0][1]) > 1.3 * size(old[0]): main = os.path.basename(z[0][1])
    elif not old and l: main = os.path.basename(l[0][1])
    for u, f in l:
        g = os.path.basename(f)
        if g == main: continue
        if any(sim(S(f), S(o)) >= SAME for o in old): n['already on the card'] += 1; continue
        if any(sim(S(f), S(f'{D}/img/{q}')) >= SAME for q in use + ([main] if main else [])): n['repeated view'] += 1; continue
        use.append(g)
    if main or use: R[p] = dict(main=main, extra=use, keep_old_main=False); n['main'] += bool(main); n['extra'] += len(use); n['cards'] += 1
json.dump(H, open(HC, 'w')); json.dump(R, open(f'{D}/photos_use.json', 'w'), indent=1); print(dict(n), 'cards with downloaded candidates', sum(1 for l in cand.values() if l))
