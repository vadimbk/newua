#!/usr/bin/env python3
"""photos.py pick|sheets|conv <work dir> <image root>  (after scripts/zhongdi_enrich/photos.py)
pick   - photo_cand.json (pid -> [[source, file below the work dir]]) -> photos.json: pid -> {main, extra}: photos the card does not show yet (perceptual hash);
         a small main photo is replaced by the same picture in a better size, one below 400 px by the first maker photo; at most 5 added
sheets - contact sheets sheet_NN.jpg (grey = present, red = new main, green = added); decisions by eye: photo_skip.tsv (pid or *, 8 characters of the file key), photo_main.tsv (pid, key)
conv   - the chosen files as jpg into image/catalog/product/virok/ and photos_final.json"""
import collections, hashlib, html, json, os, re, subprocess, sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../unit_enrich'); from imgsim import sig, sim
CMD, W, IMG = sys.argv[1:4]; A = json.load(open(W + '/before_ls_dump.json')); SAME = .82
kid = lambda f: hashlib.md5(f.encode()).hexdigest()[:8]
MOD = {p: o['code'] for p, o in json.load(open(W + '/facts.json')).items()}
rd = lambda n: [l.split()[:2] for l in open(H + '/' + n) if l.strip() and l[0] != '#'] if os.path.exists(H + '/' + n) else []
SKIP = {tuple(x) for x in rd('photo_skip.tsv')}; bad = lambda p, f: (p, kid(f)) in SKIP or ('*', kid(f)) in SKIP or (p, '*') in SKIP
KEEP = {tuple(x) for x in rd('photo_keep.tsv')}
def parts(K): return K
def flat(f):
    from PIL import Image
    im = Image.open(f).convert('RGBA'); b = Image.new('RGBA', im.size, 'white'); b.alpha_composite(im); return b.convert('RGB')
def white(f):
    q = flat(f).convert('L').resize((64, 64)).load(); v = sorted([q[i, j] for i in range(64) for j in (0, 1, 62, 63)] + [q[j, i] for i in range(64) for j in (0, 1, 62, 63)]); return v[len(v) // 2] >= 225
def th(f, T):
    from PIL import Image
    try: im = flat(f)
    except Exception: return Image.new('RGB', (T, T), 'pink')
    im.thumbnail((T, T)); return im
cur = lambda p: [IMG + '/' + html.unescape(i) for i in [A[p]['image']] + A[p]['images'] if i]
def sheet(a):
    from PIL import Image, ImageDraw, ImageFont
    k, ps, U, T = a; FT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 13); im = Image.new('RGB', (9 * (T + 8) + 8, len(ps) * (T + 28)), 'white'); d = ImageDraw.Draw(im)
    for y, p in enumerate(ps):
        u = U[p]; r = [('grey', f, '') for f in cur(p)[:3]] + [('red', W + '/' + u['main'], 'M ' + kid(u['main']))] * bool(u['main']) + [('green', W + '/' + g, kid(g)) for g in u['extra']]
        d.text((4, y * (T + 28) + 3), '%s  %s  |  %s' % (p, MOD[p], html.unescape(A[p]['name']['2'])), fill='black', font=FT)
        for x, (c, f, t) in enumerate(r[:9]):
            X, Y = 4 + x * (T + 8), y * (T + 28) + 21; im.paste(th(f, T), (X + 2, Y + 2)); d.rectangle((X, Y, X + T + 3, Y + T + 3), outline=c, width=3); d.text((X + 6, Y + 5), t, fill=c, font=FT)
    im.save(W + '/sheet_%02d.jpg' % k, quality=80)
def white0(f):
    """white corners: the empty margin can be cut"""
    q = flat(f); w, h = q.size; return all(min(q.getpixel(c)) >= 250 for c in ((2, 2), (w - 3, 2), (2, h - 3), (w - 3, h - 3)))
def conv(x):
    src, dst = x; o = IMG + '/' + dst
    if os.path.exists(o): return 0
    t = o + '.tmp.jpg'; tr = ['-fuzz', '3%', '-trim', '+repage', '-bordercolor', 'white', '-border', '4%'] if white0(W + '/' + src) else []; subprocess.run(['convert', W + '/' + src + '[0]', '-auto-orient', '-background', 'white', '-flatten', *tr, '-strip', '-resize', '1600x1600>', '-quality', '88', t], check=True, env={**os.environ, 'MAGICK_THREAD_LIMIT': '1'}); os.rename(t, o); return 1
