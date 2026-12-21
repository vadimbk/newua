#!/usr/bin/env python3
"""shop_photos.py get|sheets <work dir> <image root>: photos found by shop_search.py (<work dir>/shops/*.json).
get    - download, two threads per site, direct
sheets - per card: views that the card does not show yet (perceptual hash), one file per view (the largest), sheet_NN.jpg with file keys for a choice by eye"""
import collections, glob, hashlib, html, json, os, subprocess, sys, threading, time, urllib.parse as U, queue
from concurrent.futures import ProcessPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../unit_enrich'); from imgsim import sig, sim
CMD, W, IMG = sys.argv[1:4]; DONE = sys.argv[4].split(',') if len(sys.argv) > 4 else []; S = W + '/shops'; os.makedirs(S + '/img', exist_ok=True); SAME = .82
D = json.load(open(S + '/dump_now.json')); MOD = {p: o['code'] for p, o in json.load(open(W + '/facts.json')).items()}
key = lambda u: hashlib.md5(u.encode()).hexdigest()[:8]; path = lambda u: S + '/img/' + key(u)
A = collections.defaultdict(dict)
for s in ('rozetka', 'epicentr', 'prom', 'yandex'):
    f = '%s/%s.json' % (S, s)
    if os.path.exists(f):
        for p, r in json.load(open(f)).items():
            for u, pg, t in r:
                if u.startswith('//'): u = 'https:' + u
                if U.urlparse(u).netloc not in ('i.ytimg.com', 'virok.com.ua'): A[p].setdefault(u, [s, pg, t])
def get():
    Q = collections.defaultdict(queue.Queue); n = collections.Counter(); seen = set()
    for r in list(A.values()):
        for u in r:
            if u not in seen and not os.path.exists(path(u)): seen.add(u); Q[U.urlparse(u).netloc].put(u)
    def run(h):
        bad = 0
        while bad < 5:
            try: u = Q[h].get_nowait()
            except queue.Empty: return
            t = path(u) + '.part'; r = subprocess.run(['curl', '-sL', '-m', '40', '-A', 'Mozilla/5.0', '-o', t, '-w', '%{http_code}', u], capture_output=True, text=True)
            if r.stdout == '200' and os.path.exists(t) and os.path.getsize(t) > 3000: os.replace(t, path(u)); n['ok'] += 1; bad = 0
            else:
                n[h + ' ' + r.stdout] += 1; bad += r.stdout != '404'
                if os.path.exists(t): os.remove(t)
            time.sleep(.2)
    th = [threading.Thread(target=run, args=(h,)) for h in Q for i in range(2)]; [t.start() for t in th]; [t.join() for t in th]; print(len(seen), 'asked', dict(n))
def th(f, T):
    from PIL import Image
    im = Image.open(f).convert('RGBA'); b = Image.new('RGBA', im.size, 'white'); b.alpha_composite(im); b = b.convert('RGB'); b.thumbnail((T, T)); return b
def sheet(a):
    from PIL import Image, ImageDraw, ImageFont
    k, rows = a; T = 170; N = 9; FT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 13); im = Image.new('RGB', (N * (T + 6) + 6, len(rows) * (T + 40)), 'white'); d = ImageDraw.Draw(im)
    for y, (p, cs, new) in enumerate(rows):
        d.text((4, y * (T + 40) + 2), '%s  %s' % (MOD[p], html.unescape(D[p]['name']['2'])), fill='black', font=FT)
        for x, (f, t) in enumerate(([(c, 'now') for c in cs] + [(path(u), '%s x%d %d' % (key(u), n, z)) for u, n, z in new])[:N]):
            X, Y = 4 + x * (T + 6), y * (T + 40) + 18
            try: im.paste(th(f, T), (X, Y))
            except Exception: pass
            d.rectangle((X - 1, Y - 1, X + T, Y + T), outline='grey' if t == 'now' else 'green'); d.text((X + 2, Y + T + 2), t, fill='black', font=FT)
    im.save(S + '/sheet_%02d.png' % k)
def sheets():
    C = S + '/sig.json'; G = json.load(open(C)) if os.path.exists(C) else {}; cur = lambda p: [IMG + '/' + html.unescape(i) for i in [D[p]['image']] + D[p]['images'] if i]
    need = {path(u) for r in A.values() for u in r if os.path.exists(path(u))} | {f for p in A for f in cur(p)}; todo = [f for f in need if f not in G]
    with ProcessPoolExecutor(6) as ex:
        for f, r in zip(todo, ex.map(sig, todo, chunksize=8)): G[f] = r
    json.dump(G, open(C, 'w')); rows = []; no = []; n = collections.Counter()
    for p in sorted(D, key=lambda p: MOD[p]):
        if D[p]['images'] or p not in A or MOD[p] in DONE: continue
        cl = []; old = [G[f] for f in cur(p) if G.get(f)]
        for u in sorted((u for u in A[p] if G.get(path(u))), key=lambda u: -max(G[path(u)][:2])):
            g = G[path(u)]
            if max(g[:2]) < 450 or min(g[:2]) < 200: n['small'] += 1; continue
            if any(sim(g, o) >= SAME for o in old): n['already on the card'] += 1; continue
            c = next((c for c in cl if any(sim(g, G[path(v)]) >= SAME for v in c)), None)
            if c: c.append(u); n['repeated'] += 1
            else: cl.append([u])
        cl.sort(key=lambda c: -len(c)); n['views'] += len(cl)
        if cl: rows.append((p, cur(p), [(c[0], len(c), max(G[path(c[0])][:2])) for c in cl]))
        else: no.append(MOD[p])
    json.dump({p: [[key(u), u] + A[p][u] for u in A[p]] for p in A}, open(S + '/keys.json', 'w'), ensure_ascii=False)
    flat = [(p, c, v[i:i + 8]) for p, c, v in rows for i in range(0, len(v), 8)]; full = rows; rows = flat
    N = 6; Q = [(i // N, rows[i:i + N]) for i in range(0, len(rows), N)]
    for f in glob.glob(S + '/sheet_*.png'): os.remove(f)
    with ProcessPoolExecutor(6) as ex: list(ex.map(sheet, Q))
    print(len(full), 'cards with new views,', len(Q), 'sheets,', dict(n)); print('nothing new:', len(no), *no)
globals()[CMD]()
