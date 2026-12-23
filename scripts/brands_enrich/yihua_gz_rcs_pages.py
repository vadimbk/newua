#!/usr/bin/env python3
"""Fetch selected rcscomponents product pages (by RCS code) into src/yihua-gz-second/rcs/products/."""
import os, re, sys, time
from curl_cffi import requests
D = '/var/www/ls.radio-shop.com.ua/save/brands_20261222/src/yihua-gz-second/rcs'
os.makedirs(D + '/products', exist_ok=True)
CODES = """133682 180221 128456 178248 128465 201158 133679 133677 133681 128480 128484 128489 186484 191440 190157 128469 128468
150785 180214 128476 171197
132015 132019 132013 132025 210081 219954 207539 199019 178247 180221 128464 133684 221480 168795 149343
128459 128460 128461 128455 183812 128479 160032 186760 150786 160030 160031 203736 184877 171198 149345 149346 149344
212933 198723 211784 212937 115522 154487 129603 133674 133675 160036 160033 160034 210083 160035 160040 160039 176733
160037 160038 173016 188581 203303 132011 180279 133676 180215 214483 128458 128457 182065 150787 171202 180217 180219
203276 176731 184876 133678 128474 128475 182066 133680 180220 171203 214484 162925""".split()
urls = {u.rsplit('_', 1)[1][:-5]: u for u in open(D + '/product_urls.txt').read().split()}
s = requests.Session(impersonate='chrome')
for c in dict.fromkeys(CODES):
    u = urls.get(c) or '/product/x_%s.html' % c
    f = D + '/products/%s.html' % c
    if os.path.exists(f):
        continue
    r = s.get('https://www.rcscomponents.kiev.ua' + u, timeout=90)
    if r.status_code != 200:
        print(r.status_code, c, u, flush=True)
    else:
        open(f, 'wb').write(r.content)
    time.sleep(3)
print('done', flush=True)
