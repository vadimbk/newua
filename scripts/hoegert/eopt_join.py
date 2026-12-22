#!/usr/bin/env python3
"""eopt_<n>.json shards -> eopt.json: slug -> {uk, ru}; prints what is there"""
import glob, json, os, re, sys, collections
W = sys.argv[1]; os.chdir(W); O = {}
for f in glob.glob('eopt_[0-9].json'):
    for k, r in json.load(open(f)).items(): O.setdefault(k[3:], {})[k[:2]] = r
    os.remove(f)
json.dump(O, open('eopt.json', 'w'), ensure_ascii=False); v = [r for o in O.values() for r in o.values()]; two = [o for o in O.values() if len(o) == 2]
print(len(v), 'pages', len(O), 'offers; no features', sum(not r['feats'] for r in v), '; no text', sum(not re.sub('<[^>]+>|\\s', '', r['desc']) for r in v), '; uk/ru features differ in number', sum(len(o['uk']['feats']) != len(o['ru']['feats']) for o in two), 'of', len(two), '; pages with multi-value features', sum(any(len(f[1]) > 1 for f in r['feats']) for r in v), '; kit tables', sum(bool(r.get('kit')) for r in v), '; photos', collections.Counter(min(len(r['images']), 6) for r in v))
