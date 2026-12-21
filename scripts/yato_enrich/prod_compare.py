#!/usr/bin/env python3
"""prod_compare.py <work dir> [before_ls_dump.json ..]: three-way view of the TOYA cards: ls before the enrichment (before_ls_dump.json), ls now, prod now. Read only; prints counts and the cards edited on prod."""
import collections, html, json, re, sys
W = sys.argv[1]; L = json.load(open(W + '/ls_now.json')); R = json.load(open(W + '/prod_0.json')); B = {}
for f in sys.argv[2:] or ['save/vorel_20261221/before_ls_dump.json', 'save/yato_20261221/before_ls_dump.json']: B.update(json.load(open(f)))
K = lambda s: re.sub(r'[\s,.:;\'"`()/-]+', '', html.unescape(s or '').lower())
def pair(N, i): n = N.get(str(i)) or {}; return K(n.get('2')) + '|' + K(n.get('3'))
def base(b):
    n = collections.defaultdict(dict); t = collections.defaultdict(dict)
    for i, l, nm, x in b['attrs']: n[i][l] = nm; t[i][l] = x
    return {K(n[i].get('2')) + '|' + K(n[i].get('3')): t[i] for i in t}
st = collections.Counter(); ex = collections.defaultdict(list)
for S in (L, R):
    for c in S['cards'].values(): c['attrs'] = c['attrs'] or {}   # PHP writes an empty map as a list
for p in L['cards']:
    l, r, b = L['cards'][p], R['cards'][p], B[p]
    if l['status'] != r['status']: st['status differs'] += 1; ex['status'].append((p, l['upc'], l['status'], r['upc'], r['status']))
    if l['upc'] != r['upc']: st['upc differs'] += 1; ex['upc'].append((p, l['upc'], r['upc']))
    for g in '23':
        x, y, z = (l['text'][g]['description'], r['text'][g]['description'], b['desc'].get(g))
        k = 'text same' if x == y else 'text to bring' if y == z else 'text edited on prod'; st[k] += 1
        if k == 'text edited on prod': ex[k].append(p)
        x, y, z = l['text'][g]['name'], r['text'][g]['name'], b['name'].get(g); k = 'name same' if x == y else 'name to bring' if y == z else 'name edited on prod'; st[k] += 1
        if k == 'name edited on prod': ex[k].append((p, g, x[:80], y[:80], (z or '')[:80]))
        for f in ('meta_title', 'meta_description', 'custom_alt', 'custom_h1', 'custom_title', 'tag', 'meta_keyword'):
            if l['text'][g][f] != r['text'][g][f]: st['differs ' + f] += 1
    im = lambda c: [c['image']] + [i[1] for i in c['images']]
    k = 'photos same' if im(l) == im(r) else 'photos to bring' if im(r) == [b['image']] + b['images'] else 'photos edited on prod'; st[k] += 1
    if k == 'photos edited on prod': ex[k].append((p, im(r)[:3], ([b['image']] + b['images'])[:3]))
    ra = {pair(R['names'], i): t for i, t in r['attrs'].items()}; ba = base(b); la = {pair(L['names'], i): t for i, t in l['attrs'].items()}
    k = 'attrs same' if la == ra else 'attrs to bring' if ra == ba else 'attrs edited on prod'; st[k] += 1
    if k == 'attrs edited on prod':
        d = [(q, (ba.get(q) or {}).get('2'), ra.get(q, {}).get('2') if q in ra else None, la.get(q, {}).get('2') if q in la else None) for q in set(ra) | set(ba) if ra.get(q) != ba.get(q)]; ex[k].append((p, d)); st['attr rows edited on prod'] += len(d)
print(json.dumps(st, ensure_ascii=False, indent=0)); json.dump(ex, open(W + '/compare.json', 'w'), ensure_ascii=False)
for k, v in ex.items(): print('\n##', k, len(v)); [print('  ', str(x)[:260]) for x in v[:8]]
