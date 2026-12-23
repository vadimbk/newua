#!/usr/bin/env python3
"""Fetch URLs to a directory once (polite, parallel). Usage: daier_web_fetch.py OUTDIR URLFILE [threads]"""
import sys, os, re, time, hashlib
from concurrent.futures import ThreadPoolExecutor
from curl_cffi import requests

def proxies():
    out = []
    for line in open('/var/www/ls.radio-shop.com.ua/.env'):
        m = re.match(r'^(?:export )?(PROXY\w*|RPROXY\w*)=(.*)$', line.strip())
        if m:
            v = m.group(2).strip().strip('"\'')
            if '://' not in v:
                v = 'http://' + v
            out.append(v)
    return out

def name(url):
    s = re.sub(r'^https?://[^/]+/', '', url)
    s = re.sub(r'[^A-Za-z0-9._-]+', '_', s).strip('_') or 'index'
    if len(s) > 120:
        s = s[:100] + '_' + hashlib.md5(url.encode()).hexdigest()[:10]
    if not re.search(r'\.(html?|pdf|json|xml)$', s, re.I):
        s += '.html'
    return s

def get(url, out):
    path = os.path.join(out, name(url))
    if os.path.exists(path) and os.path.getsize(path) > 500:
        return url, 'cached', path
    err = ''
    for p in [None] + proxies():
        try:
            r = requests.get(url, impersonate='chrome', timeout=40,
                             proxies={'http': p, 'https': p} if p else None)
            if r.status_code == 200 and len(r.content) > 500:
                open(path, 'wb').write(r.content)
                time.sleep(0.5)
                return url, 200, path
            err = r.status_code
            if r.status_code == 404:
                break
        except Exception as e:
            err = type(e).__name__
    return url, err, ''

if __name__ == '__main__':
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    urls = [u for u in open(sys.argv[2]).read().split() if u]
    with ThreadPoolExecutor(int(sys.argv[3]) if len(sys.argv) > 3 else 5) as ex:
        for res in ex.map(lambda u: get(u, out), urls):
            print(res[1], res[0], os.path.basename(res[2]))
            with open(os.path.join(out, '_index.tsv'), 'a') as f:
                if res[2]:
                    f.write(res[0] + '\t' + os.path.basename(res[2]) + '\n')
