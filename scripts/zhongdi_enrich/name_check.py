#!/usr/bin/env python3
"""name_check.py <work dir>: numbers with a unit in the card name (W, V, mm, x, g, m) that the new attributes do not hold, or old values lost from the card"""
import json, re, sys
W = sys.argv[1]; C = json.load(open(W + '/content.json')); F = json.load(open(W + '/facts.json')); n = 0
CYR = str.maketrans('ХхВ', 'XxB')
for p, c in C.items():
    nm = F[p]['name']; al = ' ; '.join(a[2] for a in c['attrs']); have = {float(x.replace(',', '.')) for x in re.findall(r'\d+(?:[.,]\d+)?', al)}; miss = []
    for v, u in re.findall(r'(?<![\w.,-])[xхXХØ]?(\d+(?:[.,]\d+)?)\s?(W|Вт|V|В|мм|mm|MM|[xXхХ](?!\d)|г|гр|м|LED)(?![\w])', nm):
        if float(v.replace(',', '.')) not in have: miss.append(v + u)
    if miss:
        n += 1; k = [a[0] + '=' + a[2][:60] for a in c['attrs'] if re.search('Мощн|Напр|Диам|Длин|Кратн|Разм|Габар|Вес|Комплек', a[0])]
        print(p, nm[:85], '| MISS', miss, '|', '; '.join(k)[:230])
print(n, 'of', len(C))
