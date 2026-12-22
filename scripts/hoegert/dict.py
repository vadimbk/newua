#!/usr/bin/env python3
"""dict.py <work dir>: AI Studio answers of dict/d*.txt (*.out.txt) + dict/dict_keys.json + dict/fix.tsv (hand fixes) -> dict/dict.json
{names: {Polish name: [RU, UK] | "SKIP" | "USE" | "KIT"}, values: {"name<TAB>value": [RU, UK]}}.
Prints what is missing and the defects found by script: Latin letters inside Cyrillic words, Ukrainian letters in RU, ы э ъ ё in UK.
fix.tsv: A|B <TAB> number <TAB> RU <TAB> UK (or A <TAB> number <TAB> SKIP|USE|KIT) - wins over the answers."""
import glob, json, re, sys
W = sys.argv[1] + '/dict'; K = json.load(open(W + '/dict_keys.json')); got = {'A': {}, 'B': {}}
for f in sorted(glob.glob(W + '/d*.txt.out.txt')) + ([W + '/fix.tsv'] if glob.glob(W + '/fix.tsv') else []):
    for l in open(f, encoding='utf-8'):
        x = l.rstrip('\n').split('\t')
        if len(x) >= 3 and x[0] in ('A', 'B') and x[1].isdigit(): got[x[0]][x[1]] = [s.strip() for s in x[2:4]]
bad = []
def check(k, n, v):
    if len(v) == 1 and k == 'A' and v[0] in ('SKIP', 'USE', 'KIT'): return v[0]
    if len(v) < 2 or not v[0] or not v[1]: bad.append((k, n, 'not two fields', v)); return None
    for s in v:
        if re.search(r'[A-Za-z][\u0400-\u04ff]|[\u0400-\u04ff][A-Za-z]', s): bad.append((k, n, 'Latin letter in a Cyrillic word', s))
    if re.search(r'[іїєґІЇЄҐ]', v[0]): bad.append((k, n, 'Ukrainian letters in RU', v[0]))
    if re.search(r'[ыэъёЫЭЪЁ]', v[1]): bad.append((k, n, 'Russian letters in UK', v[1]))
    return v[:2]
names = {}; values = {}; miss = {'A': [], 'B': []}
for n, pl in K['A'].items():
    v = got['A'].get(n)
    if v is None: miss['A'].append(n); continue
    r = check('A', n, v)
    if r: names[pl] = r
for n, (name, pl) in K['B'].items():
    v = got['B'].get(n)
    if v is None: miss['B'].append(n); continue
    r = check('B', n, v)
    if r: values[name + '\t' + pl] = r
json.dump({'names': names, 'values': values}, open(W + '/dict.json', 'w'), ensure_ascii=False, indent=0)
print('names %d of %d, values %d of %d; missing A %d B %d; defects %d' % (len(names), len(K['A']), len(values), len(K['B']), len(miss['A']), len(miss['B']), len(bad)))
for b in bad: print(*b, sep='\t')
if miss['A'] or miss['B']: print('missing', miss['A'][:20], miss['B'][:20])
