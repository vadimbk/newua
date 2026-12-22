#!/usr/bin/env python3
"""Product sheets (PDF) of hoegert.com in UK/UA, RU and EN -> txt/<file>.txt (pdftotext -layout); the PDF itself is not kept.
fetch_pdf.py <work dir> [threads]. Restartable: existing texts are skipped. One connection per thread, no proxies."""
import collections, glob, html, json, os, queue, re, subprocess, sys, tempfile, threading, time, urllib.parse
import requests
W = sys.argv[1]; os.chdir(W + '/maker'); n = int(sys.argv[2]) if len(sys.argv) > 2 else 8
C = {}
for f in glob.glob('api/p*.json'):
    for p in json.load(open(f)): C[p['id']] = p
L = {}
for p in C.values():
    for u in re.findall(r'https?://[^\s\]<&]+?\.pdf', html.unescape(p['description'])):
        m = re.search(r'_(UA|UK|RU|EN)(?:[-_]\d+)*\.pdf$', u, re.I)
        if m: L[u] = {'UA': 0, 'UK': 0, 'RU': 1, 'EN': 2}[m[1].upper()]
name = lambda u: 'txt/' + re.sub(r'[^\w.-]', '_', '_'.join(u.split('/')[-3:]))[:-4] + '.txt'
q = queue.Queue(); [q.put((u, 0)) for k, u in sorted((k, u) for u, k in L.items()) if not os.path.exists(name(u))]
st = collections.Counter(); t0 = time.time(); print(len(L), 'sheets,', q.qsize(), 'to load', flush=True)
def run():
    s = requests.Session(); s.headers['User-Agent'] = 'Mozilla/5.0'
    while True:
        try: u, k = q.get_nowait()
        except queue.Empty: return
        try:
            r = s.get(u, timeout=60)
            if r.status_code == 404: st['404'] += 1; print('404', u, flush=True); continue
            if r.status_code != 200 or r.content[:4] != b'%PDF': raise RuntimeError(r.status_code)
            with tempfile.NamedTemporaryFile(suffix='.pdf') as t:
                t.write(r.content); t.flush(); x = subprocess.run(['pdftotext', '-layout', t.name, '-'], capture_output=True, timeout=60).stdout
            open(name(u) + '.part', 'wb').write(x); os.replace(name(u) + '.part', name(u)); st['ok'] += 1; st['MB'] += len(r.content) / 1e6
        except Exception as e:
            st['err %s' % e if isinstance(e, RuntimeError) else 'err ' + type(e).__name__] += 1; time.sleep(3 * (k + 1))
            if k < 4: q.put((u, k + 1))
            else: print('given up', u, flush=True)
T = [threading.Thread(target=run) for _ in range(n)]; [t.start() for t in T]; k = 0
while any(t.is_alive() for t in T):
    time.sleep(1); k += 1
    if k % 30 == 0: print('%ds left %d %s' % (time.time() - t0, q.qsize(), {a: round(b) for a, b in st.items()}), flush=True)
print('DONE %ds %s' % (time.time() - t0, {a: round(b) for a, b in st.items()}))
