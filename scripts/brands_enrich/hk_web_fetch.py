#!/usr/bin/env python3
"""Fetch pages for HandsKit research: direct first, then proxies from .env.
usage: hk_web_fetch.py <site> <url> [<url> ...]; saves to save/brands_20261222/src/<site>/"""
import os, re, sys, hashlib
from concurrent.futures import ThreadPoolExecutor
from curl_cffi import requests

ROOT = '/var/www/ls.radio-shop.com.ua/'
SRC = ROOT + 'save/brands_20261222/src/'
PX = []
for line in open(ROOT + '.env'):
    m = re.match(r'\s*((?:R?PROXY)[A-Z0-9_]*)\s*=\s*(.+)', line.strip())
    if m:
        v = m.group(2).strip().strip('"\'')
        PX.append(v if '://' in v else 'http://' + v)

def name(url):
    slug = re.sub(r'[^A-Za-z0-9]+', '_', url.split('://')[1])[:90]
    return slug + '_' + hashlib.md5(url.encode()).hexdigest()[:6] + '.html'

def get(site, url):
    os.makedirs(SRC + site, exist_ok=True)
    f = SRC + site + '/' + name(url)
    if os.path.exists(f):
        return url, 'cached', f
    last = ''
    for p in [None] + PX[:6]:
        try:
            r = requests.get(url, impersonate='chrome', timeout=30,
                             proxies={'http': p, 'https': p} if p else None)
            if r.status_code == 200 and 'captcha' not in r.text[:3000].lower():
                open(f, 'wb').write(r.content)
                return url, 200, f
            last = r.status_code
            if r.status_code == 404:
                break
        except Exception as e:
            last = type(e).__name__
    return url, last, ''

if __name__ == '__main__':
    with ThreadPoolExecutor(4) as ex:
        for u, s, f in ex.map(lambda u: get(sys.argv[1], u), sys.argv[2:]):
            print(s, u, f)
