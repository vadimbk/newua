#!/usr/bin/env python3
"""Print candidate pages with their variant titles for manual match review."""
import json, sys
B = '/var/www/ls.radio-shop.com.ua/save/brands_20261222/'
brand, src = sys.argv[1], sys.argv[2]
P = {p['handle']: p for p in json.load(open(B + 'src/' + src + '.json'))}
for line in open(B + 'match/%s_%s.tsv' % (brand, src)):
    f = line.rstrip('\n').split('\t')
    if len(f) < 5 or not f[4]:
        continue
    print('##', f[0], f[1])
    for c in f[4:]:
        h = c.split('|', 1)[1]
        p = P[h]
        vs = sorted({v['title'] for v in p['variants']})
        print('   ', h, '|', p['title'][:90], '| V:', '; '.join(vs)[:300])
