#!/usr/bin/env python3
"""Fetch prom products whose link title (not slug) names HandsKit and are still missing."""
import glob, re, os, html, random, time
from concurrent.futures import ThreadPoolExecutor
from curl_cffi import requests
from hk_web_fetch import SRC, PX, name
links = {}
for f in glob.glob(SRC + 'prom/*search*'):
    s = open(f).read()
    for tag in re.findall(r'<a\b[^>]*>', s):
        h = re.search(r'href="(?:https://prom\.ua)?((?:/ua)?/p(\d+)-[^"?]+\.html)', tag)
        t = re.search(r'title="([^"]*)"', tag)
        if h and t and re.search(r'hands?\s?-?kit', html.unescape(t.group(1)), re.I) and not re.search('hand-?s-?kit', h.group(1)):
            path = h.group(1)
            links[h.group(2)] = ('https://prom.ua' + (path if path.startswith('/ua/') else '/ua' + path), html.unescape(t.group(1)))
todo = [u for u, t in links.values() if not os.path.exists(SRC + 'prom/' + name(u))]
print('titled', len(links), 'todo', len(todo), flush=True)
def one(u):
    for p in [None] + random.sample(PX, 3):
        try:
            r = requests.get(u, impersonate='chrome', timeout=20, proxies={'http': p, 'https': p} if p else None)
            if r.status_code == 200 and 'application/ld+json' in r.text:
                open(SRC + 'prom/' + name(u), 'wb').write(r.content)
                return
        except Exception:
            pass
        time.sleep(1)
with ThreadPoolExecutor(5) as ex:
    list(ex.map(one, todo))
