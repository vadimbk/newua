#!/usr/bin/env python3
"""eopt.ua product pages, uk and ru, of every feed offer -> eopt/<uk|ru>_<slug>.html.gz. fetch_eopt.py <work dir> [direct threads] [threads per proxy].
The proxies are RPROXY* of .env (values never printed). Restartable."""
import collections, gzip, json, os, queue, re, sys, threading, time
import requests
W = sys.argv[1]; os.chdir(W); n = int(sys.argv[2]) if len(sys.argv) > 2 else 4; per = int(sys.argv[3]) if len(sys.argv) > 3 else 3
P = {m[1]: m[2].strip('"\' ') for m in re.finditer(r'^(RPROXY\w*)=(.+)$', open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../.env')).read(), re.M)}
S = sorted({m['eopt'].rsplit('/', 1)[1] for m in json.load(open('maker/match.json')).values() if m['eopt']})
q = queue.Queue(); name = lambda l, s: 'eopt/%s_%s.html.gz' % (l, s)
for s in S:
    for l in ('uk', 'ru'):
        if not os.path.exists(name(l, s)): q.put((l, s, 0))
st = collections.Counter(); t0 = time.time(); print(len(S), 'offers,', q.qsize(), 'pages to load', flush=True)
def run(px=None):
    h = requests.Session(); h.headers['User-Agent'] = 'Mozilla/5.0'
    if px: h.proxies = {'http': px, 'https': px}
    while True:
        try: l, s, k = q.get_nowait()
        except queue.Empty: return
        try:
            r = h.get('https://eopt.ua/%sproducts/%s' % ('ru/' if l == 'ru' else '', s), timeout=60)
            if r.status_code == 404: st['404'] += 1; print('404', l, s, flush=True); continue
            if r.status_code != 200 or b'<h1' not in r.content: raise RuntimeError(r.status_code)
            open(name(l, s) + '.part', 'wb').write(gzip.compress(r.content)); os.replace(name(l, s) + '.part', name(l, s)); st['ok'] += 1; st['ms'] += r.elapsed.total_seconds() * 1000
        except Exception as e:
            st['err %s' % e if isinstance(e, RuntimeError) else 'err ' + type(e).__name__] += 1; time.sleep(5 * (k + 1))
            if k < 4: q.put((l, s, k + 1))
            else: print('given up', l, s, flush=True)
T = [threading.Thread(target=run) for _ in range(n)] + [threading.Thread(target=run, args=(v,)) for v in P.values() for _ in range(per)]; [t.start() for t in T]; k = 0
while any(t.is_alive() for t in T):
    time.sleep(1); k += 1
    if k % 30 == 0: print('%ds left %d ok %d avg %d ms %s' % (time.time() - t0, q.qsize(), st['ok'], st['ms'] / max(1, st['ok']), {a: b for a, b in st.items() if a not in ('ok', 'ms')}), flush=True)
print('DONE %ds %s' % (time.time() - t0, dict(st)))
