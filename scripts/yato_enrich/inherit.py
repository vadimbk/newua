#!/usr/bin/env python3
"""inherit.py <work dir>: cards of <work dir>/noarch.tsv (no maker page anywhere) take from the maker rows of their series the attributes that are
EQUAL on every sibling (2 siblings at least): material, type of head, standard. Siblings = codes with the same stem (code without the last digit,
then without two); the checked codes: OK below or <work dir>/inherit_ok.txt whose card has the same first word of the RU name. Sizes differ between siblings and so never pass.
Sources: save/yato_20261221/maker_attrs.json (toya24 2026-12-21) and <work dir>/w/maker_attrs.json (old site). -> <work dir>/w/inherit.json: code -> {rows, from}."""
import html, json, os, re, sys
W = sys.argv[1]; Y = 'save/yato_20261221'
M = {}; D = {}
for d in (Y, 'save/vorel_20261221'):
    M.update(json.load(open(d + '/maker_attrs.json'))); D.update(json.load(open(d + '/before_ls_dump.json')))
if os.path.exists(W + '/w/maker_attrs.json'): M.update(json.load(open(W + '/w/maker_attrs.json')))
D.update(json.load(open(W + '/w/before_ls_dump.json')))
code = lambda p: re.sub(r'^\s*\w?V-\s*', '', p['upc']).strip()
first = lambda p: (re.findall(r'[А-Яа-яЁё]+', html.unescape(p['name'].get('2', ''))) or [''])[0].lower()
NAME = {code(p): first(p) for p in D.values()}
# checked by hand 2026-12-22 against the catalogues: other codes of the same stem belong to another line there (YT-2165..2168 vs YT-2170..2173,
# YT-59160/61/63 vs YT-59164..69, the rasps, the staples), so only these series pass
OK = {'YT-1643', 'YT-1645', 'YT-1646', 'YT-1648', 'YT-1689', 'YT-1691', 'YT-1694', 'YT-21843', 'YT-36500', 'YT-36501', 'YT-36503', 'YT-36504', 'YT-36505', 'YT-36511', 'YT-36512', 'YT-80436'}
if os.path.exists(W + '/inherit_ok.txt'): OK = {l.split()[0] for l in open(W + '/inherit_ok.txt') if l.strip() and l[0] != '#'}   # the series checked for this work dir
out = {}
for l in open(W + ('/noarch.tsv' if os.path.exists(W + '/noarch.tsv') else '/list_codes.txt')):
    c = l.split('\t')[0].strip()
    if c not in OK: continue
    for k in (1, 2):
        sib = [s for s in M if s != c and s[:-k] == c[:-k] and len(s) == len(c) and M[s] and NAME.get(s) == NAME.get(c)]
        if len(sib) >= 2: break
    if len(sib) < 2: continue
    rows = [r for r in M[sib[0]] if all(r in M[s] for s in sib[1:])]
    if rows: out[c] = dict(rows=rows, **{'from': sib})
json.dump(out, open(W + '/w/inherit.json', 'w'), ensure_ascii=False, indent=0)
print(len(out), 'cards take rows of their series;', sum(len(v['rows']) for v in out.values()), 'rows')
for c, v in out.items(): print(c, v['from'][:4], [r[0] + '=' + r[2] for r in v['rows']][:8])
