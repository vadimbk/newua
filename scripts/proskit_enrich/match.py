#!/usr/bin/env python3
"""match.py <work dir>: Pro'sKit cards (cards.tsv: product_id, sku, upc, mpn, quantity, RU name) -> models of proskit.com (slugs.txt) -> match.tsv
Order: a model of the site written in the card name (longest first), then overrides of match_fix.tsv (pid, slug or "-")."""
import collections, os, re, sys, urllib.parse
W = sys.argv[1]; H = os.path.dirname(os.path.abspath(__file__))
CYR = str.maketrans('\u0410\u0412\u0415\u041a\u041c\u041d\u041e\u0420\u0421\u0422\u0425\u0430\u0435\u043e\u0440\u0441\u0445', 'ABEKMHOPCTXaeopcx')
key = lambda s: re.sub(r'[\s\-_/]+', '', s.translate(CYR).upper())
slugs = [urllib.parse.unquote(x.strip()) for x in open(W + '/slugs.txt') if x.strip()]; ix = {}
for s in slugs: ix.setdefault(key(s), s)
fix = {}
if os.path.exists(H + '/match_fix.tsv'): fix = dict(l.rstrip('\n').split('\t')[:2] for l in open(H + '/match_fix.tsv') if l.strip() and l[0] != '#')
out = []; st = collections.Counter()
for l in open(W + '/cards.tsv', encoding='utf-8'):
    pid, sku, upc, mpn, qty, name = l.rstrip('\n').split('\t'); n = name.replace('&#039;', "'").replace('&amp;', '&').translate(CYR)
    toks = re.findall(r"[A-Za-z0-9][A-Za-z0-9.\-/_]*", n); cand = []
    for i in range(len(toks)):
        for j in (3, 2, 1):
            k = key(''.join(toks[i:i + j]))
            if len(k) >= 4 and re.search(r'\d', k) and k in ix: cand.append((len(k), ix[k])); break
    cand.sort(reverse=True); how = 'name' if cand else 'none'; s = cand[0][1] if cand else ''
    if pid in fix: s = '' if fix[pid] == '-' else fix[pid]; how = 'fix'
    st[how] += 1; out.append('\t'.join((pid, s, how, ' '.join(sorted({c[1] for c in cand})), qty, name)))
open(W + '/match.tsv', 'w', encoding='utf-8').write('\n'.join(out) + '\n'); print(dict(st))
