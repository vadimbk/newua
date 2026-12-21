#!/usr/bin/env python3
"""cat_jobs.py <work dir> <parts> [--prefix=cat] [--codes=<file>] <catalogue.pdf> [..]: the codes of toya/miss.tsv -> the newest catalogue page that shows them (order of the arguments), page pictures job/pages/*.jpg
and job/cat_NN.tsv (page picture, codes, our names) for the readers. The register pages (many codes, no table) are skipped, and so are
mentions as an accessory ("for / dla YT-...")."""
import collections, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
OP = dict(a[2:].split('=', 1) for a in sys.argv if a.startswith('--')); sys.argv = [a for a in sys.argv if not a.startswith('--')]; PF = OP.get('prefix', 'cat'); W, N = sys.argv[1], int(sys.argv[2]); J = W + '/job'; os.makedirs(J + '/pages', exist_ok=True)
def code(p):
    n = re.sub(r'^\s*\w?V-\s*', '', p['upc']).strip(); m = re.search(r'Y[TG]\s?-\s?(\d[\dA-Z-]*)', p['upc']); return n if re.fullmatch(r'\d{4,6}', n) else re.sub(r'\s', '', m.group(0)) if m else n
own = {code(p): p for p in json.load(open(W + '/before_ls_dump.json')).values()}; M = [l.split('\t')[0].strip() for l in open(OP.get('codes', W + '/toya/miss.tsv'))]; at = {}; ACC = re.compile(r'(for|dla|do|f.r|pour|per|para|pentru)\b[^\n]{0,60}$|[,/]\s*$', re.I); P = collections.defaultdict(list)
for f in sys.argv[3:]:
    t = f[:-4] + '.txt'
    if not os.path.exists(t): t = os.path.join(os.path.dirname(f), 'yato.txt' if 'yato' in f else 'toya.txt')
    for i, pg in enumerate(open(t, encoding='utf-8', errors='replace').read().split('\f')):
        k = {re.sub(r'\s', '', x) for x in re.findall(r'Y[TG]\s?-\s?\d[\dA-Z]*', pg)} | set(re.findall(r'(?<![\d.,-])\d{5}(?![\d.,])', pg))
        if len(k) > 130: continue  # register of codes
        for c in M:
            if c in k and c not in at and re.search(r'\bPL\b|\bGB\b|\bEN\b', pg):
                for m in re.finditer(r'(?<![\dA-Z-])' + re.escape(c) + r'(?![\dA-Z])', pg):
                    if not ACC.search(pg[max(0, pg.rfind('\n', 0, m.start()) + 1, m.start() - 70):m.start()]): at[c] = (f, i + 1); break
for c, a in at.items(): P[a].append(c)
def shot(a):
    o = '%s/pages/%s_%03d' % (J, os.path.basename(a[0])[:-4], a[1])
    if not os.path.exists(o + '.jpg'): subprocess.run(['pdftoppm', '-f', str(a[1]), '-l', str(a[1]), '-r', '115', '-jpeg', '-singlefile', a[0], o], check=True)
    return a, o + '.jpg'
with ThreadPoolExecutor(6) as ex: S = dict(ex.map(shot, P))
L = sorted(P); k = -(-len(L) // N)
for i in range(N):
    with open('%s/%s_%02d.tsv' % (J, PF, i + 1), 'w') as f:
        for a in L[i * k:(i + 1) * k]: f.write('%s\t%s\n' % (os.path.abspath(S[a]), ' ; '.join('%s = %s' % (c, own[c]['name']['3'].replace('&quot;', '"')) for c in P[a] if c in own)))
print(len(M), 'missing codes,', len(at), 'on', len(L), 'pages;', collections.Counter(os.path.basename(a[0]) for a in L), '; in stock', sum(int(own[c]['quantity']) > 0 for c in at if c in own))
