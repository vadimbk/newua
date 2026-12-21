#!/usr/bin/env python3
"""src.py <work dir> <pid,...> [chars]: all sources of the cards, short, for deciding by eye"""
import json, re, sys
W = sys.argv[1]; F = json.load(open(W + '/facts.json')); N = int(sys.argv[3]) if len(sys.argv) > 3 else 450; q = lambda s: re.sub(r'\s+', ' ', s)[:N]
for p in sys.argv[2].split(','):
    o = F[p]; print('\n##', p, o['name']); print(' DB  ', '; '.join('%s=%s' % (a, b[:70]) for a, b in o['db'] if not a.startswith('Страна')))
    for k, i in (('tcom', 0), ('wst', 1), ('rcs', 0)):
        if o.get(k): print(' %-5s' % k, q(o[k][i] + ' :: ' + o[k][i + 1]))
    for d in o.get('dist', [])[:2]: print(' dist ', q(d[0] + ' :: ' + d[1]))
    if o.get('maker'): print(' SITE ', o['site'], o['how'], q(o['maker']))
    print(' OLD  ', q(o['old']))
