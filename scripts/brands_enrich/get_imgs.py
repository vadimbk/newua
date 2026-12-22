#!/usr/bin/env python3
"""Download images of facts/*.json into save/brands_20261222/img/<pid>/<n>.<ext>; skip files already there. 8 threads."""
import json, sys, os, urllib.request, concurrent.futures as cf, time
B = '/var/www/ls.radio-shop.com.ua/save/brands_20261222/'
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'
tasks = []
for fn in sys.argv[1:]:
    for pid, f in json.load(open(fn)).items():
        if not f.get('exact'):
            continue
        for n, u in enumerate(f.get('images', [])[:15]):
            if u.startswith('//'):
                u = 'https:' + u
            ext = os.path.splitext(u.split('?')[0])[1].lower() or '.jpg'
            tasks.append((u, B + 'img/%s/%02d%s' % (pid, n, ext)))

def get(t):
    u, p = t
    if os.path.exists(p) and os.path.getsize(p) > 0:
        return 'skip'
    os.makedirs(os.path.dirname(p), exist_ok=True)
    for i in range(3):
        try:
            d = urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': UA}), timeout=60).read()
            open(p, 'wb').write(d); return 'ok'
        except Exception as e:
            time.sleep(2 + 2 * i); err = str(e)
    return 'fail ' + u + ' ' + err

with cf.ThreadPoolExecutor(8) as ex:
    res = list(ex.map(get, tasks))
print(len(tasks), 'ok', res.count('ok'), 'skip', res.count('skip'))
for r in res:
    if r.startswith('fail'): print(r)
