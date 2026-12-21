#!/usr/bin/env python3
"""photos.py pick|sheets|conv <work dir> <image root>
pick   - photos.json: pid -> {main, extra: [file of img/]}: gallery photos of the card's own model that the card does not show yet (perceptual hash);
         a main photo below 500 px is replaced by the same picture in a better size, one below 400 px by the first photo of the maker
sheets - contact sheets sheet_NN.jpg to look through photos.json (grey = present, red = new main, green = added); decisions go to photo_skip.tsv
conv   - the chosen files as jpg into image/catalog/product/proskit/ and photos_final.json with their names"""
import collections, hashlib, html, json, os, re, subprocess, sys, urllib.parse
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../unit_enrich'); from imgsim import sig, sim
CMD, W, IMG = sys.argv[1:4]; A = json.load(open(W + '/cards_ls_0.json')); D = json.load(open(W + '/models.json')); SAME = .82
fn = lambda u: hashlib.md5(u.encode()).hexdigest()[:8] + '_' + re.sub(r'[^A-Za-z0-9._-]', '', urllib.parse.unquote(os.path.basename(u)))
SLUG = {l.split('\t')[0]: l.split('\t')[1] for l in open(W + '/match.tsv', encoding='utf-8')}
SKIP = {tuple(l.rstrip('\n').split('\t')[:2]) for l in open(H + '/photo_skip.tsv')} if os.path.exists(H + '/photo_skip.tsv') else set()  # (pid or *, file prefix)
bad = lambda p, f: any((q, f[:8]) in SKIP for q in (p, '*')) or (p, '*') in SKIP
def white(f):
    """light background: the median of the border is near white (amateur shots of packages on grey paper and black studio shots are left out)"""
    from PIL import Image
    im = Image.open(f).convert('RGBA'); b = Image.new('RGBA', im.size, 'white'); b.alpha_composite(im); im = b.convert('L').resize((64, 64)); q = im.load()
    v = sorted([q[i, j] for i in range(64) for j in (0, 1, 62, 63)] + [q[j, i] for i in range(64) for j in (0, 1, 62, 63)]); return v[len(v) // 2] >= 232 and v[len(v) // 8] >= 150
def th(f, T=150):
    from PIL import Image
    try: im = Image.open(f).convert('RGBA')
    except Exception: return Image.new('RGB', (T, T), 'pink')
    b = Image.new('RGBA', im.size, 'white'); b.alpha_composite(im); im = b.convert('RGB'); im.thumbnail((T, T)); return im
def sheet(a):
    from PIL import Image, ImageDraw, ImageFont
    k, ps, U, T = a; FT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 13); rows = []
    for p in ps:
        u = U[p]; r = [('grey', IMG + '/' + html.unescape(i), '') for i in ([A[p]['image']] + A[p]['images'])[:3] if i]
        r += [('red', W + '/img/' + u['main'], 'main ' + u['main'][:8])] * bool(u['main']) + [('green', W + '/img/' + g, g[:8]) for g in u['extra']]; rows.append((p, r))
    im = Image.new('RGB', (min(max(len(r) for _, r in rows), 9) * (T + 8) + 8, len(ps) * (T + 28)), 'white'); d = ImageDraw.Draw(im)
    for y, (p, r) in enumerate(rows):
        d.text((4, y * (T + 28) + 3), '%s  %s  |  %s' % (p, SLUG[p], html.unescape(A[p]['name']['2'])), fill='black', font=FT)
        for x, (c, f, t) in enumerate(r[:9]):
            X, Y = 4 + x * (T + 8), y * (T + 28) + 21; im.paste(th(f, T), (X + 2, Y + 2)); d.rectangle((X, Y, X + T + 3, Y + T + 3), outline=c, width=3); d.text((X + 6, Y + 5), t, fill=c, font=FT)
    im.save(W + '/sheet_%02d.jpg' % k, quality=78)
def conv(x):
    src, dst = x; o = IMG + '/' + dst
    if os.path.exists(o): return 0
    t = o + '.tmp.jpg'; subprocess.run(['convert', W + '/img/' + src + '[0]', '-auto-orient', '-background', 'white', '-flatten', '-strip', '-resize', '1600x1600>', '-quality', '88', t], check=True, env={**os.environ, 'MAGICK_THREAD_LIMIT': '1'}); os.rename(t, o); return 1
