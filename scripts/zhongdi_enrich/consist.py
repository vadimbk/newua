#!/usr/bin/env python3
"""consist.py <work dir>: read only checks of content.json: letters of the other language, signs, list parts and numbers RU against UK, spelling variants of one value"""
import json, re, sys
from collections import Counter, defaultdict
C = json.load(open(sys.argv[1] + '/content.json')); names = Counter(); V = defaultdict(Counter); pair = defaultdict(lambda: defaultdict(set))
BAD = '<>&' + ''.join(map(chr, (0xab, 0xbb, 0x201c, 0x201d, 0x201e, 0x2013, 0x2014, 0x2026)))
bad = lambda s: any(x in s for x in BAD) or re.search(r'\s\s|^\s|\s$|;\s*;|;$', s)
for p, c in C.items():
    for n, u, a, b in c['attrs']:
        names[n] += 1; V[n][a] += 1; pair[n][a].add(b)
        if re.search(r'[ыэъё]', b): print('RU letter in UK', p, n, b[:80])
        if re.search(r'[іїєґ]', a): print('UK letter in RU', p, n, a[:80])
        if bad(a) or bad(b): print('sign', p, n, a[:60], '|', b[:60])
        P = [x.strip() for x in a.split(';')]
        if len(P) != len(b.split(';')): print('parts', p, n, a[:90], '|', b[:90])
        if len(P) != len(set(P)): print('dup part', p, n, a[:90])
        if re.findall(r'\d+', a) != re.findall(r'\d+', b): print('nums', p, n, a[:80], '|', b[:80])
    for l in '23':
        t = c['desc'][l]
        if t.count('<p>') != 2: print('paragraphs', p, l, t.count('<p>'))
        if any(x in re.sub('<[^>]+>', '', t) for x in BAD): print('sign in text', p, l)
    if set(re.findall(r'\d+', c['desc']['2'])) ^ set(re.findall(r'\d+', c['desc']['3'])): print('text nums differ', p, set(re.findall(r'\d+', c['desc']['2'])) ^ set(re.findall(r'\d+', c['desc']['3'])))
print(names.most_common())
for n in V:
    d = [(a, b) for a, b in pair[n].items() if len(b) > 1]
    if d: print('several UK:', n, [(a[:40], [x[:45] for x in b]) for a, b in d][:6])
    if 1 < len(V[n]) < 14: print('values', n, dict(V[n]))
    low = defaultdict(set)
    for a in V[n]: low[a.lower()].add(a)
    d = [sorted(b) for b in low.values() if len(b) > 1]
    if d: print('case:', n, d[:12])
