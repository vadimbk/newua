#!/usr/bin/env python3
"""old_check.py <attr_dict.tsv> <job/old_*.out.tsv> ..: rows of rules_old.txt against the card: names not in the shop dictionary, same name as a row of the card, same value already there, languages"""
import collections, glob, json, re, sys
rd = lambda f: [l.rstrip('\n').split('\t') for l in open(f, encoding='utf-8') if l.strip()]
N = {(a[4], a[5]): int(a[2]) for a in rd(sys.argv[1]) if a[1] == '8'}; F = {}
for W in ('save/yato_20261221', 'save/vorel_20261221'): F.update(json.load(open(W + '/attrs_final.json')))
for L in F.values():
    for a in L: N.setdefault((a[0], a[1]), 0)
c = collections.Counter(); new = collections.Counter()
for f in sys.argv[2:]:
    for r in rd(f):
        if len(r) != 5: print('FIELDS', f, r); continue
        c['rows'] += 1; at = {a[0]: a for a in F.get(r[0], [])}
        if (r[1], r[2]) not in N: new[r[1], r[2]] += 1
        if r[1] in at: c['name on the card'] += 1; print('SAME NAME', r[0], r[1], '| now', at[r[1]][2][:70], '| old', r[3][:70])
        elif any(a[2].lower() == r[3].lower() and len(r[3]) > 2 for a in at.values()): print('SAME VALUE', r[0], r[1], r[3], [a[0] for a in at.values() if a[2].lower() == r[3].lower()])
        if re.search('[\u0456\u0457\u0454\u0491]', r[1] + r[3]) or re.search('[\u044b\u044d\u044a\u0451]', r[2] + r[4]): print('LANG', r)
print(dict(c)); print('new names:', new)
