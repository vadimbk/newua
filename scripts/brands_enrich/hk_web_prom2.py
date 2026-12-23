#!/usr/bin/env python3
"""Fetch prom product pages (handskit slug) from saved search pages that are still missing; polite, rotating proxies."""
import glob, re, os, sys, time, random
from concurrent.futures import ThreadPoolExecutor
from curl_cffi import requests
from hk_web_fetch import SRC, PX, name
links = {}
for f in glob.glob(SRC + 'prom/*search*'):
    for path, i in re.findall(r'((?:/ua)?/p(\d+)-[a-z0-9-]+\.html)', open(f).read()):
        if re.search('hand-?s-?kit', path):
            links[i] = 'https://prom.ua' + (path if path.startswith('/ua/') else '/ua' + path)
todo = [u for u in links.values() if not os.path.exists(SRC + 'prom/' + name(u))]
print('todo', len(todo), flush=True)
from collections import Counter
stat = Counter()
def one(u):
    last = None
    for p in random.sample(PX, min(5, len(PX))):
        try:
            r = requests.get(u, impersonate='chrome', timeout=25, proxies={'http': p, 'https': p}, allow_redirects=True)
            last = r.status_code
            if r.status_code == 200 and 'application/ld+json' in r.text:
                open(SRC + 'prom/' + name(u), 'wb').write(r.content)
                stat['ok'] += 1
                return
            if r.status_code in (404, 410):
                break
        except Exception as e:
            last = type(e).__name__
        time.sleep(2)
    stat[last] += 1
with ThreadPoolExecutor(4) as ex:
    list(ex.map(one, todo))
print(stat)
