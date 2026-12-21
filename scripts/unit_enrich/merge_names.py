#!/usr/bin/env python3
"""merge_names.py <dir> <db>: attributes of one card with the same meaning and value under two names (dup_names.tsv) or twice under one name."""
import json, os, re, sys, collections
D, DB = sys.argv[1:3]; HERE = os.path.dirname(os.path.abspath(__file__))
P = json.load(open(f'{D}/plan_{DB}.json')); A = json.load(open(f'{D}/cards_{DB}.json')); P['cards'] = P['cards'] or {}
R = [l.rstrip('\n').split('\t') for l in open(f'{HERE}/dup_names.tsv') if l[0] != '#']; k = lambda s: re.sub(r'[^\w%±]+', '', s.lower()).replace('х', '').replace('x', '')
w = lambda s: re.sub(r'\s+', ' ', s).strip(); n = collections.Counter()
for pid, x in A.items():
    at = collections.defaultdict(list)
    for i, v in (x['a'].items() if x['a'] else []):
        if '2' in v and '3' in v: at[w(v['2'][0])].append([int(i), v['2'][1], v['3'][1]])
    de = []; op = []
    def one(a, b, nm):  # b goes, a gets the fuller value
        u, v = k(a[1]), k(b[1])
        if not (u == v or min(len(u), len(v)) > 3 and (u in v or v in u)): return False
        if len(v) > len(u): op[:] = [z for z in op if z['aid'] != a[0]]; op.append({'aid': a[0], 'key': '', 'name': nm, 'old': a[1], 'ru': b[1], 'uk': b[2]}); a[1:] = b[1:]
        de.append({'aid': b[0], 'name': nm, 'old': b[1]}); n[nm] += 1; return True
    for nm, l in at.items():
        while len(l) > 1 and one(l[0], l[1], nm): l.pop(1)
    for a, b in R:
        if at.get(a) and at.get(b) and one(at[a][0], at[b][0], a + ' <- ' + b): at[b].pop(0)
    if pid == '897589':  # the measuring range had got into "Выбор диапазона"
        for l in at.get('Выбор диапазона', []):
            if re.search(r'\d', l[1]) and not any(z['aid'] == l[0] for z in de): de.append({'aid': l[0], 'name': 'Выбор диапазона', 'old': l[1]})
    if de: P['cards'][pid] = {'before': P['states'][pid], 'desc': {}, 'attrs': [z for z in op if z['aid'] not in {d['aid'] for d in de}], 'del': de, 'main': '', 'keep_old_main': False, 'extra': [], 'empty': []}
json.dump(P, open(f'{D}/plan_{DB}.json', 'w'), ensure_ascii=False); print(sum(n.values()), dict(n))
