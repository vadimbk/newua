#!/usr/bin/env python3
"""Fetch the product pages listed in src/alibaba-yihua/product_urls.txt (skips saved ones)."""
import os, time
from curl_cffi import requests
D = '/var/www/ls.radio-shop.com.ua/save/brands_20261222/src/alibaba-yihua'
os.makedirs(D + '/products', exist_ok=True)
s = requests.Session(impersonate='chrome')
bad = 0
for line in open(D + '/product_urls.txt'):
    u = line.split('\t')[0].strip()
    f = D + '/products/' + u.rsplit('/', 1)[1]
    if os.path.exists(f):
        continue
    r = s.get(u, timeout=60)
    if r.status_code != 200 or len(r.content) < 60000:
        print('bad', r.status_code, len(r.content), u, flush=True)
        bad += 1
        if bad > 8:
            break
        time.sleep(30)
        continue
    open(f, 'wb').write(r.content)
    time.sleep(3)
print('done')
