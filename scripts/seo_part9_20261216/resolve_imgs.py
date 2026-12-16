#!/usr/bin/env python3
"""For each missing image path try: strip query, strip /image/ prefix, collapse duplicated path, add extension,
same basename anywhere in ls/prod image trees, biggest OpenCart cache thumbnail. Prints TSV: path, status, source."""
import os, re, sys
LS = '/var/www/ls.radio-shop.com.ua/html/image/'
PR = '/var/www/radio-shop.com.ua/html/image/'
EXTS = ['.jpg', '.jpeg', '.png', '.webp', '.JPG', '.PNG', '.gif']
idx = {}
for root in (LS, PR):
    for d, _, fs in os.walk(root):
        if '/cache/' in d + '/' and not d.startswith(root + 'cache'):
            pass
        for f in fs:
            idx.setdefault(f.lower(), []).append(os.path.join(d, f))
def cands(p):
    p = p.split('?')[0]
    out = [p]
    if p.startswith('/image/'): out.append(p[7:])
    if p.startswith('/'): out.append(p.lstrip('/'))
    for q in list(out):
        m = re.match(r'^(.+?)/\1/(.+)$', q)
        if m: out.append(m.group(1) + '/' + m.group(2))
    for q in list(out):
        if not os.path.splitext(q)[1]: out += [q + e for e in EXTS]
    return out
res = []
for line in open(sys.argv[1], encoding='utf-8'):
    p = line.strip()
    if not p: continue
    found = None
    for q in cands(p):
        for root, tag in ((LS, 'ls'), (PR, 'prod')):
            if os.path.isfile(root + q): found = ('path-fix:' + tag, root + q); break
        if found: break
    if not found:
        base = os.path.basename(p.split('?')[0]).lower()
        stem = os.path.splitext(base)[0]
        hits = [h for h in idx.get(base, []) if '/cache/' not in h]
        if not hits and not os.path.splitext(base)[1]:
            hits = [h for e in EXTS for h in idx.get((base + e).lower(), []) if '/cache/' not in h]
        if hits: found = ('same-name', hits[0])
        else:
            thumbs = []
            for k, v in idx.items():
                if k.startswith(stem + '-') and re.match(re.escape(stem) + r'-\d+x\d+\.\w+$', k):
                    thumbs += v
            if thumbs:
                best = max(thumbs, key=lambda h: int(re.search(r'-(\d+)x\d+\.\w+$', h).group(1)))
                found = ('cache-thumb', best)
    res.append((p, found[0] if found else 'NOT-FOUND', found[1] if found else ''))
for r in res: print('\t'.join(r))
