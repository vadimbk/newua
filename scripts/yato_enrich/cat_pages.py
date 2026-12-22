#!/usr/bin/env python3
"""cat_pages.py <work dir>: maker texts read by hand from the catalogues (<work dir>/cat_pages.tsv: code TAB title TAB text, any language of the
catalogue; one row per code, the same text may stand on many codes of one line) -> entries of <work dir>/w/toya.json, so text_jobs.py gives
them to the writers as MAKER. A code that has a page with a text keeps it; one with rows only gets the text."""
import json, os, sys
W = sys.argv[1]; F = W + '/w/toya.json'; T = json.load(open(F)) if os.path.exists(F) else {}; n = 0
for l in open(W + '/cat_pages.tsv', encoding='utf-8'):
    if not l.strip() or l[0] == '#': continue
    c, ti, tx = l.rstrip('\n').split('\t')
    if c in T and T[c]['text']: continue
    if c in T: T[c]['text'] = [tx]; n += 1; continue   # catalogue rows without a text: the text joins them
    T[c] = dict(url='catalogue', lang='cat', title=ti, crumbs=['catalogue', 'catalogue', ti], rows=[], text=[tx], img=[]); n += 1
json.dump(T, open(F, 'w'), ensure_ascii=False, indent=0); print(n, 'catalogue texts added,', len(T), 'pages')
