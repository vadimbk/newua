#!/usr/bin/env python3
"""fetch.py <work dir>: product pages of bakutool.com (urls from its store API) and of masterclub.com.ua (our upc MC<code> in mc500.xml). Resumable, 5 threads per site."""
import json, os, re, sys, html, xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from curl_cffi import requests as r
W = sys.argv[1].rstrip('/') + '/'
def get(a):
    u, f = a
    if os.path.exists(f) and os.path.getsize(f) > 5000: return 'have'
    for _ in range(3):
        try:
            x = r.get(u, impersonate='chrome', timeout=30)
            if x.status_code == 200: open(f, 'w').write(x.text); return 'ok'
            e = str(x.status_code)
        except Exception as ex: e = type(ex).__name__
    return 'FAIL ' + e + ' ' + u
D = json.load(open(W + 'dump_ls_0.json'))
os.makedirs(W + 'site/p', exist_ok=True); os.makedirs(W + 'mc/p', exist_ok=True)
A = [(p['permalink'], W + 'site/p/' + p['slug'] + '.html') for n in (1, 2, 3) if os.path.exists(W + f'api/store_{n}.json') for p in json.load(open(W + f'api/store_{n}.json'))]
offers = {}
for o in ET.parse(W + 'mc/mc500.xml').getroot().iter('offer'):
    offers[o.get('id')] = {**{c.tag: (c.text or '').strip() for c in o if c.tag not in ('param', 'picture')}, 'pictures': [c.text for c in o.findall('picture')], 'params': [[c.get('name'), c.text] for c in o.findall('param')]}
mc = {}
for pid, c in D.items():
    m = re.match(r'(?:1?MC|MAST)0*(\d+)$', c['upc'] or '')
    if not m: continue
    code = m.group(1)
    hit = [k for k, o in offers.items() if code in (k, o.get('vendorCode'), o.get('barcode'))]
    if hit: mc[pid] = {'id': hit[0], **offers[hit[0]]}
json.dump(mc, open(W + 'mc/offers.json', 'w'), ensure_ascii=False, indent=1)
B = [(o['url'], W + 'mc/p/' + pid + '.html') for pid, o in mc.items() if o.get('url')]
print('site', len(A), 'mc matched', len(mc), 'of', len(D))
with ThreadPoolExecutor(5) as x, ThreadPoolExecutor(5) as y:
    a = x.map(get, A); b = y.map(get, B)
    for n, l in (('site', list(a)), ('mc', list(b))): print(n, len(l), 'ok', sum(i in ('ok', 'have') for i in l), [i for i in l if i.startswith('FAIL')][:8])
