#!/usr/bin/env python3
"""
Language check answers of the attribute values (<base>/desc/v??.txt.out.txt) -> scripts/tcom/attr_value_fix.tsv.
A correction is taken only when numbers, Latin codes and the count of " / " parts stay the same; the rest is printed.
Run: python3 -I scripts/tcom/tcom_values_merge.py --base=save/tcom
"""
import glob
import json
import os
import re
import sys

base = dict(x[2:].partition('=')[::2] for x in sys.argv[1:])['base'] + '/desc/'
rows = json.load(open(base + 'values.json', encoding='utf-8'))
sig = lambda s: (sorted(re.findall(r'[A-Za-z]+|\d+', s)), s.count(' / '))
out, bad = [], []
for name in sorted(glob.glob(base + 'v??.txt.out.txt')):
    for line in open(name, encoding='utf-8'):
        f = line.rstrip('\n').split('\t')
        if len(f) < 3 or not f[0].isdigit() or int(f[0]) >= len(rows):
            continue
        attr, label, ru, uk = rows[int(f[0])]
        ru2, uk2 = f[-2].strip(), f[-1].strip()
        if (ru2, uk2) == (ru, uk):
            continue
        ok = sig(ru) == sig(ru2) and sig(uk) == sig(uk2) and not re.search('[\u0456\u0457\u0454\u0491]', ru2.lower()) and not re.search('[\u044b\u044d\u044a\u0451]', uk2.lower())
        (out if ok else bad).append((attr, ru, uk, ru2, uk2, label))
with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'attr_value_fix.tsv'), 'w', encoding='utf-8') as f:
    f.write('attribute\tru\tuk\tru_fixed\tuk_fixed\n' + ''.join('\t'.join(x[:5]) + '\n' for x in out))
print('corrections %d, rejected %d' % (len(out), len(bad)))
for x in bad:
    print('REJECTED', x)
