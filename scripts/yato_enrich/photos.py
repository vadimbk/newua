#!/usr/bin/env python3
"""photos.py pick|sheets|conv <work dir> <image root>  (after scripts/zhongdi_enrich/photos.py)
pick   - img/<code>_<n> of the maker page -> photos.json: pid -> {main, extra}: photos the card does not show yet (perceptual hash), at most 5; the main photo
         is the maker's, the present one goes to the gallery (keep) unless the maker has the same view. suspect.tsv: cards whose main photo is like none of the maker's
sheets - contact sheets of suspect.tsv (grey = the card, green = the maker) sheet_NN.jpg; decisions by eye: photo_main.tsv (pid, number of the maker photo or "-" = keep)
conv   - the chosen files as jpg <= 1200 px into image/catalog/product/toya/ and photos_final.json"""
import collections, html, json, math, os, re, subprocess, sys
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from PIL import Image, ImageDraw, ImageFont, ImageStat
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H + '/../unit_enrich'); from imgsim import sim
CMD, W, IMG = sys.argv[1:4]; A = json.load(open(W + '/before_ls_dump.json')); SAME = .82; P = int(os.environ.get('PROCS', '3'))
CF = dict(l.split('\t') for l in open(H + '/code_fix.tsv').read().split('\n') if l); FIXED = lambda p: CF.get(str(p.get('product_id')))  # spare parts and cards with a foreign code in upc
def code(p):
    if FIXED(p): return FIXED(p)
    n = re.sub(r'^\s*\w?V-\s*', '', p['upc']).strip(); m = re.search(r'Y[TG]\s?-\s?(\d[\dA-Z-]*)', p['upc']) or re.search(r'Y[TG]-(\d[\dA-Z-]*)', p['name'].get('2', '')); return n if re.fullmatch(r'\d{4,6}', n) else re.sub(r'\s', '', m.group(0)) if m else n
def flat(im):
    if im.mode in ('RGBA', 'LA', 'P'): im = im.convert('RGBA'); b = Image.new('RGBA', im.size, 'white'); b.alpha_composite(im); im = b
    return im.convert('RGB')
def sig(f):
    """[w, h, proportions, 32x32 grey, spread, light border]"""
    try: im = Image.open(f); w, h = im.size; im.draft('RGB', (500, 500)); im = flat(im)
    except Exception: return None
    im.thumbnail((500, 500)); g = im.convert('L'); sd = ImageStat.Stat(g).stddev[0]; q = g.resize((32, 32)).getdata(); q = list(q); b = sorted([q[i] for i in range(32)] + [q[992 + i] for i in range(32)] + [q[32 * i] for i in range(32)] + [q[32 * i + 31] for i in range(32)])
    m = g.point(lambda v: 255 if v < 215 else 0); X, Y = m.size; row = list(m.resize((1, Y), Image.BOX).getdata()); col = list(m.resize((X, 1), Image.BOX).getdata()); y = [i for i, v in enumerate(row) if v > 3]; x = [i for i, v in enumerate(col) if v > 3]
    if len(y) < 5 or len(x) < 5: return [w, h, 0, [], round(sd, 1), b[64]]
    g = g.crop((x[0], y[0], x[-1] + 1, y[-1] + 1)); p = list(g.resize((32, 32), Image.BOX).getdata()); a = sum(p) / 1024; s = math.sqrt(sum((v - a) ** 2 for v in p) / 1024) + 1e-6
    return [w, h, round(g.width / g.height, 4), [round((v - a) / s, 2) for v in p], round(sd, 1), b[64]]
def rot(a):
    """best likeness of two photos when the first is turned by 15 degree steps (also mirrored): the same shot turned is no new view"""
    f, g = a
    def box(im):
        m = im.point(lambda v: 255 if v < 225 else 0).getbbox(); return im.crop(m) if m else im
    def vec(im): p = list(im.resize((28, 28), Image.BOX).getdata()); m = sum(p) / 784; s = math.sqrt(sum((v - m) ** 2 for v in p) / 784) + 1e-6; return [(v - m) / s for v in p]
    try:
        x = Image.open(f); x.draft('RGB', (240, 240)); x = flat(x).convert('L'); x.thumbnail((150, 150)); x = box(x); y = Image.open(g); y.draft('RGB', (240, 240)); y = flat(y).convert('L'); y.thumbnail((150, 150)); y = box(y); q = vec(y); r = y.width / y.height; b = 0
    except Exception: return 0
    for z in (x, x.transpose(Image.FLIP_LEFT_RIGHT)):
        for d in range(0, 360, 5):
            t = box(z.rotate(d, Image.BILINEAR, True, fillcolor=255)); 
            if abs(math.log((t.width / t.height) / r)) > .16: continue
            b = max(b, sum(i * j for i, j in zip(vec(t), q)) / 784)
    return b
