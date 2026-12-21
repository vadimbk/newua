#!/usr/bin/env python3
"""diff_now.py <work dir> [seen file]: values of content.json that contradict the present attribute of the same meaning (other numbers), for reading by eye"""
import html, json, os, re, sys
W = sys.argv[1]; H = os.path.dirname(os.path.abspath(__file__)); C = json.load(open(W + '/content.json')); A = json.load(open(W + '/cards_ls_0.json')); F = json.load(open(W + '/facts.json'))
AL = {}; [AL.setdefault(l.split('\t')[0], []).append(l.rstrip('\n').split('\t')[1]) for l in open(H + '/alias.tsv', encoding='utf-8') if l[0] != '#']
num = lambda s: {float(x.replace(',', '.')) for x in re.findall(r'\d+(?:[.,]\d+)?', s)}
for p, c in C.items():
    at = {a[0]: a[2] for a in c['attrs']}
    for i, l, n, t in A[p]['attrs']:
        if l != '2' or n == 'Дополнительные характеристики': continue
        t = html.unescape(html.unescape(t)); v = ' '.join(at.get(k, '') for k in [n] + AL.get(n, []))
        if num(t) - num(v): print(p, F[p]['name'][:46], '|', n, ':', t[:60], '->', v.strip()[:80], '| site' if F[p].get('maker') and F[p]['how'] == 'exact' else '')
