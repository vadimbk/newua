#!/usr/bin/env python3
"""Download archived jakemy.com pages selected from the CDX index (polite, 2 threads).
usage: small_web_wb.py <regex over original url>"""
import json, re, sys, time
from concurrent.futures import ThreadPoolExecutor
from small_web_fetch import fetch, ROOT
d = json.load(open(ROOT + '/webarchive/cdx_jakemy.json'))[1:]
sel = {}
for o, t, s in d:
    if re.search(sys.argv[1], o):
        sel[o] = 'https://web.archive.org/web/%sid_/%s' % (t, o)
print(len(sel), 'urls', flush=True)
def one(u):
    r = fetch('webarchive', u)
    if r[2] != 'cached':
        time.sleep(1.5)
    return r
bad = 0
with ThreadPoolExecutor(2) as ex:
    for u, f, st in ex.map(one, sel.values()):
        if not f:
            bad += 1
            print(st, u)
print('failed', bad)