if __name__ == '__main__':
    if CMD == 'pick':
        HC = W + '/sig_cache.json'; S = json.load(open(HC)) if os.path.exists(HC) else {}; cand = {}; need = set()
        for p, s in SLUG.items():
            if not s: continue
            c = [fn(u) for u in (D[s].get('en') or {}).get('photos', [])]; c = [f for f in dict.fromkeys(c) if os.path.exists(W + '/img/' + f) and not bad(p, f)]
            if c: cand[p] = c; need |= {W + '/img/' + f for f in c} | {IMG + '/' + html.unescape(i) for i in [A[p]['image']] + A[p]['images'] if i}
        todo = [f for f in need if f not in S]
        with ProcessPoolExecutor(6) as ex:
            for f, r in zip(todo, ex.map(sig, todo, chunksize=4)): S[f] = r
        mine = [f for f in need if '/img/' in f and 'proskit_2' in f]; WC = W + '/white.json'; WH = json.load(open(WC)) if os.path.exists(WC) else {}
        with ProcessPoolExecutor(6) as ex:
            t2 = [f for f in mine if f not in WH and S.get(f)]
            for f, r in zip(t2, ex.map(white, t2, chunksize=8)): WH[f] = r
        json.dump(WH, open(WC, 'w')); json.dump(S, open(HC, 'w')); size = lambda f: max(S[f][:2]) if S.get(f) else 0; R = {}; n = collections.Counter()
        for p, l in cand.items():
            old = [IMG + '/' + html.unescape(i) for i in [A[p]['image']] + A[p]['images'] if i]; new = [W + '/img/' + f for f in l]; new = [f for f in new if size(f) >= 300 and WH.get(f)]; use = []; main = ''
            if not new: continue
            o0 = size(old[0]) if old else 0; z = max(((sim(S[old[0]], S[f]), f) for f in new), default=(0, '')) if o0 else (0, '')
            if o0 < 500 and z[0] >= SAME and size(z[1]) > 1.3 * o0: main = z[1]; n['main: same picture, larger'] += 1
            elif o0 < 400 and size(new[0]) >= 1.5 * max(o0, 300): main = new[0]; n['main: maker photo instead of a small or missing one'] += 1
            for f in new:
                if f == main: continue
                if any(sim(S[f], S.get(o)) >= SAME for o in old): n['already on the card'] += 1; continue
                if any(sim(S[f], S[q]) >= SAME for q in use + ([main] if main else [])): n['repeated view'] += 1; continue
                use.append(f)
            if main or use: R[p] = dict(main=os.path.basename(main), extra=[os.path.basename(f) for f in use]); n['cards'] += 1; n['extra'] += len(use)
        for l in open(H + '/photo_main.tsv'):  # decided by eye: the present main photo shows another product or an older version
            if l[0] == '#': continue
            p, f = l.split()[:2]; g = next(os.path.basename(x) for x in cand[p] if os.path.basename(x).startswith(f)); u = R.setdefault(p, dict(main='', extra=[])); u['extra'] = [x for x in u['extra'] if x != g]; u['main'] = g
        json.dump(R, open(W + '/photos.json', 'w'), indent=1); print(dict(n), 'candidates for', len(cand), 'cards')
    elif CMD == 'sheets':
        U = json.load(open(W + '/photos.json')); ps = sorted(U, key=lambda p: SLUG[p]); N = 12; parts = [ps[i:i + N] for i in range(0, len(ps), N)]
        with ProcessPoolExecutor(6) as ex: list(ex.map(sheet, [(i, x, {p: U[p] for p in x}, 118) for i, x in enumerate(parts)]))
        print(len(parts), 'sheets')
    elif CMD == 'conv':
        U = json.load(open(W + '/photos.json')); J = {}; F = {}; os.makedirs(IMG + '/catalog/product/proskit', exist_ok=True)
        for p, u in U.items():
            name = lambda f: 'catalog/product/proskit/' + re.sub(r'[^a-z0-9]+', '-', SLUG[p].lower()).strip('-') + '-' + f[:6] + '.jpg'
            F[p] = dict(main=name(u['main']) if u['main'] else '', extra=[name(f) for f in u['extra']])
            for f in [u['main']] + u['extra']:
                if f: J[f, name(f)] = 1
        with ThreadPoolExecutor(6) as ex: k = sum(ex.map(conv, J))
        json.dump(F, open(W + '/photos_final.json', 'w')); print(len(J), 'photos,', k, 'converted')
