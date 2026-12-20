#!/usr/bin/env python3
"""Which product opens at every duplicated product slug. Usage: slug_live.py <ls|prod> ; writes data/winner_<site>.json {lang|slug: product_id}"""
import sys, re, json, subprocess, collections
s = sys.argv[1]; host, base = ('ls.radio-shop.com.ua', 'https://127.0.0.1:4443') if s == 'ls' else ('radio-shop.com.ua', 'https://127.0.0.1')
G = collections.defaultdict(list)
for l in open('data/dups_%s.tsv' % s, encoding='utf8'):
    L, k, sid, q, i = l.rstrip('\n').split('\t')
    if q.startswith('product_id='): G[L + '|' + k].append((q[11:], i))
W = {}
for g, ps in G.items():
    L, k = g.split('|')
    h = subprocess.run(['curl', '-sk', '--max-time', '30', '-w', '\nHTTP=%{http_code}', '-H', 'Host: ' + host, base + ('/uk/' if L == '3' else '/') + k], capture_output=True).stdout.decode('utf8', 'replace')
    code = h.rsplit('HTTP=', 1)[1]; m = re.search(r'name="product_id"[^>]*value="(\d+)"|value="(\d+)"[^>]*name="product_id"|"productID"\s*:\s*"?(\d+)', h)
    pid = next((x for x in m.groups() if x), None) if m else None
    W[g] = pid; print(code, g, 'opens', pid, 'of', [p for p, _ in ps], '' if pid in [p for p, _ in ps] else '<<< CHECK')
json.dump(W, open('data/winner_%s.json' % s, 'w'))
print(len(G), 'groups', sum(len(v) for v in G.values()), 'products')
