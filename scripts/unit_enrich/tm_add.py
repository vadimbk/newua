#!/usr/bin/env python3
"""tm_add.py <dir> <batch dir>: check the AI Studio answers (tr_raw_NN.txt) of a batch and add them to tm.tsv."""
import json, os, re, sys, glob
D, B = sys.argv[1:3]; I = json.load(open(f'{B}/tr_ids.json')); T = f'{D}/tm.tsv'; bad = []; ok = 0
have = {tuple(l.split('\t')[:2]) for l in open(T)} if os.path.exists(T) else set()
def norm(s):
    for a, b in {'\u00ab': '"', '\u00bb': '"', '\u201c': '"', '\u201d': '"', '\u201e': '"', '\u2019': "'", '\u2018': "'", '\u2013': '-', '\u2014': '-', '\u2026': '...', '\xa0': ' '}.items(): s = s.replace(a, b)
    return re.sub(r'\s+', ' ', s).strip()
def n(s): return sorted(set(x.lstrip('0') or '0' for x in re.findall(r'\d+', re.sub(r'(?<=\d)[ ,](?=\d{3}(?!\d))', '', s))))
with open(T, 'a') as o:
    for f in sorted(glob.glob(f'{B}/tr_raw_*.txt')):
        want = [l.split('\t')[0] for l in open(f.replace('raw', 'in')) if re.match(r'^[pvif]\d{4}\t', l)]; got = {}
        for l in open(f):
            c = l.rstrip('\n').split('\t')
            if len(c) == 3 and c[0] in I: got[c[0]] = (norm(c[1]), norm(c[2]))
        for w in want:
            k, en = I[w]
            if w not in got: bad.append((w, 'missing', en)); continue
            r, u = got[w]; e = ''
            if re.search('[іїєґІЇЄҐ]', r): e = 'uk letters in ru'
            if re.search('[ыэъёЫЭЪЁ]', u): e = 'ru letters in uk'
            a, b = set(n(r)), set(n(u)); x = set(n(en))
            if a != b or not a <= x | {'2', '3'} and '\u00b0F' not in en or (x - a and '\u00b0F' not in en and 'inch' not in en): e = e or f'numbers {sorted(x ^ a)} {sorted(a ^ b)}'
            if e: bad.append((w, e, en + ' => ' + r + ' | ' + u))
            if e and 'letters' in e: continue
            if (k, en) not in have: have.add((k, en)); o.write(f'{k}\t{en}\t{r}\t{u}\n'); ok += 1
print('added', ok, 'to check', len(bad)); [print(*b, sep=' | ') for b in bad]
