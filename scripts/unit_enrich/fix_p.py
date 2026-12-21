#!/usr/bin/env python3
"""fix_p.py <dir> <db> [texts.json texts_uk.tsv]: unpaired <p> tags closed, a missing first paragraph added."""
import json, re, sys
D, DB = sys.argv[1:3]; P = json.load(open(f'{D}/plan_{DB}.json')); A = json.load(open(f'{D}/cards_{DB}.json')); P['cards'] = P['cards'] or {}
T = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else {}; U = dict(l.rstrip('\n').split('\t') for l in open(sys.argv[4]) if re.match(r'^\d+\t', l)) if len(sys.argv) > 4 else {}
def bal(t):
    if len(re.findall(r'<p[ >]', t)) == len(re.findall('</p>', t)): return t
    o = []; op = False
    for s in re.split(r'(<[^>]+>)', t):
        if re.match(r'<p[ >]', s, re.I): o += ['</p>'] * op + [s]; op = True
        elif re.match(r'</p>', s, re.I): o += [s] * op; op = False
        elif op and re.match(r'<(?:ul|ol|h\d|table|div)\b', s, re.I): o += ['</p>', s]; op = False
        else: o.append(s)
    return re.sub(r'<p[^>]*>(?:\s|&nbsp;|<br\s*/?>)*</p>', '', ''.join(o) + '</p>' * op)
n = 0
for pid, x in A.items():
    o = {l: x['d'][l]['description'] for l in '23'}; r = {l: bal(o[l]) for l in o}
    if pid in T: r = {'2': f'<p>{T[pid]}</p>\n' + r['2'], '3': f'<p>{U[pid]}</p>\n' + r['3']}
    if r != o and (pid in T or any(len(re.findall(r'<p[ >]', o[l])) != len(re.findall('</p>', o[l])) for l in o)):
        P['cards'][pid] = {'before': P['states'][pid], 'desc': r, 'attrs': [], 'main': '', 'keep_old_main': False, 'extra': [], 'empty': []}; n += 1
json.dump(P, open(f'{D}/plan_{DB}.json', 'w'), ensure_ascii=False); print(n, 'texts')
