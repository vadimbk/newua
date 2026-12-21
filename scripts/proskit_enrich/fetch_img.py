#!/usr/bin/env python3
"""fetch_img.py <work dir> [threads per channel] [k/n]: gallery photos of models.json -> img/<md5 8>_<file>, direct and through the project proxies
(RPROXY* of .env, values are never printed). Finished files are kept; k/n = only this part of the list."""
import collections, hashlib, json, os, queue, re, subprocess, sys, threading, time, urllib.parse
W = sys.argv[1]; per = int(sys.argv[2]) if len(sys.argv) > 2 else 4; k, n = map(int, (sys.argv[3] if len(sys.argv) > 3 else '1/1').split('/'))
env = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../.env'), encoding='utf-8').read()
ch = {'direct': ''}; ch.update({m.group(1): m.group(2).strip('"\' ') for m in re.finditer(r'^(RPROXY\w*)=(.+)$', env, re.M)})
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36'
name = lambda u: os.path.join(W, 'img', hashlib.md5(u.encode()).hexdigest()[:8] + '_' + re.sub(r'[^A-Za-z0-9._-]', '', urllib.parse.unquote(os.path.basename(u))))
D = json.load(open(W + '/models.json')); urls = list(dict.fromkeys(u for d in D.values() for l in ('en',) for u in (d.get(l) or {}).get('photos', [])))
todo = [u for u in urls if not os.path.exists(name(u))][k - 1::n]; q = queue.Queue(); [q.put((u, 0)) for u in todo]; st = collections.Counter(); off = collections.Counter(); t0 = time.time()
def run(c, i):
    while off[c] < 5:
        try: u, t = q.get_nowait()
        except queue.Empty: return
        f = name(u); tmp = f + '.part'; e = dict(os.environ)
        if ch[c]: e['https_proxy'] = ch[c]
        r = subprocess.run(['curl', '-sL', '--connect-timeout', '12', '-m', '400', '-C', '-', '--speed-limit', '2000', '--speed-time', '30', '-A', UA, '-e', 'https://www.proskit.com/', '-o', tmp, '-w', '%{http_code} %{content_type}', u.replace(' ', '%20')], capture_output=True, text=True, env=e)
        if r.returncode == 0 and re.match('20[06] image', r.stdout): os.replace(tmp, f); st[c + ' ok'] += 1; off[c] = 0; continue
        st[c + ' ' + r.stdout.strip()[:20] + ' rc%d' % r.returncode] += 1
        if r.returncode in (33, 36) or r.stdout.startswith(('4', '5')):
            if os.path.exists(tmp): os.remove(tmp)  # no resume here, or an error page
        if r.stdout.startswith('404'): print('404', u); continue
        off[c] += 1; time.sleep(2)
        if t < 4: q.put((u, t + 1))
        else: print('failed', u)
th = [threading.Thread(target=run, args=(c, i)) for c in ch for i in range(per)]
[t.start() for t in th]; [t.join() for t in th]
print(len(urls), 'photos,', len(todo), 'asked, left', q.qsize(), 'in', round(time.time() - t0), 's', dict(st), flush=True)
