#!/usr/bin/env python3
"""purge.py <cache root> <slugs file> [delete]: LSCache entries whose URL path is exactly one of the given product slugs (RU or /uk/)."""
import os, re, sys
root = sys.argv[1]; slugs = sorted({l.strip() for l in open(sys.argv[2]) if l.strip()}, key=len, reverse=True); dele = sys.argv[3:] == ['delete']
rx = re.compile(rb'/(?:uk/)?(?:' + b'|'.join(re.escape(s.encode()) for s in slugs) + rb')/?(?=(?:60aa|5201)page_product|\?)')
n = 0
for d, _, fs in os.walk(root):
    for f in fs:
        p = os.path.join(d, f)
        try:
            with open(p, 'rb') as h: b = h.read(3000)
        except OSError: continue
        if not b.startswith(b'LSCH') or b'page_product_product' not in b: continue
        u = re.search(rb'/[\x21-\x7e]{3,}', b); m = u and rx.match(u.group(0))
        if not m: continue
        n += 1; print(u.group(0)[:90].decode(), p)
        if dele: os.remove(p)
print('entries', n, 'deleted' if dele else 'listed only')
