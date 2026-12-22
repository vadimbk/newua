#!/usr/bin/env python3
"""photos_get.py <work dir>: maker photos of every card with a maker page -> <work dir>/img/<pid>/<n>.<ext>, list in photos.json {pid: [[file, url]]}.
The page with the most photos gives the set. 6 threads. Restartable."""
import concurrent.futures as c, json, os, re, sys, threading
from curl_cffi import requests
W = sys.argv[1]; P = json.load(open(W + '/pages.json')); H = json.load(open(W + '/hit_all.json')); loc = threading.local(); J = []; R = {}
for pid, h in H.items():
    v = [P[k + '_' + u.split('/')[5].lower()] for k, u in h.items() if k + '_' + u.split('/')[5].lower() in P]
    if not v: continue
    best = max(v, key=lambda q: len(q['images']))['images'][:10]; R[pid] = []
    for i, u in enumerate(best): f = '%s/%d.%s' % (pid, i + 1, u.rsplit('.', 1)[1].lower()); R[pid].append([f, u]); J.append((f, u))
json.dump(R, open(W + '/photos.json', 'w'), indent=0)
def g(x):
    f, u = x; u = re.sub(r'(_\d+)\.jpg$', r'\1_1680.webp', u); p = W + '/img/' + f   # the bare .jpg of JSON-LD answers 404
    if os.path.exists(p): return 1
    if not hasattr(loc, 's'): loc.s = requests.Session(impersonate='chrome')
    for _ in range(3):
        try:
            r = loc.s.get(u, timeout=40)
            if r.status_code == 200 and len(r.content) > 1500 and r.headers.get('content-type', '').startswith('image'):
                os.makedirs(os.path.dirname(p), exist_ok=True); open(p + '.tmp', 'wb').write(r.content); os.replace(p + '.tmp', p); return 1
        except Exception: pass
    open(W + '/img_bad.tsv', 'a').write('%s\t%s\n' % (f, u)); return 0
with c.ThreadPoolExecutor(6) as e:
    n = ok = 0
    for r in e.map(g, J):
        n += 1; ok += r
        if n % 300 == 0: print(n, 'of', len(J), 'ok', ok, flush=True)
print('DONE', ok, 'of', len(J))
