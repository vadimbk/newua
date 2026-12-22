#!/usr/bin/env python3
"""Match our cards of a brand to Shopify products by model code tokens.
usage: match_shop.py <brand> <src name> [vendor regex]
Writes save/brands_20261222/match/<brand>_<src>.tsv: pid, our name, score, handle, title."""
import json, re, sys, os
B = '/var/www/ls.radio-shop.com.ua/save/brands_20261222/'
brand, src = sys.argv[1], sys.argv[2]
vre = re.compile(sys.argv[3], re.I) if len(sys.argv) > 3 else None
cards = json.load(open(B + 'emt_brand_cards.json'))[brand]
prods = json.load(open(B + 'src/' + src + '.json'))
UNIT = re.compile(r'^\d+([.,]\d+)?(MM|ММ|ML|МЛ|ШТ|В|V|А|A|W|ВТ|Г|G|М|M|X|Х|КГ|KG|CM|СМ|МЕТРОВ|AWG)?$', re.I)

def norm(s):
    return re.sub(r'[^0-9A-ZА-Я]', '', s.upper())

def tokens(name):
    out = []
    for t in re.findall(r'[0-9A-Za-zА-Яа-я][0-9A-Za-zА-Яа-я+.\-/]*', name):
        t = t.strip('.-/')
        if not re.search(r'\d', t) or UNIT.match(t) or len(norm(t)) < 3:
            continue
        out.append(norm(t))
        if '-' in t:
            h = norm(t.rsplit('-', 1)[0])
            if len(h) >= 4 and re.search(r'\d', h):
                out.append(h)
    w = re.findall(r'[0-9A-Za-z.]+', name)
    for a, b in zip(w, w[1:]):
        p = norm(a + b)
        if re.search(r'\d', p) and re.search(r'[A-Z]', p) and len(p) >= 5 and not UNIT.match(b) and p not in out:
            out.append(p)
    return out

idx = []
for p in prods:
    if vre and not (vre.search(p.get('vendor', '')) or vre.search(p['title'])):
        continue
    hay = ' '.join([p['title'], p['handle']] + [v['title'] + ' ' + (v.get('sku') or '') for v in p['variants']])
    idx.append((p, norm(hay), {norm(t) for t in re.split(r'[\s/_,()-]+', hay) if t}, ' ' + re.sub(r'[^0-9a-z]+', ' ', hay.lower()) + ' '))
os.makedirs(B + 'match', exist_ok=True)
rows = []
for pid, upc, qty, name in cards:
    tk = tokens(name)
    best = []
    for p, hn, hs, hw in idx:
        sc = 0
        for t in tk:
            if t in hs:
                sc += 2
            elif len(t) >= 4 and t in hn:
                sc += 1
        if sc:
            best.append((sc, p['handle'], p['title']))
    best.sort(key=lambda x: -x[0])
    top = best[:3]
    rows.append((pid, name, qty, tk, top))
with open(B + 'match/%s_%s.tsv' % (brand, src), 'w') as f:
    for pid, name, qty, tk, top in rows:
        f.write('\t'.join([pid, name, str(qty), ' '.join(tk)] + ['%d|%s' % (s, h) for s, h, t in top]) + '\n')
hit = [r for r in rows if r[4]]
print(brand, src, 'cards', len(rows), 'with candidate', len(hit), 'in stock with candidate', sum(1 for r in hit if r[2] > 0))
