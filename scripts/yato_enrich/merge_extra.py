#!/usr/bin/env python3
"""merge_extra.py <out dir>: after attrs.py, adds to <out dir>/maker_attrs.json what the Polish dictionary does not cover:
  - rows of the Russian pages of the old site (toya.json lang 12): RU name -> RU/UK pair by param_map.tsv (RU column), RU value -> UK by
    val_tr.tsv (RU column) or <out dir>/ru_uk.tsv (RU, UK; checked translations); a row without a pair or a translation is listed, not written;
  - inherit.json (rows equal on the whole series, inherit.py) and hand.tsv (code, RU name, UK name, ru, uk: facts of the catalogues by hand).
A name the card has already from the maker is not written twice."""
import collections, json, os, re, sys
O = sys.argv[1]; H = os.path.dirname(os.path.abspath(__file__))
M = json.load(open(O + '/maker_attrs.json')); T = json.load(open(O + '/toya.json'))
rd = lambda f: [l.rstrip('\n').split('\t') for l in open(f, encoding='utf-8') if l.strip() and l[0] != '#'] if os.path.exists(f) else []
PN = {}
for a in rd(H + '/param_map.tsv'):
    if a[2] != '-': PN.setdefault(a[2].lower(), (a[2], a[3]))
VT = {a[1].lower(): a[2] for a in rd(H + '/val_tr.tsv')}; VT.update({a[0].lower(): a[1] for a in rd(O + '/ru_uk.tsv')})
st = collections.Counter(); todo = []
def add(c, r):
    have = {x[0].lower() for x in M.setdefault(c, [])}
    if r[0].lower() in have: st['name there already'] += 1; return
    M[c].append(r); st['added'] += 1
for c, o in T.items():
    if o.get('lang') != '12': continue
    for n, v in o['rows']:
        if not re.search('[А-Яа-яЁё]', n): continue   # Polish rows of these pages went through attrs.py
        p = PN.get(n.lower()); uk = v if re.fullmatch(r'[\d.,\s~x/()"\'±<>+\-%A-Za-z]+', v) else VT.get(v.lower())
        if p and uk: add(c, [p[0], p[1], v, uk])
        else: todo.append('%s\t%s\t%s\t%s' % (c, n, v, 'no name pair' if not p else 'no UK value'))
for c, v in json.load(open(O + '/inherit.json')).items():
    for r in v['rows']: add(c, list(r))
for a in rd(O + '/hand.tsv'): add(a[0], a[1:5])
json.dump(M, open(O + '/maker_attrs.json', 'w'), ensure_ascii=False)
open(O + '/ru_todo.tsv', 'w').write('\n'.join(todo) + ('\n' if todo else ''))
print(dict(st), 'Russian rows open', len(todo))
