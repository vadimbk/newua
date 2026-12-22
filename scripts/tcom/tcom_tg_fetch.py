#!/usr/bin/env python3
"""
Download supplier files for the Tcom import, in parallel, direct and through the project proxies (RPROXY* of .env).
Read-only for the supplier sites and for our DB. Files already on disk are never downloaded again.

  pages  --base=save/tcom --codes=<file, one code per line>
         tcom-group.com product pages (URL from research_20261220/tg_listing.tsv) -> <base>/tgpages/<code>.html.gz
         ("/" in a code becomes "_"); pages of save/tcom/new/tgpages are copied, not fetched.
  images --base=save/tcom --ids=<file, one i.nexo.com.ua image id per line>
         full-size photos (500x500, ?q=82) -> <base>/img/<id>.jpg; save/tcom/new/img/<id>.jpg is reused (hard link).

Options: --threads=<per route, default 3>. Proxy values are never printed.
"""
import collections, gzip, os, queue, re, shutil, subprocess, sys, threading, time

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..'))
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36'
OLD_PAGES = os.path.join(ROOT, 'save/tcom/new/tgpages')
OLD_IMG = os.path.join(ROOT, 'save/tcom/new/img')


def opts():
    o = {'threads': '3'}
    for a in sys.argv[2:]:
        m = re.match(r'--(\w+)=(.*)$', a)
        if not m: sys.exit('bad option ' + a)
        o[m.group(1)] = m.group(2)
    return o


def routes():
    env = open(os.path.join(ROOT, '.env'), encoding='utf-8').read()
    r = {'direct': None}
    for m in re.finditer(r'^(RPROXY\w*)=(.+)$', env, re.M): r[m.group(1)] = m.group(2).strip('"\' ')
    return r


def run(jobs, fetch, per):
    """jobs: [(key, url, dest, check)]; check(bytes) -> bool. Each route gets `per` threads; a route that fails 6 times in a row stops."""
    q = queue.Queue(); [q.put((j, 0)) for j in jobs]; stat = collections.Counter(); bad = collections.Counter(); t0 = time.time()
    def worker(name, proxy):
        while bad[name] < 6:
            try: j, n = q.get_nowait()
            except queue.Empty: return
            key, url, dest, check = j
            if os.path.exists(dest): continue
            body = fetch(url, proxy)
            if body is not None and check(body):
                tmp = dest + '.part%d' % threading.get_ident(); open(tmp, 'wb').write(body); os.replace(tmp, dest)
                stat['ok'] += 1; stat[name] += 1; bad[name] = 0
            else:
                bad[name] += 1; stat['retry'] += 1; time.sleep(3)
                if n < 4: q.put((j, n + 1))
                else: stat['failed'] += 1; print('failed', key, url, flush=True)
            if stat['ok'] and stat['ok'] % 200 == 0: print(time.strftime('%H:%M:%S'), dict(stat), flush=True)
            time.sleep(0.3)
    if not jobs: print('nothing to fetch'); return
    home = re.match(r'https?://[^/]+/', jobs[0][1]).group(0)
    live = {n: p for n, p in routes().items() if curl(home, p) is not None}    # probe on the home page: dead proxies are left out
    print('routes', sorted(live), flush=True)
    th = [threading.Thread(target=worker, args=(n, p)) for n, p in live.items() for _ in range(per)]
    [t.start() for t in th]; [t.join() for t in th]
    left = q.qsize()
    print('done in %d s' % (time.time() - t0), dict(stat), 'left in queue', left, flush=True)


def curl(url, proxy):
    env = dict(os.environ)
    for k in ('http_proxy', 'https_proxy', 'HTTP_PROXY', 'HTTPS_PROXY'): env.pop(k, None)
    if proxy: env['http_proxy'] = env['https_proxy'] = proxy
    r = subprocess.run(['curl', '-sL', '--compressed', '--connect-timeout', '15', '-m', '60', '-A', UA, '-w', '\n%{http_code}', url],
                       capture_output=True, env=env)
    if r.returncode != 0: return None
    body, _, code = r.stdout.rpartition(b'\n')
    return body if code == b'200' else None


def pages(o):
    base = o['base']; out = os.path.join(base, 'tgpages'); os.makedirs(out, exist_ok=True)
    want = [c.strip() for c in open(o['codes'], encoding='utf-8') if c.strip()]
    url = {}
    for line in open(os.path.join(base, 'research_20261220/tg_listing.tsv'), encoding='utf-8'):
        f = line.rstrip('\n').split('\t')
        if len(f) > 2: url.setdefault(f[0], f[2])
    jobs = []; copied = 0; nourl = []
    for c in want:
        dest = os.path.join(out, c.replace('/', '_') + '.html.gz')
        if os.path.exists(dest): continue
        old = os.path.join(OLD_PAGES, c.replace('/', '_') + '.html')
        if os.path.exists(old):
            with open(old, 'rb') as a, gzip.open(dest, 'wb') as b: shutil.copyfileobj(a, b)
            copied += 1; continue
        if c not in url: nourl.append(c); continue
        jobs.append((c, url[c], dest, None))
    print('codes', len(want), 'copied from save/tcom/new/tgpages', copied, 'not on tcom-group.com', len(nourl), 'to fetch', len(jobs), flush=True)
    code_of = {u: c for c, u, d, _ in jobs}
    ok = lambda b, c: b'</html>' in b and c.encode() in b          # a whole page that shows the code (goods without photos have no i.nexo link)
    jobs = [(c, u, d, lambda b: b[:2] == b'\x1f\x8b') for c, u, d, _ in jobs]     # the fetch below checks the page and returns it gzipped
    run(jobs, lambda u, p: (lambda b: gzip.compress(b) if b is not None and ok(b, code_of[u]) else None)(curl(u, p)), int(o['threads']))


def images(o):
    base = o['base']; out = os.path.join(base, 'img'); os.makedirs(out, exist_ok=True)
    ids = list(dict.fromkeys(i.strip() for i in open(o['ids'], encoding='utf-8') if i.strip()))
    jobs = []; linked = 0
    for i in ids:
        dest = os.path.join(out, i + '.jpg')
        if os.path.exists(dest): continue
        old = os.path.join(OLD_IMG, i + '.jpg')
        if os.path.exists(old):
            try: os.link(old, dest)
            except OSError: shutil.copy2(old, dest)
            linked += 1; continue
        jobs.append((i, 'https://i.nexo.com.ua/%s?q=82' % i, dest, lambda b: b[:3] == b'\xff\xd8\xff' or b[:4] == b'\x89PNG' or b[8:12] == b'WEBP'))
    print('images', len(ids), 'reused from save/tcom/new/img', linked, 'to fetch', len(jobs), flush=True)
    run(jobs, curl, int(o['threads']))


if __name__ == '__main__':
    if len(sys.argv) < 2 or sys.argv[1] not in ('pages', 'images'): sys.exit(__doc__)
    {'pages': pages, 'images': images}[sys.argv[1]](opts())
