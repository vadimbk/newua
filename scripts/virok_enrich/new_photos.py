#!/usr/bin/env python3
"""new_photos.py get|sheets|build <work dir> <image root>: photos of the NEW VIROK cards (new_facts.json: site pages and feed).
get    - download into <W>/img/<key8>, two threads per host, direct
sheets - per code: views (perceptual hash, SAME), the largest file of each view, small ones (< 450 px) out; photo_auto.json = default choice
         (main = first view of the site, else of the feed; extra = the other views, at most 5) and sheet_NN.png with file keys for a look by eye.
         Decisions by eye: new_photo_skip.tsv (code, key8: a view not to use), new_photo_main.tsv (code, key8: main photo)
build  - chosen files -> image/catalog/product/virok/<code>-<key6>.jpg (white background, trim of white borders on big photos) and photos_final.json"""
import collections, glob, hashlib, json, os, re, subprocess, sys, threading, time, queue, urllib.parse as U
from concurrent.futures import ProcessPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../unit_enrich'); from imgsim import sig, sim
CMD, W, IMG = sys.argv[1:4]; SAME = .82; os.makedirs(W + '/img', exist_ok=True)
F = json.load(open(W + '/new_facts.json')); key = lambda u: hashlib.md5(u.encode()).hexdigest()[:8]; path = lambda u: W + '/img/' + key(u)
rd = lambda n: [l.rstrip('\n').split('\t')[:2] for l in open(H + '/' + n, encoding='utf-8') if l.strip() and l[0] != '#'] if os.path.exists(H + '/' + n) else []
A = {k: list(dict.fromkeys(o.get('ua', {}).get('pics', []) + o.get('ru', {}).get('pics', []) + o['feed']['pics'])) for k, o in F.items()}
def get():
    Q = collections.defaultdict(queue.Queue); n = collections.Counter(); seen = set()
    for r in A.values():
        for u in r:
            if u not in seen and not os.path.exists(path(u)): seen.add(u); Q[U.urlparse(u).netloc].put(u)
    def run(h):
        bad = 0
        while bad < 5:
            try: u = Q[h].get_nowait()
            except queue.Empty: return
            t = path(u) + '.part'; r = subprocess.run(['curl', '-sL', '-m', '60', '-A', 'Mozilla/5.0', '-o', t, '-w', '%{http_code}', u], capture_output=True, text=True)
            if r.stdout == '200' and os.path.exists(t) and os.path.getsize(t) > 3000: os.replace(t, path(u)); n['ok'] += 1; bad = 0
            else:
                n[h + ' ' + r.stdout] += 1; bad += r.stdout != '404'
                if os.path.exists(t): os.remove(t)
            time.sleep(.2)
    th = [threading.Thread(target=run, args=(h,)) for h in Q for i in range(3)]; [t.start() for t in th]; [t.join() for t in th]; print(len(seen), 'asked', dict(n))
def th(f, T):
    from PIL import Image
    im = Image.open(f).convert('RGBA'); b = Image.new('RGBA', im.size, 'white'); b.alpha_composite(im); b = b.convert('RGB'); b.thumbnail((T, T)); return b
def sheet(a):
    from PIL import Image, ImageDraw, ImageFont
    k, rows = a; T = 190; N = 7; FT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 13); im = Image.new('RGB', (N * (T + 6) + 6, len(rows) * (T + 40)), 'white'); d = ImageDraw.Draw(im)
    for y, (c, name, vs) in enumerate(rows):
        d.text((4, y * (T + 40) + 2), '%s  %s' % (c, name[:110]), fill='black', font=FT)
        for x, (u, cnt, z, role) in enumerate(vs[:N]):
            X, Y = 4 + x * (T + 6), y * (T + 40) + 18
            try: im.paste(th(path(u), T), (X, Y))
            except Exception: pass
            d.rectangle((X - 1, Y - 1, X + T, Y + T), outline={'main': 'red', 'extra': 'green'}.get(role, 'grey'), width=3 if role else 1)
            d.text((X + 2, Y + T + 2), '%s x%d %d %s' % (key(u), cnt, z, 'site' if 'virok.com.ua/media' in u else 'feed'), fill='black', font=FT)
    im.save(W + '/sheet_%02d.png' % k)
