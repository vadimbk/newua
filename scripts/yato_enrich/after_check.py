#!/usr/bin/env python3
"""after_check.py <dump of now> ..: cards as they stand in the DB: old values of renamed cards still in the texts or attributes, RU/UK numbers of names, codes in names and texts, empty or one-language parts, photos"""
import collections, html, json, os, re, sys
A = {}; [A.update(json.load(open(f))) for f in sys.argv[1:]]; d = lambda s: re.sub(r'\s+', ' ', re.sub('<[^>]+>', ' ', html.unescape(html.unescape(s or '')))).strip(); J = json.load(open('save/yato_20261221/names_fix.json')); O = []; n = lambda t: re.findall(r'(?<![\d.,-])\d+(?:[.,]\d+)?', t)
for p, x in J.items():
    for l, (o, w) in x.items():
        t = d(A[p]['desc'][l]); gone = {g for g in set(n(o)) - set(n(w)) if len(g) > 1}
        for g in gone:
            m = re.search(r'(?<![\d.,-])' + re.escape(g) + r'(?!\d)', t)
            if m: O.append((p, 'old value in text ' + l, g, t[max(0, m.start() - 60):m.end() + 30]))
for p, a in A.items():
    r, u = d(a['name']['2']), d(a['name']['3']); x, y = sorted(re.findall(r'\d+', r)), sorted(re.findall(r'\d+', u))
    if x != y: O.append((p, 'name RU/UK', r[:90], u[:90]))
    c = re.search(r'Y[TG]\s?-\s?(\d[\dA-Z]*)', a['upc'])
    if c and not re.search(r'(?<!\d)' + c.group(1) + r'(?!\d)', r): O.append((p, 'own code not in the name', a['upc'], r[:100]))
    for l in '23':
        if len(d(a['desc'].get(l))) < 150: O.append((p, 'short text', l, d(a['desc'].get(l))[:60]))
    for i in [a['image']] + a['images']:
        if i and not os.path.isfile('html/image/' + i): O.append((p, 'no file', i, r[:60]))
    if not a['image']: O.append((p, 'no main photo', str(a['quantity']), r[:80]))
print(len(A), dict(collections.Counter(o[1] for o in O))); open('save/yato_20261221/after_check.tsv', 'w').write('\n'.join('\t'.join(o) for o in O))
