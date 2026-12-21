#!/usr/bin/env python3
"""simulate.py <pass dir> <db> <out.json>: the cards as they will be after the plan is applied, for the checks before the write."""
import json, sys
PD, DB, O = sys.argv[1:4]; A = json.load(open(f'{PD}/cards_{DB}.json')); P = json.load(open(f'{PD}/plan_{DB}.json')); k = 900000; ids = {}
for p, c in P['cards'].items():
    a = A[p]['a'] = A[p]['a'] or {}
    for l, t in c['desc'].items(): A[p]['d'][l]['description'] = t
    for z in c.get('del', []): a.pop(str(z['aid']), None)
    for z in c['attrs']:
        i = z['aid'] or ids.setdefault(z['key'], 900000 + len(ids)); nm = P['new_attrs'][z['key']] if not z['aid'] else None
        o = a.get(str(i)); n = nm or (([o['2'][0], o['3'][0]]) if o else [z['name'], z['name']]); a[str(i)] = {'2': [n[0], z['ru']], '3': [n[1], z['uk']]}
json.dump(A, open(O, 'w'), ensure_ascii=False)
