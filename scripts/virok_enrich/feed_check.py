#!/usr/bin/env python3
"""feed_check.py <feed.xml> <feed.csv> <catalog.json> <out prefix>: which offers of the Virok feed have no card (upc V-<vendorCode>).
A miss is looked up again without the prefix, case and spaces, and in sku/mpn/model/ean of other suppliers; out: <prefix>_missing.tsv, summary on stdout"""
import collections, html, json, re, sys
X, CSV, CAT, OUT = sys.argv[1:5]
norm = lambda s: re.sub(r'[\s\-_./]', '', html.unescape(s or '')).upper()
F = []
for o in re.findall(r'<offer\b.*?</offer>', open(X, encoding='utf-8', errors='ignore').read(), re.S):
    g = lambda t: html.unescape(re.sub(r'<!\[CDATA\[|\]\]>', '', (re.search(r'<%s>(.*?)</%s>' % (t, t), o, re.S) or [None, ''])[1])).strip()
    F.append(dict(code=g('vendorCode'), name=g('name'), qty=int(float(g('quantity') or 0)), price=g('price'), av=re.search(r'available="(\w+)"', o)[1], brand=(re.search(r'<param name="BRAND">(.*?)</param>', o) or [None, '?'])[1].strip()))
C = {l.split(';')[0].strip(): l.strip().split(';') for l in open(CSV, encoding='utf-8', errors='ignore') if l.strip() and not l.startswith('sku;')}
P = json.load(open(CAT)); up = {}; nup = collections.defaultdict(list); other = collections.defaultdict(list)
for p in P:
    u = p['upc'] or ''
    if u.startswith('V-'): up.setdefault(u[2:], p); nup[norm(u[2:])].append(p)
    for k in ('sku', 'mpn', 'model', 'ean'):
        if p[k] and len(norm(p[k])) >= 4: other[norm(p[k])].append(p)
S = collections.Counter(); miss = []; codes = collections.Counter(f['code'] for f in F)
for f in F:
    c = f['code']
    if not c: S['offer without code'] += 1; continue
    if c in up: S['card: exact'] += 1; continue
    if norm(c) in nup: S['card: same code, other spelling'] += 1; miss.append((f, 'spelling', nup[norm(c)][0])); continue
    hit = [p for p in other.get(norm(c), []) if not (p['upc'] or '').startswith('V-')]
    if hit: S['card of another supplier, same code'] += 1; miss.append((f, 'other supplier', hit[0])); continue
    S['no card'] += 1; miss.append((f, 'none', None))
print(len(F), 'offers,', len(codes), 'codes,', sum(v > 1 for v in codes.values()), 'codes twice;', len(C), 'rows in the csv'); print(dict(S))
none = [f for f, k, p in miss if k == 'none']
by = collections.Counter(f['brand'] for f in none); st = collections.Counter(('in stock' if f['qty'] > 0 else 'qty 0') for f in none)
print('no card, by stock:', dict(st)); print('no card, by brand:', by.most_common(25))
print('no card and in stock, by brand:', collections.Counter(f['brand'] for f in none if f['qty'] > 0).most_common(25))
print('no card, in the csv:', sum(f['code'] in C for f in none), ', of them stock > 0 in the csv:', sum(f['code'] in C and float(C[f['code']][2] or 0) > 0 for f in none))
fc = {f['code'] for f in F}; print('csv codes not in the yml:', sum(c not in fc for c in C), '; csv codes without card:', sum(c not in up for c in C))
with open(OUT + '_missing.tsv', 'w') as w:
    w.write('code\tbrand\tqty\tprice\tavailable\tin_csv\tkind\tcard\tname\n')
    for f, k, p in sorted(miss, key=lambda x: (x[1], x[0]['brand'], -x[0]['qty'])): w.write('\t'.join(map(str, [f['code'], f['brand'], f['qty'], f['price'], f['av'], f['code'] in C, k, '%s %s %s' % (p['id'], p['upc'], p['name']) if p else '', f['name']])) + '\n')
for k in ('spelling', 'other supplier'):
    x = [(f['code'], p['upc'], p['name'][:60]) for f, kk, p in miss if kk == k]; print(k, len(x), x[:8])
