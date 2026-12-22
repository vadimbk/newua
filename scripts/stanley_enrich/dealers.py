#!/usr/bin/env python3
"""dealers.py <work dir>: dealer pages for the cards without a maker page (hit_all.json) -> <work dir>/dealers.json {pid: [{shop, url, name, specs, desc, images, ean}]}.
prom.ua answers 429 (bot protection) on product pages since 2026-12-22: switched off. kvshop.com.ua (search by article, the article must stand in the product URL) and prom.ua (the article must stand in the product name). Two threads per shop, restartable."""
import html, json, os, re, sys, threading, time, urllib.parse as up, collections
from curl_cffi import requests
W = sys.argv[1]; D = json.load(open(W + '/before_ls_dump.json')); H = json.load(open(W + '/hit_all.json')); O = W + '/dealers'; os.makedirs(O, exist_ok=True)
nz = lambda s: re.sub(r'[^a-z0-9]', '', s.lower()); lock = threading.Lock(); st = collections.Counter()
TODO = [(p, (c['mpn'] or c['upc'].split('-', 1)[1]).strip()) for p, c in D.items() if p not in H]
TODO.sort(key=lambda x: -int(D[x[0]]['quantity']))
def ld(t):
    for m in re.findall(r'<script[^>]*ld\+json[^>]*>(.*?)</script>', t, re.S):
        try: j = json.loads(m)
        except Exception: continue
        for x in (j if isinstance(j, list) else [j]):
            if isinstance(x, dict) and x.get('@type') == 'Product': return x
    return {}
def lines(t):
    b = re.sub(r'<(script|style|svg)\b.*?</\1>', ' ', t, flags=re.S); return [x.strip() for x in html.unescape(re.sub(r'\s*(?:<[^>]+>\s*)+', '\n', b)).split('\n') if x.strip()]
def kv(s, a):
    t = s.get('https://kvshop.com.ua/search/?q=' + up.quote(a), timeout=25).text; k = re.sub(r'-[A-Z]{2}$', '', a)
    U = [u for u in re.findall(r'href="(https://kvshop\.com\.ua/[^"]+\.html)"', t) if '/ru/' not in u and re.search('stanley', u) and nz(k) in nz(u.rsplit('/', 1)[1])]
    if not U: return None
    x = s.get(U[0], timeout=25).text; j = ld(x); L = lines(x); i = next((n for n, y in enumerate(L) if y.startswith('Характеристики ') and 'Stanley' in y), None); sp = []
    if i is not None:
        for y in L[i + 1:i + 90]:
            if re.match(r'(Відгуки|Схожі|Залишити|Опис|Показати)', y): break
            sp.append(y)
    im = j.get('image') or []; im = [im] if isinstance(im, str) else im
    im += [('https://kvshop.com.ua' + u if u[0] == '/' else u) for u in re.findall(r'(?:src|href)="([^"]*/users/products/[^"]+/big/[^"]+)"', x) if nz(k) in nz(u)]
    return {'shop': 'kvshop', 'url': U[0], 'name': j.get('name', ''), 'specs': sp, 'desc': '', 'images': list(dict.fromkeys(im)), 'ean': j.get('gtin13', '') or ''}
def prom(s, a):
    t = s.get('https://prom.ua/ua/search?search_term=' + up.quote('stanley ' + a), timeout=25).text; r = []
    U = list(dict.fromkeys(re.findall(r'"(/ua/p\d+-[^"?]*)', t)))[:12]
    # the article is checked on the product page, at most four pages are opened
    for u in U[:4]:
        x = s.get('https://prom.ua' + u, timeout=25).text; j = ld(x); n = j.get('name', '')
        if nz(re.sub(r'-[A-Z]{2}$', '', a)) in nz(n) or nz(a) == nz(str(j.get('sku', ''))) or nz(a) == nz(str(j.get('mpn', ''))):
            im = j.get('image') or []; pr = [[q.get('name'), q.get('value')] for q in j.get('additionalProperty') or []]
            r.append({'shop': 'prom', 'url': 'https://prom.ua' + u, 'name': n, 'specs': pr, 'desc': (j.get('description') or '')[:2500], 'images': [im] if isinstance(im, str) else im, 'ean': j.get('gtin13', '') or j.get('gtin', '') or ''})
        time.sleep(.3)
        if len(r) == 2: break
    return r or None
def run(shop, fn, part):
    s = requests.Session(impersonate='chrome'); bad = 0
    for p, a in TODO[part::2]:
        f = '%s/%s_%s.json' % (O, shop, p)
        if os.path.exists(f): continue
        try: v = fn(s, a); json.dump(v, open(f, 'w'), ensure_ascii=False); st[shop + (' hit' if v else ' none')] += 1; bad = 0
        except Exception as e:
            bad += 1; st[shop + ' err'] += 1; time.sleep(4)
            if bad > 8: st[shop + ' stopped'] += 1; return
        time.sleep(.4)
th = [threading.Thread(target=run, args=(n, f, k)) for n, f in (('kv', kv),) for k in (0, 1)]
for t in th: t.start()
while any(t.is_alive() for t in th): time.sleep(20); print(dict(st), 'of', len(TODO), flush=True)
R = collections.defaultdict(list)
for f in os.listdir(O):
    v = json.load(open(O + '/' + f)); 
    if v: R[f.split('_')[1][:-5]] += v if isinstance(v, list) else [v]
json.dump(R, open(W + '/dealers.json', 'w'), ensure_ascii=False); print('DONE', len(R), dict(st))
