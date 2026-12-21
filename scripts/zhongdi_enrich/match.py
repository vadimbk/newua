#!/usr/bin/env python3
"""match.py <work dir>: Zhongdi cards (cards_ls_0.json) -> models of china-zhongdi.com (api/store*.json) -> match.tsv
pid, model of the card, model of the site, how (exact / base / fix / none), qty, RU name. match_fix.tsv: pid, site model or "-"."""
import collections, glob, html, json, os, re, sys
W = sys.argv[1]; H = os.path.dirname(os.path.abspath(__file__))
CYR = str.maketrans('\u0410\u0412\u0415\u041a\u041c\u041d\u041e\u0420\u0421\u0422\u0425\u0430\u0435\u043e\u0440\u0441\u0445', 'ABEKMHOPCTXaeopcx')
key = lambda s: re.sub(r'[\s\-_/.]+', '', s.translate(CYR).upper())
S = {}
for f in sorted(glob.glob(W + '/api/store*.json')):
    for x in json.load(open(f)): S.setdefault(key(x['sku'] or x['name']), x['sku'])
fix = {}
if os.path.exists(H + '/match_fix.tsv'): fix = dict(l.rstrip('\n').split('\t')[:2] for l in open(H + '/match_fix.tsv', encoding='utf-8') if l.strip() and l[0] != '#')
C = json.load(open(W + '/cards_ls_0.json')); out = []; st = collections.Counter(); used = set()
RX = re.compile(r'\b(?:(?:ZD|DZ)[\s-]*\d+[A-Z]*(?:-\d+[A-Z]?|-[A-Z]{1,2}\b)?(?:\s*KIT)?|(?:TLW|WDB?)[\s-]*\d+W?|MG[\s-]*\w+(?:-\w+)*(?:\(RD\))?|N[O\u00ba][.\s]*[\w+-]+|(?:HT|TIP|N\d+|B\d|C\d|D\d|G\d)-\d+|SM\d+|SR-?\d+X?)', re.I)
for p, c in C.items():
    n = html.unescape(html.unescape(c['name']['2'])).translate(CYR).replace('\u2116', 'NO.'); ms = [m.group(0) for m in RX.finditer(n)]; s = how = ''
    for m in ms:
        if key(m) in S: s, how = S[key(m)], 'exact'; break
    if not s:
        for m in ms:
            k = key(m)
            for t in (re.sub(r'\d$', '', k) if re.search(r'-\d$', m) else '', re.sub(r'[A-Z]+$', '', k)):
                if t in S and t != k: s, how = S[t], 'base'; break
            if s: break
    if p in fix: s, how = ('', 'none') if fix[p] == '-' else (fix[p].lstrip('~'), 'base' if fix[p][0] == '~' else 'fix')
    st[how or 'none'] += 1; used.add(s); out.append('\t'.join((p, ' '.join(ms), s, how or 'none', c['quantity'], n)))
open(W + '/match.tsv', 'w', encoding='utf-8').write('\n'.join(out) + '\n'); print(dict(st), 'site models used', len(used - {''}), 'of', len(S))
