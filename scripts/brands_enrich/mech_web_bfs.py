"""Breadth-first cached crawl of dealer sections (webshopmechanic, gsm-forsage)."""
import re, json, html, sys
from urllib.parse import urljoin
from concurrent.futures import ThreadPoolExecutor
from mech_web_lib import *

def crawl(name, starts, allow, limit=2500):
    seen, queue, pages = set(starts), list(starts), {}
    def f(u):
        s, t, p = get(u, timeout=30, order=[None, 'PROXY1', 'PROXY6'])
        return u, s, t, p
    while queue:
        with ThreadPoolExecutor(8) as ex:
            res = list(ex.map(f, queue))
        queue = []
        for u, s, t, p in res:
            if s != 200:
                continue
            pages[u] = p
            for h in re.findall(r'href="([^"#]+)"', t):
                h = urljoin(u, html.unescape(h))
                if h not in seen and re.match(allow, h) and len(seen) < limit:
                    seen.add(h); queue.append(h)
        json.dump(pages, open(BASE + f'/src/mech_web_{name}_pages.json', 'w'), indent=0)
        print(name, len(pages), 'queue', len(queue), flush=True)

if __name__ == '__main__':
    crawl('wm', ['http://webshopmechanic.com/', 'http://webshopmechanic.com/38.html', 'http://webshopmechanic.com/17.html'],
          r'http://webshopmechanic\.com/[\w\-/]+\.html$')
    crawl('forsage', ['https://gsm-forsage.com/mechanic.html'],
          r'https://gsm-forsage\.com/(mechanic/[\w\-/]+\.html(\?page=\d+)?|mechanic\.html\?page=\d+|[\w\-]*mechanic[\w\-]*\.html)$')
