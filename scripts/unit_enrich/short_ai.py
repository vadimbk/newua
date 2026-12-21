#!/usr/bin/env python3
"""short_ai.py <data dir>: the AI Studio answers of short_cmp.py / short_check.py files -> txt/cmp_ai.json, txt/chk_ai.json (same form as the spark ones)."""
import json, sys, glob, re, os
D = sys.argv[1]; I = json.load(open(f'{D}/txt/cmp/ids.json')); R = {}
for f in glob.glob(f'{D}/txt/cmp/tr_raw_*.txt'):
    for l in open(f):
        c = l.rstrip('\n').split('\t')
        if c[0] in I and len(c) >= 2: R[I[c[0]][1]] = [I[c[0]][0], c[1].strip().upper() + ' | ' + ' '.join(c[2:])]
json.dump(R, open(f'{D}/txt/cmp_ai.json', 'w'), ensure_ascii=False); print('comparisons', len(R), 'of', len(I), 'NO', sum(not v[1].startswith('YES') for v in R.values()))
T = json.load(open(f'{D}/txt/texts_checked.json')) if os.path.exists(f'{D}/txt/texts_checked.json') else {}; C = {}
for f in glob.glob(f'{D}/txt/chk/tr_raw_*.txt'):
    for l in open(f):
        c = l.rstrip('\n').split('\t')
        if c[0] in T and len(c) >= 2: C.setdefault(c[0], []).append('OK' if c[1].strip().upper() == 'OK' else ' | '.join(c[1:]))
if C:
    json.dump({p: {'t': T[p], 'a': 'OK' if all(x == 'OK' for x in v) else '\n'.join(x for x in v if x != 'OK')} for p, v in C.items()}, open(f'{D}/txt/chk_ai.json', 'w'), ensure_ascii=False)
    print('texts', len(C), 'of', len(T), 'with remarks', sum(any(x != 'OK' for x in v) for v in C.values()))
