#!/usr/bin/env python3
"""Download rozetka API main + characteristic data for every id found by the HandsKit searches."""
import glob, json, re
from concurrent.futures import ThreadPoolExecutor
from hk_web_fetch import get, SRC
ids = set()
for f in glob.glob(SRC + 'rozetka/search*'):
    ids |= {x['id'] for x in json.load(open(f))['data'].get('goods') or []}
A = 'https://product-api.rozetka.com.ua/v4/goods/%s?front-type=xl&country=UA&lang=ua&goodsId=%d'
def one(i):
    m = get('rozetka', A % ('get-main', i))
    d = json.load(open(m[2]))['data'] if m[2] else {}
    if not re.search('hands?.?kit', (str(d.get('title')) + str(d.get('brand'))), re.I):
        return None
    get('rozetka', A % ('get-characteristic', i))
    return i, d.get('brand'), d.get('seller_id'), d.get('title'), d.get('status'), len(d.get('docket') or '')
with ThreadPoolExecutor(5) as ex:
    for r in ex.map(one, sorted(ids)):
        if r:
            print(*r, sep=' | ')
