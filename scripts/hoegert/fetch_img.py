#!/usr/bin/env python3
"""Full-size photos of hoegert.com for the products matched to our cards -> img/<year>_<month>_<file>. fetch_img.py <work dir> [threads]. Restartable, main photos first."""
import collections, glob, json, os, queue, re, sys, threading, time
import requests
W = sys.argv[1]; os.chdir(W + '/maker'); n = int(sys.argv[2]) if len(sys.argv) > 2 else 8; os.makedirs('img', exist_ok=True)
use = {i for m in json.load(open('match.json')).values() for i in m['maker']}; L = {}
for f in glob.glob('api/p*.json'):
    for p in json.load(open(f)):
        if p['id'] in use:
            for k, x in enumerate(p['images']): L[x['src']] = min(k, L.get(x['src'], 99))
name = lambda u: 'img/' + re.sub(r'[^\w.-]', '_', '_'.join(u.split('/')[-3:]))
q = queue.Queue(); [q.put((u, 0)) for k, u in sorted((k, u) for u, k in L.items()) if not os.path.exists(name(u))]
st = collections.Counter(); t0 = time.time(); print(len(L), 'photos,', q.qsize(), 'to load', flush=True)
def run():
    s = requests.Session(); s.headers['User-Agent'] = 'Mozilla/5.0'
    while True:
        try: u, k = q.get_nowait()
        except queue.Empty: return
        try:
            r = s.get(u, timeout=60)
            if r.status_code == 404: st['404'] += 1; print('404', u, flush=True); continue
            if r.status_code != 200 or r.content[:3] not in (b'\xff\xd8\xff', b'\x89PN', b'RIF', b'GIF'): raise RuntimeError(r.status_code)
            open(name(u) + '.part', 'wb').write(r.content); os.replace(name(u) + '.part', name(u)); st['ok'] += 1; st['MB'] += len(r.content) / 1e6
        except Exception as e:
            st['err %s' % e if isinstance(e, RuntimeError) else 'err ' + type(e).__name__] += 1; time.sleep(3 * (k + 1))
            if k < 4: q.put((u, k + 1))
            else: print('given up', u, flush=True)
T = [threading.Thread(target=run) for _ in range(n)]; [t.start() for t in T]; k = 0
while any(t.is_alive() for t in T):
    time.sleep(1); k += 1
    if k % 30 == 0: print('%ds left %d %s' % (time.time() - t0, q.qsize(), {a: round(b) for a, b in st.items()}), flush=True)
print('DONE %ds %s' % (time.time() - t0, {a: round(b) for a, b in st.items()}))
