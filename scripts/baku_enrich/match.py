#!/usr/bin/env python3
"""match.py <work dir>: candidates card -> bakutool.com product by model code (BK/BA prefixes dropped, the maker swaps them). Writes match_auto.json; every pair is reviewed by hand."""
import json, re, sys, html
W = sys.argv[1].rstrip('/') + '/'
D = json.load(open(W + 'dump_ls_0.json')); P = [p for n in (1, 2, 3) for p in json.load(open(W + f'api/store_{n}.json'))]
def codes(s):
    s = html.unescape(s).upper().replace('А', 'A').replace('В', 'B').replace('К', 'K').replace('С', 'C')
    out = set()
    for m in re.finditer(r'\b(?:BK|BA)?[\s-]?([A-Z]?\d{2,5}[A-Z]{0,2}\+?)(?![\d.])', s): out.add(m.group(1))
    return out
txt = lambda s: re.sub(r'\s*\n\s*', '\n', html.unescape(re.sub(r'<[^>]+>', '', re.sub(r'</(p|tr|li|h\d|td)>|<br */?>', '\n', s)))).strip()
S = {p['slug']: (codes(p['name'] + ' ' + p['slug'].replace('-plus', '+').upper()), codes(txt(p['description']))) for p in P}
O = {}
for pid, c in D.items():
    n = codes(re.sub(r'\([^)]*\)', '', c['name']['2']) if 'BK' in c['name']['2'].upper() or 'BA' in c['name']['2'].upper() else c['name']['2'])
    n = {x for x in n if len(x) >= 3}
    a = [s for s, (t, d) in S.items() if n & t]; b = [s for s, (t, d) in S.items() if n & d and s not in a]
    near = [s for s, (t, d) in S.items() if s not in a + b and {re.sub(r'\D', '', x) for x in n if len(re.sub(r'\D', '', x)) > 2} & {re.sub(r'\D', '', x) for x in t}]
    O[pid] = {'codes': sorted(n), 'title': a, 'text': b, 'near': near}
json.dump(O, open(W + 'match_auto.json', 'w'), indent=1)
for pid, o in O.items(): print(pid, D[pid]['quantity'], D[pid]['name']['2'][:75], '|T', *o['title'], '|D', *o['text'], '|N', *o['near'])
