#!/usr/bin/env python3
"""fetch_img.py <work dir> [threads per exit] [photos per product]: large photos (pol_pl) of toya.json through the squid exits (owner's yes 2026-12-21)
-> img/<code>_<n>.<ext>. The main photos first. Restartable. Proxy values are never printed."""
import collections, json, os, queue, re, sys, threading, time
from curl_cffi import requests
W = sys.argv[1]; per = int(sys.argv[2]) if len(sys.argv) > 2 else 6; top = int(sys.argv[3]) if len(sys.argv) > 3 else 6; os.makedirs(W + '/img', exist_ok=True)
env = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../.env'), encoding='utf-8').read()
A = re.search(r'(?m)^RPROXY1=.*?(?:://|=["\']?)([^:/@"\'=\s]+:[^@/]+)@', env).group(1); EX = {str(p): 'http://%s@10.100.0.61:%d' % (A, p) for p in (25602, 25601, 25608, 25606)}
have = set(os.listdir(W + '/img')); L = []
for c, o in json.load(open(W + '/toya.json')).items():
    for i, x in enumerate(o['img'][:top]):
        u = x.get('pl') or x.get('pm'); f = '%s_%d.%s' % (c, i + 1, u.rsplit('.', 1)[1])
        if f not in have: L.append((i, f, u))
q = queue.Queue(); [q.put((f, u, 0)) for i, f, u in sorted(L)]; st = collections.Counter(); bad = collections.Counter(); t0 = time.time(); print(len(L), 'photos to load', flush=True)
def run(n):
    s = requests.Session(impersonate='chrome', proxies={'http': EX[n], 'https': EX[n]})
    while bad[n] < 20:
        try: f, u, k = q.get_nowait()
        except queue.Empty: return
        try:
            r = s.get('https://toya24.pl' + u, timeout=40)
            if r.status_code == 404: st['404'] += 1; continue
            if r.status_code != 200 or r.content[:3] not in (b'\xff\xd8\xff', b'\x89PN', b'RIF', b'GIF'): raise RuntimeError('HTTP %d' % r.status_code)
            p = '%s/img/%s' % (W, f); open(p + '.part', 'wb').write(r.content); os.replace(p + '.part', p); st[n] += 1; st['MB'] += len(r.content) / 1e6; bad[n] = 0
        except Exception as x:
            bad[n] += 1; st['err'] += 1; time.sleep(2)
            if k < 4: q.put((f, u, k + 1))
            else: st['given up'] += 1
th = [threading.Thread(target=run, args=(n,)) for n in EX for _ in range(per)]; [t.start() for t in th]; k = 0
while any(t.is_alive() for t in th):
    time.sleep(1); k += 1
    if k % 30 == 0: print('%ds left %d %s' % (time.time() - t0, q.qsize(), {a: round(b) for a, b in st.items()}), flush=True)
print('DONE %ds left %d %s' % (time.time() - t0, q.qsize(), {a: round(b) for a, b in st.items()}))
