"""Polite cached fetcher for Mechanic dealer research. Never prints proxy values."""
import os, re, hashlib, time, random
from curl_cffi import requests

ROOT = '/var/www/ls.radio-shop.com.ua'
BASE = ROOT + '/save/brands_20261222'
ENV = {}
for line in open(ROOT + '/.env', errors='ignore'):
    m = re.match(r'\s*(?:export\s+)?([A-Z0-9_]*PROXY[A-Z0-9_]*)\s*=\s*["\']?([^"\'\s#]+)', line)
    if m:
        v = m.group(2)
        ENV[m.group(1)] = v if '://' in v else 'http://' + v
ORDER = [None, 'PROXY1', 'PROXY6', 'RPROXY1', 'PROXYUS01', 'PROXY8']

def path_for(url, ext=None):
    site = re.sub(r'^www\.', '', url.split('/')[2])
    d = f'{BASE}/src/{site}'
    os.makedirs(d, exist_ok=True)
    tail = re.sub(r'[^A-Za-z0-9]+', '_', url.split('/', 3)[-1])[:80].strip('_') or 'index'
    h = hashlib.md5(url.encode()).hexdigest()[:8]
    return f'{d}/{tail}_{h}.{ext or "html"}'

def get(url, ext=None, order=None, timeout=40, quiet=False):
    """Return (status, text, path). Cached on disk when status is 200."""
    p = path_for(url, ext)
    if os.path.exists(p):
        return 200, open(p, encoding='utf-8', errors='replace').read(), p
    last = 0
    for name in (order or ORDER):
        if name and name not in ENV:
            continue
        try:
            px = {'http': ENV[name], 'https': ENV[name]} if name else None
            r = requests.get(url, impersonate='chrome', proxies=px, timeout=timeout)
            last = r.status_code
            if r.status_code == 200 and 'Just a moment' not in r.text[:3000]:
                open(p, 'w', encoding='utf-8').write(r.text)
                time.sleep(random.uniform(0.3, 1.0))
                return 200, r.text, p
            if r.status_code in (404, 410):
                return r.status_code, '', None
        except Exception as e:
            last = type(e).__name__
    return last, '', None
