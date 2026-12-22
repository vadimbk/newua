#!/usr/bin/env python3
"""keep_old.py <work dir>: rows of our old spec lists whose figures are not on the new card (lost_old.tsv) -> keep_old.json pid -> [[RU, UK, ru, uk]].
A row is kept when the new card has no attribute of the same fact (CONCEPTS: then the Bosch value wins) and the old UK list has the row at the
same place with the same figures. Names are cleaned (Max/Макс, Ø -> диаметр)."""
import json, re, sys, collections
W = sys.argv[1]; C = json.load(open(W + '/content.json')); O = json.load(open(W + '/old.json'))
CONCEPTS = [('мощност', 'потужн'), ('вес', 'вага'), ('удар', 'удар'), ('оборот', 'оберт'), ('вращени', 'оберт'), ('энерги', 'енергі'), ('крутящ', 'крутн'), ('напряжени', 'напруг'), ('емкост', 'ємн'), ('ход', 'хід')]
def concept(n):
    n = n.lower(); return [c for c in CONCEPTS if c[0] in n]
nums = lambda s: sorted(re.findall(r'\d+(?:[.,]\d+)?', re.sub(r'(?<=\d)\.(?=\d{3}\b)', '', s)))
def clean(n, uk=False):
    n = re.sub(r'^\s*Max\b', 'Макс.', n); n = re.sub(r'^\s*Макс\b(?!\.)', 'Макс.', n)
    n = re.sub(r'\bØ\s*', 'диаметр ' if not uk else 'діаметр ', n); n = re.sub(r'\s+', ' ', n).strip(' :')
    return n[0].upper() + n[1:] if n else n
out = collections.defaultdict(list); skipped = collections.Counter()
for l in open(W + '/lost_old.tsv'):
    pid, base, name, val, miss = l.rstrip('\n').split('\t')
    if not name: skipped['no name'] += 1; continue
    have = [r[0] for r in C[pid]['attrs']]
    if any(set(concept(name)) & set(concept(h)) for h in have) and concept(name): skipped['bosch has the fact'] += 1; continue
    ru = O[pid]['2']['specs']; uk = O[pid]['3']['specs']; i = [k for k, x in enumerate(ru) if x[0] == name and x[1] == val][0]
    if len(ru) != len(uk) or i >= len(uk) or nums(uk[i][1]) != nums(val): skipped['no UK pair'] += 1; continue
    out[pid].append([clean(name), clean(uk[i][0], True), val.strip(), uk[i][1].strip()])
import os
FX = {}
for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'keep_fix.tsv')):
    if l.startswith('#') or not l.strip(): continue
    x = l.rstrip('\n').split('\t'); FX[(x[0], x[1])] = x[2:]
def nv(v, uk=False):
    v = re.sub(r'(?<![\d,.])([1-9]\d{0,2})\.(\d{3})\b', r'\1\2', v); v = re.sub(r'(?<=\d)\.(?=\d)', ',', v)
    v = re.sub(r'\s*А\s*\*\s*(ч|год)\b', lambda m: ' А·' + m.group(1), v); v = re.sub(r'(?<=\d)\s*Ач\b', ' А·ч' if not uk else ' А·год', v)
    v = re.sub(r'дБ\s*\(А\)', 'дБ(A)', v); v = v.replace('об / мин', 'об/мин').replace('об / хв', 'об/хв')
    return re.sub(r'\s+', ' ', v).strip()
for pid in list(out):
    rows = []
    for r in out[pid]:
        fx = FX.get((pid, r[0]))
        if fx and fx[0] == '-': continue
        rows.append(fx[:4] if fx else [r[0], r[1], nv(r[2]), nv(r[3], True)])
    out[pid] = rows
json.dump(out, open(W + '/keep_old.json', 'w'), ensure_ascii=False, indent=0)
print(sum(len(v) for v in out.values()), 'rows kept on', len(out), 'cards;', dict(skipped))
