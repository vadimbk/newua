#!/usr/bin/env python3
"""lost_text.py <work dir>: numbers of the full old RU text (and name) that stand nowhere on the new card (text, kit, attributes) -> lost.tsv; cut = the old text was cut in the job of the author."""
import html, json, re, sys
W = sys.argv[1]; D = json.load(open(W + '/before_ls_dump.json')); S = json.load(open(W + '/texts/series.json')); import glob
T, A, K = {}, {}, {}
for f in glob.glob(W + '/texts/part*/out.tsv'):
    for l in open(f):
        r = l.rstrip('\n').split('\t'); {'T': T, 'A': A, 'K': K}.get(r[0], {})[r[1]] = ' '.join(r[2:4] if r[0] == 'K' else r[2:])
def old(p):
    d = re.sub(r'<style.*?</style>', ' ', D[p]['desc']['2'], flags=re.S); d = re.sub(r'(?i)</?(li|p|h\d|br|div|tr|ul)[^>]*>', ' ¦ ', d); d = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', d))); return re.sub(r'(\s*¦\s*)+', ' ¦ ', d).strip(' ¦')
num = lambda s: {x.replace('.', ',') for x in re.findall(r'\d+(?:[.,]\d+)?', s)}
out = []
for g, ps in S.items():
    for p in ps:
        if p not in A: continue
        o = old(p); art = D[p]['mpn'] or D[p]['upc'].split('-', 1)[1]; cut = len(o) > (900 if len(ps) < 4 else 600)
        new = num(T.get(g, '') + ' ' + A[p] + ' ' + K.get(p, '')); q = num(o.replace(art, ' ')) - new
        q = {x for x in q if not any(y in new for y in (x + '0', x + ',0', x.rstrip('0').rstrip(','), x.replace(',', '') ))}
        if cut or q: out.append((p, 'cut' if cut else '', len(q), ' '.join(sorted(q)), p in K, o))
open(W + '/lost.tsv', 'w').write(''.join('\t'.join(map(str, x)) + '\n' for x in out))
c = [x for x in out if x[1]]; print('checked', len(A), 'cut', len(c), 'of them with lost numbers', sum(x[2] > 0 for x in c), '; not cut, lost numbers', sum(1 for x in out if not x[1]))
for x in c: print(x[0], len(x[5]), 'kit' if x[4] else '-', D[x[0]]['name']['2'][:55], '|', x[3][:90])
