#!/usr/bin/env python3
"""review.py <work dir> <from batch> <to batch> <out.txt>: attributes and both texts of the cards in the order of the batches, compact, for reading"""
import json, re, sys
W, a, b, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; C = json.load(open(W + '/content.json')); F = json.load(open(W + '/facts.json')); L = json.load(open(W + '/gen/list.json')); o = []
for k in sorted(L):
    if a <= int(k) <= b:
        for p in L[k]:
            if p not in C: continue
            c = C[p]; t = {l: re.sub(r'\n', ' // ', re.sub('<[^>]+>', '', c['desc'][l])) for l in '23'}
            o.append('## %s %s\n%s\nR %s\nU %s' % (p, F[p]['name'], '; '.join('%s=%s%s' % (x[0], x[2], '' if x[2] == x[3] or len(x[2]) < 4 else ' [%s]' % x[3]) for x in c['attrs'] if not x[0].startswith('Страна')), t['2'], t['3']))
open(out, 'w', encoding='utf-8').write('\n'.join(o) + '\n'); print(len(o), sum(map(len, o)))
