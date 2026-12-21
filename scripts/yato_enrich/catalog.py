#!/usr/bin/env python3
"""catalog.py <work dir> <rows.tsv> ..: what the readers wrote from the old catalogues and the feed (code, name, value) -> catalog.json in the form of toya.json; conflicts.tsv."""
import collections, json, sys
W = sys.argv[1]; O = {}; X = []
for f in sys.argv[2:]:
    for l in open(f, encoding='utf-8'):
        a = [x.strip() for x in l.rstrip('\n').split('\t')]
        if len(a) != 3 or not a[2]: print('BAD', f, l[:80]); continue
        c, n, v = a
        if n == 'TITLE' and v == 'NOT FOUND': continue
        if n == 'CONFLICT': X.append('%s\t%s' % (c, v)); continue
        o = O.setdefault(c, dict(url='catalogue', title='', crumbs=[], rows=[], text=[], img=[]))
        if n == 'TITLE': o['title'] = v; o['crumbs'] = [v]
        elif n == 'TEXT': o['text'] += [x.strip() for x in v.split(';') if x.strip()]
        elif [n, v] not in o['rows']: o['rows'].append([n, v])
json.dump({c: o for c, o in O.items() if o['rows'] or o['text']}, open(W + '/catalog.json', 'w'), ensure_ascii=False); open(W + '/conflicts.tsv', 'w').write('\n'.join(X) + '\n')
print(len(O), 'codes, rows', sum(len(o['rows']) for o in O.values()), 'conflicts', len(X))
