#!/usr/bin/env python3
"""prom.ua: run HandsKit searches, then fetch every product page whose slug mentions handskit."""
import re, html, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from hk_web_fetch import get
QS = ['handskit', 'handskit паяльна станція', 'handskit паяльник', 'handskit жало', 'handskit T12', 'handskit припій',
      'handskit килимок силіконовий', 'handskit провід силіконовий', 'handskit пінцет', 'handskit викрутка', 'handskit кримпер',
      'handskit кліщі', 'handskit стрічка випаювання', 'handskit флюс', 'handskit тримач', 'handskit клейовий пістолет',
      'handskit щупи', 'handskit набір інструментів', 'handskit блок живлення', 'handskit органайзер', 'handskit лупа',
      'handskit фен', 'handskit підставка', 'handskit гравірування', 'handskit оловоотсос', 'handskit 908', 'handskit SN', 'handskit SN-2549', 'handskit 937D', 'handskit 938D', 'handskit 852D', 'handskit 862DW', 'handskit 8586', 'handskit 861DW', 'handskit 8858D', 'handskit 909D',
      'handskit 702', 'handskit T245', 'handskit 816', 'handskit 112C', 'handskit 912', 'handskit 939', 'handskit 901', 'handskit 908S', 'handskit 927', 'handskit HB-585A',
      'handskit 900M', 'handskit T12-I', 'handskit JZQ', 'handskit TE-01', 'handskit 071A', 'handskit 609', 'handskit HS-725', 'handskit органайзер відсіків',
      'handskit мультиметр', 'handskit DP-306S', 'handskit HP3010', 'handskit PS-1502D', 'handskit FG-100', 'handskit паяльна ванна', 'handskit щуп', 'handskit пістолет клейовий',
      'handskit магнітний тримач', 'handskit кусачки', 'handskit плоскогубці', 'handskit тиски', 'handskit лопатка', 'handskit насадки фен', 'handskit нагрівальний елемент',
      'handskit шуруповерт', 'handskit електровикрутка', 'handskit припій ПОС-60', 'handskit паяльна паста', 'handskit коврик силіконовий', 'handskit провід AWG', 'handskit набір викруток', 'handskit набір пінцетів',
      'handskit паяльник 220V деревяна ручка', 'handskit SN-01BM']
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
