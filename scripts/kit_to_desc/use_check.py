#!/usr/bin/env python3
"""use_check.py <use dir> <part>...: written purpose phrases against the source values: ids, numbers, alphabets, lost words, form."""
import re, sys
W = sys.argv[1]
for n in sys.argv[2:]:
    I = [l.rstrip('\n').split('\t') for l in open('%s/in_%s.tsv' % (W, n))]; O = [l.rstrip('\n').split('\t') for l in open('%s/out_%s.tsv' % (W, n))]
    assert [x[0] for x in I] == [x[0] for x in O] and all(len(x) == 3 for x in O), 'ids or columns differ in part %s' % n
    c = 0
    for i, o in zip(I, O):
        if o[1] == '-' or o[2] == '-': print(i[0], 'SKIP', i[1], '|', i[3][:70]); continue
        e = []
        for v, p, bad, l in ((i[1], o[1], 'іїєґ', 'RU'), (i[2], o[2], 'ыэъё', 'UK')):
            if not p.startswith('для '): e.append(l + ' start')
            if re.search('[%s]' % bad, p, re.I): e.append(l + ' alphabet')
            if re.search('[\u2013\u2014\u00ab\u00bb\u2019\u201c\u201d]|[.]$|;', p): e.append(l + ' punctuation')
            if sorted(re.findall(r'\d+', v)) != sorted(re.findall(r'\d+', p)): e.append(l + ' numbers')
            st = lambda t: {w[:3] for w in re.findall(r"[а-яёіїєґa-z']{5,}", t.lower())}
            m = {w for w in st(v) - {x[:3] for x in re.findall(r"[а-яёіїєґa-z']{3,}", p.lower())} if w not in ('роб', 'раб')}
            if m: e.append(l + ' lost ' + ' '.join(sorted(m)))
        if e: c += 1; print(i[0], '; '.join(e), '\n    ', i[1][:200], '->', o[1][:220], '\n    ', i[2][:200], '->', o[2][:220])
    print('part', n, len(O), 'flagged', c)
