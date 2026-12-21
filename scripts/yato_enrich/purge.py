#!/usr/bin/env python3
"""purge.py <cache root> <cards.json> <slugs.txt> [delete] [k/n]  (part k of n, for parallel runs): LSCache entries of the product pages, of the TOYA brands (env BRANDS: ids joined by |) and of every page that
mentions a product. The entry header holds the URL glued to the tags ("/uk/slug5201page_product_product,5201P_121860,5201M_14"), so
tags P_<id> / M_<id> are searched there; bodies are gzip or brotli."""
import json, os, re, sys, zlib, collections
import brotli
root, cf, sf = sys.argv[1:4]; ids = set(json.load(open(cf))); S = {l.strip().lower().encode() for l in open(sf) if l.strip()}; tok = lambda t: not S.isdisjoint(re.findall(rb'[a-z0-9][a-z0-9_.\-]{3,}', t.lower())); n = collections.Counter(); BR = os.environ.get('BRANDS', '17|16|746|747|748|770|795').encode()
def body(b):
    i = b.find(b'\x1f\x8b\x08')
    if i >= 0:
        try: return zlib.decompressobj(31).decompress(b[i:])
        except zlib.error: pass
    j = b.rfind(b'\r\n', 0, 6000); j = j + 2 if j >= 0 else max(b.rfind(b'\n', 0, 6000) + 1, 0)
    for k in [j, j + 2] + list(range(max(0, j - 4), j + 12)):
        try: return brotli.decompress(b[k:])
        except brotli.error: continue
    n['body not read'] += 1; return b
K, M = map(int, sys.argv[5].split('/')) if len(sys.argv) > 5 else (0, 1)
for d, _, fs in os.walk(root):
    for f in fs:
        if M > 1 and zlib.crc32(f.encode()) % M != K: continue
        p = os.path.join(d, f)
        try: b = open(p, 'rb').read()
        except OSError: continue
        if not b.startswith(b'LSCH'): continue
        n['entries'] += 1; h = b[:6000]; hit = {x.decode() for x in re.findall(rb'P_(\d+)', h)} & ids or re.search(rb"M_(?:%s)(?!\d)" % BR, h)
        if hit: n['by the header'] += 1
        elif tok(body(b)): n['by the page text'] += 1; hit = True
        if hit and len(sys.argv) > 4: os.remove(p); n['deleted'] += 1
print(dict(n))
