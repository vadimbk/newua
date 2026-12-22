#!/usr/bin/env python3
"""fetch_arch.py <work dir>: archived Bosch product pages (key = <RU|UK|OT>_<article>) listed in <work dir>/archive_todo.tsv (pid, code, timestamp, original URL;
made from the CDX index of web.archive.org) -> <work dir>/arch/<code>.html. One thread per project proxy, a pause between requests,
a longer one when the archive refuses (owner 2026-12-21: very carefully). Proxy values are never printed. Restartable."""
import collections, os, re, sys, threading, time
from curl_cffi import requests
H = os.path.dirname(os.path.abspath(__file__)); W = sys.argv[1]; os.makedirs(W + '/arch', exist_ok=True)
T = [l.rstrip('\n').split('\t') for l in open(W + '/' + os.environ.get('TODO', 'archive_todo.tsv')) if l.strip()]
env = open(H + '/../../.env', encoding='utf-8').read(); RT = {'direct': None}; RT.update({m.group(1): m.group(2).strip('"\' ') for m in re.finditer(r'(?m)^(R?PROXY\w*)=(.+)$', env) if m.group(1) != 'PROXY_URL' and m.group(1) not in os.environ.get('SKIP_ROUTES', '').split(',')}); pass  # no squid exits here: that permission covers TOYA only
PAUSE = 6; lock = threading.Lock(); busy = set(); st = collections.Counter(); t0 = time.time()
todo = lambda: [t for t in T if not os.path.exists('%s/arch/%s.html' % (W, t[1])) and t[1] not in st.get('gone', ())]
GONE = set()
def take():
    with lock:
        for t in T:
            if t[1] not in busy and t[1] not in GONE and not os.path.exists('%s/arch/%s.html' % (W, t[1])): busy.add(t[1]); return t
def run(n):
    px = RT[n] if not RT[n] or '://' in RT[n] else 'http://' + RT[n]
    s = requests.Session(impersonate='chrome', proxies={'http': px, 'https': px} if px else None); wait = PAUSE; bad = 0
    while bad < 6:
        x = take()
        if not x: return
        pid, c, ts, url = x
        try:
            r = s.get('https://web.archive.org/web/%sid_/%s' % (ts, url), timeout=60)
            if r.status_code == 200 and c.split('_', 1)[1].lower() in r.text.lower(): open('%s/arch/%s.html' % (W, c), 'w', encoding='utf-8').write('<!-- URL %s -->\n' % url + r.text); st[n + ' ok'] += 1; bad = 0; wait = max(PAUSE, wait * .8)
            elif r.status_code in (200, 404):
                with lock: GONE.add(c); open(W + '/arch/miss.tsv', 'a').write('%s\t%d\n' % (c, r.status_code))
                st['none'] += 1; bad = 0
            else: raise RuntimeError('HTTP %d' % r.status_code)
        except Exception as e:
            bad += 1; st['%s %s' % (n, re.sub(r'\S*@\S*|\d+\.\d+\.\d+\.\d+\S*', '***', str(e))[:42])] += 1; wait = min(180, wait * 2.5)
            with lock: busy.discard(c)
        time.sleep(wait)
    st['stopped ' + n] = 1
th = [threading.Thread(target=run, args=(n,)) for n in RT]
for t in th: t.start(); time.sleep(.7)
k = 0
while any(t.is_alive() for t in th):
    time.sleep(1); k += 1
    if k % 30 == 0: print('%ds have %d of %d %s' % (time.time() - t0, len(os.listdir(W + '/arch')), len(T), dict(st)), flush=True)
print('DONE have %d of %d %s' % (len([f for f in os.listdir(W + '/arch') if f.endswith('.html')]), len(T), dict(st)))
