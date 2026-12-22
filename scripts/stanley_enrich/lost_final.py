#!/usr/bin/env python3
"""lost_final.py <work dir> <out>: numbers of the whole old text (RU, UK) that are not in the finished card of content.json; ranges 10-19 cover the numbers inside."""
import html, json, re, sys
W = sys.argv[1]; D = json.load(open(W + '/before_ls_dump.json')); N = json.load(open(W + '/content.json')); H = set(open(W + '/hold_before_fix.txt').read().split())
st = lambda d: re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', ' ', re.sub(r'(?s)<style.*?</style>', ' ', html.unescape(html.unescape(d)))))
num = lambda s: {x.replace('.', ',') for x in re.findall(r'\d+(?:[.,]\d+)?', s)}
o = open(sys.argv[2], 'w'); n = 0
for p, c in N.items():
    d = D[p]; t = ' '.join(c['desc'].values()) + ' ' + ' '.join(a[2] for a in c['attrs']); new = num(st(t) + ' ' + d['name']['2'].replace(d['mpn'] or '~', ' ')); g = [(float(a), float(b)) for a, b in re.findall(r'(\d+)-(\d+)', t)]
    q = {l: st(d['desc'][l]) for l in '23'}; miss = {}
    for l, s in q.items():
        for a in {d['mpn'], d['upc'].split('-', 1)[-1]} - {''}: s = s.replace(a, ' ')
        s = re.sub(r'\d-\d\d-\d{3}|\d\d-\d{3}\b|\d+-(?:х|мя|ти|ма|м|ю|тью|ми|гранн\w+|грамм)\b|\d+[.,]?\d*\s*%|EN ?\d+|IEC/CEI ?\d+|VDE ?\d+|до 2 Дж|\d+\s*(?:заклеп|раз)\w*|1-GS\d+DT|в \d раз\w*', ' ', s)
        for x in num(s) - new:
            f = float(x.replace(',', '.'))
            if any(abs(f * k - float(y.replace(',', '.'))) < 1e-6 for y in new for k in (1, 10, .1, 100, .01, 1000, .001)) or (f == int(f) and any(a <= f <= b for a, b in g)): continue
            miss.setdefault(x, l)
    if miss:
        n += 1; ctx = [re.search(r'.{0,38}(?<![\d,.])' + re.escape(x).replace(',', '[.,]') + r'(?![\d]).{0,22}', q[l]) for x, l in sorted(miss.items())]
        o.write('%s%s %s | %s\n' % (p, '*' if p in H else '', d['name']['2'][:50], ' || '.join((m[0] if m else '?').strip() for m in ctx)))
print(n, 'cards of', len(N))
