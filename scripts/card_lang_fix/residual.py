#!/usr/bin/env python3
"""Find segments that stay untranslated in the plan but hold words of the other language (letters), add them as units and turn
them into translate segments of plan.json. Run before make_prompts.py. Works on descriptions only."""
import json, collections
from build import *
P = json.load(open(D + 'plan.json')); U = json.load(open(D + 'units.json')); m = load()
reg = {(u['dir'], u['kind'], u['text']): u['id'] for u in U}; top = max(u['id'] for u in U); c = collections.Counter(); ex = []
def uid(d, t):
    global top
    t = cyrfix(t); k = (d, 'seg', t)
    if k not in reg: top += 1; reg[k] = top; U.append({'id': top, 'dir': d, 'kind': 'seg', 'text': t}); c['new units'] += 1; ex.append(t)
    return reg[k]
for k, e in P.items():
    if 'd' not in e: continue
    d = 'uk' if k[-1] == '3' else 'ru'; bl = RU if d == 'uk' else UK; new = []
    for s in e['d']['segs']:
        if s[0] == 's' or not bl.search(txt(s[1])): new.append(s); continue
        for kd, x in cut(s[1]):
            if kd == 's' and any(bl.search(w) and len(w) > 2 for w in words(txt(x))): t, tags = compact(x); new.append(['s', uid(d, t), tags]); c['segments'] += 1
            else: new.append(['x', x])
    e['d']['segs'] = new
json.dump(P, open(D + 'plan.json', 'w'), ensure_ascii=False); json.dump(U, open(D + 'units.json', 'w'), ensure_ascii=False)
print(dict(c)); [print('  ', t[:140]) for t in ex[:20]]
