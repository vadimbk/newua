#!/usr/bin/env python3
"""fetch.py <list.tsv: file, url> <out dir> [threads per channel]: parallel download through the direct line and the project proxies (RPROXY* of .env,
values are never printed). Finished files are kept, 404 is not repeated."""
import collections, os, queue, re, subprocess, sys, threading, time
lst, out = sys.argv[1], sys.argv[2]; per = int(sys.argv[3]) if len(sys.argv) > 3 else 3; os.makedirs(out, exist_ok=True)
env = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../.env'), encoding='utf-8').read()
ch = {'direct': ''}; ch.update({m.group(1): m.group(2).strip('"\' ') for m in re.finditer(r'^(RPROXY\w*)=(.+)$', env, re.M)})
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36'
q = queue.Queue(); st = collections.Counter(); off = collections.Counter(); miss = []; t0 = time.time()
for l in open(lst, encoding='utf-8'):
    f, u = l.rstrip('\n').split('\t')[:2]
    if not os.path.exists(os.path.join(out, f)): q.put((f, u, 0))
def run(c, i):
    while off[c] < 6:
        try: f, u, n = q.get_nowait()
        except queue.Empty: return
        p = os.path.join(out, f); t = p + '.%s%d.part' % (c, i); e = dict(os.environ)
        if ch[c]: e['https_proxy'] = e['http_proxy'] = ch[c]
        r = subprocess.run(['curl', '-sL', '--compressed', '--connect-timeout', '12', '-m', '60', '-A', UA, '-o', t, '-w', '%{http_code}', u], capture_output=True, text=True, env=e)
        if r.returncode == 0 and r.stdout == '200' and os.path.getsize(t) > 200: os.replace(t, p); st[c + ' ok'] += 1; off[c] = 0; continue
        st['%s %s rc%d' % (c, r.stdout, r.returncode)] += 1
        if os.path.exists(t): os.remove(t)
        if r.returncode == 0 and r.stdout in ('404', '410'): miss.append(f); continue
        off[c] += 1; time.sleep(2)
        if n < 4: q.put((f, u, n + 1))
        else: miss.append(f)
th = [threading.Thread(target=run, args=(c, i)) for c in ch for i in range(per)]
[t.start() for t in th]; [t.join() for t in th]
print('left', q.qsize(), 'in', round(time.time() - t0), 's', dict(st)); print('missing', len(miss), ' '.join(miss[:40]))
