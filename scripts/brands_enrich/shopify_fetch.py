#!/usr/bin/env python3
"""Download a Shopify store catalogue via /products.json into save/brands_20261222/src/<name>.json."""
import json, sys, time, urllib.request
OUT = '/var/www/ls.radio-shop.com.ua/save/brands_20261222/src/'
UA = 'Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36'

def get(url):
    for i in range(4):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=60)
            return json.loads(r.read())
        except Exception as e:
            print('retry', url, e, file=sys.stderr); time.sleep(3 + i * 3)
    raise SystemExit('failed ' + url)

name, base = sys.argv[1], sys.argv[2].rstrip('/')
allp, page = [], 1
while True:
    d = get(f'{base}/products.json?limit=250&page={page}')['products']
    if not d:
        break
    allp += d; page += 1; time.sleep(1)
json.dump(allp, open(OUT + name + '.json', 'w'), ensure_ascii=False)
print(name, len(allp))
