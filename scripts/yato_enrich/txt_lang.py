#!/usr/bin/env python3
"""txt_lang.py <txt dir>: words of the other language that carry no telling letter: a word in a RU field that lives in UK fields of all texts, and the reverse; prints the place"""
import collections, glob, re, sys
T = {}; F = [r'\b\u0443\b', r'\u0442\u043e\u043c\u0443', r'\u0440\u0435\u043c\u043e\u043d\u0442\u0443', r'\u043c\u043e\u043d\u0442\u0430\u0436\u0443', r'\u043f\u0438\u043b\u0443?']  # Russian words too
for f in glob.glob(sys.argv[1] + '/part_??.out.tsv'):
    for l in open(f, encoding='utf-8'):
        r = l.rstrip('\n').split('\t')
        if len(r) == 7: T[r[0]] = r
w = lambda s: re.findall("[\u0430-\u044f\u0456\u0457\u0454\u0491\u0451']+", s.lower()); ru = collections.Counter(); uk = collections.Counter()
for r in T.values(): ru.update(set(w(' '.join(r[1:4])))); uk.update(set(w(' '.join(r[4:7]))))
for s, r in sorted(T.items()):
    for n, t, a, b in (('ru', ' '.join(r[1:4]), ru, uk), ('uk', ' '.join(r[4:7]), uk, ru)):
        for x in sorted(set(w(t))):
            if b[x] >= 8 * max(1, a[x] - 1) and b[x] >= 4 and not (n == 'ru' and any(re.fullmatch(i, x) for i in F)): m = re.search(r'(?<!\w)' + re.escape(x) + r'(?!\w)', t, re.I); print(s, n, x, '|', t[max(0, m.start() - 40):m.end() + 30])
