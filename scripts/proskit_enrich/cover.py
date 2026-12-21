#!/usr/bin/env python3
"""cover.py <work dir>: rows of the maker whose numbers or words are not in the old text of the card -> uncovered.txt (path, value, cards)"""
import json, re, sys, collections, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from blocks import blocks
W = sys.argv[1]; M = json.load(open(W + '/makerspec.json')); A = json.load(open(W + '/cards_ls_0.json'))
num = lambda s: {float(x) for x in re.findall(r'\d+(?:\.\d+)?', s.replace(',', '.') if not re.search(r'\d,\d{3}', s) else s.replace(',', ''))}
P = collections.defaultdict(list); c = collections.Counter()
for p, m in M.items():
    t = ' '.join(x[1] for x in blocks(A[p]['desc']['2']) if x[0] != 'img') + ' ' + ' '.join(a[3] for a in A[p]['attrs']) + ' ' + A[p]['name']['2']; n = num(t)
    for k, v in m['rows']:
        w = num(v); c['rows'] += 1
        if w and len(w & n) >= .7 * len(w): c['covered'] += 1; continue
        P[k.lower()].append((v, p))
open(W + '/uncovered.txt', 'w').write('\n'.join('%d\t%s :: %s' % (len(v), k, ' ;; '.join('%s [%s]' % (a[:110], ','.join(q for b, q in v if b == a)[:20]) for a in list(dict.fromkeys(x for x, y in v))[:7])) for k, v in sorted(P.items(), key=lambda z: -len(z[1]))))
print(dict(c), len(P))
