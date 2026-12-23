#!/usr/bin/env python3
"""prod_compare_state.py <work dir> <base state>: three-way view of cards for a repeated ls -> prod deploy (copy of
scripts/brands_enrich/prod_compare.py; the base is a prod_state.php file of ls taken at the previous deploy, not an emt dump).
<work>/ls_now.json = ls now, <work>/prod_0.json = prod now (both yato_enrich/prod_state.php). Descriptions, attributes (by RU+UK name pair)
and photos. Read only. Writes <work>/compare.json: pid -> {field: same | bring | prod_edited | ls_same_prod_differs}.
  same                  ls and prod are equal
  bring                 ls changed since the base and prod still holds the base (or the card is not in the base)
  ls_same_prod_differs  ls kept the base value, prod changed it: prod_plan.py keeps the prod value
  prod_edited           both changed it in different ways: looked at by hand before the deploy"""
import collections, html, json, re, sys
W, BASE = sys.argv[1], sys.argv[2]
L = json.load(open(W + '/ls_now.json')); R = json.load(open(W + '/prod_0.json')); B = json.load(open(BASE))
K = lambda s: re.sub(r'[\s,.:;\'"`()/-]+', '', html.unescape(s or '').lower())


def pair(N, i):
    n = N.get(str(i)) or {}
    return K(n.get('2')) + '|' + K(n.get('3'))


def attrs_state(S, c):
    return {pair(S['names'], i): tuple(K(t.get(l)) for l in ('2', '3')) for i, t in (c['attrs'] or {}).items()}


def pics(c):
    return [c['image']] + [i[1] for i in c['images']]


def three(x, y, z):
    if x == y:
        return 'same'
    if z is None or y == z:
        return 'bring'
    return 'ls_same_prod_differs' if x == z else 'prod_edited'


st = collections.Counter(); out = {}; ex = collections.defaultdict(list)
for p in L['cards']:
    l, r, b = L['cards'][p], R['cards'].get(p), B['cards'].get(p)
    if r is None:
        st['not on prod'] += 1
        continue
    res = {}
    for g in '23':
        res['desc' + g] = three(K(l['text'][g]['description']), K(r['text'][g]['description']), K(b['text'][g]['description']) if b else None)
    res['attrs'] = three(attrs_state(L, l), attrs_state(R, r), attrs_state(B, b) if b else None)
    res['photos'] = three(pics(l), pics(r), pics(b) if b else None)
    for k, v in res.items():
        st[k[:5] + ' ' + v] += 1
        if v in ('prod_edited', 'ls_same_prod_differs'):
            ex[k[:5] + ' ' + v].append(p)
    out[p] = res
json.dump(out, open(W + '/compare.json', 'w'))
for k in sorted(st):
    print(k, st[k])
for k, v in ex.items():
    print(k, len(v), v[:20])