def sheets():
    C = W + '/sig.json'; G = json.load(open(C)) if os.path.exists(C) else {}
    need = {path(u) for r in A.values() for u in r if os.path.exists(path(u))}; todo = [f for f in need if f not in G]
    with ProcessPoolExecutor(6) as ex:
        for f, r in zip(todo, ex.map(sig, todo, chunksize=8)): G[f] = r
    json.dump(G, open(C, 'w')); SK = {tuple(x) for x in rd('new_photo_skip.tsv')}; MN = dict(rd('new_photo_main.tsv')); AUTO = {}; rows = []; n = collections.Counter()
    for c in sorted(A):
        cl = []
        for u in A[c]:
            g = G.get(path(u))
            if not g: n['not downloaded'] += 1; continue
            if max(g[:2]) < 450 or min(g[:2]) < 200: n['small'] += 1; continue
            v = next((v for v in cl if any(sim(g, G[path(x)]) >= SAME for x in v)), None)
            if v: v.append(u); n['repeated'] += 1
            else: cl.append([u])
        views = [max(v, key=lambda u: max(G[path(u)][:2])) for v in cl]; cnt = {key(max(v, key=lambda u: max(G[path(u)][:2]))): len(v) for v in cl}
        ok = [u for u in views if (c, key(u)) not in SK]
        main = next((u for u in ok if key(u) == MN.get(c)), ok[0] if ok else None); extra = [u for u in ok if u != main][:5]
        AUTO[c] = {'main': main, 'extra': extra}; n['main'] += bool(main); n['extra'] += len(extra); n['no photo'] += not main
        name = F[c]['feed']['name']
        rows.append((c, name, [(u, cnt[key(u)], max(G[path(u)][:2]), 'main' if u == main else 'extra' if u in extra else '') for u in views]))
    json.dump(AUTO, open(W + '/photo_auto.json', 'w'), indent=0)
    for f in glob.glob(W + '/sheet_*.png'): os.remove(f)
    N = 8; Q = [(i // N, rows[i:i + N]) for i in range(0, len(rows), N)]
    with ProcessPoolExecutor(6) as ex: list(ex.map(sheet, Q))
    print(len(rows), 'codes,', len(Q), 'sheets,', dict(n)); print('without a photo:', *[c for c, v in AUTO.items() if not v['main']])
def build():
    from PIL import Image
    AUTO = json.load(open(W + '/photo_auto.json')); R = {}; os.makedirs(IMG + '/catalog/product/virok', exist_ok=True); tmp = W + '/tmp_build.png'
    for c, v in sorted(AUTO.items()):
        out = {'main': '', 'extra': []}
        for role, u in [('main', v['main'])] + [('extra', x) for x in v['extra']]:
            if not u: continue
            n = 'catalog/product/virok/%s-%s.jpg' % (re.sub(r'[^a-z0-9]+', '-', c.lower()).strip('-'), key(u)[:6]); o = IMG + '/' + n
            if not os.path.exists(o):
                im = Image.open(path(u)).convert('RGBA'); b = Image.new('RGBA', im.size, 'white'); b.alpha_composite(im); b = b.convert('RGB'); w, h = b.size
                trim = max(w, h) >= 800 and all(min(b.getpixel(q)) >= 250 for q in ((2, 2), (w - 3, 2), (2, h - 3), (w - 3, h - 3)))
                b.save(tmp); subprocess.run(['convert', tmp, *(['-fuzz', '3%', '-trim', '+repage', '-bordercolor', 'white', '-border', '4%'] if trim else []), '-strip', '-resize', '1600x1600>', '-quality', '88', o], check=True)
            if role == 'main': out['main'] = n
            else: out['extra'].append(n)
        R[c] = out
    if os.path.exists(tmp): os.remove(tmp)
    json.dump(R, open(W + '/photos_final.json', 'w'), indent=0); print(len(R), 'codes', sum(bool(r['main']) for r in R.values()), 'main', sum(len(r['extra']) for r in R.values()), 'extra')
globals()[CMD]()
