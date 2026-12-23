#!/usr/bin/env python3
"""mpn.py <work dir>: maker model (from the RU name, only when the UK name holds it too) and EAN of dealer facts (valid check digit, one card only)
-> gtin/plan.tsv + gtin/export.jsonl for scripts/gtin_mpn/apply.php. Filled fields are never touched."""
import collections, json, os, re, sys
W = sys.argv[1].rstrip('/') + '/'; D = json.load(open(W + 'dump_ls_0.json')); os.makedirs(W + 'gtin', exist_ok=True); F = {}
for x in 'AB': F.update(json.load(open(W + 'dealers/facts_%s.json' % x)))
RX = [r'\b(?:BK|BA|B|ba)[- ]?\d[\dA-Za-z]*(?:-[A-Z]\b(?!/))?\+*(?:\s?A\+\+)?', r'\b(?:A8 7 Sa U\.R\.ESD|A8 7 Sa U\.R\.|A8 SS sa U\.R\.ESD|A8 SS sa U\.R\.|A3 7 SA|A3 SS-Sa|V9 7-Sa SR|V9 SSsa-SR|V9 2A-SaSR|BK-SSsa|BK-i164|i7-7\d MZ|34-SA-15|RMA-225-Lo|R-625 Lo)', r'\b900M-T-\w+|\bK-\d\b|\bG600\b|\bA830L\b|\b601D\+|\b909A\+|\b937C\b']
ok = lambda e: re.fullmatch(r'\d{13}', e) and (sum(int(c) * (3 if i % 2 else 1) for i, c in enumerate(e)) % 10 == 0); sq = lambda s: re.sub(r'[\s.]', '', s.lower()); R = {}; E = collections.defaultdict(list); no = []
for p, c in D.items():
    if c['status'] != '1': continue
    n, u = c['name']['2'], c['name']['3']; part = re.search(r'к станции|для паяльной станции|для фена|для паяльника Baku|Держатель фена|к паяльн', n); m = None
    for r in ([] if part else [RX[1], RX[0], RX[2]]):
        m = m or re.search(r, n)
    if m and sq(m.group(0)) in sq(u): R[p] = m.group(0).strip()
    else: no.append((p, n[:60]))
    e = str(F.get(p, {}).get('ean') or next((s.get('ean') for s in F.get(p, {}).get('sources', []) if s.get('ean')), ''))
    if ok(e): E[e].append(p)
K = collections.Counter(re.sub(r'[\W_]', '', v.lower()) for v in R.values())   # one model on several cards (tip sizes, volumes): no mpn, it must name one product
out = [(p, 'mpn', v, 'model in the name') for p, v in R.items() if not D[p]['mpn'] and K[re.sub(r'[\W_]', '', v.lower())] == 1] + [(ps[0], 'isbn', e, 'dealer page') for e, ps in E.items() if len(ps) == 1 and not D[ps[0]]['isbn']]
open(W + 'gtin/plan.tsv', 'w').write(''.join('\t'.join(x) + '\n' for x in out))
print(collections.Counter(x[1] for x in out), 'shared EAN', {e: ps for e, ps in E.items() if len(ps) > 1}); print('no model', no); print(' '.join('%s=%s' % (p, v) for p, v in R.items()))