cur = lambda p: [IMG + '/' + html.unescape(i) for i in [A[p]['image']] + A[p]['images'] if i]
CL = re.compile(r'футбол|толстов|брюк|комбинез|куртк|рубашк|поло|жилет|шорт|свитер|кофт|бель|костюм|термо', re.I)
def pages():
    F = collections.defaultdict(dict)
    for f in os.listdir(W + '/img'):
        m = re.match(r'(.*)_(\d+)\.\w+$', f)
        if m: F[m.group(1)][int(m.group(2))] = W + '/img/' + f
    return {p: F[code(A[p])] for p in A if F.get(code(A[p]))}
def th(f, T):
    try: im = Image.open(f); im.draft('RGB', (300, 300)); im = flat(im)
    except Exception: return Image.new('RGB', (T, T), 'pink')
    im.thumbnail((T, T)); return im
def sheet(a):
    k, L = a; T = 116; FT = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', 12); im = Image.new('RGB', (2 * 5 * (T + 6) + 10, -(-len(L) // 2) * (T + 24)), 'white'); d = ImageDraw.Draw(im); K = pages()
    for i, p in enumerate(L):
        x0, y = (i % 2) * 5 * (T + 6) + 4 + (i % 2) * 6, i // 2 * (T + 24); d.text((x0, y + 2), ('%s %s %s' % (p, code(A[p]), html.unescape(A[p]['name']['2'])))[:88], fill='black', font=FT)
        for x, (c, f) in enumerate([('grey', f) for f in cur(p)[:2]] + [('green', K[p][n]) for n in sorted(K[p])[:3]]): im.paste(th(f, T - 4), (x0 + x * (T + 6) + 2, y + 20)); d.rectangle((x0 + x * (T + 6), y + 18, x0 + x * (T + 6) + T, y + 18 + T), outline=c, width=2)
    im.save(W + '/sheet_%02d.jpg' % k, quality=82)
def conv(x):
    src, dst = x; o = IMG + '/' + dst
    if os.path.exists(o): return 0
    im = Image.open(src); im = flat(im); im.thumbnail((1200, 1200), Image.LANCZOS); im.save(o + '.part', 'JPEG', quality=88, optimize=True); os.rename(o + '.part', o); return 1
