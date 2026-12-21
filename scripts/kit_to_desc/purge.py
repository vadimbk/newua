#!/usr/bin/env python3
"""purge.py <cache root> <ids.json> [delete]: LSCache entries whose tags hold a product (P_<id>) of the list. Tags sit in the entry header."""
import json, os, re, sys, collections
from concurrent.futures import ThreadPoolExecutor
root, ids = sys.argv[1], set(json.load(open(sys.argv[2]))); n = collections.Counter()
def go(p):
    try: h = open(p, 'rb').read(8000)
    except OSError: return
    if h.startswith(b'LSCH') and {x.decode() for x in re.findall(rb'P_(\d+)', h)} & ids:
        n['hit'] += 1
        if len(sys.argv) > 3: os.remove(p); n['deleted'] += 1
with ThreadPoolExecutor(8) as ex: list(ex.map(go, [os.path.join(d, f) for s in '0123456789abcdef' for d, _, fs in os.walk(os.path.join(root, s)) for f in fs]))
print(dict(n))
