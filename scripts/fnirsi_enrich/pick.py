#!/usr/bin/env python3
"""pick.py <work dir> <image root>: maker photos per card -> <dir>/photos_use.json {pid: {main, extra, skip}} (names below <dir>/img).
main = the featured photo of the card's variant, else photo 00 (the maker photo becomes the main one, Vadym 2026-12-22); the old main
goes to the gallery (content.py). extra = photos tied to no variant; accessory pages (one page, many different parts) give only the
variant photo. A maker photo that is already on the card (imgsim >= .82) is skipped; if it is the present main, the main stays.
Hand decisions: photo_fix.tsv (pid, main file or '-', extra files to drop, comma separated)."""
import html, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../unit_enrich'))
from imgsim import sig, sim
W, IMG = sys.argv[1:3]; SAME = .82; HERE = os.path.dirname(os.path.abspath(__file__))
P = {p['handle']: p for p in json.load(open(W + '/com/products.json'))['products']}
B = json.load(open(W + '/bundles.json')); D = json.load(open(W + '/dump_ls_first.json'))
ACC = {'power-charging', 'hs-01-tips', 'f245-f210-tips', 'soldering-station-replacement'}
FIX = {}
if os.path.exists(HERE + '/photo_fix.tsv'):
    for l in open(HERE + '/photo_fix.tsv'):
        if l.strip() and not l.startswith('#'):
            f = (l.rstrip('\n').split('\t') + ['', ''])[:3]; FIX[f[0]] = (f[1], [x for x in f[2].split(',') if x])
HC = W + '/sig_cache.json'; H = json.load(open(HC)) if os.path.exists(HC) else {}
def S(f):
    if f not in H: H[f] = sig(f)
    return H[f]
fn = lambda h, i: '%s/%02d.%s' % (h, i, P[h]['images'][i]['src'].split('?')[0].rsplit('.', 1)[-1].lower())
out = {}
for pid, b in B.items():
    h = b['handle']
    if not h: continue
    p = P[h]; ims = p['images']; ids = {im['id']: i for i, im in enumerate(ims)}
    vs = [v for v in p['variants'] if b['variant'] and v['title'].startswith(b['variant'])] if b['variant'] else []
    if b['variant'] and not vs: vs = [v for v in p['variants'] if b['variant'] in v['title']]
    vi = [ids[v['featured_image']['id']] for v in vs if v.get('featured_image') and v['featured_image']['id'] in ids]
    main = vi[0] if vi else 0
    extra = [] if h in ACC else [i for i, im in enumerate(ims) if not im['variant_ids'] and i != main]
    old = [IMG + html.unescape(x) for x in [D[pid]['image']] + D[pid]['images'] if x]
    r = {'main': fn(h, main), 'extra': [], 'skip': []}
    if old and sim(S(old[0]), S(W + '/img/' + r['main'])) >= SAME: r['skip'].append(r['main'] + ' = present main'); r['main'] = ''
    elif any(sim(S(o), S(W + '/img/' + r['main'])) >= SAME for o in old[1:]): r['skip'].append(r['main'] + ' = a gallery photo, main kept'); r['main'] = ''
    for i in extra:
        f = fn(h, i)
        if any(sim(S(o), S(W + '/img/' + f)) >= SAME for o in old): r['skip'].append(f + ' already on the card'); continue
        r['extra'].append(f)
    if pid in FIX:
        m, drop = FIX[pid]
        if m == '-': r['main'] = ''
        elif m: r['main'] = m
        r['extra'] = [x for x in r['extra'] if x not in drop and x != r['main']]
    out[pid] = r
json.dump(H, open(HC, 'w')); json.dump(out, open(W + '/photos_use.json', 'w'), indent=1)
print(len(out), 'cards, main', sum(1 for r in out.values() if r['main']), 'extra', sum(len(r['extra']) for r in out.values()))
