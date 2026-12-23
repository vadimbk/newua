#!/usr/bin/env python3
"""Parse saved Alibaba product pages into src/alibaba-yihua/parsed.json. Run with python3 -I."""
import re, json, glob, os
D = '/var/www/ls.radio-shop.com.ua/save/brands_20261222/src/alibaba-yihua/'
dec = json.JSONDecoder()
def grab(h, key):
    i = h.find('"%s":' % key)
    if i < 0: return None
    try: return dec.raw_decode(h, i + len(key) + 3)[0]
    except ValueError: return None
urls = {}
for l in open(D + 'product_urls_all.txt'):
    u = l.split('\t')[0].strip(); urls[u.rsplit('/', 1)[1]] = u
res = {}
for f in sorted(glob.glob(D + 'products/*.html')):
    h = open(f, errors='ignore').read(); n = os.path.basename(f)
    attrs = []
    for k in ('productBasicProperties', 'productKeyIndustryProperties', 'productOtherProperties'):
        for a in grab(h, k) or []:
            p = [a.get('attrName'), a.get('attrValue')]
            if p not in attrs: attrs.append(p)
    imgs = []
    for m in grab(h, 'mediaItems') or []:
        u = (m.get('imageUrl') or {}).get('big')
        if m.get('group') == 'photos' and u and u not in imgs: imgs.append(u)
    res[n] = {'url': urls.get(n, ''), 'raw': 'save/brands_20261222/src/alibaba-yihua/products/' + n,
              'title': grab(h, 'subject') or '', 'attrs': attrs, 'images': imgs}
json.dump(res, open(D + 'parsed.json', 'w'), indent=1, ensure_ascii=False)
print(len(res))
