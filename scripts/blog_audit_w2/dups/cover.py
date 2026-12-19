#!/usr/bin/env python3
"""cover.py NEW_PREFIX SRC_PREFIX... - sentences (>25 chars) of the source articles missing in the merged text.
Example: cover.py a128/new a128/prod/cur a127/prod/cur"""
import re, html, sys
def norm(t):
    t = html.unescape(re.sub(r'<[^>]+>', ' ', t)).replace(chr(0x2013), '-').replace(chr(0x2014), '-').replace(chr(0xa0), ' ')
    return re.sub(r'\s+', ' ', t)
def sents(t):
    return [s.strip() for s in re.split(r'(?<=[.!?:])\s+', norm(t)) if len(s.strip()) > 25]
new_p, srcs = sys.argv[1], sys.argv[2:]
for l in '23':
    new = norm(open(f'{new_p}_{l}.html').read())
    miss = [s for p in srcs for s in sents(open(f'{p}_{l}.html').read()) if s not in new]
    print(l, 'missing sentences:', len(miss))
    for m in miss: print('   ', m[:160])
