#!/usr/bin/env python3
"""ids_plan.py <work dir>: ids/plan.tsv + ids/export.jsonl for gtin_mpn/apply.php: empty mpn from the upc article, EAN of the maker pages (ean.tsv) into isbn.
SKIP: the EAN of the page belongs to another article (FMHT0-20559 shows the EAN of 0-20-556)."""
import json, os, re, sys
W = sys.argv[1]; SKIP = {'877276'}; D = json.load(open(W + '/before_ls_dump.json')); os.makedirs(W + '/ids', exist_ok=True); n = [0, 0]
HAND = {'878192': '1-95-611', '901122': '1-70-326', '7789150': 'SBH20D2K'}   # the article of our name / a typo of the prefix in upc
with open(W + '/ids/plan.tsv', 'w') as f:
    for p, c in D.items():
        a = HAND.get(p) or re.sub(r'^\w+?-', '', c['upc'], count=1).strip()
        if not c['mpn'].strip():
            if p in HAND or re.fullmatch(r'(?i)\d-\d\d-\d{3}[a-z]?|\d-[a-z]+\d+[a-z]*|[a-z]{2,6}\d{0,2}-?\d{4,6}(-[a-z0-9]{1,3})?', a): f.write('%s\tmpn\t%s\tupc\n' % (p, a)); n[0] += 1
            else: print('no article in upc:', p, c['upc'], c['name']['2'][:70])
    for l in open(W + '/ean.tsv'):
        p, u, e = l.rstrip('\n').split('\t')
        if p not in SKIP and not D[p]['isbn'].strip(): f.write('%s\tisbn\t%s\tstanley page\n' % (p, e)); n[1] += 1
print('mpn', n[0], 'EAN', n[1])
