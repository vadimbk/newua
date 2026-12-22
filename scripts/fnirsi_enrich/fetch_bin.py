#!/usr/bin/env python3
"""fetch_bin.py <list.tsv: url TAB file name> <out dir> [threads per route]
Binary download (PDF, images) with curl_cffi over direct + PROXY*/RPROXY* of the project .env (values never printed);
FN_ROUTES=a,b picks the routes. Restartable: existing non-empty files are skipped."""
import os, queue, re, sys, threading, time, collections
from curl_cffi import requests as cr
src, out = sys.argv[1], sys.argv[2]
per = int(sys.argv[3]) if len(sys.argv) > 3 else 2
os.makedirs(out, exist_ok=True)
env = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../.env'), encoding='utf-8').read()
routes = {'direct': None}
routes.update({m.group(1): m.group(2).strip('"\' ') for m in re.finditer(r'^((?:R?PROXY)\w*)=(.+)$', env, re.M)})
if os.environ.get('FN_ROUTES'):
    routes = {k: v for k, v in routes.items() if k in os.environ['FN_ROUTES'].split(',')}
jobs = [l.rstrip('\n').split('\t') for l in open(src) if l.strip()]
jobs = [(u, n) for u, n in jobs if not (os.path.exists(os.path.join(out, n)) and os.path.getsize(os.path.join(out, n)) > 0)]
q = queue.Queue(); [q.put((u, n, 0)) for u, n in jobs]
stat = collections.Counter(); bad = collections.Counter(); t0 = time.time()
def work(route):
    s = cr.Session(impersonate='chrome', timeout=120)
    if routes[route]: s.proxies = {'http': routes[route], 'https': routes[route]}
    while bad[route] < 6:
        try: u, n, k = q.get_nowait()
        except queue.Empty: return
        try:
            r = s.get(u)
            if r.status_code != 200: raise RuntimeError('http %d' % r.status_code)
            f = os.path.join(out, n); open(f + '.part', 'wb').write(r.content); os.replace(f + '.part', f)
            stat[route + ' ok'] += 1; bad[route] = 0
        except Exception as e:
            stat[route + ' err'] += 1; bad[route] += 1
            if k < 4: q.put((u, n, k + 1))
            time.sleep(2)
th = [threading.Thread(target=work, args=(r,)) for r in routes for _ in range(per)]
[t.start() for t in th]; [t.join() for t in th]
left = sum(1 for u, n in jobs if not os.path.exists(os.path.join(out, n)))
print('%d jobs, left %d in %d s %s' % (len(jobs), left, time.time() - t0, dict(stat)))
