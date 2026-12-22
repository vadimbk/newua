#!/usr/bin/env python3
"""photo_pick.py <work dir>: maker photos (photos.json, img/) + card photos -> photos_use.json pid -> {main, add, drop_old, old, src} (the format of
bosch_enrich/photo_conv.py) and facts.json {pid: {article}}; pair sheets pairs/p_NN.jpg (old | new main), 60 cards each.
Up to 6 maker photos, under 300 px and repeats (imgsim >= 0.93) skipped; an old photo that repeats the new main is dropped. photo_skip.tsv = not used, photo_main.tsv = goes first."""
import json, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../unit_enrich')
from imgsim import sig, sim
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageDraw, ImageFont
W = sys.argv[1]; IMG = H + '/../../html/image/'; P = json.load(open(W + '/photos.json')); D = json.load(open(W + '/before_ls_dump.json'))
SKIP = {l.split('\t')[0] for l in open(H + '/photo_skip.tsv') if l[0] != '#'} if os.path.exists(H + '/photo_skip.tsv') else set()
FIRST = {l.split('\t')[0].strip() for l in open(H + '/photo_main.tsv') if l[0] != '#'} if os.path.exists(H + '/photo_main.tsv') else set()
def art(c): return (c['mpn'] or c['upc'].split('-', 1)[1]).strip()
def one(pid):
    c = D[pid]; olds = [(f, sig(IMG + f)) for f in ([c['image']] if c['image'] else []) + c['images'] if os.path.exists(IMG + f)]; keep = []
    for f, u in sorted(P[pid], key=lambda x: 'img/' + x[0] not in FIRST):
        f = 'img/' + f
        if f in SKIP or not os.path.exists(W + '/' + f): continue
        try: s = sig(W + '/' + f)
        except Exception: continue
        if not s or max(s[0], s[1]) < 300 or any(sim(s, t) >= .93 for _, t in keep): continue
        keep.append((f, s))
        if len(keep) == 6: break
    if not keep: return pid, None
    return pid, {'main': keep[0][0], 'add': [f for f, s in keep[1:] if not any(t and sim(s, t) >= .93 for _, t in olds)], 'drop_old': [o for o, t in olds if t and sim(keep[0][1], t) >= .93], 'old': [o for o, _ in olds], 'src': 'live', 'sim': round(max([sim(keep[0][1], t) for _, t in olds if t] or [0]), 2)}
FT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 11); T = 128
def th(f):
    try: im = Image.open(f).convert('RGBA')
    except Exception: return Image.new('RGB', (T, T), 'pink')
    b = Image.new('RGBA', im.size, 'white'); b.alpha_composite(im); im = b.convert('RGB'); im.thumbnail((T, T)); return im
def sheet(a):
    n, ks, U = a; sh = Image.new('RGB', (6 * 268, 10 * 160), 'white'); d = ImageDraw.Draw(sh)
    for i, p in enumerate(ks):
        x, y = (i % 6) * 268 + 2, (i // 6) * 160; d.text((x, y + 1), p + ' ' + art(D[p]), fill='blue', font=FT); d.text((x, y + 14), D[p]['name']['2'][:40], fill='black', font=FT)
        if U[p]['old']: sh.paste(th(IMG + U[p]['old'][0]), (x, y + 29))
        sh.paste(th(W + '/' + U[p]['main']), (x + 132, y + 29)); d.rectangle([x + 131, y + 28, x + 261, y + 158], outline='red')
    sh.save('%s/pairs/p_%02d.jpg' % (W, n), quality=82)
if __name__ == '__main__':
    with ProcessPoolExecutor(2) as ex: U = {p: v for p, v in ex.map(one, list(P), chunksize=20) if v}
    json.dump(U, open(W + '/photos_use.json', 'w'), indent=0); json.dump({p: {'article': art(c)} for p, c in D.items()}, open(W + '/facts.json', 'w'))
    os.makedirs(W + '/pairs', exist_ok=True); ks = sorted((p for p in U if U[p]['sim'] < .93), key=int)
    with ProcessPoolExecutor(2) as ex: list(ex.map(sheet, [(i // 60 + 1, ks[i:i + 60], U) for i in range(0, len(ks), 60)]))
    print(len(U), 'cards, photos', sum(1 + len(v['add']) for v in U.values()), 'old main repeats', len(U) - len(ks), 'to look at', len(ks), 'no photo', len(P) - len(U))
