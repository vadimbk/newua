#!/usr/bin/env python3
"""Follow the JSON fragments of the rcscomponents YIHUA search and list all product URLs."""
import os, re, json, time
from curl_cffi import requests
D = '/var/www/ls.radio-shop.com.ua/save/brands_20261222/src/yihua-gz-second/rcs'
s = requests.Session(impersonate='chrome')
pat = re.compile(r'/product/[A-Za-z0-9._%-]+_\d+\.html')
L = dict.fromkeys(pat.findall(open(D + '/search_1.html', errors='ignore').read()))
for p in range(2, 30):
    f = D + '/search_%d.html' % p
    if not os.path.exists(f):
        r = s.get('https://www.rcscomponents.kiev.ua/search?q=yihua&page=%d&fragment=1' % p,
                  headers={'X-Requested-With': 'XMLHttpRequest'}, timeout=90)
        open(f, 'wb').write(r.content)
        time.sleep(3)
    try:
        j = json.load(open(f))
    except ValueError:
        break
    new = [u for u in pat.findall(j.get('html', '')) if u not in L]
    L.update(dict.fromkeys(new))
    print(p, len(new), len(L), sorted(k for k in j if k != 'html'))
    if not new:
        break
open(D + '/product_urls.txt', 'w').write('\n'.join(L) + '\n')
