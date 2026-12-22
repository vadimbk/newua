#!/usr/bin/env python3
"""prod_compare.py <work dir> <base dump>: three-way view of the EMT cards: ls before the Tcom job (base, emt dump of 2026-12-22 09:13),
ls now and prod now (prod_state.php). Descriptions, attributes (by RU+UK name pair) and photos. Read only.
Writes <work>/compare.json: pid -> {field: same | bring | prod_edited | ls_same_prod_differs}."""
import collections, html, json, re, sys
W, BASE = sys.argv[1], sys.argv[2]
L = json.load(open(W + '/ls_now.json')); R = json.load(open(W + '/prod_0.json')); B = json.load(open(BASE))
K = lambda s: re.sub(r'[\s,.:;\'"`()/-]+', '', html.unescape(s or '').lower())
def pair(N, i):
    n = N.get(str(i)) or {}
    return K(n.get('2')) + '|' + K(n.get('3'))
def attrs_state(S, c):
    return {pair(S['names'], i): tuple(K(t.get(l)) for l in ('2', '3')) for i, t in (c['attrs'] or {}).items()}
def attrs_base(b):
    n = collections.defaultdict(dict); t = collections.defaultdict(dict)
    for r in b['attrs']:
        i, l, nm, x = r[0], r[1], r[2], r[3]; n[i][l] = nm; t[i][l] = x
    return {K(n[i].get('2')) + '|' + K(n[i].get('3')): tuple(K(t[i].get(l)) for l in ('2', '3')) for i in t}
def pics(c, base=False):
    if base:
        return [c['image']] + [i if isinstance(i, str) else i[1] for i in c['images']]
    return [c['image']] + [i[1] for i in c['images']]
st = collections.Counter(); out = {}; ex = collections.defaultdict(list)
for p in L['cards']:
    l, r, b = L['cards'][p], R['cards'].get(p), B.get(p)
    if r is None:
        st['not on prod'] += 1; continue
    res = {}
    for g in '23':
        x, y = K(l['text'][g]['description']), K(r['text'][g]['description'])
        z = K(b['desc'].get(g)) if b else None
        res['desc' + g] = 'same' if x == y else 'bring' if (z is None or y == z) else ('ls_same_prod_differs' if x == z else 'prod_edited')
    la, ra = attrs_state(L, l), attrs_state(R, r); ba = attrs_base(b) if b else None
    res['attrs'] = 'same' if la == ra else 'bring' if (ba is None or ra == ba) else ('ls_same_prod_differs' if la == ba else 'prod_edited')
    lp, rp = pics(l), pics(r); bp = pics(b, True) if b else None
    res['photos'] = 'same' if lp == rp else 'bring' if (bp is None or rp == bp) else ('ls_same_prod_differs' if lp == bp else 'prod_edited')
    for k, v in res.items():
        st[k[:5] + ' ' + v] += 1
        if v in ('prod_edited', 'ls_same_prod_differs'):
            ex[k[:5] + ' ' + v].append(p)
    out[p] = res
json.dump(out, open(W + '/compare.json', 'w'))
for k in sorted(st): print(k, st[k])
for k, v in ex.items(): print(k, len(v), v[:15])
