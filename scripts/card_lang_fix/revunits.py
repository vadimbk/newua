#!/usr/bin/env python3
"""Words of accepted description translations that the correct catalogue part does not know. Usage: revunits.py <ru|uk> [seen file]"""
import json, sys, collections, os
from lang import *
d = sys.argv[1]; L = '3' if d == 'uk' else '2'; kf = D + 'known_%s.json' % d
if not os.path.exists(kf):
    P = json.load(open(D + 'plan1.json')); K = collections.Counter()
    for l in open(D + 'all_prod.jsonl', encoding='utf8'):
        r = json.loads(l)
        if str(r['l']) == L and '%s/%s' % (r['i'], L) not in P: K.update(set(words(txt(r['n']) + ' ' + txt(r['d']))))
    json.dump(K, open(kf, 'w'), ensure_ascii=False)
K = json.load(open(kf)); T = json.load(open(D + 'done.json')); sf = D + 'reviewed_%s.json' % d; S = set(json.load(open(sf))) if os.path.exists(sf) else set()
c = collections.Counter(); ex = {}
for u in json.load(open(D + 'units.json')):
    i = str(u['id'])
    if u['dir'] != d or u['kind'] != 'seg' or i not in T or i in S: continue
    S.add(i)
    for w in set(words(txt(T[i]))):
        if len(w) > 3 and K.get(w, 0) < 2: c[w] += 1; ex.setdefault(w, i)
json.dump(sorted(S), open(sf, 'w')); print(len(S), 'units,', len(c), 'unknown words'); print('; '.join('%s%s' % (w, '' if n < 2 else ' x%d' % n) + ' ' + ex[w] for w, n in c.most_common()))
