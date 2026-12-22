#!/usr/bin/env python3
"""cdx_match.py <bosch_ids.tsv> <cdx dir> <out json>: archive URLs per article (articles end the URL as -<10 chars> or /<10 chars>)."""
import re, glob, json, sys, collections
arts = {l.split('\t')[1].upper(): l.split('\t')[0] for l in open(sys.argv[1]) if l.split('\t')[1]}
idx = collections.defaultdict(list)
for f in glob.glob(sys.argv[2] + '/*.txt'):
    src = f.split('/')[-1][:-4]
    for l in open(f, errors='replace'):
        p = l.split()
        if len(p) < 3 or not p[0].isdigit(): continue
        for m in re.finditer(r'(?<![0-9A-Za-z])([0-9][0-9A-Za-z]{9})(?![0-9A-Za-z])', p[1]):
            a = m.group(1).upper()
            if a in arts: idx[a].append([src, p[0], p[1]])
json.dump(idx, open(sys.argv[3], 'w'), ensure_ascii=False, indent=0)
dead = [l.split('\t')[1].upper() for l in open('dead.tsv')]
print('articles in archive', len(idx), 'of', len(arts), '; dead in archive', sum(a in idx for a in dead), 'of', len(dead))
