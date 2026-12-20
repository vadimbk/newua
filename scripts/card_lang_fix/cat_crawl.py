#!/usr/bin/env python3
"""Snapshot of category pages (status, h1, breadcrumbs, canonical, hreflang, category links, products) to prove a router change.
Usage: cat_crawl.py <ls|prod> <paths file> <out.json>"""
import sys, re, json, subprocess, html
from concurrent.futures import ThreadPoolExecutor
s, pf, out = sys.argv[1:4]
host, base = ('ls.radio-shop.com.ua', 'https://127.0.0.1:4443') if s == 'ls' else ('radio-shop.com.ua', 'https://127.0.0.1')
paths = [l.strip() for l in open(pf) if l.strip()]
slugs = set(json.load(open('data/cat_slugs.json')))
def one(p):
    r = subprocess.run(['curl', '-sk', '--max-time', '60', '-w', '\nHTTP=%{http_code} %{redirect_url}', '-H', 'Host: ' + host, base + p], capture_output=True).stdout.decode('utf8', 'replace')
    h, st = r.rsplit('\nHTTP=', 1); a = lambda rx: [html.unescape(x) for x in re.findall(rx, h)]
    b = h.find('BreadcrumbList'); hrefs = {x.replace('https://' + host, '').split('#')[0] for x in a(r'href="(https://%s[^"]*)"' % re.escape(host))}
    i = h.find('<h1'); body = h[i:] if i > 0 else ''
    cards = sorted(set(re.findall(r'(?:data-product-id|data-id)="(\d+)"|cart\.add\(\'?(\d+)|octPopPurchase\(\'?(\d+)|wishlist\.add\(\'?(\d+)', body)))
    return p, {'st': st.strip(), 'h1': a(r'<h1[^>]*>([^<]*)')[:1], 'title': a(r'<title>([^<]*)')[:1],
               'crumbs': re.findall(r'"name":\s*"([^"]+)"', h[b:b + 4000]) if b >= 0 else [],
               'canonical': a(r'<link[^>]*href="([^"]*)"[^>]*rel="canonical"') + a(r'<link[^>]*rel="canonical"[^>]*href="([^"]*)"'),
               'hreflang': sorted(a(r'hreflang="[^"]*"[^>]*href="([^"]*)"') + a(r'href="([^"]*)"[^>]*hreflang="[^"]*"')),
               'catlinks': sorted(x for x in hrefs if set(x.split('?')[0].strip('/').split('/')) & slugs),
               'products': [next(y for y in t if y) for t in cards]}
with ThreadPoolExecutor(4) as ex: D = dict(ex.map(one, paths))
json.dump(D, open(out, 'w'), ensure_ascii=False)
from collections import Counter
print(len(D), Counter(v['st'].split()[0] for v in D.values()))
