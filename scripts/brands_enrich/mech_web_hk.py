"""Crawl the maker site mechanic.hk (category, goods and product pages), cached."""
import re, json, html
from concurrent.futures import ThreadPoolExecutor
from mech_web_lib import *
B = 'https://mechanic.hk'
start = ['http://www.mechanic.hk/index/index/l/en-us.html']
seen, queue, pages = set(start), list(start), {}
def f(u):
    s, t, p = get(u, timeout=30, order=[None, 'PROXY1', 'PROXY6'])
    return u, s, t, p
while queue and len(seen) < 3000:
    with ThreadPoolExecutor(6) as ex:
        res = list(ex.map(f, queue))
    queue = []
    for u, s, t, p in res:
        if s != 200:
            print('bad', s, u); continue
        pages[u] = p
        for h in re.findall(r'href="([^"#]+)"', t):
            h = html.unescape(h)
            if h.startswith('/'):
                h = B + h
            if not re.match(r'https?://(www\.)?mechanic\.hk/(category|goods|product|Product)', h):
                continue
            h = re.sub(r'https?://(www\.)?mechanic\.hk', B, h)
            if h not in seen:
                seen.add(h); queue.append(h)
    print(len(pages), 'queue', len(queue), flush=True)
json.dump(pages, open(BASE + '/src/mech_web_hk_pages.json', 'w'), indent=0)
