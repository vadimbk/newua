#!/usr/bin/env python3
"""prom.ua: run HandsKit searches, then fetch every product page whose slug mentions handskit."""
import re, html, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from hk_web_fetch import get
QS = ['handskit дріт силіконовий', 'handskit дріт 305м', 'handskit T12-BL', 'handskit T12-D24', 'handskit жало з нагрівачем', 'handskit килимок з осередками 350', 'handskit пластиковий органайзер',
      'handskit паяльник деревяна ручка кутове жало', 'handskit клейовий пістолет SD-808', 'handskit кусачки радіотехнічні', 'handskit PS-1502D блок', 'handskit 12-0773 викрутки 8 шт', 'handskit гравіювання 31', 'handskit металева лопатка скребок']
urls = [('https://prom.ua/ua/search?search_term=' + urllib.parse.quote(q) + ('&page=%d' % p if p > 1 else ''))
        for q in QS for p in (1, 2)]
links = {}
with ThreadPoolExecutor(4) as ex:
    for u, st, f in ex.map(lambda u: get('prom', u), urls):
        if not f:
            print(st, u)
            continue
        for m in re.findall(r'(?:https://prom\.ua)?(/(?:ua/)?p(\d+)-[a-z0-9-]+\.html)', open(f).read()):
            if re.search('hand-?s-?kit', m[0]):
                links[m[1]] = 'https://prom.ua' + (m[0] if m[0].startswith('/ua/') else '/ua' + m[0])
print('products', len(links))
with ThreadPoolExecutor(5) as ex:
    r = list(ex.map(lambda u: get('prom', u), links.values()))
print('fetched', sum(1 for x in r if x[2]))
