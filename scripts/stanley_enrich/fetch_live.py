#!/usr/bin/env python3
"""fetch_live.py <work dir>: maker pages listed in <work dir>/hit_all.json ({pid: {site: url}}) -> <work dir>/live/<site>_<article>.html.gz.
Two threads per site, a short pause between requests, a site is left after 8 failures in a row. Restartable: existing files are skipped."""
import gzip, json, os, queue, sys, threading, time, collections
from curl_cffi import requests
W = sys.argv[1]; H = json.load(open(W + '/hit_all.json')); Q = collections.defaultdict(queue.Queue); st = collections.Counter(); bad = collections.Counter(); t0 = time.time()
name = lambda k, u: '%s/live/%s_%s.html.gz' % (W, k, u.split('/')[5].lower())
jobs = {(k, u) for h in H.values() for k, u in h.items()}
for k, u in sorted(jobs):
    if not os.path.exists(name(k, u)): Q[k].put(u)
def run(k):
    s = requests.Session(impersonate='chrome')
    while bad[k] < 8:
        try: u = Q[k].get_nowait()
        except queue.Empty: return
        try:
            r = s.get(u, timeout=30)
            if r.status_code == 200 and u.split('/')[5].lower() in r.text.lower():
                f = name(k, u); open(f + '.tmp', 'wb').write(gzip.compress(r.text.encode(), 4)); os.replace(f + '.tmp', f); st[k + ' ok'] += 1; bad[k] = 0
            else: raise RuntimeError('HTTP %d' % r.status_code)
        except Exception as e:
            bad[k] += 1; st[k + ' bad'] += 1; open(W + '/live_bad.tsv', 'a').write('%s\t%s\t%s\n' % (k, u, str(e)[:80])); time.sleep(5)
        time.sleep(.3)
th = [threading.Thread(target=run, args=(k,)) for k in list(Q) for _ in range(2)]
for t in th: t.start()
while any(t.is_alive() for t in th):
    time.sleep(20); print('%ds %s of %d' % (time.time() - t0, dict(st), len(jobs)), flush=True)
print('DONE', dict(st))
