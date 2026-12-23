#!/usr/bin/env python3
"""Crawl the product list pages of the maker's Alibaba store; save raw pages and print product URLs."""
import os, re, time
from curl_cffi import requests
D = '/var/www/ls.radio-shop.com.ua/save/brands_20261222/src/alibaba-yihua'
s = requests.Session(impersonate='chrome')
seen = {}
for n in range(1, 41):
    f = os.path.join(D, 'productlist-%d.html' % n)
    if not os.path.exists(f):
        r = s.get('https://gz-yh.en.alibaba.com/productlist-%d.html' % n, timeout=60)
        if r.status_code != 200:
            print('status', r.status_code, n)
            break
        open(f, 'wb').write(r.content)
        time.sleep(3)
    h = open(f, errors='ignore').read()
    new = 0
    for u in re.findall(r'//www\.alibaba\.com/product-detail/[^"\s?&\\]+?\.html', h):
        if u not in seen:
            seen[u] = 1
            new += 1
    print('page', n, 'new', new, len(h))
    if not new:
        break
open(os.path.join(D, 'product_urls.txt'), 'w').write(''.join('https:' + u + '\n' for u in seen))
print(len(seen))
