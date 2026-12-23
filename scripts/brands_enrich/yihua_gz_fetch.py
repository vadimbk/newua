#!/usr/bin/env python3
"""Fetch pages of www.yihua-gz.com listed in a URL file into src/yihua-gz/pages/ (skips existing)."""
import sys, os, time, hashlib, re
from curl_cffi import requests
D = '/var/www/ls.radio-shop.com.ua/save/brands_20261222/src/yihua-gz/pages'
os.makedirs(D, exist_ok=True)

def fname(u):
    path = u.split('yihua-gz.com', 1)[1].strip('/') or 'home'
    s = re.sub(r'[^A-Za-z0-9._-]+', '_', path)
    if len(s) > 120:
        s = s[:110] + '_' + hashlib.md5(u.encode()).hexdigest()[:8]
    return os.path.join(D, s + '.html')

session = requests.Session(impersonate='chrome')
for u in open(sys.argv[1]).read().split():
    f = fname(u)
    if os.path.exists(f):
        continue
    try:
        r = session.get(u, timeout=60)
    except Exception as e:
        print('ERR', u, e, flush=True)
        continue
    if r.status_code != 200:
        print(r.status_code, u, flush=True)
        time.sleep(5)
        continue
    with open(f, 'wb') as out:
        out.write(r.content)
    with open(os.path.join(D, 'urls.tsv'), 'a') as idx:
        idx.write(os.path.basename(f) + '\t' + u + '\n')
    time.sleep(4)
print('done', flush=True)