if __name__ == '__main__':
    if CMD == 'pick':
        K = pages(); HC = W + '/sig_cache.json'; S = json.load(open(HC)) if os.path.exists(HC) else {}; need = {f for v in K.values() for f in v.values()} | {f for p in K for f in cur(p)}; todo = sorted(f for f in need if f not in S); print(len(K), 'cards,', len(todo), 'pictures to read', flush=True)
        with ProcessPoolExecutor(P) as ex:
            for i, (f, r) in enumerate(zip(todo, ex.map(sig, todo, chunksize=16))):
                S[f] = r
                if i % 4000 == 3999: print(i + 1, flush=True)
        json.dump(S, open(HC, 'w')); size = lambda f: max(S[f][:2]) if S.get(f) else 0; n = collections.Counter(); R = {}; X = []
        FM = {l.split('\t')[0]: l.split('\t')[1].strip() for l in open(H + '/photo_main.tsv')} if os.path.exists(H + '/photo_main.tsv') else {}
        NO = set(open(H + '/photo_skip.tsv').read().split()) if os.path.exists(H + '/photo_skip.tsv') else set()  # the maker shows another colour of the housing: our photos stay alone
        for p, v in K.items():
            if p in NO: n['left as it is'] += 1; continue
            old = [f for f in cur(p) if S.get(f)]; top = 3 if CL.search(A[p]['name'].get('2', '')) else 6
            new = [v[k] for k in sorted(v) if k <= top and size(v[k]) >= 400 and S[v[k]][4] > 14 and min(S[v[k]][:2]) * 5 > size(v[k]) and (S[v[k]][5] >= 225 or k <= 6 and S[v[k]][4] > 35)]; use = []; main = ''; o0 = size(old[0]) if old and cur(p)[0] == old[0] else 0
            z = max(((sim(S[old[0]], S[f]), size(f), f) for f in new), default=(0, 0, '')) if o0 else (0, 0, ''); keep = ''
            # owner 2026-12-21: the TOYA photo is the main one; the present main photo moves to the gallery unless TOYA has the same view
            best = next((f for f in new if S[f][5] >= 225), new[0] if new else '')
            if FM.get(p) == '-': pass
            elif p in FM: main = v[int(FM[p])]; old = []; n['main by eye'] += 1
            elif not best: n['no usable maker photo'] += 1
            elif not o0: main = best; n['main: there was none'] += 1
            elif sim(S[old[0]], S[best]) >= SAME:
                if size(best) > 1.1 * o0: main = best; n['main: same picture, larger'] += 1
                else: n['main: already the TOYA picture'] += 1
            else:
                main = best; n['main: TOYA instead of ours'] += 1
                if z[0] >= SAME and z[1] >= o0 or o0 < 400: old = old[1:]
                else: keep = old[0]; n['our main to the gallery'] += 1
            if new and z[0] < .6 and p not in FM: X.append((z[0], p))
            for f in new:
                if f == main or len(use) >= 5: continue
                if any(sim(S[f], S.get(o)) >= SAME for o in old): n['already on the card'] += 1; continue
                if any(sim(S[f], S[q]) >= .93 for q in use + ([main] if main else [])): n['repeated view'] += 1; continue
                use.append(f)
            if main or use: R[p] = dict(main=main, extra=use, keep=keep); n['cards'] += 1; n['extra'] += len(use)
        PR = [(p, f, o) for p, r in R.items() for f in r['extra'][:3] + [r['keep']] * bool(r['keep']) for o in [r['main'] or (cur(p) or [''])[0]] if o]
        RC = W + '/rot_cache.json'; Q = json.load(open(RC)) if os.path.exists(RC) else {}; todo = list(dict.fromkeys((o, f) for p, f, o in PR if o + '|' + f not in Q)); print(len(todo), 'pairs to turn', flush=True)
        with ProcessPoolExecutor(P) as ex: Q.update(zip((a + '|' + b for a, b in todo), ex.map(rot, todo, chunksize=16)))
        json.dump(Q, open(RC, 'w'))
        for p, f, o in PR:
            if Q[o + '|' + f] >= .82:
                n['the same shot turned'] += 1
                if f == R[p]['keep']: R[p]['keep'] = ''
                else: R[p]['extra'].remove(f); n['extra'] -= 1
        R = {p: r for p, r in R.items() if r['main'] or r['extra']}; n['cards'] = len(R)
        json.dump(R, open(W + '/photos.json', 'w')); open(W + '/suspect.tsv', 'w').write('\n'.join('%s\t%.2f\t%s' % (p, z, code(A[p])) for z, p in sorted(X))); print(dict(n), 'suspect', len(X))
    elif CMD == 'sheets':
        L = [l.split('\t')[0] for l in open(W + '/suspect.tsv')]; N = 24; Q = [(i // N, L[i:i + N]) for i in range(0, len(L), N)]
        with ProcessPoolExecutor(P) as ex: list(ex.map(sheet, Q))
        print(len(Q), 'sheets')
    elif CMD == 'conv':
        U = json.load(open(W + '/photos.json')); os.makedirs(IMG + '/catalog/product/toya', exist_ok=True); name = lambda f: 'catalog/product/toya/' + re.sub(r'\.\w+$', '', os.path.basename(f)).lower() + '.jpg'; J = {}; F = {}
        for p, u in U.items():
            F[p] = dict(main=name(u['main']) if u['main'] else '', extra=([u['keep'][len(IMG) + 1:]] if u['keep'] else []) + [name(f) for f in u['extra']])
            for f in [u['main']] + u['extra']:
                if f: J[f] = name(f)
        with ProcessPoolExecutor(P) as ex: k = sum(ex.map(conv, J.items(), chunksize=16))
        json.dump(F, open(W + '/photos_final.json', 'w')); print(len(J), 'files,', k, 'converted')
