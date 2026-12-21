#!/usr/bin/env python3
"""fetch_old.py <work dir> [<work dir> ..]: old official product pages yato.com/products/11/<code> (web archive) for the codes of toya/miss.tsv -> old/<code>.html.
Exactly one thread per project proxy (owner's order 2026-12-21: very carefully), a pause between requests, a longer one when the archive refuses this route.
Proxy values are never printed. In stock first, then codes found in no catalogue.
Codes without a page go to old/miss.tsv. Restartable; runs again over the lists until nothing is new for the finished downloads."""
import collections, glob, json, os, re, sys, threading, time
from curl_cffi import requests
H = os.path.dirname(os.path.abspath(__file__)); K = set()
for f in glob.glob(H + '/../../save/yato_20261221/cat/*.txt') + glob.glob(H + '/../blog_audit_w2/toya_cat/*.txt'):
    s = open(f, encoding='utf-8', errors='replace').read(); K |= {re.sub(r'\s', '', x) for x in re.findall(r'Y[TG]\s?-\s?\d[\dA-Z]*', s)} | set(re.findall(r'(?<![\d.,-])\d{5}(?![\d.,])', s))
def code(p):
    n = re.sub(r'^\s*\w?V-\s*', '', p['upc']).strip(); m = re.search(r'Y[TG]\s?-\s?(\d[\dA-Z-]*)', p['upc']); return n if re.fullmatch(r'\d{4,6}', n) else re.sub(r'\s', '', m.group(0)) if m else n
def todo():
    o = []
    for W in sys.argv[1:]:
        os.makedirs(W + '/old', exist_ok=True)
        if not os.path.exists(W + '/toya/miss.tsv'): continue
        st = {code(p): int(p['quantity']) for p in json.load(open(W + '/before_ls_dump.json')).values()}
        m = W + '/old/miss.tsv'; bad = {l.split('\t')[0] for l in open(m)} if os.path.exists(m) else set()
        for l in open(W + '/toya/miss.tsv'):
            c = l.split('\t')[0]
            if c not in bad and not os.path.exists('%s/old/%s.html' % (W, c)): o.append((st.get(c, 0) <= 0, c in K, W, c))
    return sorted(o)
env = open(H + '/../../.env', encoding='utf-8').read(); A = re.search(r'(?m)^RPROXY1=.*?(?:://|=["\']?)([^:/@"\'=\s]+:[^@/]+)@', env).group(1)
RT = {'direct': None}; RT.update({m.group(1): m.group(2).strip('"\' ') for m in re.finditer(r'(?m)^(RPROXY\w*)=(.+)$', env)}); RT.update({str(p): 'http://%s@10.100.0.61:%d' % (A, p) for p in (25602, 25601, 25608, 25606)})
PAUSE = 6; lock = threading.Lock(); busy = set(); st = collections.Counter(); t0 = time.time()
def take():
    with lock:
        for a, b, W, c in todo():
            if (W, c) not in busy: busy.add((W, c)); return W, c
def run(n):
    px = RT[n] if not RT[n] or '://' in RT[n] else 'http://' + RT[n]
    s = requests.Session(impersonate='chrome', proxies={'http': px, 'https': px} if px else None); wait = PAUSE; bad = 0
    while bad < 6:
        x = take()
        if not x: return
        W, c = x
        try:
            r = s.get('http://web.archive.org/web/2018id_/http://yato.com/products/11/' + c, timeout=45)
            if r.status_code == 200 and c in r.text: open('%s/old/%s.html' % (W, c), 'w', encoding='utf-8').write('<!-- URL %s -->\n' % r.url + r.text); st[n + ' ok'] += 1; bad = 0; wait = max(PAUSE, wait * .8)
            elif r.status_code in (200, 404):
                with lock: open(W + '/old/miss.tsv', 'a').write('%s\t%d\n' % (c, r.status_code))
                st['none'] += 1; bad = 0
            else: raise RuntimeError('HTTP %d' % r.status_code)
        except Exception as e:
            bad += 1; st['%s %s' % (n, re.sub(r'\S*@\S*|\d+\.\d+\.\d+\.\d+\S*', '***', str(e))[:42])] += 1; wait = min(180, wait * 2.5); busy.discard(x)
        time.sleep(wait)
    st['stopped ' + n] = 1
th = [threading.Thread(target=run, args=(n,)) for n in RT]
for t in th: t.start(); time.sleep(.7)
k = 0
while any(t.is_alive() for t in th):
    time.sleep(1); k += 1
    if k % 30 == 0: print('%ds left %d %s' % (time.time() - t0, len(todo()), dict(st)), flush=True)
print('DONE left %d %s' % (len(todo()), dict(st)))
