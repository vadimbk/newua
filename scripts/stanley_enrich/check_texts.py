#!/usr/bin/env python3
"""check_texts.py <part dir>: form check of out.tsv against in.txt (every block and card once, fields, letters, lengths, article numbers, lost numbers of our names)."""
import re, sys, collections as C, os
d = sys.argv[1]; I = open(d + '/in.txt').read(); O = [l.rstrip('\n').split('\t') for l in open(d + '/out.tsv') if l.strip()]; bad = []
G = re.findall(r'(?m)^### (G\d+)', I); N = dict(re.findall(r'(?m)^- (\d+) = (.*)$', I))
sz = {g: len(re.findall(r'(?m)^- \d+ = ', b)) for g, b in re.findall(r'(?ms)^### (G\d+)(.*?)(?=^### |\Z)', I)}
t = C.Counter(r[1] for r in O if r[0] == 'T'); a = C.Counter(r[1] for r in O if r[0] == 'A')
bad += ['no T ' + g for g in G if t[g] != 1] + ['no/double A ' + p for p in N if a[p] != 1] + ['unknown ' + x for x in t if x not in G] + ['unknown ' + x for x in a if x not in N]
WORDS = r'(?i)наявн\w*|гарант\w*|являється|повин\w*|на протязі|при роботі|идеальн\w*|ідеальн\w*|незаменим\w*|незамінн\w*'
for r in O:
    k = ' '.join(r[:2])
    if re.search('[<>&\u00ab\u00bb\u201c\u201d\u201e\u2013\u2014\u2026]', '\t'.join(r)): bad.append(k + ': banned character')
    if r[0] == 'T':
        if len(r) != 10: bad.append(k + ': %d fields' % len(r)); continue
        ru, uk = ' '.join(r[2:6]), ' '.join(r[6:])
        if re.search('[іїєґІЇЄҐ]', ru): bad.append(k + ': Ukrainian letters in RU')
        if re.search('[ыэъёЫЭЪЁ]', uk): bad.append(k + ': Russian letters in UK')
        if 'ё' in ru: bad.append(k + ': yo letter')
        for f, n in ((r[4], 'RF'), (r[8], 'UF')):
            if not 3 <= len(f.split(' | ')) <= 7: bad.append(k + ': %s items' % n)
        if len(r[4].split(' | ')) != len(r[8].split(' | ')): bad.append(k + ': RF/UF differ')
        if not 150 <= len(r[2] + r[3]) <= 800: bad.append(k + ': length %d' % len(r[2] + r[3]))
        if re.search(r'\b\d-\d\d-\d{3}\b|\b(?:STA|STHT|FMHT|XTHT|FMST|STST)\d', ' '.join(r)): bad.append(k + ': article in the text')
        m = re.search(WORDS, ' '.join(r))
        if m: bad.append(k + ': banned word ' + m[0])
        if sz.get(r[1], 1) > 1 and re.search(r'\d+\s*(мм|см|шт)\b', ' '.join(r[2:])): bad.append(k + ': a size in a family text')
    elif r[0] == 'A':
        q = [x.split('=', 1) for x in r[2:] if x]
        if any(len(x) != 2 or not x[1].strip() for x in q): bad.append(k + ': bad pair'); continue
        if len(q) < 2: bad.append(k + ': under 2 attributes')
        if len({x[0] for x in q}) < len(q): bad.append(k + ': a name twice')
        if any(len(x[0]) > 50 for x in q): bad.append(k + ': long name')
        if re.search('[іїєґІЇЄҐ]', '\t'.join(r)): bad.append(k + ': Ukrainian letters')
        nums = lambda s: set(re.findall(r'\d+(?:[.,]\d+)?', s.replace('.', ',')))
        nm = re.sub(r'\b\d-\d\d-\d{3}\b|\b[A-Za-z0-9]*[A-Z]{2,}\d[\w-]*|\b1/4\b', ' ', N.get(r[1], '')); have = nums(' '.join(r[2:]))
        lost = {x for x in nums(nm) - have if x + '0' not in have and len(x) > 1}
        if lost: bad.append(k + ': number of our name not in the attributes: ' + ', '.join(sorted(lost)) + ' (' + N.get(r[1], '')[:60] + ')')
    elif r[0] == 'K':
        if len(r) != 4 or len(r[2].split(' | ')) != len(r[3].split(' | ')): bad.append(k + ': kit lists differ')
    else: bad.append('unknown line ' + k)
print(len(G), 'blocks', len(N), 'cards; problems', len(bad)); print('\n'.join(bad[:80]))
