#!/usr/bin/env python3
"""parse_all.py <work dir>: parse every live/<loc>/<article>.html -> facts_live.json {article: {loc: facts}}."""
import os, sys, json, glob
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from parse_live import parse
W = sys.argv[1]; out = {}
for f in sorted(glob.glob(W + '/live/*/*.html')):
    loc = f.split('/')[-2]; a = os.path.basename(f)[:-5]
    out.setdefault(a, {})[loc] = parse(open(f, encoding='utf-8', errors='replace').read(), a)
json.dump(out, open(W + '/facts_live.json', 'w'), ensure_ascii=False, indent=0)
print(len(out), 'articles')
