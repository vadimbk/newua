#!/usr/bin/env python3
"""arch_todo2.py <work dir>: for the articles still without facts (facts.json base 'none') the oldest site layout (2011-2017,
/<cc>/<lang>/<slug>-<category>-<article>.html and /commerce/scope_of_delivery-...-<article>.html) -> archive_todo2.tsv
(article, key, timestamp, url); keys UK2_/RU2_ = product page, UKK_/RUK_ = scope of delivery. Newest snapshot of each."""
import json, re, sys
W = sys.argv[1]; m = json.load(open(W + '/cdx_match.json')); F = json.load(open(W + '/facts.json'))
none = {f['article'].upper(): f['article'] for f in F.values() if f['base'] == 'none'}
out = open(W + '/archive_todo2.tsv', 'w'); n = 0
for A, art in none.items():
    best = {}
    for src, ts, url in m.get(A, []):
        lang = 'UK' if '/ua/uk/' in url else 'RU' if re.search(r'/(ru|kz|by)/ru/', url) else None
        if not lang: continue
        if '/commerce/scope_of_delivery' in url: k = lang + 'K'
        elif '/commerce/' in url or '/products/' in url: continue
        else: k = lang + '2'
        if k not in best or ts > best[k][0]: best[k] = (ts, url)
    for k, (ts, url) in best.items(): out.write('%s\t%s_%s\t%s\t%s\n' % (art, k, art, ts, url)); n += 1
print(n, 'snapshots for', len(none), 'articles')