if __name__ == '__main__':
    if CMD == 'pick':
        HC = W + '/sig_cache.json'; S = json.load(open(HC)) if os.path.exists(HC) else {}; K = parts(json.load(open(W + '/photo_cand.json'))); n = collections.Counter(); R = {}
        ALL = {p: [f for s, f in v if os.path.exists(W + '/' + f)] for p, v in K.items()}; K = {p: [f for f in v if not bad(p, f)] for p, v in ALL.items()}; need = {W + '/' + f for v in ALL.values() for f in v} | {f for p in K for f in cur(p)}; todo = [f for f in need if f not in S]
        with ProcessPoolExecutor(6) as ex:
            for f, r in zip(todo, ex.map(sig, todo, chunksize=4)): S[f] = r
        json.dump(S, open(HC, 'w')); size = lambda f: max(S[f][:2]) if S.get(f) else 0
        with ProcessPoolExecutor(6) as ex: g = [f for f in need if f.startswith(W + '/') and S.get(f)]; WH = dict(zip(g, ex.map(white, g, chunksize=8)))
        FORCE = dict(rd('photo_main.tsv'))
        for p, l in K.items():
            no = [S[W + '/' + f] for f in ALL[p] if (p, kid(f)) in SKIP and S.get(W + '/' + f)]; ok = lambda f: (p, kid(f)) in KEEP or FORCE.get(p) == kid(f) or not any(sim(S[W + '/' + f], q) >= .9 for q in no if S.get(W + '/' + f)); l = [f for f in l if ok(f)]; old = cur(p); new = [W + '/' + f for f in l]; new = [f for f in new if size(f) >= 400 and (WH.get(f) or (p, kid(f[len(W) + 1:])) in KEEP)]; o0 = size(old[0]) if old else 0; main = ''; use = []
            z = max(((sim(S[old[0]], S[f]), size(f), f) for f in new), default=(0, 0, '')) if o0 else (0, 0, '')
            if FORCE.get(p) == '-': pass
            elif p in FORCE: main = next(W + '/' + f for f in l if kid(f) == FORCE[p]); n['main by eye'] += 1
            elif z[0] >= SAME and o0 < 600 and z[1] > 1.3 * o0: main = z[2]; n['main: same picture, larger'] += 1
            elif o0 < 400 and new and size(new[0]) >= 1.5 * max(o0, 260): main = new[0]; n['main: instead of a small one'] += 1
            for f in new:
                if f == main or len(use) >= 5: continue
                if any(sim(S[f], S.get(o)) >= SAME for o in old): n['already on the card'] += 1; continue
                if any(sim(S[f], S[q]) >= SAME for q in use + ([main] if main else [])): n['repeated view'] += 1; continue
                use.append(f)
            if main or use: R[p] = dict(main=main[len(W) + 1:], extra=[f[len(W) + 1:] for f in use]); n['cards'] += 1; n['extra'] += len(use)
        json.dump(R, open(W + '/photos.json', 'w'), indent=1); print(dict(n))
    elif CMD == 'sheets':
        U = json.load(open(W + '/photos.json')); ps = sorted(U, key=lambda p: (MOD[p], int(p))); N = 12; parts = [ps[i:i + N] for i in range(0, len(ps), N)]
        with ProcessPoolExecutor(6) as ex: list(ex.map(sheet, [(i, x, U, 125) for i, x in enumerate(parts)]))
        print(len(parts), 'sheets')
    elif CMD == 'conv':
        U = json.load(open(W + '/photos.json')); J = {}; F = {}; os.makedirs(IMG + '/catalog/product/virok', exist_ok=True)
        for p, u in U.items():
            name = lambda f: 'catalog/product/virok/' + (re.sub(r'[^a-z0-9]+', '-', MOD[p].split(' ')[0].lower()).strip('-') or 'virok') + '-' + kid(f)[:6] + '.jpg'
            F[p] = dict(main=name(u['main']) if u['main'] else '', extra=[name(f) for f in u['extra']])
            for f in [u['main']] + u['extra']:
                if f: J[f, name(f)] = 1
        with ThreadPoolExecutor(6) as ex: k = sum(ex.map(conv, J))
        json.dump(F, open(W + '/photos_final.json', 'w'), indent=1); print(len(J), 'files,', k, 'converted')
