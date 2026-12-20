#!/usr/bin/env python3
"""List words of the new texts (out.json) unknown to the correct part of the catalogue. Usage: review.py <field> [limit]"""
import json, sys, collections
from lang import *
P = json.load(open(D + 'plan1.json')); O = json.load(open(D + 'out.json')); f0 = sys.argv[1]; lim = int(sys.argv[2]) if len(sys.argv) > 2 else 200
K = {'2': collections.Counter(), '3': collections.Counter()}
for l in open(D + 'all_prod.jsonl', encoding='utf8'):
    r = json.loads(l); L = str(r['l'])
    if str(r['i']) + '/' + L not in P: K[L].update(set(words(txt(r['n']) + ' ' + txt(r['d']))))
for L in '32':
    c = collections.Counter(); ex = {}
    for k, o in O.items():
        if k[-1] != L or f0 not in o: continue
        for w in set(words(txt(o[f0]['new']))) - set(words(txt(o[f0]['old']))):
            if len(w) > 3 and K[L][w] < 2: c[w] += 1; ex.setdefault(w, k)
    print('lang', L, len(c)); print('; '.join('%s %d %s' % (w, n, ex[w]) for w, n in c.most_common(lim)))
