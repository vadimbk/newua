#!/usr/bin/env python3
"""Parse saved prom / rozetka / hotline product pages into one list: src/hk_web_pages.json"""
import glob, re, json, html, hashlib
from hk_web_fetch import SRC

def txt(s):
    s = re.sub(r'(?s)<(script|style)[^>]*>.*?</\1>', '', s or '')
    s = re.sub(r'(?i)</(p|tr|li|h\d|div|ul|table)>|<br\s*/?>', '\n', s)
    s = re.sub(r'(?i)</t[dh]>', ' | ', s)
    s = html.unescape(re.sub('<[^>]+>', '', s)).replace('\xa0', ' ')
    return '\n'.join(x.strip(' |\t') for x in s.split('\n') if x.strip(' |\t'))

def block(s, qa):
    """inner html of the first element carrying data-qaid=qa (div balanced)"""
    i = s.find('data-qaid="%s"' % qa)
    if i < 0:
        return ''
    i = s.rfind('<', 0, i)
    tag = re.match(r'<(\w+)', s[i:]).group(1)
    depth = 0
    for m in re.finditer(r'<(/?)%s\b[^>]*?(/?)>' % tag, s[i:]):
        if m.group(1):
            depth -= 1
        elif not m.group(2):
            depth += 1
        if depth == 0:
            return s[i:i + m.end()]
    return ''

out = []
for f in sorted(glob.glob(SRC + 'prom/*.html')):
    if not re.search(r'_p\d+_', f):
        continue
    s = open(f).read()
    p = None
    for m in re.findall(r'<script[^>]*application/ld\+json[^>]*>(.*?)</script>', s, re.S):
        d = json.loads(m)
        if d.get('@type') == 'Product':
            p = d
    if not p:
        continue
    specs = []
    ab = block(s, 'attribute_block')
    for tr in re.findall(r'(?s)<tr[^>]*>(.*?)</tr>', ab):
        c = [' '.join(txt(x).split()) for x in re.findall(r'(?s)<t[dh][^>]*>(.*?)</t[dh]>', tr)]
        if len(c) == 2 and all(c):
            specs.append(c)
    imgs = p.get('image') or []
    imgs = imgs if isinstance(imgs, list) else [imgs]
    ib = block(s, 'image_block')
    for u in re.findall(r'https://images\.prom\.ua/\d+_[^"\s\\?]+?\.(?:jpg|png|webp)', ib):
        imgs.append(u)
    full = []
    for u in imgs:
        u = re.sub(r'_w\d+_h\d+_', '_', u)
        if u not in full:
            full.append(u)
    br = p.get('brand') if isinstance(p.get('brand'), dict) else {}
    brand = dict(specs).get('Виробник') or br.get('name', '')
    offer = p.get('offers') or {}
    offer = offer[0] if isinstance(offer, list) else offer
    out.append({'src': 'prom.ua', 'url': p.get('url'), 'raw': f.split('brands_20261222/')[1], 'title': html.unescape(p.get('name', '')),
                'brand': brand, 'sku': p.get('sku', ''), 'seller': (offer.get('seller') or {}).get('name', ''),
                'specs': specs, 'text': txt(block(s, 'descriptions')), 'images': full, 'ean': p.get('gtin13', ''), 'mpn': p.get('mpn', '')})

A = 'https://product-api.rozetka.com.ua/v4/goods/%s?front-type=xl&country=UA&lang=ua&goodsId=%d'
def rz(k, i):
    g = glob.glob(SRC + 'rozetka/*%s.html' % hashlib.md5((A % (k, i)).encode()).hexdigest()[:6])
    return (json.load(open(g[0]))['data'], g[0]) if g else (None, '')
for f in glob.glob(SRC + 'rozetka/*get_main*'):
    d = json.load(open(f))['data']
    if not re.search(r'^hands?\s?kit', str(d.get('brand')), re.I):
        continue
    specs, kit = [], []
    for g in rz('get-characteristic', d['id'])[0] or []:
        for o in g['options']:
            v = ', '.join(txt(x['title']) for x in o['values'])
            if o['title'] == 'Комплектація':
                kit = [x.strip() for x in v.split('\n') if x.strip()]
            specs.append([o['title'], v])
    desc = d.get('description') or {}
    out.append({'src': 'rozetka.com.ua', 'url': d['href'], 'raw': f.split('brands_20261222/')[1], 'title': d['title'], 'brand': d['brand'],
                'sku': d.get('article', ''), 'seller': str(d.get('seller_id')), 'specs': specs, 'kit': kit,
                'text': txt(desc.get('text') or ''), 'images': [x['original']['url'] for x in d.get('images') or []], 'ean': '', 'mpn': ''})

for f in glob.glob(SRC + 'hotline/*.html'):
    if 'hotline_ua_ua_brands' in f or 'hotline_ua_brands' in f:
        continue
    s = open(f).read()
    t = re.search(r'<title>(.*?)</title>', s, re.S)
    out.append({'src': 'hotline.ua', 'url': '', 'raw': f.split('brands_20261222/')[1], 'title': html.unescape(t.group(1)).split(' купити')[0],
                'brand': 'Handskit', 'sku': '', 'seller': '', 'specs': [], 'text': '', 'images': []})
for site, fn, base in (('handskit.com', 'handskit.json', 'https://handskit.com/products/'), ('diyfixtool.com', 'diyfixtool.json', 'https://www.diyfixtool.com/products/')):
    d = json.load(open(SRC + fn))
    for x in d.get('products', d) if isinstance(d, dict) else d:
        if site == 'diyfixtool.com' and not re.search(r'hands\s?kit', x['title'], re.I):
            continue
        out.append({'src': site, 'url': base + x['handle'], 'raw': 'src/' + fn, 'title': x['title'], 'brand': 'Handskit', 'sku': '',
                    'seller': site, 'specs': [], 'text': txt(x['body_html']), 'images': [i['src'].split('?')[0] for i in x['images']]})
json.dump(out, open(SRC + 'hk_web_pages.json', 'w'), ensure_ascii=False, indent=0)

if __name__ == '__main__':
    from collections import Counter
    print(len(out), Counter(x['src'] for x in out))
    print(Counter(x['seller'] for x in out if x['src'] == 'prom.ua').most_common(20))
