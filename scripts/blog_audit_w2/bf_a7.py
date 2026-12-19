#!/usr/bin/env python3
"""bf_a7.py ID... - apply aNNN/bf/a7_edits.py (E = [(lang, old, new, reason)]) to aNNN/bf/prod/cur_L.html -> aNNN/bf/new_L.html."""
import os, sys
W = os.path.dirname(os.path.abspath(__file__))
BAD = {0xab, 0xbb, 0x2013, 0x2014, 0x201c, 0x201d, 0x2026}
for aid in sys.argv[1:]:
    ns = {}; exec(open(f'{W}/a{aid}/bf/a7_edits.py').read(), ns)
    for l in '23':
        s = open(f'{W}/a{aid}/bf/prod/cur_{l}.html').read()
        for el, o, n, _ in ns['E']:
            if el != l: continue
            assert s.count(o) == 1, (aid, l, o[:60]); assert not any(ord(c) in BAD for c in n), (aid, n[:60])
            s = s.replace(o, n)
        assert '<ul>\n</ul>' not in s and '<li></li>' not in s
        open(f'{W}/a{aid}/bf/new_{l}.html', 'w').write(s)
    print(aid, len(ns['E']), 'edits')
