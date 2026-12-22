#!/usr/bin/env python3
"""Whole hoegert.com catalogue through the WooCommerce store API: 50 products a request, 3 threads. Repeatable: existing pages are kept."""
import json, os, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor
W = sys.argv[1]; os.chdir(W + '/maker')
def get(n):
    f = 'api/p%03d.json' % n
    if os.path.exists(f): return n, 'kept'
    for k in range(4):
        r = subprocess.run(['curl', '-s', '--compressed', '-m', '120', '-o', f + '.part', '-w', '%{http_code} %{time_total}',
            'https://hoegert.com/wp-json/wc/store/v1/products?per_page=50&page=%d&orderby=id&order=asc' % n], capture_output=True, text=True)
        try:
            d = json.load(open(f + '.part'))
            if r.stdout.startswith('200') and isinstance(d, list): os.replace(f + '.part', f); return n, r.stdout, len(d)
        except Exception: pass
        time.sleep(5 * (k + 1))
    return n, 'FAILED ' + r.stdout
with ThreadPoolExecutor(3) as ex:
    for r in ex.map(get, range(1, 86)): print(*r, flush=True)
