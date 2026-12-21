#!/usr/bin/env python3
"""sheet_fix.py <pass dir>: cards whose description was one bare list of specs get a text: the present prose, else the maker's intro,
and the features that no attribute holds. sheet_texts.tsv: hand-made intros (pid, ru, uk). sheet_attrs.tsv: pid, attribute, ru, uk; empty = delete."""
import json, re, sys, html, collections
PD = sys.argv[1]; sys.argv = ['x', f'{PD}/cards_ls.json']
from sheet import R, F, A, un
from strict import load, nums, near, stems
from sheet_tr import feats
TM, _ = load('../../save/unit_20261221'); P = json.load(open(f'{PD}/plan_ls.json')); P['cards'] = {}; P['new_attrs'] = {}
rd = lambda f: [l.rstrip('\n').split('\t') for l in open(f) if l.strip() and l[0] != '#']
TX = {q[0]: q[1:] for q in rd('sheet_texts.tsv')}; E = lambda s: html.escape(s, quote=False); cap = lambda s: s[:1].upper() + s[1:]
def prose(t):
    o = []
    for x in [un(x) for x in re.split(r'<br\s*/?>|</?(?:p|li|h\d|div|ul|td|tr)\b[^>]*>', t)]:
        if len(x) > 90 and re.match(r'^[A-ZА-ЯІЇЄ]', x) and not re.match('Wi-Fi', x) and (re.search(r'\bU(?:T|DP|TP|TD|PO|ni)', x) or o) and re.search(r'[.!]$|[.!] ', x) and x.count(':') < 3: o.append(x)
    return o
FIXT = [('протягом 10 з макс', 'протягом 10 с макс'), ('напругу до 1700,', 'напругу до 1700 В,'), ('напругу до 1500,', 'напругу до 1500 В,'), ('от 0 до 600 для', 'от 0 В до 600 В для'), ('від 0 до 600 для напруги', 'від 0 В до 600 В для напруги'), ('перевірку діодів, транзисторов та дзвінка ланцюга', 'перевірку діодів, транзисторів і продзвонювання кола'), ('UT171B це', 'UT171B - це'), ('Микросхема UTP1303', 'Блок UTP1303'), ('Мікросхема UTP1303', 'Блок UTP1303')]
BAD = re.compile(r'\d+\s*(?:x|\*)\s*\d+ ?mm|weight|warranty|carton', re.I); out = []
for r in R:
    p = r[0]; f = F.get(p, {}); c = A[p]; at = [(v['2'][0], v['2'][1]) for v in c['a'].values()]; d = {}
    for l, j in (('2', 0), ('3', 1)):
        name = html.unescape(c['d'][l]['name']).strip(' .'); pr = prose(html.unescape(c['d'][l]['description']))
        if p in TX: head = f'<p>{TX[p][j]}</p>\n'
        elif pr: head = ''.join(f'<p>{E(x)}</p>\n' for x in pr)
        else: head = f'<p><strong>{E(name)}.</strong> ' + E(' '.join(TM[('i', s)][j] for s in f.get('intro', [])[:5] if ('i', s) in TM and not re.match('Models?:', s))) + '</p>\n'
        for a, b in FIXT: head = head.replace(a, b)
        d[l] = [head]
    fe = []; fs = [s for s in feats(f) if ('f', s) in TM]
    for i, s in enumerate(fs):
        a, b = TM[('f', s)]; nx = TM[('f', fs[i + 1])][0] if i + 1 < len(fs) else ''
        if BAD.search(s) or re.match(r'^\d+\. ', a) or '/' in a and len(a) < 90 or re.search(r'CAT I|IP\d\d', a) or len(a) < 60 and (re.search(r'\d', a) or len(nx) > 70) or len(a) < 25 or len(a) > 260 or re.match(r'^(\u0438|\u0418) ', a) or re.search('AUTO \u043c\u043e\u0436\u043d\u043e|\u041e\u0431\u0437\u043e\u0440|\u041f\u0440\u043e\u0441\u0442\u043e\u0439 \u0434\u0438\u0437|\u0412\u044b\u0441\u043e\u043a\u0430\u044f \u0442\u043e\u0447\u043d\u043e\u0441\u0442\u044c$|\u0411\u043b\u0430\u0433\u043e\u0434\u0430\u0440\u044f \u043e\u0440\u0438\u0433', a): continue
        st = stems(a); q = [x for x in nums(a) if x > 2]
        if any((not q or all(near(x, nums(v)) for x in q)) and st and len(st & stems(n + ' ' + v)) >= .7 * len(st) for n, v in at): continue
        if st and st <= stems(un(d['2'][0])): continue
        if any(len(st & stems(x)) >= .7 * max(1, len(st)) for x, _ in fe): continue
        fe.append((a, b))
    for l, j, h in (('2', 0, 'Особенности'), ('3', 1, 'Особливості')):
        if len(fe) > 1: d[l].append(f'<h2>{h}:</h2>\n<ul>\n' + ''.join(f'<li>{E(cap(x[j].rstrip(".")))}</li>\n' for x in fe[:6]) + '</ul>')
        d[l] = ''.join(d[l]).strip()
    if len(un(d['2'])) < 110 or len(un(d['3'])) < 110: out.append((p, r[1], un(d['2'])[:150])); continue
    P['cards'][p] = {'before': P['states'][p], 'desc': d, 'attrs': [], 'del': [], 'main': '', 'keep_old_main': False, 'extra': [], 'empty': []}
for p, name, r, u in rd('sheet_attrs.tsv'):
    c = P['cards'].setdefault(p, {'before': P['states'][p], 'desc': {}, 'attrs': [], 'del': [], 'main': '', 'keep_old_main': False, 'extra': [], 'empty': []}); i = next((int(i) for i, v in A[p]['a'].items() if v['2'][0].strip() == name), None)
    if r == '-': 
        if i: c['del'].append({'aid': i, 'name': name})
        else: print('no attribute', p, name)
    else: c['attrs'].append({'aid': i or next(int(l.split('\t')[0]) for l in open('../../save/unit_20261221/pass7/all_attrs_ls.tsv') if l.split('\t')[1] == name), 'key': '', 'name': name, 'ru': r, 'uk': u})
json.dump(P, open(f'{PD}/plan_ls.json', 'w'), ensure_ascii=False); print(len(P['cards']), 'cards; too short:', *out, sep='\n')
