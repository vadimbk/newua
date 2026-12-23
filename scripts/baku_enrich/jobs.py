#!/usr/bin/env python3
"""jobs.py <work dir>: jobs.json for the content agents: full current texts (never cut), maker page by match.tsv, Masterclub text, dealer facts."""
import html, json, os, re, sys
W = sys.argv[1].rstrip('/') + '/'; L = lambda f: json.load(open(W + f)) if os.path.exists(W + f) else {}
D, M, O = L('dump_ls_0.json'), L('maker.json'), L('mc/offers.json'); F = {**L('dealers/facts_A.json'), **L('dealers/facts_B.json')}
A = L('attrs_ls_0.json'); T = {}
for l in open(os.path.dirname(os.path.abspath(__file__)) + '/match.tsv'):
    if l[0] != '#': x = l.rstrip('\n').split('\t') + ['']; T[x[0]] = x[1:4]
tx = lambda s: re.sub(r'\s*\n\s*', '\n', re.sub(r'[ \t\r\xa0]+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'</(p|tr|li|h\d)>|<br ?/?>', '\n', s))))).strip()
ad = re.compile(r'купить|оптом|MasterClub|службами доставки|уточняйте у вашего|<div', re.I)
J = {}
for p, c in D.items():
    if c['status'] != '1': continue
    j = {'name': c['name'], 'text_ru': tx(c['desc']['2']), 'text_uk': tx(c['desc']['3']), 'cur_attrs': (A['cards'] or {}).get(p, []), 'cat_names': [x[:2] for x in A['cats'].get(p, [])]}
    if p in T: m = M[T[p][0]]; j['maker'] = {'match': T[p][1], 'note': T[p][2], 'specs': m['specs'], 'text': [x for x in m['text'] if len(x) > 30]}
    if O.get(p, {}).get('descr'): j['supplier'] = [x.strip() for x in O[p]['descr'].split(' / ') if x.strip() and not ad.search(x)]
    if p in F: j['dealers'] = F[p]
    J[p] = j
json.dump(J, open(W + 'jobs.json', 'w'), ensure_ascii=False, indent=1)
print(len(J), 'jobs, KB:', os.path.getsize(W + 'jobs.json') // 1024, '| maker', sum('maker' in j for j in J.values()), '| supplier', sum('supplier' in j for j in J.values()), '| dealers', sum('dealers' in j for j in J.values()))
