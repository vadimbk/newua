#!/usr/bin/env python3
"""get_img_proxy.py <work dir> [threads per proxy] [max files]: photos of photo_urls.txt through the project proxies (RPROXY* of .env), from the
end of the list, so that get_img.sh can go on from the start. Same file names as get_img.sh. Proxy values are never printed."""
import hashlib, os, queue, re, subprocess, sys, threading, time, collections
work = sys.argv[1]; per = int(sys.argv[2]) if len(sys.argv) > 2 else 3; lim = int(sys.argv[3]) if len(sys.argv) > 3 else 10**9
env = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../.env'), encoding='utf-8').read()
prox = {m.group(1): m.group(2).strip('"\' ') for m in re.finditer(r'^(RPROXY\w*)=(.+)$', env, re.M)}
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36'
name = lambda u: os.path.join(work, 'img', hashlib.md5((u + '\n').encode()).hexdigest()[:8] + '_' + os.path.basename(u))
urls = [u for u in dict.fromkeys(open(os.path.join(work, 'photo_urls.txt')).read().split()) if not os.path.exists(name(u))][::-1][:lim]
q = queue.Queue(); [q.put((u, 0)) for u in urls]; stat = collections.Counter(); off = collections.Counter(); t0 = time.time()
def run(p, i):
    while off[p] < 6:
        try: u, n = q.get_nowait()
        except queue.Empty: return
        f = name(u)
        if os.path.exists(f): continue
        tmp = f + '.%s%d.part' % (p, i)
        r = subprocess.run(['curl', '-sL', '--connect-timeout', '15', '-m', '90', '-A', UA, '-o', tmp, '-w', '%{http_code} %{content_type}', u], capture_output=True, text=True, env={**os.environ, 'https_proxy': prox[p], 'http_proxy': prox[p]})
        if r.returncode == 0 and r.stdout.startswith('200 image'): os.replace(tmp, f); stat[p + ' ok'] += 1; off[p] = 0
        else:
            stat[p + ' ' + r.stdout.strip() + ' rc%d' % r.returncode] += 1
            if os.path.exists(tmp): os.remove(tmp)
            if r.stdout.startswith('404'): print('404', u, flush=True); continue
            off[p] += 1; time.sleep(3)
            if n < 4: q.put((u, n + 1))
            else: print('failed', u, flush=True)
        time.sleep(0.5)
th = [threading.Thread(target=run, args=(p, i)) for p in prox for i in range(per)]
[t.start() for t in th]; [t.join() for t in th]
print(len(urls), 'asked,', sum(v for k, v in stat.items() if k.endswith(' ok')), 'ok, left', q.qsize(), 'in', round(time.time() - t0), 's', dict(stat))
