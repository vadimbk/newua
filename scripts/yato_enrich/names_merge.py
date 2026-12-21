#!/usr/bin/env python3
"""names_merge.py <attr_dict.tsv> <names.out.tsv> ..: adds the translated maker names to param_map.tsv (names already there stay), applies name_fix.tsv, gives one UK name
to every RU name (the pair of the shop with the most cards wins) and prints what was changed and what stays doubtful."""
import collections, os, re, sys
H = os.path.dirname(os.path.abspath(__file__)); rd = lambda f: [l.rstrip('\n').split('\t') for l in open(f, encoding='utf-8') if l.strip() and l[0] != '#']
key = lambda s: re.sub(r'[\s.,-]+', '', s.lower()).replace('c', 'с')
TYPO = re.compile('^[а-я]|Масимал|аккумулятор(у|а)?$|вісі|об.єктиву|Обсяг (туби|масляного)')  # pairs of the shop with a mistake in the UK name or a small first letter
EX = {}
for a in rd(sys.argv[1]):
    if a[1] == '8' and not (TYPO.search(a[4]) and a[4][0].islower()) and not TYPO.search(a[5]): EX.setdefault(key(a[4]), []).append((int(a[2]), a[4], a[5]))
M = rd(H + '/param_map.tsv'); have = {a[0] for a in M}; X = rd(H + '/name_fix.tsv'); fx = {a[0] for a in X}; M = [a for a in M if a[0] not in fx]
for f in sys.argv[2:]:
    for a in rd(f):
        if len(a) == 4 and a[0] not in have and a[0] not in fx: M.append(a)
    have |= {a[0] for a in rd(f)}
M += X; n = 0; P = collections.defaultdict(collections.Counter)
for a in M: P[a[2]][a[3]] += 1
for a in M:
    if a[2] == '-': continue
    e = max(EX.get(key(a[2]), [(0, '', '')])); w = (e[1], e[2]) if e[0] else (a[2], P[a[2]].most_common(1)[0][0])
    if not e[0]: w = (w[0], re.sub(r'(р)іжуч(і|е|ого|их|а|ий|ої)\b', r'\1ізальн\2', w[1]).replace('Ріжуч', 'Різальн'))
    if (a[2], a[3]) != w: n += 1; print('  %s | %s -> %s | %s' % (a[2], a[3], *w)) if n <= 60 else None; a[2], a[3] = w
s = set(); L = [a for a in M if not (tuple(a[:2]) in s or s.add(tuple(a[:2])))]
head = [l for l in open(H + '/param_map.tsv', encoding='utf-8') if l[0] == '#']
open(H + '/param_map.tsv', 'w', encoding='utf-8').write(''.join(head) + '\n'.join('\t'.join(a) for a in L) + '\n'); print(len({a[0] for a in L}), 'maker names,', len({(a[2], a[3]) for a in L}), 'attributes,', n, 'renamed to the pair of the shop')
