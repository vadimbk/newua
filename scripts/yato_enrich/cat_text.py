#!/usr/bin/env python3
"""cat_text.py <cat dir> <miss.tsv> [miss.tsv ..]: text of every catalogue (pdftotext -layout) next to it, then how many codes missing on toya24.pl each one holds."""
import glob, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
C = sys.argv[1]; M = {l.split('\t')[0] for f in sys.argv[2:] if os.path.exists(f) for l in open(f)}
def one(p):
    t = p[:-4] + '.txt'
    if not os.path.exists(t):
        try: r = subprocess.run(['pdftotext', '-layout', p, t], capture_output=True, text=True, timeout=300)
        except subprocess.TimeoutExpired: return p, 'timeout', set(), 0
        if not os.path.exists(t): return p, 'broken: ' + r.stderr.strip().split('\n')[-1][:80], set(), 0
    s = open(t, encoding='utf-8', errors='replace').read(); k = set(re.findall(r'Y[TG]\s?-\s?\d[\dA-Z]*', s)); k = {re.sub(r'\s', '', x) for x in k} | set(re.findall(r'(?<![\d.,-])\d{5}(?![\d.,])', s))
    return p, '%d pages' % s.count('\f'), k, len(s)
with ThreadPoolExecutor(6) as ex: R = list(ex.map(one, sorted(glob.glob(C + '/*.pdf')) + sorted(glob.glob(os.path.dirname(os.path.abspath(__file__)) + '/../blog_audit_w2/toya_cat/*.pdf'))))
A = set()
for p, i, k, n in R: A |= k & M; print('%-36s %-12s %8d chars, codes %5d, missing found %d' % (os.path.basename(p), i, n, len(k), len(k & M)))
print('missing codes', len(M), 'found in the catalogues', len(A))
