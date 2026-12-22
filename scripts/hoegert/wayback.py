#!/usr/bin/env python3
"""archived sheets (web.archive.org) of discontinued articles from no_source.json -> wayback/<file>.txt, two at a time"""
import glob, json, os, re, sys, subprocess, tempfile, time, collections, requests
from concurrent.futures import ThreadPoolExecutor
W = sys.argv[1]; os.makedirs(W + '/wayback', exist_ok=True); os.chdir(W + '/wayback'); N = json.load(open('../no_source.json')); R = [l.split() for f in glob.glob('cdx_*.txt') for l in open(f) if l.startswith('http')]
def codes(f):
    f = f.upper().replace('%20', '_'); s = set(re.findall(r'HT\d[A-Z]\d{3}(?:-\d(?=[_.]))?', f))
    for a, b, c in re.findall(r'(HT\d[A-Z])(\d{3})-(?:HT\d[A-Z])?(\d{3})(?!\d)', f): s |= {a + '%03d' % i for i in range(int(b), int(c) + 1)} if int(c) - int(b) < 100 else set()
    return s
I = collections.defaultdict(list)
for u, t, *_ in R:
    f = u.rsplit('/', 1)[1]; m = re.search(r'_(RU|UK|UA|EN|PL)(?:[-_]\d+)*\.pdf', f, re.I)
    if m:
        for c in codes(f): I[c].append((m[1].upper(), u, t))
A = {}; J = {}
for a, *_ in N:
    b = re.sub(r'^\.|[_.][A0-9]*$', '', a); k = re.match(r'HT\d[A-Z]\d{3}', b); f = I.get(b) or (I.get(k[0]) if k else None)
    if f: A[a] = [x[1].rsplit('/', 1)[1] for x in f]; J.update({x[1]: x[2] for x in f})
print(len(N), 'without a source,', len(A), 'have archived sheets,', len(J), 'files')
def get(x):
    o = x[0].rsplit('/', 1)[1] + '.txt'
    if os.path.exists(o): return 'kept'
    for k in range(3):
        try:
            r = requests.get('https://web.archive.org/web/%sid_/%s' % (x[1], x[0]), timeout=40)
            if r.content[:4] == b'%PDF':
                with tempfile.NamedTemporaryFile(suffix='.pdf') as t: t.write(r.content); t.flush(); open(o, 'wb').write(subprocess.run(['pdftotext', '-layout', t.name, '-'], capture_output=True).stdout)
                return 'ok'
            e = r.status_code
        except Exception as z: e = type(z).__name__
        time.sleep(4 * (k + 1))
    return e
json.dump(A, open('articles.json', 'w'), ensure_ascii=False); t0 = time.time()
with ThreadPoolExecutor(3) as ex: print(collections.Counter(ex.map(get, J.items())), round(time.time() - t0), 's')
print('still nothing:', [a for a, p, e, q in N if a not in A and not e])
