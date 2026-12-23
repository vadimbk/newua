#!/usr/bin/env python3
"""photos_get.py <work dir>: photos of the maker page (match.tsv) and of the Masterclub offer -> img/<pid>/<b|m><n>.<ext>, list in photos.json {pid: [[file, url]]}. 5 threads per site, resumable."""
import concurrent.futures as c, json, os, re, sys, urllib.parse
from curl_cffi import requests
W = sys.argv[1].rstrip('/') + '/'; M = json.load(open(W + 'maker.json')); O = json.load(open(W + 'mc/offers.json')); D = json.load(open(W + 'dump_ls_0.json')); J = []; R = {}
MT = dict(l.rstrip('\n').split('\t')[:2] for l in open(os.path.dirname(os.path.abspath(__file__)) + '/match.tsv') if l[0] != '#')
for pid in D:
    for k, L in (('b', M[MT[pid]]['images'] if pid in MT else []), ('m', O.get(pid, {}).get('pictures', []))):
        for i, u in enumerate(L):
            f = '%s/%s%d.%s' % (pid, k, i + 1, u.split('?')[0].rsplit('.', 1)[1].lower()); R.setdefault(pid, []).append([f, u]); J.append((f, u))
json.dump(R, open(W + 'photos.json', 'w'), indent=0)
def g(x):
    f, u = x; p = W + 'img/' + f
    if os.path.exists(p): return 1
    for _ in range(3):
        try:
            r = requests.get(urllib.parse.quote(u, safe=':/%?=&'), impersonate='chrome', timeout=30)
            if r.status_code == 200 and len(r.content) > 1500 and r.headers.get('content-type', '').startswith('image'):
                os.makedirs(os.path.dirname(p), exist_ok=True); open(p + '.tmp', 'wb').write(r.content); os.replace(p + '.tmp', p); return 1
        except Exception: pass
    return 0
A = [j for j in J if 'bakutool' in j[1]]; B = [j for j in J if 'bakutool' not in j[1]]
with c.ThreadPoolExecutor(5) as e, c.ThreadPoolExecutor(5) as h:
    a, b = e.map(g, A), h.map(g, B); a, b = list(a), list(b)
print('maker', sum(a), 'of', len(A), '| masterclub', sum(b), 'of', len(B), '| cards', len(R)); print([j for j, r in zip(A + B, a + b) if not r][:10])
