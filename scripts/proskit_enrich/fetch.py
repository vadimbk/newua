#!/usr/bin/env python3
"""fetch.py <work dir> <list of slugs> [threads per channel]: product pages of proskit.com (en-US and zh-TW) -> pages/<slug>.<lang>.html
Channels: direct and the project proxies (RPROXY* of .env, values are never printed). Finished files are kept."""
import collections, os, queue, re, subprocess, sys, threading, time, urllib.parse
W, lst = sys.argv[1], sys.argv[2]; per = int(sys.argv[3]) if len(sys.argv) > 3 else 3
env = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../.env'), encoding='utf-8').read()
ch = {'direct': ''}; ch.update({m.group(1): m.group(2).strip('"\' ') for m in re.finditer(r'^(RPROXY\w*)=(.+)$', env, re.M)})
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36'
path = lambda s, l: os.path.join(W, 'pages', s.replace('/', '_') + '.' + l + '.html')
q = queue.Queue(); st = collections.Counter(); off = collections.Counter(); miss = []; t0 = time.time()
for s in dict.fromkeys(x.strip() for x in open(lst) if x.strip()):
    for l in ('en', 'zh'):
        if not os.path.exists(path(s, l)): q.put((s, l, 0))
def run(c, i):
    while off[c] < 6:
        try: s, l, n = q.get_nowait()
        except queue.Empty: return
        f = path(s, l); t = f + '.%s%d.part' % (c, i); e = dict(os.environ)
        if ch[c]: e['https_proxy'] = ch[c]
        u = 'https://www.proskit.com/Product/' + urllib.parse.quote(s) + '?hl=' + {'en': 'en-US', 'zh': 'zh-TW'}[l]
        r = subprocess.run(['curl', '-sL', '--connect-timeout', '15', '-m', '60', '-A', UA, '-o', t, '-w', '%{http_code} %{url_effective}', u], capture_output=True, text=True, env=e)
        ok = r.returncode == 0 and r.stdout.startswith('200') and '/Product/' in r.stdout
        if ok and 'ProductPic' in open(t, encoding='utf-8', errors='replace').read(): os.replace(t, f); st[c + ' ok'] += 1; off[c] = 0
        else:
            st[c + ' ' + r.stdout[:3] + ' rc%d' % r.returncode] += 1
            if os.path.exists(t): os.remove(t)
            if r.returncode == 0 and r.stdout[:3] in ('200', '404'): miss.append(s + '.' + l); continue
            off[c] += 1; time.sleep(3)
            if n < 4: q.put((s, l, n + 1))
            else: miss.append(s + '.' + l)
        time.sleep(0.3)
th = [threading.Thread(target=run, args=(c, i)) for c in ch for i in range(per)]
[t.start() for t in th]; [t.join() for t in th]
print('left', q.qsize(), 'in', round(time.time() - t0), 's', dict(st)); print('missing', ' '.join(miss))
