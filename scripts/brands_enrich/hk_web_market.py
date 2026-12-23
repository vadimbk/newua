#!/usr/bin/env python3
"""Search rozetka API, prom.ua, vseinstrumenti, e-katalog for HandsKit; save raw pages."""
import json, sys, urllib.parse
from hk_web_fetch import get
base = 'https://search.rozetka.com.ua/ua/search/api/v6/?text='
for q in ['handskit', 'hands kit']:
    for p in [1, 2, 3, 4]:
        u, st, f = get('rozetka', base + urllib.parse.quote(q) + ('&page=%d' % p))
        try:
            d = json.load(open(f))['data']
            g = d.get('goods') or d.get('goods_with_filter') or []
            print(q, p, st, len(g), d.get('pagination', {}), list(d)[:8])
            for x in g:
                print('  ', x.get('id'), x.get('title'), x.get('brand'))
        except Exception as e:
            print(q, p, st, type(e).__name__, f)
for u in ['https://prom.ua/ua/search?search_term=handskit', 'https://www.vseinstrumenti.ru/brand/handskit-2095028/',
          'https://voron.ua/uk/search?q=handskit', 'https://e-katalog.kz/cmp/117922/908s-vs-zd-931']:
    print(get('market', u))
