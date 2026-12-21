#!/usr/bin/env python3
"""LIST.md for review, from ui_changes.json and other.tsv."""
import json, re, difflib
c = json.load(open('ui_changes.json'))
st = lambda s: re.sub(r'\s+', ' ', re.sub(r'<!--.*?-->|<[^>]+>', ' ', s.replace('&#39;', "'"), flags=re.S)).strip()
esc = lambda s: s.replace('|', '\\|').replace('*', '\\*').replace('<', '&lt;')
def pieces(a, b):
    """for a long text show only the sentences that change"""
    sp = lambda s: [x for x in re.split(r'(?<=[.!?:])\s+', s) if x]
    A, B = sp(a), sp(b); out = []
    for t, i1, i2, j1, j2 in difflib.SequenceMatcher(None, A, B, autojunk=False).get_opcodes():
        if t != 'equal': out.append((' '.join(A[i1:i2]) or '-', ' '.join(B[j1:j2]) or '-'))
    return out
T = [('A', '1. Russian text or wrong meaning on the Ukrainian site'), ('S', '2. Stock wording'), ('O', '3. Database dictionaries, checkout settings, templates'), ('B', '4. Errors and stiff wording'), ('M', '5. Seen by managers only (order editing)')]
out = ['# Ukrainian storefront strings: before and after', '', 'Nothing is applied yet. Edit the "After" column or write the row number and your version.', '']
n = 0; cnt = {}
for s, title in T:
    rows = {}
    if s == 'O':
        for l in open('other.tsv'):
            w, a, b = l.rstrip('\n').split('\t'); rows.setdefault((a, b), []).append(w)
    else:
        for k, r in c.items():
            if r['sec'] != s: continue
            a, b = st(r['old']), st(r['new'])
            for p in (pieces(a, b) if len(a) > 260 else [(a, b)]):
                rows.setdefault(p, []).append(k.split('#')[0])
    out += [f'## {title} ({len(rows)})', '', '| # | Before | After | Where |', '|---|---|---|---|']
    cnt[s] = len(rows)
    for (a, b), w in rows.items():
        n += 1; w = list(dict.fromkeys(w))
        out.append(f'| {n} | {esc(a)} | {esc(b) or "(label removed)"} | {w[0]}{f" +{len(w)-1}" if len(w) > 1 else ""} |')
    out.append('')
open('LIST.md', 'w').write('\n'.join(out)); print(n, cnt)
