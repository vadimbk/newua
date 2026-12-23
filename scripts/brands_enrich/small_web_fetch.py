#!/usr/bin/env python3
"""Fetch URLs into save/brands_20261222/src/<site>/; skip existing files.
usage: small_web_fetch.py <site> <url>... (name = slug of url)"""
import os, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from curl_cffi import requests
ROOT = '/var/www/ls.radio-shop.com.ua/save/brands_20261222/src'

def name_of(u):
    s = re.sub(r'^https?://', '', u)
    s = re.sub(r'[^A-Za-z0-9._-]+', '_', s)[-150:]
    if not re.search(r'\.(pdf|json|jpg|png|html?)$', s, re.I):
        s += '.html'
    return s

def proxies():
    env = {}
    for line in open('/var/www/ls.radio-shop.com.ua/.env'):
        if '=' in line and not line.startswith('#'):
            k, v = line.strip().split('=', 1)
            env[k] = v.strip('"\'')
    return [env[k] for k in ('PROXY', 'PROXY1', 'PROXY6', 'PROXY8') if env.get(k)]

def fetch(site, u):
    d = os.path.join(ROOT, site)
    os.makedirs(d, exist_ok=True)
    f = os.path.join(d, name_of(u))
    if os.path.exists(f) and os.path.getsize(f) > 500:
        return u, f, 'cached'
    st = ''
    for p in [None] + proxies():
        try:
            r = requests.get(u, impersonate='chrome', timeout=60,
                             proxies={'http': p, 'https': p} if p else None)
            st = r.status_code
            if r.status_code == 200:
                open(f, 'wb').write(r.content)
                return u, f, 200
            if r.status_code in (404, 410):
                break
        except Exception as e:
            st = type(e).__name__
        time.sleep(2)
    return u, None, st

if __name__ == '__main__':
    site = sys.argv[1]
    with ThreadPoolExecutor(3) as ex:
        for res in ex.map(lambda u: fetch(site, u), sys.argv[2:]):
            print(*res)
