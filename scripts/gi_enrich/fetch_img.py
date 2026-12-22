#!/usr/bin/env python3
"""fetch_img.py <urls.txt> <img dir> [threads per route]
Photos over direct + PROXY*/RPROXY* of the project .env (values never printed); GI_ROUTES=a,b picks routes.
File = <img dir>/<md5(url)[:10]>_<basename>; only answers with an image content type are kept. Restartable.
fname(url) is imported by the build to find the file of a URL."""
import hashlib, os, queue, re, sys, threading, time, collections


def fname(d, u):
    b = re.sub(r'[^\w.-]', '_', os.path.basename(u.split('?')[0]))[-80:]
    return os.path.join(d, hashlib.md5(u.encode()).hexdigest()[:10] + '_' + b)


if __name__ == '__main__':
    from curl_cffi import requests as cr
    src, out = sys.argv[1], sys.argv[2]
    per = int(sys.argv[3]) if len(sys.argv) > 3 else 2
    os.makedirs(out, exist_ok=True)
    env = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../.env'), encoding='utf-8').read()
    routes = {'direct': None}
    routes.update({m.group(1): m.group(2).strip('"\' ') for m in re.finditer(r'^((?:R?PROXY)\w*)=(.+)$', env, re.M)})
    if os.environ.get('GI_ROUTES'):
        routes = {k: v for k, v in routes.items() if k in os.environ['GI_ROUTES'].split(',')}
    urls = [u for u in dict.fromkeys(open(src).read().split()) if not os.path.exists(fname(out, u))]
    q = queue.Queue(); [q.put((u, 0)) for u in urls]
    stat = collections.Counter(); bad = collections.Counter(); lock = threading.Lock(); t0 = time.time(); done = [0]
    miss = open(os.path.join(out, 'missing.tsv'), 'a', encoding='utf-8')

    def work(route):
        s = cr.Session(impersonate='chrome', timeout=90)
        if routes[route]:
            s.proxies = {'http': routes[route], 'https': routes[route]}
        while bad[route] < 8:
            try:
                u, n = q.get_nowait()
            except queue.Empty:
                return
            try:
                r = s.get(u)
                if r.status_code in (404, 410):
                    with lock:
                        miss.write('%s\t%d\n' % (u, r.status_code)); miss.flush(); stat['404'] += 1
                    continue
                if r.status_code != 200 or not r.headers.get('content-type', '').startswith('image'):
                    raise RuntimeError('http %d %s' % (r.status_code, r.headers.get('content-type', '')[:20]))
                f = fname(out, u)
                open(f + '.part', 'wb').write(r.content); os.replace(f + '.part', f)
                with lock:
                    stat[route + ' ok'] += 1; bad[route] = 0; done[0] += 1
                    if done[0] % 1000 == 0:
                        print(done[0], 'files', round(time.time() - t0), 's', flush=True)
            except Exception as e:
                with lock:
                    stat['%s err %s' % (route, str(e)[:30])] += 1; bad[route] += 1
                if n < 4:
                    q.put((u, n + 1))
                else:
                    print('failed', u, e, flush=True)
                time.sleep(3)
            time.sleep(0.2)

    th = [threading.Thread(target=work, args=(r,)) for r in routes for _ in range(per)]
    [t.start() for t in th]; [t.join() for t in th]
    print(len(urls), 'urls,', done[0], 'saved, left', q.qsize(), 'in', round(time.time() - t0), 's', dict(stat), flush=True)
