#!/usr/bin/env python3
"""shop_search.py <dump.json> <facts.json> <out dir>: extra photos of cards with a single photo in other shops, direct requests with pauses, one thread per site.
A hit counts only when the title (or the page address) holds the exact article. A site that answers 403/429 three times in a row is left alone.
out: <site>.json = {pid: [[image url, page, title]]}"""
import html, json, os, re, sys, threading, time, urllib.parse as U
import subprocess
D, F, O = json.load(open(sys.argv[1])), json.load(open(sys.argv[2])), sys.argv[3]
ONLY = set(sys.argv[4].split(',')) if len(sys.argv) > 4 else None
T = {p: F[p]['code'] for p, o in D.items() if len(o['images']) == 0}
def rx(c): return re.compile(r'(?<![0-9A-Za-z])' + re.escape(c).replace('V', '[VvВв]').replace(r'\-', r'[-_ ]') + r'(?![0-9]|[-_]\d(?!\d))', re.I)
class Stop(Exception): pass
bad = {}
def get(site, u):
    for i in range(2):
        r = subprocess.run(['curl', '-sL', '--compressed', '-m', '40', '-A', 'Mozilla/5.0', '-w', '\n%{http_code}', u], capture_output=True)
        t, _, c = r.stdout.decode('utf8', 'replace').rpartition('\n')
        if c == '200': bad[site] = 0; return t
        if c in ('403', '429'):
            bad[site] = bad.get(site, 0) + 1
            if bad[site] >= 3: raise Stop(c)
            time.sleep(30)
        else: time.sleep(3)
    return ''
def prom(p, c, R):
    t = get('prom', 'https://prom.ua/ua/search?search_term=' + U.quote('VIROK ' + c)); k = 'window.ApolloCacheState = '
    if k not in t: return
    d, _ = json.JSONDecoder().raw_decode(t[t.index(k) + len(k):]); st = [d]
    while st:
        o = st.pop()
        if isinstance(o, dict):
            if o.get('__typename') == 'Product' and o.get('image640') and rx(c).search(html.unescape(o.get('name') or '')):
                R.append([re.sub(r'_w\d+_h\d+_', '_w1280_h1280_', o['image640']), 'prom:%s %s' % (o['id'], (o.get('company') or {}).get('name')), o['name']])
            st += o.values()
        elif isinstance(o, list): st += o
def rozetka(p, c, R):
    t = get('rozetka', 'https://search.rozetka.com.ua/ua/search/api/v6/?text=' + U.quote('VIROK ' + c))
    try: g = [x['id'] for x in json.loads(t)['data']['goods'] or []][:8]
    except Exception: return
    for i in g:
        time.sleep(.6)
        try: j = json.loads(get('rozetka', 'https://product-api.rozetka.com.ua/v4/goods/get-main?front-type=xl&country=UA&lang=ua&goodsId=%s' % i))['data']
        except (ValueError, KeyError, TypeError): continue
        if rx(c).search(j.get('title') or ''): R += [[x['original']['url'], j['href'], j['title']] for x in j.get('images') or [] if x.get('original')]
def epicentr(p, c, R):
    t = get('epicentr', 'https://epicentrk.ua/ua/search/?q=' + U.quote('VIROK ' + c))
    for l in list(dict.fromkeys(x for x in re.findall(r'href="(/ua/shop/[^"]*\.html)"', t) if rx(c).search(x.replace('-', ' ')) or rx(c).search(x)))[:6]:
        time.sleep(1); q = get('epicentr', 'https://epicentrk.ua' + l)
        n = re.search(r'<h1[^>]*>(.*?)</h1>', q, re.S); R += [[x, 'https://epicentrk.ua' + l, re.sub('<[^>]+>', '', n[1]).strip() if n else ''] for x in dict.fromkeys(re.findall(r'https://cdn\.27\.ua/original/[^"\s\\]+', q))]
def yandex(p, c, R):
    t = get('yandex', 'https://yandex.com/images/search?text=' + U.quote('VIROK ' + c))
    if 'showcaptcha' in t[:5000] or 'CheckboxCaptcha' in t: raise Stop('captcha')
    for m in re.finditer(r'data-state="([^"]{100,})"', t):
        s = html.unescape(m[1])
        if '"origUrl"' not in s: continue
        for x in json.loads(s)['initialState']['serpList']['items']['entities'].values():
            n = x.get('snippet') or {}; ti = '%s %s' % (n.get('title') or '', x.get('alt') or '')
            if rx(c).search(ti) or rx(c).search(U.unquote(n.get('url') or '')) or rx(c).search(U.unquote(x['origUrl'].rsplit('/', 1)[-1])): R.append([x['origUrl'], n.get('url') or '', ti[:160]])
        break
P = {'prom': 3, 'rozetka': 1, 'epicentr': 1.5, 'yandex': 3}
def run(site):
    f = O + '/' + site + '.json'; A = json.load(open(f)) if os.path.exists(f) else {}
    for p, c in T.items():
        if p in A: continue
        R = []
        try: globals()[site](p, c, R)
        except Stop as e: print(site, 'refuses', e, 'after', len(A), flush=True); break
        except Exception as e: print(site, c, type(e).__name__, e, flush=True); continue
        A[p] = R; json.dump(A, open(f, 'w'), ensure_ascii=False); time.sleep(P[site])
    print(site, 'done', len(A), 'cards,', sum(1 for r in A.values() if r), 'with hits,', sum(map(len, A.values())), 'urls', flush=True)
th = [threading.Thread(target=run, args=(s,)) for s in P if not ONLY or s in ONLY]
[t.start() for t in th]; [t.join() for t in th]
