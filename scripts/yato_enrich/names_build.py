#!/usr/bin/env python3
"""names_build.py <dump.json of now> .. : names_num.tsv (pid, old piece, new piece, both languages), names_full.tsv (pid, RU, UK; empty = by the pieces), pack size for names in the singular
(pack_ok.json: the supplier sells the pack) -> save/yato_20261221/names_fix.json pid -> {2: [old, new], 3: [old, new]}; prints pieces that were not found"""
import collections, html, json, re, sys
H = 'scripts/yato_enrich/'; S = 'save/yato_20261221/'; dec = lambda s: html.unescape(html.unescape(s)); A = {}; F = {}
for f in sys.argv[1:]: A.update(json.load(open(f)))
for w in ('yato', 'vorel'): F.update(json.load(open('save/%s_20261221/attrs_final.json' % w)))
rd = lambda f: [l.rstrip('\n').split('\t') for l in open(f, encoding='utf-8') if l.strip()]
N = {p: {l: re.sub(r'\s+', ' ', dec(a['name'][l])).strip() for l in '23'} for p, a in A.items()}; O = {p: {l: dec(a['name'][l]) for l in '23'} for p, a in A.items()}; T = set()
for p, a, b in rd(H + 'names_num.tsv'):
    for l in '23':
        n = N[p][l]; T.add((p, l)); r = re.escape(a).replace('\\ ', r'\s*').replace('=', r'\s*=\s*').replace(',', r'[.,]\s?').replace('\\.', r'[.,]').replace('\u041c', '[\u041cM]').replace('\u0447', '(?:\u0447|\u0433\u043e\u0434)').replace('\u043c\u0438\u043d', '(?:\u043c\u0438\u043d|\u0445\u0432)').replace('/', r'\s*/\s*')
        r = re.sub('[\u0445x\u00d7]', '[\u0445x\u00d7]', r); r += r'(?!\d)' if re.search(r'\d$', a) else ''; m = re.findall(r, n)
        if len(m) != 1: print('NOT FOUND' if not m else 'TWICE', p, l, a, '|', n); continue
        new = b.replace('\u043b/\u043c\u0438\u043d', '\u043b/\u0445\u0432') if l == '3' else b; N[p][l] = re.sub(r',(?=YATO)', ', ', re.sub(r, lambda _: new, n)).strip()
for r in rd(H + 'names_full.tsv'):
    p, a, b = (r + ['', ''])[:3]
    if a: N[p]['2'] = a
    if b: N[p]['3'] = b
for p, n in N.items():
    if re.search('\u0441\u0432\u0435\u0440\u043b\u043e \u0441\u043f\u0438\u0440\u0430\u043b\u044c\u043d\u043e\u0435 \u041b\u0435\u0432\u0438\u0441\u0430', n['2'], re.I):  # Levis drills: the maker gives the whole length
        v = {a[0]: a[2] for a in F[p]}.get('\u041e\u0431\u0449\u0430\u044f \u0434\u043b\u0438\u043d\u0430, \u043c\u043c')
        if v in ('230', '460'):
            for l in '23': n[l] = re.sub(r'L\s*=\s*\d+', 'L = ' + v, n[l])
    n['2'] = n['2'].replace('\u041a\u043e\u0432\u0430\u043d\u043d\u044b\u0439', '\u041a\u043e\u0432\u0430\u043d\u044b\u0439').replace('MERSEDES', 'MERCEDES'); n['3'] = n['3'].replace('MERSEDES', 'MERCEDES')
    n['3'] = re.sub(r'(?<=YT-)(\d{1,2}) (\d{3})\b', r'\1\2', re.sub(r'(?<=V-)(\d\d) (\d{3})\b', r'\1\2', re.sub(r'\((\d\d) (\d{3})\)', r'(\1\2)', n['3'])))
    n['3'] = re.sub(r'(\d+), (\d+)', lambda m: '%s,%s' % m.groups() if '%s,%s' % m.groups() in n['2'] else m.group(0), n['3'])
ONE = '\u0418\u0437\u043e\u043b\u0435\u043d\u0442\u0430 \u0411\u044b\u0441\u0442\u0440\u043e\u0441\u044a\u0435\u043c\u043d\u0430\u044f \u041a\u0430\u0440\u0430\u043d\u0434\u0430\u0448 \u0420\u0443\u0447\u043a\u0430 \u0428\u043f\u0430\u0442\u0435\u043b\u044c \u041b\u0435\u0437\u0432\u0438\u0435 \u041d\u0430\u0436\u0434\u0430\u0447\u043d\u0430\u044f \u0421\u0442\u0435\u043a\u043b\u043e \u0412\u043e\u043b\u043e\u043a\u043d\u043e \u0421\u0435\u0442\u043a\u0430 \u0417\u0430\u0449\u0438\u0442\u043d\u0430\u044f \u041a\u0440\u0443\u0433 \u0412\u0430\u043b\u0438\u043a \u041f\u0440\u043e\u0442\u0435\u043a\u0442\u043e\u0440 \u0421\u0442\u044f\u0436\u043a\u0430 \u041d\u0430\u043a\u043b\u0430\u0434\u043a\u0430 \u041f\u0440\u043e\u043a\u043b\u0430\u0434\u043a\u0430 \u0429\u0435\u0442\u043a\u0430 \u0420\u0435\u043c\u0435\u043d\u044c \u041d\u0430\u0441\u0430\u0434\u043a\u0430 \u041f\u043e\u043b\u043e\u0442\u043d\u043e \u0421\u0432\u0435\u0440\u043b\u043e \u041b\u0435\u043d\u0442\u0430 \u0413\u0440\u0443\u0437\u0438\u043b\u043e'.split()
KIT = ['\u0421\u044a\u0435\u043c\u043d\u0438\u043a', '\u0411\u043b\u043e\u043a\u0438\u0440\u043e\u0432\u043a\u0430']; ratio = json.load(open('/tmp/claude-33/s/504569001704/scratchpad/ratio.json')); k = collections.Counter()
for p, q, n0, fn in json.load(open('/tmp/claude-33/s/504569001704/scratchpad/pack_ok.json')):
    w = n0.split()[0]
    if ratio.get(p, 1) < .4 or w not in ONE + KIT or not {a[0]: a[2] for a in F[p]}.get('\u041a\u043e\u043b\u0438\u0447\u0435\u0441\u0442\u0432\u043e \u0432 \u043d\u0430\u0431\u043e\u0440\u0435, \u0448\u0442'): k['not a pack: ' + w] += w in ONE + KIT; continue
    for l in '23':
        if not re.search(r',\s*(?:\u043d\u0430\u0431\S+ )?%s \u0448\u0442\.$' % q, N[p][l]): N[p][l] = N[p][l].rstrip(' .,') + (', ' + {'2': '\u043d\u0430\u0431\u043e\u0440 ', '3': '\u043d\u0430\u0431\u0456\u0440 '}[l] if w in KIT else ', ') + q + ' \u0448\u0442.'
    k['pack: ' + w] += 1
J = {p: {l: [O[p][l], n[l]] for l in '23' if n[l] != re.sub(r'\s+', ' ', O[p][l]).strip()} for p, n in N.items()}; J = {p: v for p, v in J.items() if v}; json.dump(J, open(S + 'names_fix.json', 'w'), ensure_ascii=False)
print(len(J), 'cards,', sum(map(len, J.values())), 'names', dict(k)); print('longest', max(len(x[1]) for v in J.values() for x in v.values()))
