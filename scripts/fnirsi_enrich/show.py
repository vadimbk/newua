#!/usr/bin/env python3
"""show.py <work dir> [old|new|all] [lang 2|3]: one block per answer group for reading: card name, RU text (tags stripped to lines), notes."""
import json, re, sys, html, collections
W = sys.argv[1]; K = sys.argv[2] if len(sys.argv) > 2 else 'all'; L = sys.argv[3] if len(sys.argv) > 3 else '2'
C = json.load(open(W + '/content.json')); B = json.load(open(W + '/bundles.json')); D = json.load(open(W + '/dump_ls_first.json'))
by = collections.OrderedDict()
for p, c in C.items(): by.setdefault(c['gid'], []).append(p)
for g, ps in by.items():
    old = B[ps[0]]['model'] == 'OLD'
    if (K == 'old' and not old) or (K == 'new' and old): continue
    t = C[ps[0]]['desc'][L]
    t = re.sub(r'<h2>(.*?)</h2>', r'\n## \1\n', t); t = re.sub(r'<li>', '\n- ', t); t = re.sub(r'</p>', '\n', t); t = re.sub(r'<[^>]+>', '', t)
    print('=== %s %s %s' % (g, ps, html.unescape(D[ps[0]]['name']['2'])))
    print(re.sub(r'\n+', '\n', t).strip())
