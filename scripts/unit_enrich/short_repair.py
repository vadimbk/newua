#!/usr/bin/env python3
"""short_repair.py <data dir> <pass dir> <round>: everything the checks found (chk_spark.json, chk_ai.json, cmp_spark.json, cmp_ai.json, bad.tsv, my own remarks in
short_notes.tsv: pid, remark) -> prompts txt/rep<round>/tr_in_NN.txt that correct the texts; the checks run again on the answers."""
import sys, os, json
D, PD, RND = sys.argv[1:4]; ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.argv = ['x', D, PD, 'none']; exec(open(f'{ROOT}/scripts/unit_enrich/short_cmp.py').read().split("C = cmps()")[0].replace("sys.argv[1:4]; ROOT", "sys.argv[1:4]; ROOT"))
C = cmps(); W = {}; jl = lambda n: json.load(open(f'{D}/txt/{n}')) if os.path.exists(f'{D}/txt/{n}') else {}
def add(p, x): W.setdefault(p, []).append(x)
for n in ('chk_spark.json', 'chk_ai.json'):
    for p, r in jl(n).items():
        if r['t'] == T.get(p) and r['a'].strip() != 'OK': add(p, r['a'].strip()[:1200])
for n in ('cmp_spark.json', 'cmp_ai.json'):
    R = jl(n)
    for p, l in C.items():
        for s, m in l:
            if s in R and not R[s][1].lstrip('*_ ').upper().startswith('YES'): add(p, f'COMPARISON NOT CONFIRMED: "{s}" - {R[s][1][:400]}')
for l in open(f'{D}/txt/bad.tsv'):
    c = l.rstrip('\n').split('\t')
    if c[1] != 'no answer' and c[0] in T: add(c[0], 'FORMAL CHECK: ' + c[1])
nf = f'{ROOT}/scripts/unit_enrich/short_notes.tsv'
for l in open(nf) if os.path.exists(nf) else []:
    c = l.rstrip('\n').split('\t')
    if len(c) == 3 and c[0] == RND: add(c[1], c[2])
RL = open(f'{ROOT}/scripts/unit_enrich/short_rules.txt').read().split('Facts:')[1].split('Products:')[0]
H = '''You correct product descriptions of an online shop of measuring instruments. For every product you get its full data, the present text (two RU and two UK paragraphs) and REMARKS of the checkers.
Correct the texts: a statement that is wrong or is not in the data is replaced by a true one from the data, or by general, always true words about the use of this type of tool, or removed. If a remark is itself wrong (the statement IS confirmed by the data), keep the statement. A comparison that is not confirmed is removed or made exact, comparing only what the data of both models show. Keep everything else as it is; keep the length of the RU text at SIZE characters: when something is removed, add another useful thing from the data. RU and UK say the same.
Answer with ONE ```tsv code block, one line per product, every product, 5 fields divided by TAB: id<TAB>RU paragraph 1<TAB>RU paragraph 2<TAB>UK paragraph 1<TAB>UK paragraph 2

Facts:''' + RL + '\nProducts:\n\n'
os.makedirs(f'{D}/txt/rep{RND}', exist_ok=True); L = [p for p in S if p in W]; k = 0
for i in range(0, len(L), 7):
    k += 1; open(f'{D}/txt/rep{RND}/tr_in_{k:02d}.txt', 'w').write(H + '\n\n'.join(f'### {p}\nSIZE: {"350-600" if "SIZE: 350" in P[p] else "600-900"}\n' + block(p).split('\n=== NEW TEXT RU')[0] + '\nPRESENT TEXT:\nRU1: ' + T[p][0] + '\nRU2: ' + T[p][1] + '\nUK1: ' + T[p][2] + '\nUK2: ' + T[p][3] + '\nREMARKS:\n- ' + '\n- '.join(W[p]) for p in L[i:i + 7]) + '\n')
print(len(L), 'texts to correct', k, 'files'); json.dump(W, open(f'{D}/txt/rep{RND}/remarks.json', 'w'), ensure_ascii=False)
