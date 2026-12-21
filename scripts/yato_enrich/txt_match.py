#!/usr/bin/env python3
"""txt_match.py <txt dir>: does the text belong to its block? S numbers outside the part, texts without a word of the card name"""
import glob, html, json, re, sys
D = sys.argv[1]; low = []
for f in sorted(glob.glob(D + '/part_??.out.tsv')):
    B = {b.split('\n', 1)[0].strip(): b for b in re.split(r'^### ', open(f[:-8] + '.txt', encoding='utf-8').read(), flags=re.M)[1:]}; seen = set(); fo = 0
    for l in open(f, encoding='utf-8'):
        r = l.rstrip('\n').split('\t')
        if r[0] not in B: fo += 1; continue
        seen.add(r[0]); st = lambda s: {w[:5] for w in re.findall('[\u0430-\u044f]{4,}', s.lower().replace('\u0451', '\u0435'))}
        src = html.unescape(''.join(x for x in B[r[0]].split('\n') if x.startswith(('NAMES', 'OLD')))); a, b = st(re.sub('^(OLD|NAMES):', '', src)), st(' '.join(r[1:4])); k = len(a & b) / max(1, min(len(a), 12)); low.append((k, r[0], re.search(r'NAMES: (.{0,90})', B[r[0]]).group(1), r[1][:110]))
    print(f[-11:-8], len(seen), 'of', len(B), 'foreign' if fo else '', fo or '')
low.sort(); print(len(low)); [print('%.2f %s | %s | %s' % x) for x in low[:30]]
