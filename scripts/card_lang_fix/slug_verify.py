#!/usr/bin/env python3
"""Every slug of data/slug_check_<site>.tsv must answer 200 and open its own product. Usage: slug_verify.py <ls|prod>"""
import sys, re, subprocess
from concurrent.futures import ThreadPoolExecutor
s = sys.argv[1]; host, base = ('ls.radio-shop.com.ua', 'https://127.0.0.1:4443') if s == 'ls' else ('radio-shop.com.ua', 'https://127.0.0.1')
R = [l.rstrip('\n').split('\t') for l in open('data/slug_check_%s.tsv' % s)]
def one(r):
    L, k, p = r; u = ('/uk/' if L == '3' else '/') + k
    h = subprocess.run(['curl', '-sk', '--max-time', '40', '-w', '\nHTTP=%{http_code}', '-H', 'Host: ' + host, base + u], capture_output=True).stdout.decode('utf8', 'replace')
    m = re.search(r'name="product_id"[^>]*value="(\d+)"|value="(\d+)"[^>]*name="product_id"|"productID"\s*:\s*"?(\d+)', h); got = next((x for x in m.groups() if x), None) if m else None
    alt = re.search(r'hreflang="%s"[^>]*href="([^"]*)"|href="([^"]*)"[^>]*hreflang="%s"' % (('uk', 'uk') if L == '3' else ('ru', 'ru')), h); a = next((x for x in alt.groups() if x), '') if alt else ''
    return h.rsplit('HTTP=', 1)[1] == '200' and got == p and a.endswith(u), u, p, got, a
with ThreadPoolExecutor(4) as ex: O = list(ex.map(one, R))
for o in O:
    if not o[0]: print('BAD', *o[1:])
n = sum(o[0] for o in O); print(s, 'pages ok', n, 'of', len(O)); sys.exit(n != len(O))
