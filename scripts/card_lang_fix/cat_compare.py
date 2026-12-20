#!/usr/bin/env python3
"""Differences of two cat_crawl.py snapshots; link-only changes of the two cordless categories are counted, everything else is printed."""
import json, sys, collections
A, B = (json.load(open(f)) for f in sys.argv[1:3]); c = collections.Counter(); NEW = {'/uk/akumulyatornyj-instrument/nozhivky', '/uk/akumulyatornyj-instrument/zaryadni-prystroyi'}; same = 0
import re
city = lambda v: [re.sub(r'(в (?:Києві|Киеве)),.*?( [іи] по (?:Україні|Украине))', r'\1\2', t) for t in v]  # random cities in titles
for p in A:
    a, b = A[p], B[p]; a['title'], b['title'] = city(a['title']), city(b['title']); d = [k for k in a if a[k] != b[k]]
    if not d: same += 1; continue
    if d == ['catlinks'] and {x.split('?')[0] for x in set(a['catlinks']) ^ set(b['catlinks'])} <= NEW: c['only the two menu links changed'] += 1; continue
    print(p)
    for k in d:
        if k in ('catlinks', 'products'): print('   ', k, '-', sorted(set(a[k]) - set(b[k]))[:5], '+', sorted(set(b[k]) - set(a[k]))[:5], len(a[k]), '->', len(b[k]))
        else: print('   ', k, a[k], '->', b[k])
print('identical', same, dict(c), 'of', len(A))
