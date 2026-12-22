#!/usr/bin/env python3
"""fetch_urls.py <urls.txt> <out dir> [threads per route] [limit]
Plain page download (curl_cffi, Chrome) over direct + RPROXY* of the project .env (values never printed); GI_ROUTES=a,b picks routes.
File name = md5(url)[:12].html.gz; index.tsv in <out> maps file -> url -> http code. Restartable: done files are skipped."""
import gzip, hashlib, os, queue, re, sys, threading, time, collections
from curl_cffi import requests as cr

src, out = sys.argv[1], sys.argv[2]
per = int(sys.argv[3]) if len(sys.argv) > 3 else 2
lim = int(sys.argv[4]) if len(sys.argv) > 4 else 10 ** 9
os.makedirs(out, exist_ok=True)
env = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../.env'), encoding='utf-8').read()
routes = {'direct': None}
routes.update({m.group(1): m.group(2).strip('"\' ') for m in re.finditer(r'^((?:R?PROXY)\w*)=(.+)$', env, re.M)})
if os.environ.get('GI_ROUTES'):
    routes = {k: v for k, v in routes.items() if k in os.environ['GI_ROUTES'].split(',')}
fn = lambda u: os.path.join(out, hashlib.md5(u.encode()).hexdigest()[:12] + '.html.gz')
urls = [u for u in dict.fromkeys(open(src).read().split()) if not os.path.exists(fn(u))][:lim]
q = queue.Queue(); [q.put((u, 0)) for u in urls]
stat = collections.Counter(); bad = collections.Counter(); lock = threading.Lock(); t0 = time.time(); done = [0]
idx = open(os.path.join(out, 'index.tsv'), 'a', encoding='utf-8')


def work(route):
    s = cr.Session(impersonate='chrome', timeout=60)
    if routes[route]:
        s.proxies = {'http': routes[route], 'https': routes[route]}
    while bad[route] < 8:
        try:
            u, n = q.get_nowait()
        except queue.Empty:
            return
        try:
            r = s.get(u)
            if r.status_code not in (200, 404, 410):
                raise RuntimeError('http %d' % r.status_code)
            f = fn(u); tmp = f + '.part'
            with gzip.open(tmp, 'wt', encoding='utf-8') as g:
                g.write(r.text if r.status_code == 200 else '<!-- HTTP %d -->' % r.status_code)
            os.replace(tmp, f)
            with lock:
                idx.write('%s\t%s\t%d\n' % (os.path.basename(f), u, r.status_code)); idx.flush()
                stat[route + ' %d' % r.status_code] += 1; bad[route] = 0; done[0] += 1
                if done[0] % 500 == 0:
                    print(done[0], 'pages', round(time.time() - t0), 's', dict(stat), flush=True)
        except Exception as e:
            with lock:
                stat['%s err %s' % (route, str(e)[:40])] += 1; bad[route] += 1
            if n < 4:
                q.put((u, n + 1))
            else:
                print('failed', u, e, flush=True)
            time.sleep(5)
        time.sleep(0.4)


th = [threading.Thread(target=work, args=(r,)) for r in routes for _ in range(per)]
[t.start() for t in th]; [t.join() for t in th]
print(len(urls), 'urls,', done[0], 'saved, left', q.qsize(), 'in', round(time.time() - t0), 's', dict(stat), flush=True)
