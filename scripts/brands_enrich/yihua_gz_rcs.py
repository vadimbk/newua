#!/usr/bin/env python3
"""rcscomponents.kiev.ua (dealer, second source): save the YIHUA search result pages."""
import os, re, sys, time, html
from curl_cffi import requests
D = '/var/www/ls.radio-shop.com.ua/save/brands_20261222/src/yihua-gz-second/rcs'
os.makedirs(D, exist_ok=True)
s = requests.Session(impersonate='chrome')
def get(u, f):
    p = os.path.join(D, f)
    if not os.path.exists(p):
        r = s.get(u, timeout=90)
        if r.status_code != 200:
            print(r.status_code, u)
            return ''
        open(p, 'wb').write(r.content)
        time.sleep(3)
    return open(p, errors='ignore').read()
h = get('https://www.rcscomponents.kiev.ua/search?q=yihua', 'search_1.html')
print(sorted(set(re.findall(r'href="([^"]*(?:[?&](?:p|page)=\d+)[^"]*)"', h)))[:20])
print(len(h))
for u, t in re.findall(r'<a[^>]+href="([^"]*/product/[^"]+)"[^>]*>(.*?)</a>', h, re.S)[:10]:
    print(u, re.sub(r'<[^>]+>|\s+', ' ', t)[:80])
i = h.lower().find('yihua', 20000); print(h[i-1200:i+600])
